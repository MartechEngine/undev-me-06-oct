"""
Market Explorer API Endpoints

AI-powered market analysis endpoints including competitor mapping,
trend analysis, opportunity identification, and SWOT analysis.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, Path
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import json
from datetime import datetime, timedelta

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.market_explorer import MarketExplorer, MarketAnalysisStatus
from app.services.market_explorer_service import MarketExplorerService
from app.schemas.market_explorer import (
    MarketAnalysisRequest,
    MarketAnalysisResponse,
    MarketAnalysisProgress,
    MarketAnalysisSummary,
    MarketAnalysisDetail,
    MarketExplorerCreate,
    MarketExplorerUpdate,
    CompetitorAnalysisRequest,
    CompetitorMap,
    TrendAnalysis,
    OpportunityMatrix,
    MarketDashboard,
    MarketMetrics,
    BulkMarketAction,
    BulkMarketResponse,
    MarketDataExport,
    MarketDataExportResponse
)
from app.core.logging import get_logger
logger = get_logger(__name__)

router = APIRouter()


def get_market_explorer_service(db: Session = Depends(get_db)) -> MarketExplorerService:
    """Dependency to get MarketExplorerService instance."""
    return MarketExplorerService(db)


@router.post("/analyses", response_model=MarketAnalysisResponse)
async def create_market_analysis(
    request: MarketAnalysisRequest,
    background_tasks: BackgroundTasks,
    project_id: int = Query(..., description="Project ID"),
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new AI-powered market analysis.
    
    This endpoint initiates a comprehensive market analysis including:
    - Competitor mapping and analysis
    - Market trend identification
    - Opportunity discovery
    - SWOT analysis
    - Visual asset generation
    """
    try:
        logger.info(f"Creating market analysis for project {project_id}, user {current_user.id}")
        
        # Convert request to market config
        market_config = {
            "market_name": request.market_name,
            "market_segment": request.market_segment,
            "target_geography": request.target_geography,
            "market_size_estimate": request.market_size_estimate,
            "analysis_depth": request.analysis_depth or "comprehensive",
            "include_competitors": request.include_competitors,
            "include_trends": request.include_trends,
            "include_opportunities": request.include_opportunities,
            "include_threats": request.include_threats,
            "include_swot": request.include_swot
        }
        
        # Create market analysis
        analysis = await service.create_market_analysis(
            project_id=project_id,
            user_id=current_user.id,
            market_config=market_config
        )
        
        # Start background processing
        background_tasks.add_task(
            service.process_market_analysis_background,
            analysis.explorer_id
        )
        
        return MarketAnalysisResponse(
            explorer_id=analysis.explorer_id,
            status=analysis.status,
            message="Market analysis initiated successfully",
            estimated_completion_minutes=15 if request.analysis_depth == "comprehensive" else 8
        )
        
    except Exception as e:
        logger.error(f"Error creating market analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create market analysis: {str(e)}")


