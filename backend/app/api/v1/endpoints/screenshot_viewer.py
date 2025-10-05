"""
Screenshot Viewer API Endpoints

REST API endpoints for screenshot viewing with AI insights and coordinate annotations.
Provides secure access to page screenshots with visual analysis capabilities.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from typing import List, Optional, Dict, Any
import json

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.project import Project
from app.models.user import User
from app.models.page_asset import PageAsset
from app.models.crawl_results import CrawlResult
from app.services.global_screenshot_viewer import GlobalScreenshotViewerService
from app.services.ai_insight_overlay import AIInsightOverlayService

router = APIRouter()


@router.get("/pages/{page_id}/screenshots", response_model=Dict[str, Any])
async def get_page_screenshots(
    page_id: int,
    include_ai_insights: bool = Query(True),
    insight_types: Optional[List[str]] = Query(None),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get screenshots for a specific page with optional AI insights.
    
    Returns screenshots with signed URLs, coordinate annotations,
    and AI-powered visual analysis for SEO optimization.
    """
    
    screenshot_service = GlobalScreenshotViewerService(db)
    
    result = await screenshot_service.get_page_screenshots(
        project_id=project.id,
        page_id=page_id,
        include_ai_insights=include_ai_insights,
        insight_types=insight_types
    )
    
    return result


