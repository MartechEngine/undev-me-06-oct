from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.dependencies import get_db, get_current_user
from app.crud import project as project_crud
from app.models.user import User
from app.services.content_audit_service import EnhancedContentAuditService
from app.schemas.content_audit import ContentAuditCreate, ContentAudit, ContentAuditResult, ContentAuditInsight
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

def get_content_audit_service(db: Session = Depends(get_db)) -> EnhancedContentAuditService:
    return EnhancedContentAuditService(db)

@router.post("/projects/{project_id}/content-audits", response_model=ContentAudit, status_code=202)
async def create_content_audit(
    project_id: int,
    audit_create: ContentAuditCreate,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create and start a comprehensive content audit for a project.
    
    This endpoint initiates a multi-stage content audit process including:
    - Website crawling and URL discovery
    - SEO analysis and content quality assessment
    - Freshness and performance evaluation
    - AI-powered insights generation
    - Actionable recommendations
    
    The audit runs asynchronously and progress can be tracked via SSE events.
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Create and start audit
        audit = await audit_service.create_audit(
            project_id=project_id,
            user_id=current_user.id,
            audit_create=audit_create
        )
        
        logger.info(f"Content audit created: {audit.audit_id} for project {project_id}")
        return audit
        
    except Exception as e:
        logger.error(f"Failed to create content audit: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create content audit")

@router.get("/projects/{project_id}/content-audits", response_model=List[ContentAudit])
def list_content_audits(
    project_id: int,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all content audits for a specific project.
    
    Returns audits ordered by creation date (most recent first) with
    summary information including status, progress, and key metrics.
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        audits = audit_service.get_audits_for_project(project_id=project_id)
        return audits
        
    except Exception as e:
        logger.error(f"Failed to list content audits: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve content audits")

@router.get("/content-audits/{audit_id}", response_model=ContentAudit)
def get_content_audit(
    audit_id: int,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve a specific content audit with complete details.
    
    Returns comprehensive audit information including status, progress,
    summary metrics, AI insights, and metadata.
    """
    try:
        audit = audit_service.get_audit(audit_id=audit_id)
        if not audit:
            raise HTTPException(status_code=404, detail="Content audit not found")
        
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=audit.project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return audit
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get content audit: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve content audit")


@router.get("/content-audits/{audit_id}/results", response_model=List[ContentAuditResult])
def get_audit_results(
    audit_id: int,
    limit: int = Query(100, ge=1, le=1000, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed results for a content audit with pagination.
    
    Returns individual page analysis results including SEO scores,
    content quality metrics, recommendations, and identified issues.
    """
    try:
        audit = audit_service.get_audit(audit_id=audit_id)
        if not audit:
            raise HTTPException(status_code=404, detail="Content audit not found")
        
        project = project_crud.get_owned_project(db=db, project_id=audit.project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=403, detail="Access denied")
        
        results = audit_service.get_audit_results(audit_id=audit_id, limit=limit, offset=offset)
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get audit results: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve audit results")


@router.get("/content-audits/{audit_id}/insights", response_model=List[ContentAuditInsight])
def get_audit_insights(
    audit_id: int,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get AI-generated insights and recommendations for a content audit.
    
    Returns actionable insights including content gaps, optimization
    opportunities, trends, and strategic recommendations with impact estimates.
    """
    try:
        audit = audit_service.get_audit(audit_id=audit_id)
        if not audit:
            raise HTTPException(status_code=404, detail="Content audit not found")
        
        project = project_crud.get_owned_project(db=db, project_id=audit.project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=403, detail="Access denied")
        
        insights = audit_service.get_audit_insights(audit_id=audit_id)
        return insights
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get audit insights: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve audit insights")


@router.delete("/content-audits/{audit_id}")
def delete_content_audit(
    audit_id: int,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a content audit and all associated results.
    
    This permanently removes the audit, all page analysis results,
    insights, and related data. This action cannot be undone.
    """
    try:
        audit = audit_service.get_audit(audit_id=audit_id)
        if not audit:
            raise HTTPException(status_code=404, detail="Content audit not found")
        
        project = project_crud.get_owned_project(db=db, project_id=audit.project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=403, detail="Access denied")
        
        db.delete(audit)
        db.commit()
        
        logger.info(f"Content audit deleted: {audit.audit_id} by user {current_user.id}")
        return {"message": "Content audit deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete content audit: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete content audit")


@router.post("/content-audits/{audit_id}/cancel")
def cancel_content_audit(
    audit_id: int,
    audit_service: EnhancedContentAuditService = Depends(get_content_audit_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cancel a running content audit.
    
    Stops the audit process if it's currently running and marks it as canceled.
    Partial results may be available depending on how far the audit progressed.
    """
    try:
        audit = audit_service.get_audit(audit_id=audit_id)
        if not audit:
            raise HTTPException(status_code=404, detail="Content audit not found")
        
        project = project_crud.get_owned_project(db=db, project_id=audit.project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=403, detail="Access denied")
        
        if audit.status in ['completed', 'failed', 'canceled']:
            raise HTTPException(status_code=400, detail="Audit cannot be canceled in current status")
        
        audit.status = 'canceled'
        audit.error_message = f"Canceled by user {current_user.email}"
        db.commit()
        
        logger.info(f"Content audit canceled: {audit.audit_id} by user {current_user.id}")
        return {"message": "Content audit canceled successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel content audit: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to cancel content audit")




