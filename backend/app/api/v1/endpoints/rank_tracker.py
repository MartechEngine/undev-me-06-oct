"""
Rank Tracker API Endpoints

REST API endpoints for keyword rank tracking subscription management.
Provides keyword tracking, ranking history, and competitive analysis.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body, Path
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.api.deps import get_db, get_current_user
from app.crud import project as project_crud
from app.models.project import Project
from app.models.user import User
from app.services.rank_tracker_service import RankTrackerService
from app.worker.rank_tracker_worker import check_single_keyword, bulk_keyword_check

router = APIRouter()
alias_router = APIRouter()


# Request/Response Models

class StartTrackingRequest(BaseModel):
    keyword: str = Field(..., min_length=1, max_length=500)
    target_url: Optional[str] = Field(None, max_length=2000)
    location: Optional[str] = Field(None, max_length=100)
    search_engine: str = Field("google", pattern="^(google|bing|yahoo)$")
    device: str = Field("desktop", pattern="^(desktop|mobile|tablet)$")
    check_frequency: str = Field("daily", pattern="^(daily|weekly|monthly)$")


class UpdateTrackingRequest(BaseModel):
    status: str = Field(..., pattern="^(active|paused|stopped)$")


class BulkCheckRequest(BaseModel):
    keyword_ids: List[int] = Field(..., min_items=1, max_items=50)


class TrackedKeywordResponse(BaseModel):
    id: int
    keyword: str
    target_url: Optional[str]
    status: str
    search_engine: str
    location: Optional[str]
    device: str
    check_frequency: str
    last_checked: Optional[str]
    next_check: Optional[str]
    total_checks: int
    total_cost: float
    current_position: Optional[int]
    position_change: Optional[int]
    search_volume: Optional[int]
    created_at: str


class RankingHistoryResponse(BaseModel):
    date: str
    position: Optional[int]
    position_change: Optional[int]
    search_volume: Optional[int]
    cpc: Optional[float]
    competition: Optional[float]
    ranking_url: Optional[str]
    title: Optional[str]
    description: Optional[str]
    click_through_rate: Optional[float]
    search_visibility: Optional[float]
    serp_features: Dict[str, Any]


# API Endpoints

@router.post("/keywords", response_model=Dict[str, Any])
async def start_tracking_keyword(
    request: StartTrackingRequest,
    project_id: int = Query(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Start tracking a new keyword for ranking positions.
    
    Initiates subscription-based rank tracking with daily monitoring.
    Performs initial rank check and schedules future checks.
    """
    
    # Verify ownership
    project = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")

    rank_service = RankTrackerService(db)
    
    result = await rank_service.start_tracking_keyword(
        project_id=project.id,
        user_id=current_user.id,
        keyword=request.keyword,
        target_url=request.target_url,
        location=request.location,
        search_engine=request.search_engine,
        device=request.device,
        check_frequency=request.check_frequency
    )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


