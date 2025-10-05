"""
Content Analysis API Endpoints

FastAPI endpoints for content audit, benchmarking, and freshness tracking.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

from app.api import deps
from app.models.user import User
from app.crud import content_analysis as crud
from app.models.content_analysis import ContentAnalysisType, ContentAnalysisStatus
from pydantic import BaseModel

router = APIRouter()


# Pydantic schemas
class ContentAnalysisCreate(BaseModel):
    analysis_type: ContentAnalysisType
    title: str
    description: Optional[str] = None
    target_urls: Optional[List[str]] = None
    competitor_urls: Optional[List[str]] = None
    analysis_config: Optional[Dict[str, Any]] = None


class ContentAnalysisResponse(BaseModel):
    id: str
    analysis_type: str
    status: str
    title: str
    description: Optional[str]
    target_urls: Optional[List[str]]
    competitor_urls: Optional[List[str]]
    summary_metrics: Optional[Dict[str, Any]]
    recommendations: Optional[List[str]]
    total_pages: int
    processed_pages: int
    failed_pages: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ContentPageResponse(BaseModel):
    id: str
    url: str
    title: Optional[str]
    meta_description: Optional[str]
    word_count: Optional[int]
    seo_score: Optional[float]
    readability_score: Optional[float]
    content_quality_score: Optional[float]
    freshness_score: Optional[float]
    issues_found: Optional[List[Dict[str, Any]]]
    suggestions: Optional[List[str]]
    content_age_days: Optional[int]
    analyzed_at: Optional[datetime]

    class Config:
        from_attributes = True


class PortfolioSummaryResponse(BaseModel):
    total_pages: int
    avg_seo_score: float
    avg_readability: float
    total_issues: int
    recent_analyses: List[Dict[str, Any]]


class FreshnessInsightsResponse(BaseModel):
    stale_content_count: int
    avg_content_age: float
    stale_pages: List[Dict[str, Any]]
    update_recommendations: List[str]


# Background task functions
def run_content_audit(db: Session, analysis_id: uuid.UUID, target_urls: List[str]):
    """Background task to run content audit analysis."""
    try:
        # Update status to running
        crud.update_analysis_status(db, analysis_id, ContentAnalysisStatus.RUNNING)
        
        # Mock analysis - in production, this would crawl and analyze URLs
        for i, url in enumerate(target_urls):
            # Simulate analysis
            seo_score = 75 + (i % 25)  # Mock scores
            readability_score = 80 + (i % 20)
            word_count = 800 + (i * 100)
            
            issues = []
            suggestions = []
            
            if seo_score < 80:
                issues.append({"type": "seo", "severity": "medium", "message": "Missing meta description"})
                suggestions.append("Add a compelling meta description")
            
            if word_count < 300:
                issues.append({"type": "content", "severity": "high", "message": "Content too short"})
                suggestions.append("Expand content to at least 300 words")
            
            crud.create_content_page(
                db=db,
                analysis_id=analysis_id,
                url=url,
                title=f"Page Title {i+1}",
                word_count=word_count,
                seo_score=seo_score,
                readability_score=readability_score,
                content_quality_score=(seo_score + readability_score) / 2,
                issues_found=issues,
                suggestions=suggestions
            )
        
        # Generate summary metrics
        summary_metrics = {
            "avg_seo_score": 82.5,
            "avg_readability": 85.0,
            "total_issues": len(target_urls) * 2,
            "pages_analyzed": len(target_urls)
        }
        
        recommendations = [
            "Focus on improving meta descriptions across all pages",
            "Expand content length for better SEO performance",
            "Implement structured data markup"
        ]
        
        # Mark as completed
        crud.update_analysis_status(
            db, analysis_id, ContentAnalysisStatus.COMPLETED,
            summary_metrics=summary_metrics,
            recommendations=recommendations
        )
        
    except Exception as e:
        crud.update_analysis_status(db, analysis_id, ContentAnalysisStatus.FAILED)
        raise e


def run_freshness_analysis(db: Session, analysis_id: uuid.UUID, target_urls: List[str]):
    """Background task to run content freshness analysis."""
    try:
        crud.update_analysis_status(db, analysis_id, ContentAnalysisStatus.RUNNING)
        
        # Mock freshness analysis
        for i, url in enumerate(target_urls):
            age_days = 30 + (i * 45)  # Mock content age
            freshness_score = max(100 - (age_days / 3), 20)  # Decreases with age
            
            page = crud.create_content_page(
                db=db,
                analysis_id=analysis_id,
                url=url,
                title=f"Content Page {i+1}",
                word_count=600 + (i * 50)
            )
            
            # Update freshness-specific fields
            page.content_age_days = age_days
            page.freshness_score = freshness_score
            page.last_modified = datetime.utcnow()
            db.commit()
        
        summary_metrics = {
            "avg_content_age": 120,
            "stale_pages_count": 3,
            "freshness_score": 65
        }
        
        recommendations = [
            "Update content older than 90 days",
            "Implement regular content review schedule",
            "Add publication dates to all content"
        ]
        
        crud.update_analysis_status(
            db, analysis_id, ContentAnalysisStatus.COMPLETED,
            summary_metrics=summary_metrics,
            recommendations=recommendations
        )
        
    except Exception as e:
        crud.update_analysis_status(db, analysis_id, ContentAnalysisStatus.FAILED)
        raise e


# API endpoints
@router.post("/analyses", response_model=ContentAnalysisResponse, status_code=201)
def create_analysis(
    project_id: int,
    analysis_in: ContentAnalysisCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Create a new content analysis."""
    analysis = crud.create_analysis(
        db=db,
        user_id=current_user.id,
        project_id=project_id,
        **analysis_in.dict()
    )
    
    # Start background analysis
    if analysis_in.target_urls:
        if analysis_in.analysis_type == ContentAnalysisType.AUDIT:
            background_tasks.add_task(run_content_audit, db, analysis.id, analysis_in.target_urls)
        elif analysis_in.analysis_type == ContentAnalysisType.FRESHNESS:
            background_tasks.add_task(run_freshness_analysis, db, analysis.id, analysis_in.target_urls)
    
    return analysis


