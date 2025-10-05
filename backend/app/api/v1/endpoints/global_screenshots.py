"""
Global Screenshots API Endpoints - Phase 6.0

API endpoints for global screenshot viewer with AI-powered insights
and coordinate annotations for visual-first Site Audit experience.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.user import User
from app.models.project import Project
from app.services.global_screenshot_viewer import GlobalScreenshotViewerService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/pages/{page_id}/screenshots", response_model=Dict[str, Any])
async def get_page_screenshots(
    page_id: int,
    project: Project = Depends(get_owned_project),
    include_ai_insights: bool = Query(True, description="Include AI-generated insights"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get screenshots for a specific page with optional AI insights.
    
    Powers visual-first Site Audit experience and On-Page Checker.
    Includes signed URLs for secure screenshot access and AI-powered
    coordinate annotations for frontend overlay rendering.
    """
    try:
        service = GlobalScreenshotViewerService(db)
        
        screenshots_data = service.get_page_screenshots(
            project_id=project.id,
            page_id=page_id,
            include_ai_insights=include_ai_insights
        )
        
        return {
            "success": True,
            "data": screenshots_data,
            "message": f"Screenshots retrieved for page {page_id}"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting page screenshots: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pages/screenshots/bulk", response_model=Dict[str, Any])
async def get_bulk_screenshots(
    page_ids: List[int] = Query(..., description="List of page IDs"),
    screenshot_types: Optional[List[str]] = Query(None, description="Filter by screenshot types"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get screenshots for multiple pages efficiently.
    
    Optimized for bulk operations when loading multiple page screenshots
    in dashboard views or batch processing scenarios.
    """
    try:
        if len(page_ids) > 50:
            raise HTTPException(
                status_code=400, 
                detail="Maximum 50 pages allowed per bulk request"
            )
        
        service = GlobalScreenshotViewerService(db)
        
        bulk_data = service.get_bulk_screenshots(
            project_id=project.id,
            page_ids=page_ids,
            screenshot_types=screenshot_types
        )
        
        return {
            "success": True,
            "data": bulk_data,
            "message": f"Bulk screenshots retrieved for {len(page_ids)} pages"
        }
        
    except Exception as e:
        logger.error(f"Error getting bulk screenshots: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/screenshots/stats", response_model=Dict[str, Any])
async def get_screenshot_stats(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics about screenshots for a project.
    
    Provides overview of screenshot availability, AI insights generated,
    storage usage, and other metrics for project dashboard.
    """
    try:
        service = GlobalScreenshotViewerService(db)
        
        stats = service.get_screenshot_stats(project_id=project.id)
        
        return {
            "success": True,
            "data": stats,
            "message": "Screenshot statistics retrieved"
        }
        
    except Exception as e:
        logger.error(f"Error getting screenshot stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/pages/{page_id}/screenshots/refresh", response_model=Dict[str, Any])
async def refresh_page_screenshots(
    page_id: int,
    force_regenerate_ai: bool = Query(False, description="Force regenerate AI insights"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Refresh screenshots and AI insights for a specific page.
    
    Triggers new screenshot capture and optionally regenerates AI insights.
    Useful for getting updated visual data after page changes.
    """
    try:
        # Mock refresh operation - will be replaced with real screenshot capture
        refresh_data = {
            "page_id": page_id,
            "project_id": project.id,
            "refresh_initiated": True,
            "estimated_completion": "2-3 minutes",
            "force_regenerate_ai": force_regenerate_ai,
            "job_id": f"refresh_{page_id}_{project.id}"
        }
        
        logger.info(f"Screenshot refresh initiated for page {page_id}")
        
        return {
            "success": True,
            "data": refresh_data,
            "message": f"Screenshot refresh initiated for page {page_id}"
        }
        
    except Exception as e:
        logger.error(f"Error refreshing page screenshots: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/ai-insights/{insight_id}", response_model=Dict[str, Any])
async def get_ai_insight_details(
    insight_id: str,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed information about a specific AI insight.
    
    Provides comprehensive details about AI-generated insights including
    confidence scores, suggested fixes, and related recommendations.
    """
    try:
        # Mock insight details - will be replaced with real AI insight retrieval
        insight_details = {
            "insight_id": insight_id,
            "project_id": project.id,
            "type": "performance",
            "title": "Large Contentful Paint Issue",
            "description": "The hero image is causing slow LCP. Consider optimizing image size and format.",
            "severity": "high",
            "confidence": 0.92,
            "coordinates": {"x": 150, "y": 200, "width": 800, "height": 400},
            "suggested_fix": "Compress hero image and use WebP format",
            "impact_score": 8.5,
            "related_insights": ["insight_4", "insight_7"],
            "technical_details": {
                "current_lcp": "3.2s",
                "target_lcp": "<2.5s",
                "image_size": "1.2MB",
                "recommended_size": "<500KB"
            },
            "generated_at": "2025-08-30T16:00:00Z",
            "model_version": "gemini-pro-vision-1.0"
        }
        
        return {
            "success": True,
            "data": insight_details,
            "message": f"AI insight {insight_id} details retrieved"
        }
        
    except Exception as e:
        logger.error(f"Error getting AI insight details: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")




