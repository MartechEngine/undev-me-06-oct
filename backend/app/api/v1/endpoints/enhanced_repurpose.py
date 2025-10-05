"""
Enhanced Content Repurpose API Endpoints

Comprehensive API for content repurposing with multi-format output generation,
job management, template handling, and real-time progress tracking.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.project import Project
from app.models.content_repurpose import ContentRepurposingJob, RepurposeOutput as ContentRepurposeOutput, RepurposeTemplate
from app.schemas.repurpose import (
    ContentRepurposingJobCreate, ContentRepurposingJob as ContentRepurposingJobSchema,
    ContentRepurposeOutput as ContentRepurposeOutputSchema,
    RepurposeTemplateCreate, RepurposeTemplate as RepurposeTemplateSchema
)
from app.services.enhanced_repurpose_service import EnhancedRepurposeService
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


def get_project_or_404(db: Session, project_id: int, user: User) -> Project:
    """Get project and verify user access."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if user has access to project
    if project.user_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied to project")
    
    return project


@router.post("/projects/{project_id}/repurpose", response_model=ContentRepurposingJobSchema)
async def create_repurpose_job(
    project_id: int,
    job_create: ContentRepurposingJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new content repurposing job."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Validate input
    if not any([job_create.source_text, job_create.source_url, job_create.original_content_draft_id]):
        raise HTTPException(
            status_code=400, 
            detail="At least one content source must be provided"
        )
    
    # Create repurpose service
    repurpose_service = EnhancedRepurposeService(db)
    
    try:
        # Create and start job
        job = await repurpose_service.create_repurpose_job(
            project_id=project_id,
            user_id=current_user.id,
            job_create=job_create
        )
        
        logger.info(f"Created repurpose job {job.job_id} for project {project_id}")
        return job
        
    except Exception as e:
        logger.error(f"Failed to create repurpose job: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create repurpose job: {str(e)}")


@router.get("/projects/{project_id}/repurpose", response_model=List[ContentRepurposingJobSchema])
def list_repurpose_jobs(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List repurpose jobs for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Build query
    query = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.project_id == project_id
    )
    
    # Filter by status if provided
    if status:
        query = query.filter(ContentRepurposingJob.status == status)
    
    # Apply pagination and ordering
    jobs = query.order_by(ContentRepurposingJob.created_at.desc()).offset(skip).limit(limit).all()
    
    return jobs


@router.get("/projects/{project_id}/repurpose/{job_id}", response_model=ContentRepurposingJobSchema)
def get_repurpose_job(
    project_id: int,
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific repurpose job."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get job
    job = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.id == job_id,
        ContentRepurposingJob.project_id == project_id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Repurpose job not found")
    
    return job


@router.get("/projects/{project_id}/repurpose/{job_id}/outputs", response_model=List[ContentRepurposeOutputSchema])
def get_job_outputs(
    project_id: int,
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get outputs for a repurpose job."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Verify job exists and belongs to project
    job = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.id == job_id,
        ContentRepurposingJob.project_id == project_id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Repurpose job not found")
    
    # Get outputs
    outputs = db.query(ContentRepurposeOutput).filter(
        ContentRepurposeOutput.job_id == job_id
    ).all()
    
    return outputs


@router.get("/projects/{project_id}/repurpose/{job_id}/outputs/{output_id}", response_model=ContentRepurposeOutputSchema)
def get_job_output(
    project_id: int,
    job_id: int,
    output_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific output from a repurpose job."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Verify job exists and belongs to project
    job = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.id == job_id,
        ContentRepurposingJob.project_id == project_id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Repurpose job not found")
    
    # Get specific output
    output = db.query(ContentRepurposeOutput).filter(
        ContentRepurposeOutput.id == output_id,
        ContentRepurposeOutput.job_id == job_id
    ).first()
    
    if not output:
        raise HTTPException(status_code=404, detail="Output not found")
    
    return output


@router.delete("/projects/{project_id}/repurpose/{job_id}")
def delete_repurpose_job(
    project_id: int,
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a repurpose job and its outputs."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get job
    job = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.id == job_id,
        ContentRepurposingJob.project_id == project_id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Repurpose job not found")
    
    # Delete outputs first
    db.query(ContentRepurposeOutput).filter(ContentRepurposeOutput.job_id == job_id).delete()
    
    # Delete job
    db.delete(job)
    db.commit()
    
    logger.info(f"Deleted repurpose job {job.job_id} for project {project_id}")
    
    return {"message": "Repurpose job deleted successfully"}


@router.post("/projects/{project_id}/repurpose/{job_id}/cancel")
def cancel_repurpose_job(
    project_id: int,
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cancel a running repurpose job."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get job
    job = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.id == job_id,
        ContentRepurposingJob.project_id == project_id
    ).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Repurpose job not found")
    
    # Check if job can be cancelled
    if job.status in ["completed", "failed", "cancelled"]:
        raise HTTPException(status_code=400, detail="Job cannot be cancelled in current status")
    
    # Cancel job
    job.status = "cancelled"
    job.error_message = "Job cancelled by user"
    db.commit()
    
    logger.info(f"Cancelled repurpose job {job.job_id} for project {project_id}")
    
    return {"message": "Repurpose job cancelled successfully"}


# Template Management Endpoints

@router.post("/projects/{project_id}/repurpose/templates", response_model=RepurposeTemplateSchema)
def create_repurpose_template(
    project_id: int,
    template_create: RepurposeTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new repurpose template."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Create template
    template = RepurposeTemplate(
        project_id=project_id,
        created_by_id=current_user.id,
        **template_create.dict()
    )
    
    db.add(template)
    db.commit()
    db.refresh(template)
    
    logger.info(f"Created repurpose template {template.id} for project {project_id}")
    
    return template


@router.get("/projects/{project_id}/repurpose/templates", response_model=List[RepurposeTemplateSchema])
def list_repurpose_templates(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    content_format: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List repurpose templates for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Build query
    query = db.query(RepurposeTemplate).filter(
        RepurposeTemplate.project_id == project_id
    )
    
    # Apply filters
    if content_format:
        query = query.filter(RepurposeTemplate.content_format == content_format)
    
    if is_active is not None:
        query = query.filter(RepurposeTemplate.is_active == is_active)
    
    # Apply pagination and ordering
    templates = query.order_by(RepurposeTemplate.created_at.desc()).offset(skip).limit(limit).all()
    
    return templates


@router.get("/projects/{project_id}/repurpose/templates/{template_id}", response_model=RepurposeTemplateSchema)
def get_repurpose_template(
    project_id: int,
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific repurpose template."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get template
    template = db.query(RepurposeTemplate).filter(
        RepurposeTemplate.id == template_id,
        RepurposeTemplate.project_id == project_id
    ).first()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template


@router.put("/projects/{project_id}/repurpose/templates/{template_id}", response_model=RepurposeTemplateSchema)
def update_repurpose_template(
    project_id: int,
    template_id: int,
    template_update: RepurposeTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a repurpose template."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get template
    template = db.query(RepurposeTemplate).filter(
        RepurposeTemplate.id == template_id,
        RepurposeTemplate.project_id == project_id
    ).first()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Update template
    for field, value in template_update.dict(exclude_unset=True).items():
        setattr(template, field, value)
    
    db.commit()
    db.refresh(template)
    
    logger.info(f"Updated repurpose template {template_id} for project {project_id}")
    
    return template


@router.delete("/projects/{project_id}/repurpose/templates/{template_id}")
def delete_repurpose_template(
    project_id: int,
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a repurpose template."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get template
    template = db.query(RepurposeTemplate).filter(
        RepurposeTemplate.id == template_id,
        RepurposeTemplate.project_id == project_id
    ).first()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Delete template
    db.delete(template)
    db.commit()
    
    logger.info(f"Deleted repurpose template {template_id} for project {project_id}")
    
    return {"message": "Template deleted successfully"}


# Analytics and Statistics Endpoints

@router.get("/projects/{project_id}/repurpose/stats")
def get_repurpose_stats(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get repurpose statistics for a project."""
    
    # Verify project access
    project = get_project_or_404(db, project_id, current_user)
    
    # Get job statistics
    total_jobs = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.project_id == project_id
    ).count()
    
    completed_jobs = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.project_id == project_id,
        ContentRepurposingJob.status == "completed"
    ).count()
    
    failed_jobs = db.query(ContentRepurposingJob).filter(
        ContentRepurposingJob.project_id == project_id,
        ContentRepurposingJob.status == "failed"
    ).count()
    
    # Get output statistics
    total_outputs = db.query(ContentRepurposeOutput).join(ContentRepurposingJob).filter(
        ContentRepurposingJob.project_id == project_id
    ).count()
    
    # Calculate success rate
    success_rate = (completed_jobs / total_jobs * 100) if total_jobs > 0 else 0
    
    return {
        "total_jobs": total_jobs,
        "completed_jobs": completed_jobs,
        "failed_jobs": failed_jobs,
        "running_jobs": total_jobs - completed_jobs - failed_jobs,
        "success_rate": round(success_rate, 2),
        "total_outputs": total_outputs,
        "avg_outputs_per_job": round(total_outputs / max(completed_jobs, 1), 2)
    }




