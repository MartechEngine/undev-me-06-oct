from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.api import deps
from app.models.user import User
from app.services.content_repurpose_service import ContentRepurposeService
from app.services.credit_service import CreditService
from app.core.sse_manager import SSEManager
from app.schemas.content_repurpose import (
    ContentRepurposingJobOut,
    ContentRepurposingJobCreate,
    CreditEstimateRequest,
    CreditEstimateResponse
)

router = APIRouter()

def get_repurpose_service(
    db: Session = Depends(deps.get_db),
    credit_service: CreditService = Depends(deps.get_credit_service),
    sse_manager: SSEManager = Depends(deps.get_sse_manager)
) -> ContentRepurposeService:
    return ContentRepurposeService(db, credit_service, sse_manager)

@router.post("/projects/{project_id}/repurpose-jobs", response_model=ContentRepurposingJobOut, status_code=201)
def create_repurposing_job(
    project_id: int,
    job_in: ContentRepurposingJobCreate,
    repurpose_service: ContentRepurposeService = Depends(get_repurpose_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Create a new content repurposing job.
    """
    # TODO: Add authorization check to ensure user has access to the project
    try:
        job = repurpose_service.create_repurposing_job(
            project_id=project_id, 
            user_id=current_user.id, 
            job_in=job_in
        )
        return job
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/projects/{project_id}/repurpose-jobs", response_model=List[ContentRepurposingJobOut])
def list_repurposing_jobs(
    project_id: int,
    repurpose_service: ContentRepurposeService = Depends(get_repurpose_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    List all content repurposing jobs for a project.
    """
    # TODO: Add authorization check
    jobs = repurpose_service.get_jobs_for_project(project_id=project_id)
    return jobs

@router.get("/repurpose-jobs/{job_id}", response_model=ContentRepurposingJobOut)
def get_repurposing_job(
    job_id: int,
    repurpose_service: ContentRepurposeService = Depends(get_repurpose_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get the status and result of a specific repurposing job.
    """
    job = repurpose_service.get_job(job_id=job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    # TODO: Add authorization check to ensure user has access to the project this job belongs to
    return job

@router.post("/estimate-credits", response_model=CreditEstimateResponse)
def estimate_repurpose_credits(
    request: CreditEstimateRequest,
    repurpose_service: ContentRepurposeService = Depends(get_repurpose_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Estimate credits needed for a repurposing job.
    """
    result = repurpose_service.estimate_credits(
        user_id=current_user.id,
        source_content=request.source_content,
        target_outputs=request.target_outputs,
    )
    return result




