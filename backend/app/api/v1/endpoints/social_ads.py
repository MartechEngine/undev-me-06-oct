from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.api import deps
from app.models.user import User
from app.services.social_planner_service import SocialPlannerService
from app.services.creative_service import CreativeService # Placeholder dependency
from app.schemas.social import SocialCampaign, SocialCampaignCreate

router = APIRouter()

def get_social_planner_service(db: Session = Depends(deps.get_db)) -> SocialPlannerService:
    return SocialPlannerService(db)

def get_creative_service(db: Session = Depends(deps.get_db)) -> CreativeService:
    return CreativeService(db)

@router.get("/projects/{project_id}/social-planner", response_model=dict)
def get_social_calendar(
    project_id: int,
    month: Optional[str] = None,
    planner_service: SocialPlannerService = Depends(get_social_planner_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    # TODO: Add authorization check to ensure user has access to the project
    calendar_data = planner_service.get_social_calendar(project_id=project_id, month=month)
    return calendar_data

@router.post("/projects/{project_id}/social-planner/campaigns", response_model=SocialCampaign, status_code=201)
def create_social_campaign(
    project_id: int,
    campaign_in: SocialCampaignCreate,
    planner_service: SocialPlannerService = Depends(get_social_planner_service),
    current_user: User = Depends(deps.get_current_active_user)
):
    # TODO: Add authorization check
    return planner_service.create_campaign(project_id=project_id, campaign_in=campaign_in)