# Project-scoped aliases under /projects/{project_id}/seo-toolkit/rank-tracker/*
@alias_router.post("/projects/{project_id}/seo-toolkit/rank-tracker/keywords", response_model=Dict[str, Any])
async def start_tracking_keyword_alias(
    request: StartTrackingRequest,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Reuse same logic as primary handler
    project = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")
    rank_service = RankTrackerService(db)
    result = await rank_service.start_tracking_keyword(
        project_id=project.id,
        user_id=current_user.id,
        keyword=request.keyword,
        target_url=request.target_url,
        location=request.location,
        search_engine=request.search_engine,
        device=request.device,
        check_frequency=request.check_frequency
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.put("/keywords/{keyword_id}", response_model=Dict[str, Any])
async def update_tracking_keyword(
    keyword_id: int,
    request: UpdateTrackingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update tracking status for a keyword (pause/resume/stop).
    
    Manages subscription lifecycle with credit checks for resumption.
    """
    
    rank_service = RankTrackerService(db)
    
    if request.status == "paused":
        result = await rank_service.pause_tracking_keyword(keyword_id, current_user.id)
    elif request.status == "active":
        result = await rank_service.resume_tracking_keyword(keyword_id, current_user.id)
    elif request.status == "stopped":
        result = await rank_service.stop_tracking_keyword(keyword_id, current_user.id)
    else:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.delete("/keywords/{keyword_id}", response_model=Dict[str, Any])
async def delete_tracking_keyword(
    keyword_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Stop tracking a keyword permanently.
    
    Equivalent to setting status to 'stopped' but more explicit.
    """
    
    rank_service = RankTrackerService(db)
    
    result = await rank_service.stop_tracking_keyword(keyword_id, current_user.id)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.get("/keywords", response_model=Dict[str, Any])
async def get_tracked_keywords(
    project_id: int = Query(..., description="Project ID"),
    status: Optional[str] = Query(None, pattern="^(active|paused|stopped)$"),
    search_engine: Optional[str] = Query(None, pattern="^(google|bing|yahoo)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get tracked keywords for a project with filtering and pagination.
    
    Returns keywords with current ranking positions and metadata.
    """
    
    # Verify ownership
    project = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")

    rank_service = RankTrackerService(db)

    result = await rank_service.get_tracked_keywords(
        project_id=project.id,
        status=status,
        search_engine=search_engine,
        limit=limit,
        offset=offset
    )
    
    return result


@router.get("/keywords/{keyword_id}/history", response_model=Dict[str, Any])
async def get_ranking_history(
    keyword_id: int,
    days: int = Query(30, ge=1, le=365),
    include_competitors: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get ranking history for a tracked keyword.
    
    Returns time-series data with position changes, SERP features, and trends.
    """
    
    rank_service = RankTrackerService(db)
    
    result = rank_service.get_ranking_history(
        keyword_id=keyword_id,
        days=days,
        include_competitors=include_competitors
    )
    
    return result


@router.post("/keywords/{keyword_id}/check", response_model=Dict[str, Any])
async def manual_rank_check(
    keyword_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Trigger an immediate rank check for a keyword.
    
    Performs on-demand ranking check outside of scheduled monitoring.
    Consumes credits and updates ranking history.
    """
    
    # Trigger async task for rank checking
    task = check_single_keyword.delay(keyword_id, current_user.id)
    
    return {
        "message": "Manual rank check initiated",
        "task_id": task.id,
        "keyword_id": keyword_id
    }


@router.post("/keywords/bulk-check", response_model=Dict[str, Any])
async def bulk_rank_check(
    request: BulkCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Trigger bulk rank checks for multiple keywords.
    
    More efficient than individual checks for large batches.
    """
    
    # Trigger async task for bulk checking
    task = bulk_keyword_check.delay(request.keyword_ids, current_user.id)
    
    return {
        "message": "Bulk rank check initiated",
        "task_id": task.id,
        "keyword_count": len(request.keyword_ids)
    }


@router.get("/keywords/{keyword_id}/competitors", response_model=Dict[str, Any])
async def get_keyword_competitors(
    keyword_id: int,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get competitor analysis for a tracked keyword.
    
    Returns competitor positions, domains, and competitive intelligence.
    """
    
    rank_service = RankTrackerService(db)
    
    # Get latest ranking data with competitors
    history = await rank_service.get_ranking_history(
        keyword_id=keyword_id,
        days=1,
        include_competitors=True
    )
    
    if not history["history"]:
        return {"competitors": [], "keyword_id": keyword_id}
    
    latest_data = history["history"][-1]
    competitor_positions = latest_data.get("competitor_positions", {})
    
    # Format competitor data
    competitors = []
    for domain, data in competitor_positions.items():
        competitors.append({
            "domain": domain,
            "position": data.get("position"),
            "title": data.get("title"),
            "description": data.get("description"),
            "url": data.get("url")
        })
    
    # Sort by position and limit results
    competitors.sort(key=lambda x: x["position"] or 999)
    competitors = competitors[:limit]
    
    return {
        "competitors": competitors,
        "keyword_id": keyword_id,
        "check_date": latest_data["date"],
        "total_competitors": len(competitor_positions)
    }


@router.get("/keywords/{keyword_id}/serp-features", response_model=Dict[str, Any])
async def get_keyword_serp_features(
    keyword_id: int,
    days: int = Query(30, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get SERP features analysis for a tracked keyword.
    
    Returns featured snippets, local pack, knowledge panels, and other SERP features.
    """
    
    rank_service = RankTrackerService(db)
    
    history = await rank_service.get_ranking_history(
        keyword_id=keyword_id,
        days=days,
        include_competitors=False
    )
    
    # Analyze SERP features over time
    features_timeline = []
    feature_summary = {}
    
    for entry in history["history"]:
        serp_features = entry.get("serp_features", {})
        features_timeline.append({
            "date": entry["date"],
            "features": serp_features
        })
        
        # Count feature occurrences
        for feature_type, feature_data in serp_features.items():
            if feature_type not in feature_summary:
                feature_summary[feature_type] = {
                    "occurrences": 0,
                    "our_presence": 0,
                    "latest_data": None
                }
            
            feature_summary[feature_type]["occurrences"] += 1
            if feature_data.get("our_presence"):
                feature_summary[feature_type]["our_presence"] += 1
            feature_summary[feature_type]["latest_data"] = feature_data
    
    # Calculate feature presence percentages
    total_checks = len(history["history"])
    for feature_type, data in feature_summary.items():
        data["presence_percentage"] = (data["occurrences"] / total_checks * 100) if total_checks > 0 else 0
        data["our_presence_percentage"] = (data["our_presence"] / data["occurrences"] * 100) if data["occurrences"] > 0 else 0
    
    return {
        "keyword_id": keyword_id,
        "timeline": features_timeline,
        "summary": feature_summary,
        "total_checks": total_checks,
        "days_analyzed": days
    }


@router.get("/stats", response_model=Dict[str, Any])
async def get_rank_tracking_stats(
    project_id: int = Query(..., description="Project ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get rank tracking statistics and overview for a project.
    
    Returns keyword counts, average positions, costs, and performance metrics.
    """
    
    # Verify ownership
    project = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")

    rank_service = RankTrackerService(db)

    # Get all keywords for the project
    all_keywords = await rank_service.get_tracked_keywords(
        project_id=project.id,
        limit=1000  # Get all keywords for stats
    )
    
    keywords = all_keywords["keywords"]
    
    # Calculate statistics
    total_keywords = len(keywords)
    active_keywords = len([k for k in keywords if k["status"] == "active"])
    paused_keywords = len([k for k in keywords if k["status"] == "paused"])
    
    # Position statistics
    positions = [k["current_position"] for k in keywords if k["current_position"] is not None]
    avg_position = sum(positions) / len(positions) if positions else None
    top_10_count = len([p for p in positions if p <= 10])
    top_3_count = len([p for p in positions if p <= 3])
    
    # Cost statistics
    total_cost = sum(k["total_cost"] for k in keywords)
    total_checks = sum(k["total_checks"] for k in keywords)
    
    # Position changes (improvements vs declines)
    position_changes = [k["position_change"] for k in keywords if k["position_change"] is not None]
    improvements = len([c for c in position_changes if c > 0])
    declines = len([c for c in position_changes if c < 0])
    
    return {
        "project_id": project.id,
        "total_keywords": total_keywords,
        "active_keywords": active_keywords,
        "paused_keywords": paused_keywords,
        "average_position": avg_position,
        "top_10_keywords": top_10_count,
        "top_3_keywords": top_3_count,
        "total_cost": total_cost,
        "total_checks": total_checks,
        "recent_improvements": improvements,
        "recent_declines": declines,
        "keywords_with_data": len(positions)
    }


@alias_router.get("/projects/{project_id}/seo-toolkit/rank-tracker/stats", response_model=Dict[str, Any])
async def get_rank_tracking_stats_alias(
    project_id: int = Path(..., description="Project ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or access denied")
    rank_service = RankTrackerService(db)
    all_keywords = rank_service.get_tracked_keywords(project_id=project.id, limit=1000)
    keywords = all_keywords["keywords"]
    total_keywords = len(keywords)
    active_keywords = len([k for k in keywords if k["status"] == "active"])
    paused_keywords = len([k for k in keywords if k["status"] == "paused"])
    positions = [k["current_position"] for k in keywords if k["current_position"] is not None]
    avg_position = sum(positions) / len(positions) if positions else None
    top_10_count = len([p for p in positions if p <= 10])
    top_3_count = len([p for p in positions if p <= 3])
    total_cost = sum(k["total_cost"] for k in keywords)
    total_checks = sum(k["total_checks"] for k in keywords)
    position_changes = [k["position_change"] for k in keywords if k["position_change"] is not None]
    improvements = len([c for c in position_changes if c > 0])
    declines = len([c for c in position_changes if c < 0])
    return {
        "project_id": project.id,
        "total_keywords": total_keywords,
        "active_keywords": active_keywords,
        "paused_keywords": paused_keywords,
        "average_position": avg_position,
        "top_10_keywords": top_10_count,
        "top_3_keywords": top_3_count,
        "total_cost": total_cost,
        "total_checks": total_checks,
        "recent_improvements": improvements,
        "recent_declines": declines,
        "keywords_with_data": len(positions)
    }




