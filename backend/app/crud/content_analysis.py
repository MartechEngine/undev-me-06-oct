"""
Content Analysis CRUD Operations

Database operations for content audit, benchmarking, and freshness tracking.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from datetime import datetime
import uuid

from app.models.content_analysis import ContentAnalysis, ContentPage, ContentBenchmark, ContentAnalysisType, ContentAnalysisStatus
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_analysis(
    db: Session,
    user_id: int,
    project_id: int,
    analysis_type: ContentAnalysisType,
    title: str,
    description: Optional[str] = None,
    target_urls: Optional[List[str]] = None,
    competitor_urls: Optional[List[str]] = None,
    analysis_config: Optional[Dict[str, Any]] = None
) -> ContentAnalysis:
    """Create a new content analysis."""
    analysis = ContentAnalysis(
        user_id=user_id,
        project_id=project_id,
        analysis_type=analysis_type.value,
        title=title,
        description=description,
        target_urls=target_urls or [],
        competitor_urls=competitor_urls or [],
        analysis_config=analysis_config or {},
        total_pages=len(target_urls or [])
    )
    
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    
    logger.info(f"Created content analysis: {analysis.id}")
    return analysis


def get_analysis(db: Session, analysis_id: uuid.UUID, user_id: int) -> Optional[ContentAnalysis]:
    """Get a content analysis by ID."""
    return db.query(ContentAnalysis).filter(
        and_(
            ContentAnalysis.id == analysis_id,
            ContentAnalysis.user_id == user_id
        )
    ).first()


def list_analyses(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    analysis_type: Optional[ContentAnalysisType] = None,
    status: Optional[ContentAnalysisStatus] = None,
    limit: int = 50,
    offset: int = 0
) -> List[ContentAnalysis]:
    """List content analyses with filters."""
    query = db.query(ContentAnalysis).filter(ContentAnalysis.user_id == user_id)
    
    if project_id:
        query = query.filter(ContentAnalysis.project_id == project_id)
    
    if analysis_type:
        query = query.filter(ContentAnalysis.analysis_type == analysis_type.value)
    
    if status:
        query = query.filter(ContentAnalysis.status == status.value)
    
    return query.order_by(desc(ContentAnalysis.created_at)).offset(offset).limit(limit).all()


def update_analysis_status(
    db: Session,
    analysis_id: uuid.UUID,
    status: ContentAnalysisStatus,
    summary_metrics: Optional[Dict[str, Any]] = None,
    recommendations: Optional[List[str]] = None
) -> Optional[ContentAnalysis]:
    """Update analysis status and results."""
    analysis = db.query(ContentAnalysis).filter(ContentAnalysis.id == analysis_id).first()
    if not analysis:
        return None
    
    analysis.status = status.value
    
    if status == ContentAnalysisStatus.RUNNING and not analysis.started_at:
        analysis.started_at = datetime.utcnow()
    elif status == ContentAnalysisStatus.COMPLETED:
        analysis.completed_at = datetime.utcnow()
        if summary_metrics:
            analysis.summary_metrics = summary_metrics
        if recommendations:
            analysis.recommendations = recommendations
    
    db.commit()
    db.refresh(analysis)
    
    logger.info(f"Updated analysis status: {analysis_id} -> {status.value}")
    return analysis


def create_content_page(
    db: Session,
    analysis_id: uuid.UUID,
    url: str,
    title: Optional[str] = None,
    meta_description: Optional[str] = None,
    word_count: Optional[int] = None,
    seo_score: Optional[float] = None,
    readability_score: Optional[float] = None,
    content_quality_score: Optional[float] = None,
    issues_found: Optional[List[Dict[str, Any]]] = None,
    suggestions: Optional[List[str]] = None
) -> ContentPage:
    """Create a content page analysis result."""
    page = ContentPage(
        analysis_id=analysis_id,
        url=url,
        title=title,
        meta_description=meta_description,
        word_count=word_count,
        seo_score=seo_score,
        readability_score=readability_score,
        content_quality_score=content_quality_score,
        issues_found=issues_found or [],
        suggestions=suggestions or [],
        analysis_status="completed",
        analyzed_at=datetime.utcnow()
    )
    
    db.add(page)
    db.commit()
    db.refresh(page)
    
    # Update analysis progress
    analysis = db.query(ContentAnalysis).filter(ContentAnalysis.id == analysis_id).first()
    if analysis:
        analysis.processed_pages = (analysis.processed_pages or 0) + 1
        db.commit()
    
    logger.info(f"Created content page analysis: {page.id}")
    return page


def get_analysis_pages(db: Session, analysis_id: uuid.UUID) -> List[ContentPage]:
    """Get all pages for an analysis."""
    return db.query(ContentPage).filter(ContentPage.analysis_id == analysis_id).all()


def get_portfolio_summary(db: Session, user_id: int, project_id: int) -> Dict[str, Any]:
    """Get portfolio summary for content audit."""
    # Get recent completed analyses
    recent_analyses = db.query(ContentAnalysis).filter(
        and_(
            ContentAnalysis.user_id == user_id,
            ContentAnalysis.project_id == project_id,
            ContentAnalysis.status == ContentAnalysisStatus.COMPLETED.value
        )
    ).order_by(desc(ContentAnalysis.completed_at)).limit(5).all()
    
    if not recent_analyses:
        return {
            "total_pages": 0,
            "avg_seo_score": 0,
            "avg_readability": 0,
            "total_issues": 0,
            "recent_analyses": []
        }
    
    # Aggregate metrics from recent analyses
    total_pages = 0
    total_seo_score = 0
    total_readability = 0
    total_issues = 0
    
    for analysis in recent_analyses:
        pages = get_analysis_pages(db, analysis.id)
        total_pages += len(pages)
        
        for page in pages:
            if page.seo_score:
                total_seo_score += page.seo_score
            if page.readability_score:
                total_readability += page.readability_score
            if page.issues_found:
                total_issues += len(page.issues_found)
    
    avg_seo_score = total_seo_score / max(total_pages, 1)
    avg_readability = total_readability / max(total_pages, 1)
    
    return {
        "total_pages": total_pages,
        "avg_seo_score": round(avg_seo_score, 2),
        "avg_readability": round(avg_readability, 2),
        "total_issues": total_issues,
        "recent_analyses": [
            {
                "id": str(analysis.id),
                "title": analysis.title,
                "completed_at": analysis.completed_at.isoformat() if analysis.completed_at else None,
                "pages_analyzed": analysis.processed_pages or 0
            }
            for analysis in recent_analyses
        ]
    }


def create_benchmark(
    db: Session,
    analysis_id: uuid.UUID,
    competitor_domain: str,
    competitor_name: Optional[str] = None,
    avg_content_length: Optional[int] = None,
    avg_seo_score: Optional[float] = None,
    content_volume: Optional[int] = None,
    top_keywords: Optional[List[str]] = None
) -> ContentBenchmark:
    """Create a content benchmark result."""
    benchmark = ContentBenchmark(
        analysis_id=analysis_id,
        competitor_domain=competitor_domain,
        competitor_name=competitor_name,
        avg_content_length=avg_content_length,
        avg_seo_score=avg_seo_score,
        content_volume=content_volume,
        top_keywords=top_keywords or []
    )
    
    db.add(benchmark)
    db.commit()
    db.refresh(benchmark)
    
    logger.info(f"Created content benchmark: {benchmark.id}")
    return benchmark


def get_freshness_insights(db: Session, user_id: int, project_id: int) -> Dict[str, Any]:
    """Get content freshness insights."""
    # Get recent freshness analyses
    freshness_analyses = db.query(ContentAnalysis).filter(
        and_(
            ContentAnalysis.user_id == user_id,
            ContentAnalysis.project_id == project_id,
            ContentAnalysis.analysis_type == ContentAnalysisType.FRESHNESS.value,
            ContentAnalysis.status == ContentAnalysisStatus.COMPLETED.value
        )
    ).order_by(desc(ContentAnalysis.completed_at)).limit(3).all()
    
    if not freshness_analyses:
        return {
            "stale_content_count": 0,
            "avg_content_age": 0,
            "update_recommendations": []
        }
    
    stale_pages = []
    total_age = 0
    page_count = 0
    
    for analysis in freshness_analyses:
        pages = get_analysis_pages(db, analysis.id)
        for page in pages:
            if page.content_age_days and page.content_age_days > 90:  # Consider 90+ days as stale
                stale_pages.append({
                    "url": page.url,
                    "title": page.title,
                    "age_days": page.content_age_days,
                    "freshness_score": page.freshness_score
                })
            
            if page.content_age_days:
                total_age += page.content_age_days
                page_count += 1
    
    avg_age = total_age / max(page_count, 1)
    
    # Generate update recommendations
    recommendations = []
    if len(stale_pages) > 0:
        recommendations.append(f"Update {len(stale_pages)} stale content pieces")
    if avg_age > 180:
        recommendations.append("Consider implementing a regular content refresh schedule")
    
    return {
        "stale_content_count": len(stale_pages),
        "avg_content_age": round(avg_age, 1),
        "stale_pages": stale_pages[:10],  # Top 10 stale pages
        "update_recommendations": recommendations
    }