@router.get("/analyses", response_model=List[ContentAnalysisResponse])
def list_analyses(
    project_id: Optional[int] = Query(None),
    analysis_type: Optional[ContentAnalysisType] = Query(None),
    status: Optional[ContentAnalysisStatus] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """List content analyses."""
    return crud.list_analyses(
        db=db,
        user_id=current_user.id,
        project_id=project_id,
        analysis_type=analysis_type,
        status=status,
        limit=limit,
        offset=offset
    )


@router.get("/analyses/{analysis_id}", response_model=ContentAnalysisResponse)
def get_analysis(
    analysis_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get a content analysis by ID."""
    try:
        analysis_uuid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid analysis ID format")
    
    analysis = crud.get_analysis(db, analysis_uuid, current_user.id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Content analysis not found")
    
    return analysis


@router.get("/analyses/{analysis_id}/pages", response_model=List[ContentPageResponse])
def get_analysis_pages(
    analysis_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get pages for a content analysis."""
    try:
        analysis_uuid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid analysis ID format")
    
    # Verify user owns the analysis
    analysis = crud.get_analysis(db, analysis_uuid, current_user.id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Content analysis not found")
    
    return crud.get_analysis_pages(db, analysis_uuid)


@router.get("/portfolio-summary", response_model=PortfolioSummaryResponse)
def get_portfolio_summary(
    project_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get portfolio summary for content audit."""
    summary = crud.get_portfolio_summary(db, current_user.id, project_id)
    return PortfolioSummaryResponse(**summary)


@router.get("/freshness-insights", response_model=FreshnessInsightsResponse)
def get_freshness_insights(
    project_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get content freshness insights."""
    insights = crud.get_freshness_insights(db, current_user.id, project_id)
    return FreshnessInsightsResponse(**insights)


@router.post("/quick-audit", response_model=ContentAnalysisResponse, status_code=201)
def create_quick_audit(
    project_id: int,
    urls: List[str],
    background_tasks: BackgroundTasks,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Create a quick content audit for specific URLs."""
    analysis = crud.create_analysis(
        db=db,
        user_id=current_user.id,
        project_id=project_id,
        analysis_type=ContentAnalysisType.AUDIT,
        title=f"Quick Audit - {len(urls)} pages",
        description="Quick content audit analysis",
        target_urls=urls
    )
    
    # Start background audit
    background_tasks.add_task(run_content_audit, db, analysis.id, urls)
    
    return analysis