@router.get("/analyses/{explorer_id}", response_model=MarketAnalysisDetail)
async def get_market_analysis(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Get detailed market analysis results including all components."""
    try:
        analysis = await service.get_market_analysis_detail(explorer_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Market analysis not found")
        
        return analysis
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving market analysis {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve analysis: {str(e)}")


@router.get("/analyses/{explorer_id}/progress", response_model=MarketAnalysisProgress)
async def get_analysis_progress(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Get real-time progress of a market analysis."""
    try:
        progress = await service.get_analysis_progress(explorer_id)
        if not progress:
            raise HTTPException(status_code=404, detail="Market analysis not found")
        
        return progress
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analysis progress {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get progress: {str(e)}")


@router.get("/analyses/{explorer_id}/events")
async def stream_analysis_events(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Stream real-time analysis progress events via Server-Sent Events."""
    try:
        def event_generator():
            return service.stream_analysis_events(explorer_id, current_user.id)
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Cache-Control"
            }
        )
        
    except Exception as e:
        logger.error(f"Error streaming analysis events {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to stream events: {str(e)}")


@router.get("/analyses", response_model=List[MarketAnalysisSummary])
async def list_market_analyses(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    status: Optional[MarketAnalysisStatus] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100, description="Number of analyses to return"),
    offset: int = Query(0, ge=0, description="Number of analyses to skip"),
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """List market analyses with optional filtering."""
    try:
        analyses = await service.list_market_analyses(
            user_id=current_user.id,
            project_id=project_id,
            status=status,
            limit=limit,
            offset=offset
        )
        
        return analyses
        
    except Exception as e:
        logger.error(f"Error listing market analyses: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list analyses: {str(e)}")


@router.put("/analyses/{explorer_id}", response_model=MarketAnalysisSummary)
async def update_market_analysis(
    explorer_id: str,
    update_data: MarketExplorerUpdate,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Update market analysis configuration."""
    try:
        analysis = await service.update_market_analysis(explorer_id, update_data.dict(exclude_unset=True))
        if not analysis:
            raise HTTPException(status_code=404, detail="Market analysis not found")
        
        return analysis
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating market analysis {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update analysis: {str(e)}")


@router.delete("/analyses/{explorer_id}")
async def delete_market_analysis(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Delete a market analysis and all associated data."""
    try:
        success = await service.delete_market_analysis(explorer_id)
        if not success:
            raise HTTPException(status_code=404, detail="Market analysis not found")
        
        return {"message": "Market analysis deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting market analysis {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete analysis: {str(e)}")


@router.post("/analyses/{explorer_id}/reanalyze", response_model=MarketAnalysisResponse)
async def reanalyze_market(
    explorer_id: str,
    background_tasks: BackgroundTasks,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Trigger a re-analysis of an existing market analysis."""
    try:
        analysis = await service.reanalyze_market(explorer_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Market analysis not found")
        
        # Start background processing
        background_tasks.add_task(
            service.process_market_analysis_background,
            explorer_id
        )
        
        return MarketAnalysisResponse(
            explorer_id=explorer_id,
            status=analysis.status,
            message="Market re-analysis initiated successfully",
            estimated_completion_minutes=12
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reanalyzing market {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to reanalyze market: {str(e)}")


# Competitor Analysis Endpoints
@router.post("/analyses/{explorer_id}/competitors", response_model=Dict[str, Any])
async def add_competitor_analysis(
    explorer_id: str,
    request: CompetitorAnalysisRequest,
    background_tasks: BackgroundTasks,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Add a specific competitor to the analysis."""
    try:
        competitor = await service.add_competitor_analysis(
            explorer_id=explorer_id,
            competitor_name=request.competitor_name,
            website_url=request.website_url,
            analysis_depth=request.analysis_depth
        )
        
        return {
            "competitor_id": competitor.competitor_id,
            "message": "Competitor analysis added successfully"
        }
        
    except Exception as e:
        logger.error(f"Error adding competitor analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add competitor: {str(e)}")


@router.get("/analyses/{explorer_id}/competitors/map", response_model=CompetitorMap)
async def get_competitor_map(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Generate visual competitor mapping."""
    try:
        competitor_map = await service.generate_competitor_map(explorer_id)
        if not competitor_map:
            raise HTTPException(status_code=404, detail="No competitors found for mapping")
        
        return competitor_map
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating competitor map {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate competitor map: {str(e)}")


# Trend Analysis Endpoints
@router.get("/analyses/{explorer_id}/trends", response_model=TrendAnalysis)
async def get_trend_analysis(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Get market trend analysis and visualization."""
    try:
        trend_analysis = await service.generate_trend_analysis(explorer_id)
        if not trend_analysis:
            raise HTTPException(status_code=404, detail="No trends found for analysis")
        
        return trend_analysis
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating trend analysis {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate trend analysis: {str(e)}")


# Opportunity Analysis Endpoints
@router.get("/analyses/{explorer_id}/opportunities", response_model=OpportunityMatrix)
async def get_opportunity_matrix(
    explorer_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Generate opportunity matrix visualization."""
    try:
        opportunity_matrix = await service.generate_opportunity_matrix(explorer_id)
        if not opportunity_matrix:
            raise HTTPException(status_code=404, detail="No opportunities found for matrix")
        
        return opportunity_matrix
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating opportunity matrix {explorer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate opportunity matrix: {str(e)}")


# Dashboard and Analytics Endpoints
@router.get("/dashboard", response_model=MarketDashboard)
async def get_market_dashboard(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Get market research dashboard with key metrics and insights."""
    try:
        dashboard = await service.get_market_dashboard(
            user_id=current_user.id,
            project_id=project_id
        )
        
        return dashboard
        
    except Exception as e:
        logger.error(f"Error generating market dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate dashboard: {str(e)}")


@router.get("/metrics", response_model=MarketMetrics)
async def get_market_metrics(
    date_from: Optional[datetime] = Query(None, description="Start date for metrics"),
    date_to: Optional[datetime] = Query(None, description="End date for metrics"),
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Get detailed market research metrics and analytics."""
    try:
        if not date_from:
            date_from = datetime.utcnow() - timedelta(days=30)
        if not date_to:
            date_to = datetime.utcnow()
        
        metrics = await service.get_market_metrics(
            user_id=current_user.id,
            date_from=date_from,
            date_to=date_to
        )
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error generating market metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate metrics: {str(e)}")


# Bulk Operations
@router.post("/bulk-actions", response_model=BulkMarketResponse)
async def bulk_market_actions(
    action_request: BulkMarketAction,
    background_tasks: BackgroundTasks,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Perform bulk operations on multiple market analyses."""
    try:
        result = await service.bulk_market_actions(
            action=action_request.action,
            explorer_ids=action_request.explorer_ids,
            parameters=action_request.parameters or {},
            user_id=current_user.id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error performing bulk market actions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to perform bulk actions: {str(e)}")


# Export Endpoints
@router.post("/export", response_model=MarketDataExportResponse)
async def export_market_data(
    export_request: MarketDataExport,
    background_tasks: BackgroundTasks,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Export market research data in various formats."""
    try:
        export_result = await service.export_market_data(
            export_type=export_request.export_type,
            explorer_ids=export_request.explorer_ids,
            date_from=export_request.date_from,
            date_to=export_request.date_to,
            format=export_request.format,
            include_visuals=export_request.include_visuals,
            user_id=current_user.id
        )
        
        return export_result
        
    except Exception as e:
        logger.error(f"Error exporting market data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to export data: {str(e)}")


@router.get("/export/{export_id}/download")
async def download_market_export(
    export_id: str,
    service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(get_current_user)
):
    """Download exported market research data."""
    try:
        file_response = await service.download_market_export(export_id, current_user.id)
        if not file_response:
            raise HTTPException(status_code=404, detail="Export file not found or expired")
        
        return file_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading market export {export_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to download export: {str(e)}")


# Health and Status Endpoints
@router.get("/health")
async def market_explorer_health():
    """Health check for market explorer service."""
    return {
        "status": "healthy",
        "service": "market_explorer",
        "timestamp": datetime.utcnow(),
        "version": "1.0.0"
    }