@router.get("/screenshots/bulk", response_model=Dict[str, Any])
async def get_bulk_screenshots(
    page_ids: List[int] = Query(..., max_items=50),
    include_ai_insights: bool = Query(False),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get screenshots for multiple pages in bulk.
    
    Efficient endpoint for loading screenshots across multiple pages
    with optional AI insights for dashboard views.
    """
    
    screenshot_service = GlobalScreenshotViewerService(db)
    
    result = await screenshot_service.get_bulk_screenshots(
        project_id=project.id,
        page_ids=page_ids,
        include_ai_insights=include_ai_insights
    )
    
    return result


@router.get("/screenshots/stats", response_model=Dict[str, Any])
async def get_screenshot_stats(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get screenshot statistics and coverage metrics.
    
    Returns overview of screenshot availability, AI analysis coverage,
    and visual audit progress for the project.
    """
    
    screenshot_service = GlobalScreenshotViewerService(db)
    
    result = await screenshot_service.get_screenshot_stats(project_id=project.id)
    
    return result


@router.post("/screenshots/{screenshot_id}/refresh", response_model=Dict[str, Any])
async def refresh_screenshot(
    screenshot_id: int,
    include_ai_analysis: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Refresh a specific screenshot with new capture and AI analysis.
    
    Triggers new screenshot capture and AI insight generation
    for updated visual analysis.
    """
    
    screenshot_service = GlobalScreenshotViewerService(db)
    
    result = await screenshot_service.refresh_screenshot(
        screenshot_id=screenshot_id,
        user_id=current_user.id,
        include_ai_analysis=include_ai_analysis
    )
    
    return result


@router.get("/ai-insights/{insight_id}/details", response_model=Dict[str, Any])
async def get_ai_insight_details(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific AI insight.
    
    Returns comprehensive analysis, recommendations, and context
    for a specific visual insight annotation.
    """
    
    ai_insight_service = AIInsightOverlayService(db)
    
    result = await ai_insight_service.get_insight_details(
        insight_id=insight_id,
        user_id=current_user.id
    )
    
    return result


@router.post("/screenshots/analyze", response_model=Dict[str, Any])
async def analyze_screenshot_with_ai(
    screenshot_url: str = Query(..., max_length=2000),
    page_url: str = Query(..., max_length=2000),
    analysis_types: Optional[List[str]] = Query(None),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze a screenshot URL with AI for visual insights.
    
    Performs on-demand AI analysis of screenshot images
    for immediate visual feedback and optimization suggestions.
    """
    
    ai_insight_service = AIInsightOverlayService(db)
    
    # Download screenshot data
    import httpx
    async with httpx.AsyncClient() as client:
        response = await client.get(screenshot_url)
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to download screenshot")
        
        screenshot_data = response.content
    
    result = await ai_insight_service.analyze_screenshot(
        screenshot_data=screenshot_data,
        page_url=page_url,
        analysis_types=analysis_types
    )
    
    return result


@router.get("/screenshots/search", response_model=Dict[str, Any])
async def search_screenshots(
    query: str = Query(..., min_length=1, max_length=200),
    filters_json: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Search screenshots by content, insights, or metadata.
    
    Enables finding specific screenshots based on visual content,
    AI insights, or page characteristics for efficient navigation.
    """
    
    # Search in page assets for screenshots
    query_filter = and_(
        PageAsset.project_id == project.id,
        PageAsset.asset_type == "screenshot"
    )
    
    # Add search filters
    if query:
        # Search in associated crawl results
        crawl_subquery = db.query(CrawlResult.id).filter(
            and_(
                CrawlResult.project_id == project.id,
                CrawlResult.url.ilike(f"%{query}%") | 
                CrawlResult.title.ilike(f"%{query}%")
            )
        ).subquery()
        
        query_filter = and_(
            query_filter,
            PageAsset.page_id.in_(crawl_subquery)
        )
    
    # Parse filters JSON if provided and apply additional filters
    filters: Dict[str, Any] = {}
    if filters_json:
        try:
            filters = json.loads(filters_json)
        except json.JSONDecodeError:
            filters = {}

    if filters:
        if filters.get("has_ai_insights"):
            query_filter = and_(query_filter, PageAsset.ai_insights.isnot(None))
        
        if filters.get("min_file_size"):
            query_filter = and_(query_filter, PageAsset.file_size >= filters["min_file_size"])
        
        if filters.get("created_after"):
            from datetime import datetime
            date_filter = datetime.fromisoformat(filters["created_after"])
            query_filter = and_(query_filter, PageAsset.created_at >= date_filter)
    
    # Execute search
    total = db.query(PageAsset).filter(query_filter).count()
    screenshots = db.query(PageAsset).filter(query_filter)\
        .order_by(desc(PageAsset.created_at))\
        .offset(offset).limit(limit).all()
    
    # Format results
    results = []
    for screenshot in screenshots:
        # Get associated page info
        page_info = db.query(CrawlResult).filter(
            CrawlResult.id == screenshot.page_id
        ).first()
        
        results.append({
            "id": screenshot.id,
            "asset_url": screenshot.asset_url,
            "signed_url": screenshot.signed_url,
            "page_info": {
                "id": page_info.id if page_info else None,
                "url": page_info.url if page_info else None,
                "title": page_info.title if page_info else None
            },
            "file_size": screenshot.file_size,
            "ai_insights_count": len(screenshot.ai_insights) if screenshot.ai_insights else 0,
            "created_at": screenshot.created_at.isoformat(),
            "expires_at": screenshot.expires_at.isoformat() if screenshot.expires_at else None
        })
    
    return {
        "query": query,
        "results": results,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total
        },
        "filters_applied": filters or {}
    }


@router.get("/screenshots/compare", response_model=Dict[str, Any])
async def compare_screenshots(
    screenshot_ids: List[int] = Query(..., min_items=2, max_items=4),
    comparison_type: str = Query("side_by_side", pattern="^(side_by_side|overlay|diff)$"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Compare multiple screenshots for visual differences.
    
    Enables side-by-side comparison, overlay analysis, or difference detection
    for tracking visual changes over time.
    """
    
    # Get screenshots
    screenshots = db.query(PageAsset).filter(
        and_(
            PageAsset.id.in_(screenshot_ids),
            PageAsset.project_id == project.id,
            PageAsset.asset_type == "screenshot"
        )
    ).all()
    
    if len(screenshots) != len(screenshot_ids):
        raise HTTPException(status_code=404, detail="One or more screenshots not found")
    
    screenshot_service = GlobalScreenshotViewerService(db)
    
    result = await screenshot_service.compare_screenshots(
        screenshots=screenshots,
        comparison_type=comparison_type,
        user_id=current_user.id
    )
    
    return result


@router.get("/screenshots/timeline/{page_id}", response_model=Dict[str, Any])
async def get_screenshot_timeline(
    page_id: int,
    days: int = Query(30, ge=1, le=365),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get screenshot timeline for a specific page.
    
    Returns chronological screenshots showing visual evolution
    of a page over time with change detection.
    """
    
    from datetime import datetime, timezone, timedelta
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Get screenshots for the page within timeframe
    screenshots = db.query(PageAsset).filter(
        and_(
            PageAsset.project_id == project.id,
            PageAsset.page_id == page_id,
            PageAsset.asset_type == "screenshot",
            PageAsset.created_at >= start_date
        )
    ).order_by(PageAsset.created_at).all()
    
    # Get page info
    page_info = db.query(CrawlResult).filter(
        CrawlResult.id == page_id
    ).first()
    
    if not page_info:
        raise HTTPException(status_code=404, detail="Page not found")
    
    # Format timeline data
    timeline = []
    for i, screenshot in enumerate(screenshots):
        timeline_entry = {
            "id": screenshot.id,
            "asset_url": screenshot.asset_url,
            "signed_url": screenshot.signed_url,
            "captured_at": screenshot.created_at.isoformat(),
            "file_size": screenshot.file_size,
            "ai_insights": screenshot.ai_insights or [],
            "changes_detected": False,
            "change_summary": None
        }
        
        # Detect changes from previous screenshot
        if i > 0:
            # Simple change detection based on file size difference
            prev_screenshot = screenshots[i-1]
            size_diff = abs(screenshot.file_size - prev_screenshot.file_size)
            
            if size_diff > (prev_screenshot.file_size * 0.05):  # 5% size difference
                timeline_entry["changes_detected"] = True
                timeline_entry["change_summary"] = f"Significant visual changes detected ({size_diff:,} bytes difference)"
        
        timeline.append(timeline_entry)
    
    return {
        "page_id": page_id,
        "page_url": page_info.url,
        "page_title": page_info.title,
        "timeframe_days": days,
        "timeline": timeline,
        "total_screenshots": len(screenshots),
        "changes_detected": len([t for t in timeline if t["changes_detected"]]),
        "first_capture": screenshots[0].created_at.isoformat() if screenshots else None,
        "last_capture": screenshots[-1].created_at.isoformat() if screenshots else None
    }




