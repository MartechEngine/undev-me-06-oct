import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

from .celery import celery
from app.db.session import SessionLocal
from app.models.import_job import ImportJob
from app.services.imports_events import publish_job_event


@celery.task(name="imports.process_import_csv")
def process_import_csv(job_id: str, file_path: str, mapping: Optional[dict] = None):
    """Celery task stub to process an import job.
    For now, simulates progress and publishes SSE events; replace with real parsing/validation/upserts later.
    """
    db = SessionLocal()
    try:
        job = db.query(ImportJob).filter(ImportJob.job_id == job_id).one_or_none()
        if not job:
            return
        try:
            # Start
            job.state = "parsing"
            job.started_at = datetime.now(timezone.utc)
            job.total_rows = 20000
            db.commit()
            publish_job_event(job_id, {"type": "import.progress", "job_id": job_id, "project_id": job.project_id, "state": job.state, "processed_rows": 0, "total_rows": job.total_rows, "invalid_rows": 0, "percent": 0})

            # Simulate stages
            stages = [
                ("validating", 5000, 10),
                ("batch_upserting", 12000, 60),
                ("batch_upserting", 19850, 95),
            ]
            for state, processed, percent in stages:
                # Sleep in a Celery context using blocking sleep for simplicity
                time.sleep(0.2)
                job.state = state
                job.processed_rows = processed
                db.commit()
                publish_job_event(job_id, {"type": "import.progress", "job_id": job_id, "project_id": job.project_id, "state": state, "processed_rows": processed, "total_rows": job.total_rows, "invalid_rows": job.invalid_rows, "percent": percent})

            # Complete
            time.sleep(0.2)
            job.state = "completed"
            job.processed_rows = 19850
            job.invalid_rows = 150
            db.commit()
            publish_job_event(job_id, {"type": "import.completed", "job_id": job_id, "project_id": job.project_id, "processed_rows": job.processed_rows, "invalid_rows": job.invalid_rows})
        except Exception as e:
            # Mark as failed and publish event
            job.state = "failed"
            db.commit()
            publish_job_event(job_id, {"type": "import.failed", "job_id": job_id, "project_id": job.project_id, "reason": str(e)})
            return
    finally:
        db.close()




