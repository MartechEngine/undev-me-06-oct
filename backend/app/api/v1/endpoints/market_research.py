from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.api import deps
from app.models.user import User
from app.services.market_explorer_service import MarketExplorerService
from app.services.competitor_analysis_service import CompetitorAnalysisService
from app.schemas.market_research import MarketExplorerRequest, MarketReport, CompetitorAnalysisRequest

router = APIRouter()

def get_market_explorer_service(db: Session = Depends(deps.get_db)) -> MarketExplorerService:
    return MarketExplorerService(db)

def get_competitor_analysis_service(db: Session = Depends(deps.get_db)) -> CompetitorAnalysisService:
    return CompetitorAnalysisService(db)

@router.post("/projects/{project_id}/market-explorer", response_model=MarketReport, status_code=202)
async def explore_market(
    project_id: int,
    explorer_request: MarketExplorerRequest,
    market_service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Start a new market exploration report generation.
    The process runs in the background.
    """
    # TODO: Add authorization check
    # TODO: Add credit reservation logic
    report = await market_service.generate_market_report(
        project_id=project_id, 
        user_id=current_user.id, 
        request=explorer_request
    )
    return report

@router.get("/projects/{project_id}/market-reports", response_model=List[MarketReport])
def list_market_reports(
    project_id: int,
    market_service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    List all market reports for a project.
    """
    # TODO: Add authorization check
    return market_service.get_reports_for_project(project_id=project_id)

@router.get("/market-reports/{report_id}", response_model=MarketReport)
def get_market_report(
    report_id: int,
    market_service: MarketExplorerService = Depends(get_market_explorer_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Retrieve a specific market report.
    """
    report = market_service.get_report(report_id=report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    # TODO: Add authorization check
    return report

# Placeholder for Competitor Analysis endpoint from docs
@router.post("/projects/{project_id}/competitor-analysis")
async def analyze_competitors(
    project_id: int,
    analysis_request: CompetitorAnalysisRequest,
    current_user: User = Depends(deps.get_current_active_user),
    competitor_service: CompetitorAnalysisService = Depends(get_competitor_analysis_service)
):
    raise HTTPException(status_code=501, detail="Not Implemented")




