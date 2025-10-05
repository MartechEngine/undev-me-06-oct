"""
Scan History API Endpoints - Phase 5.0

Provides endpoints for retrieving historical scan data for dashboard trends.
"""
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.crud import project as project_crud
from app.models.user import User
from app.services.scan_history import (
    get_project_scan_history,
    get_dcs_trend_data,
    get_scan_comparison_data
)
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/projects/{project_id}/scans/history")
async def get_scan_history(
    project_id: int = Path(..., description="Project ID"),
    limit: int = Query(30, ge=1, le=100, description="Number of entries to return"),
    scan_type: Optional[str] = Query(None, description="Filter by scan type (quick/deep)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get scan history for a project for dashboard trends.
    
    Args:
        project_id: Project ID
        limit: Maximum number of entries to return
        scan_type: Optional filter by scan type
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Historical scan data with trend information
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get scan history
        history_entries = get_project_scan_history(
            db=db,
            project_id=project_id,
            limit=limit,
            scan_type=scan_type
        )
        
        # Convert to response format
        history_data = []
        for entry in history_entries:
            history_data.append({
                "scan_id": entry.scan_id,
                "scan_type": entry.scan_type,
                "overall_dcs_score": entry.overall_dcs_score,
                "pillar_scores": entry.pillar_scores,
                "total_issues": entry.total_issues,
                "critical_issues": entry.critical_issues,
                "pages_analyzed": entry.pages_analyzed,
                "credits_spent": entry.credits_spent,
                "created_at": entry.created_at.isoformat()
            })
        
        return {
            "project_id": project_id,
            "total_entries": len(history_data),
            "history": history_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get scan history for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve scan history")


@router.get("/projects/{project_id}/scans/trends")
async def get_scan_trends(
    project_id: int = Path(..., description="Project ID"),
    days: int = Query(30, ge=7, le=90, description="Number of days to look back"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get DCS trend data for dashboard charts.
    
    Args:
        project_id: Project ID
        days: Number of days to look back
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Trend data for dashboard visualization
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get trend data
        trend_data = get_dcs_trend_data(
            db=db,
            project_id=project_id,
            days=days
        )
        
        return {
            "project_id": project_id,
            "period_days": days,
            "trend_data": trend_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get scan trends for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve scan trends")


@router.get("/projects/{project_id}/scans/compare")
async def compare_scans(
    project_id: int = Path(..., description="Project ID"),
    scan_1: str = Query(..., description="First scan ID"),
    scan_2: str = Query(..., description="Second scan ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Compare two scans for the History & Compare feature.
    
    Args:
        project_id: Project ID
        scan_1: First scan ID
        scan_2: Second scan ID
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Comparison data between the two scans
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get comparison data
        comparison_data = get_scan_comparison_data(
            db=db,
            project_id=project_id,
            scan_id_1=scan_1,
            scan_id_2=scan_2
        )
        
        if not comparison_data:
            raise HTTPException(status_code=404, detail="One or both scans not found")
        
        return {
            "project_id": project_id,
            "comparison": comparison_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to compare scans {scan_1} vs {scan_2} for project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to compare scans")




