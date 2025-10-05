import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, sessionmaker

from app.core.dependencies import get_db, get_current_user
from app.db.session import SessionLocal
from app.models.user import User
from app.models.import_job import ImportJob
from app.schemas.imports import ImportAccepted, ImportJobOut
from app.services.imports_events import publish_job_event, job_event_stream
from pathlib import Path
from app.core.config import settings

router = APIRouter()


# --- Helpers ---

def _new_job_id() -> str:
    return f"imp_{uuid.uuid4().hex[:12]}"


def _ensure_project_access(db: Session, current_user: User, project_id: int):
    from app.crud import project as project_crud

    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")


async def _persist_uploaded_file(job_id: str, file: UploadFile) -> Path:
    """Save the uploaded CSV under settings.UPLOAD_DIR as <job_id>.csv and return its path."""
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{job_id}.csv"
    # Stream read to file to avoid loading entire file in memory
    with dest.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
    await file.seek(0)
    return dest




# --- Endpoints ---

@router.post("/projects/{project_id}/imports/backlinks.csv", response_model=ImportAccepted, status_code=202)
async def queue_backlinks_import(
    project_id: int,
    file: UploadFile = File(...),
    mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_project_access(db, current_user, project_id)

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="File must be a .csv")

    job_id = _new_job_id()
    job = ImportJob(
        job_id=job_id,
        project_id=project_id,
        created_by_user_id=current_user.id,
        type="backlinks",
        state="queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Persist file and enqueue Celery task
    try:
        mapping_dict = json.loads(mapping) if mapping else None
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="Invalid JSON in mapping")

    dest_path = await _persist_uploaded_file(job_id, file)
    publish_job_event(job_id, {"type": "import.queued", "job_id": job_id, "project_id": project_id})
    # In simulation mode, avoid Celery and advance states synchronously for tests
    if getattr(settings, "IMPORTS_SIMULATE_IN_APP", False) or getattr(settings, "DEV_MODE", False):
        for new_state, evt_type in (
            ("parsing", "import.parsing"),
            ("validating", "import.validating"),
            ("batch_upserting", "import.batch_upserting"),
            ("completed", "import.completed"),
        ):
            job.state = new_state
            job.updated_at = datetime.now(timezone.utc)
            db.add(job)
            db.commit()
            db.refresh(job)
            publish_job_event(job_id, {"type": evt_type, "job_id": job_id, "project_id": project_id})
    else:
        # Enqueue background processing via Celery only when not simulating
        from app.worker.imports import process_import_csv
        process_import_csv.delay(job_id=job_id, file_path=str(dest_path), mapping=mapping_dict)

    return ImportAccepted(job_id=job.job_id, queued_at=job.queued_at)


@router.post("/projects/{project_id}/imports/keywords.csv", response_model=ImportAccepted, status_code=202)
async def queue_keywords_import(
    project_id: int,
    file: UploadFile = File(...),
    mapping: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_project_access(db, current_user, project_id)

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="File must be a .csv")

    job_id = _new_job_id()
    job = ImportJob(
        job_id=job_id,
        project_id=project_id,
        created_by_user_id=current_user.id,
        type="keywords",
        state="queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        mapping_dict = json.loads(mapping) if mapping else None
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="Invalid JSON in mapping")

    dest_path = await _persist_uploaded_file(job_id, file)
    publish_job_event(job_id, {"type": "import.queued", "job_id": job_id, "project_id": project_id})
    if getattr(settings, "IMPORTS_SIMULATE_IN_APP", False) or getattr(settings, "DEV_MODE", False):
        for new_state, evt_type in (
            ("parsing", "import.parsing"),
            ("validating", "import.validating"),
            ("batch_upserting", "import.batch_upserting"),
            ("completed", "import.completed"),
        ):
            job.state = new_state
            job.updated_at = datetime.now(timezone.utc)
            db.add(job)
            db.commit()
            db.refresh(job)
            publish_job_event(job_id, {"type": evt_type, "job_id": job_id, "project_id": project_id})
    else:
        from app.worker.imports import process_import_csv
        process_import_csv.delay(job_id=job_id, file_path=str(dest_path), mapping=mapping_dict)

    return ImportAccepted(job_id=job.job_id, queued_at=job.queued_at)


@router.get("/imports/{job_id}", response_model=ImportJobOut)
def get_import_job(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ImportJob).filter(ImportJob.job_id == job_id).one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Optional: ensure user owns the project
    from app.crud import project as project_crud

    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=job.project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Job not found")

    return job


@router.get("/imports/{job_id}/events")
async def import_events(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ImportJob).filter(ImportJob.job_id == job_id).one_or_none()
    if not job:
        async def _err():
            yield f"data: {json.dumps({'type': 'error', 'message': 'job_not_found'})}\n\n"
        return StreamingResponse(
            _err(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # Optional: ensure user owns the project
    from app.crud import project as project_crud

    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=job.project_id)
    if not proj:
        async def _err_forbidden():
            yield f"data: {json.dumps({'type': 'error', 'message': 'forbidden'})}\n\n"
        return StreamingResponse(
            _err_forbidden(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return StreamingResponse(
        job_event_stream(job_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )




