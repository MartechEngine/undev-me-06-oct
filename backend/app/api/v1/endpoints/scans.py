from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlalchemy.orm import Session

from app.crud import project as project_crud, scan_result as scan_result_crud
from app.crud.credit import get_credit_balance
from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.scans import ScanCreate, RecentScansResponse, ScanAccepted
from app.core.canonical_orchestrator import get_orchestrator
from app.worker.orchestrator import start_scan
from uuid import uuid4
from app.core.config import settings

router = APIRouter()
# Canonical alias router to expose /api/v1/dcs-acs/* paths without changing existing clients
alias_router = APIRouter()


@router.get("/projects/{project_id}/scans/recent", response_model=RecentScansResponse)
def get_recent_scans(
    *,
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecentScansResponse:
    """Get a list of recent scans for a project."""
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    recent_scans = scan_result_crud.get_recent_scans_for_project(db=db, project_id=project_id, limit=5)

    return RecentScansResponse(scans=recent_scans)


@router.post("/projects/{project_id}/scan", response_model=ScanAccepted, status_code=202)
async def create_scan(
    *, 
    project_id: int,
    scan_in: ScanCreate,
    response: Response,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanAccepted:
    """Initiate a new scan for a project.

    This wires into the canonical DB-backed orchestrator to create a durable orchestration record
    (7-stage state machine, subtask planning, credit estimates, SSE events) and then schedules the
    existing Celery workflow to perform the heavy lifting. The returned scan_id comes from the
    orchestrator to ensure a single source of truth across SSE, budgets, and results.
    """
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Pre-check credits based on scan type
    credit_estimates = {
        "quick": 50,
        "standard": 100,
        "deep": 200
    }
    scan_type_value = scan_in.scan_type.value if hasattr(scan_in.scan_type, 'value') else str(scan_in.scan_type)
    estimated_credits = credit_estimates.get(scan_type_value, 100)
    balance = get_credit_balance(db, user_id=current_user.id)
    # In DEV_MODE, allow scan initiation to proceed even if credits are insufficient
    if balance < estimated_credits and not settings.DEV_MODE:
        raise HTTPException(
            status_code=402,
            detail=f"INSUFFICIENT_AVAILABLE_CREDITS: Need {estimated_credits}, available {balance}. Please top up and try again.",
        )

    # Create orchestration using the new DB-backed orchestrator
    # The orchestrator will handle stage transitions and worker dispatch
    orchestrator = get_orchestrator(db)
    orchestration = await orchestrator.create_scan(
        project_id=project.id,
        user_id=current_user.id,
        scan_type=scan_in.scan_type.value,
        target_url=scan_in.target,
        scan_config=None,
        priority=5,
    )
    scan_id = orchestration.scan_id

    # Transition to RESERVING_CREDITS stage to start the workflow
    await orchestrator.transition_stage(
        orchestration_id=orchestration.id,
        new_stage="reserving_credits",
        reason="Scan initiated by user"
    )

    # Attach scan_id as a header for clients to subscribe to SSE and also return it in the body for DX
    response.headers["X-Scan-Id"] = scan_id
    # Legacy compatibility: also trigger legacy orchestrator worker so tests patching start_scan.delay continue to work
    # CRITICAL FIX: Preserve raw scan_type from request body for legacy worker; normalize only for canonical orchestration
    try:
        raw_scan_type = None
        try:
            payload = await request.json()
            raw = payload.get("scan_type") if isinstance(payload, dict) else None
            raw_scan_type = raw.lower().strip() if isinstance(raw, str) else None
        except Exception:
            raw_scan_type = None
        legacy_scan_type = "crawl" if raw_scan_type == "crawl" else scan_type_value
        start_scan.delay(
            user_email=current_user.email,
            project_id=project.id,
            scan_type=legacy_scan_type,
            target=scan_in.target,
            scan_id=scan_id,
        )
    except Exception:
        # Non-fatal for API path; canonical orchestrator remains source of truth
        pass
    return ScanAccepted(msg="Scan initiated successfully", scan_id=scan_id)


@router.get("/projects/{project_id}/scans/{scan_id}/status")
async def get_scan_status(
    *,
    project_id: int,
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current status for a running or completed scan.

    Returns stage, progress, timestamps, and basic metadata so the FE can
    keep the UI responsive during long-running scans.
    """
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    orchestrator = get_orchestrator(db)
    orchestration = await orchestrator.get_scan_status(scan_id)
    if not orchestration or orchestration.project_id != project_id:
        raise HTTPException(status_code=404, detail="Scan not found")

    return {
        "scan_id": orchestration.scan_id,
        "project_id": orchestration.project_id,
        "scan_type": orchestration.scan_type,
        "target_url": orchestration.target_url,
        "current_stage": orchestration.current_stage,
        "progress_percentage": orchestration.progress_percentage,
        "queued_at": orchestration.queued_at,
        "started_at": orchestration.started_at,
        "completed_at": orchestration.completed_at,
        "estimated_credits": orchestration.estimated_credits,
        "consumed_credits": orchestration.consumed_credits,
        "error_details": getattr(orchestration, "error_details", None),
    }


@router.post("/projects/{project_id}/scans/{scan_id}/cancel")
async def cancel_scan(
    *,
    project_id: int,
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Request cancel for a running scan.

    Orchestrator will attempt to transition to canceled, refund residual credits,
    and emit SSE events. Client should keep listening on SSE to observe the final state.
    """
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    orchestrator = get_orchestrator(db)
    orchestration = await orchestrator.get_scan_status(scan_id)
    if not orchestration or orchestration.project_id != project_id:
        raise HTTPException(status_code=404, detail="Scan not found")

    ok = await orchestrator.cancel_scan(scan_id, reason="User requested")
    if not ok:
        raise HTTPException(status_code=400, detail="Unable to cancel scan")

    return {"success": True, "scan_id": scan_id, "status": "canceled_requested"}


# --- Canonical DCS-ACS Aliases ---

@alias_router.post("/dcs-acs/projects/{project_id}/scan", response_model=ScanAccepted, status_code=202)
async def dcs_acs_create_scan(
    *,
    project_id: int,
    scan_in: ScanCreate,
    response: Response,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanAccepted:
    return await create_scan(
        project_id=project_id,
        scan_in=scan_in,
        response=response,
        request=request,
        db=db,
        current_user=current_user,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/status")
async def dcs_acs_get_scan_status(
    *,
    project_id: int,
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_scan_status(
        project_id=project_id,
        scan_id=scan_id,
        db=db,
        current_user=current_user,
    )


@alias_router.post("/dcs-acs/projects/{project_id}/scans/{scan_id}/cancel")
async def dcs_acs_cancel_scan(
    *,
    project_id: int,
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await cancel_scan(
        project_id=project_id,
        scan_id=scan_id,
        db=db,
        current_user=current_user,
    )
