"""
AI Cost Optimization API endpoints for monitoring and managing AI usage costs.
Provides endpoints for cost analysis, threshold monitoring, and optimization recommendations.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.ai_cost_optimization import AICostOptimizationService
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.ai_cost_optimization import (
    AICostStatsResponse,
    CostThresholdResponse,
    OptimizationRecommendationsResponse
)
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/usage-stats", response_model=AICostStatsResponse)
async def get_ai_usage_stats(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get AI usage statistics and cost analysis.
    
    Args:
        project_id: Optional project filter
        days: Number of days to analyze (1-365)
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        AI usage statistics with cost breakdown
    """
    try:
        service = AICostOptimizationService(db)
        
        stats = service.get_ai_usage_stats(
            user_id=current_user.id,
            project_id=project_id,
            days=days
        )
        
        return AICostStatsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Failed to get AI usage stats for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve AI usage statistics")


@router.get("/cost-thresholds", response_model=CostThresholdResponse)
async def monitor_cost_thresholds(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Monitor AI cost thresholds and get current status.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Cost threshold monitoring status with alerts
    """
    try:
        service = AICostOptimizationService(db)
        
        threshold_status = service.monitor_cost_thresholds(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return CostThresholdResponse(**threshold_status)
        
    except Exception as e:
        logger.error(f"Failed to monitor cost thresholds for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to monitor cost thresholds")


@router.get("/recommendations", response_model=OptimizationRecommendationsResponse)
async def get_optimization_recommendations(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get AI cost optimization recommendations.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        List of cost optimization recommendations
    """
    try:
        service = AICostOptimizationService(db)
        
        recommendations = service.get_cost_optimization_recommendations(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return OptimizationRecommendationsResponse(recommendations=recommendations)
        
    except Exception as e:
        logger.error(f"Failed to get optimization recommendations for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get optimization recommendations")


@router.post("/check-limits")
async def check_cost_limits(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Manually trigger cost limit checks and alerts.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Cost limit check results
    """
    try:
        service = AICostOptimizationService(db)
        
        results = service.monitor_cost_thresholds(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return {
            "success": True,
            "status": results["status"],
            "alerts_triggered": len(results["alerts"]),
            "message": f"Cost limit check completed. Status: {results['status']}"
        }
        
    except Exception as e:
        logger.error(f"Failed to check cost limits for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check cost limits")


@router.get("/monthly-report")
async def get_monthly_cost_report(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get monthly AI cost report.
    
    Args:
        project_id: Optional project filter
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Monthly cost report with trends and analysis
    """
    try:
        service = AICostOptimizationService(db)
        
        # Get current month stats
        current_month = service.get_ai_usage_stats(
            user_id=current_user.id,
            project_id=project_id,
            days=30
        )
        
        # Get previous month for comparison
        previous_month = service.get_ai_usage_stats(
            user_id=current_user.id,
            project_id=project_id,
            days=60
        )
        
        # Calculate trends
        current_cost = current_month['total_cost_estimate']
        previous_cost = previous_month['total_cost_estimate'] - current_cost
        
        cost_trend = 0
        if previous_cost > 0:
            cost_trend = ((current_cost - previous_cost) / previous_cost) * 100
        
        return {
            "current_month": current_month,
            "cost_trend_percent": cost_trend,
            "summary": {
                "total_cost": current_cost,
                "total_tokens": current_month['total_tokens'],
                "total_calls": current_month['total_ai_calls'],
                "average_daily_cost": current_cost / 30,
                "trend_direction": "up" if cost_trend > 0 else "down" if cost_trend < 0 else "stable"
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get monthly cost report for user {current_user.id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate monthly cost report")




