"""
Content Planner API Endpoints

FastAPI endpoints for content planning, scheduling, and calendar management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import uuid

from app.api import deps
from app.models.user import User
from app.crud import content_planner as crud
from app.models.content_planner import ContentPlanStatus, ContentPlanType
from pydantic import BaseModel

router = APIRouter()


# Pydantic schemas for request/response
class ContentPlanItemCreate(BaseModel):
    title: str
    content_type: str
    project_id: Optional[int] = None
    description: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    target_audience: Optional[str] = None
    keywords: Optional[List[str]] = None
    channels: Optional[List[str]] = None
    priority: str = "medium"
    estimated_hours: Optional[int] = None
    assigned_to: Optional[int] = None


class ContentPlanItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ContentPlanStatus] = None
    scheduled_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    published_date: Optional[datetime] = None
    target_audience: Optional[str] = None
    keywords: Optional[List[str]] = None
    channels: Optional[List[str]] = None
    priority: Optional[str] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = None
    assigned_to: Optional[int] = None
    writer_session_id: Optional[str] = None
    social_campaign_id: Optional[str] = None


class ContentPlanItemResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    content_type: str
    status: str
    scheduled_date: Optional[datetime]
    due_date: Optional[datetime]
    published_date: Optional[datetime]
    target_audience: Optional[str]
    keywords: Optional[List[str]]
    channels: Optional[List[str]]
    priority: str
    estimated_hours: Optional[int]
    actual_hours: Optional[int]
    assigned_to: Optional[int]
    writer_session_id: Optional[str]
    social_campaign_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ContentCalendarCreate(BaseModel):
    name: str
    project_id: Optional[int] = None
    description: Optional[str] = None
    color: str = "#3b82f6"
    default_channels: Optional[List[str]] = None
    default_tags: Optional[List[str]] = None


class ContentCalendarResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    color: str
    default_channels: Optional[List[str]]
    default_tags: Optional[List[str]]
    is_public: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


@router.post("/plan-items", response_model=ContentPlanItemResponse, status_code=201)
def create_plan_item(
    item_in: ContentPlanItemCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Create a new content plan item."""
    plan_item = crud.create_plan_item(
        db=db,
        user_id=current_user.id,
        **item_in.dict()
    )
    return plan_item


@router.get("/plan-items", response_model=List[ContentPlanItemResponse])
def list_plan_items(
    project_id: Optional[int] = Query(None),
    status: Optional[ContentPlanStatus] = Query(None),
    content_type: Optional[ContentPlanType] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """List content plan items with filters."""
    return crud.list_plan_items(
        db=db,
        user_id=current_user.id,
        project_id=project_id,
        status=status,
        content_type=content_type,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset
    )


@router.get("/plan-items/{item_id}", response_model=ContentPlanItemResponse)
def get_plan_item(
    item_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get a content plan item by ID."""
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid item ID format")
    
    plan_item = crud.get_plan_item(db, item_uuid, current_user.id)
    if not plan_item:
        raise HTTPException(status_code=404, detail="Content plan item not found")
    
    return plan_item


@router.put("/plan-items/{item_id}", response_model=ContentPlanItemResponse)
def update_plan_item(
    item_id: str,
    item_update: ContentPlanItemUpdate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Update a content plan item."""
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid item ID format")
    
    plan_item = crud.update_plan_item(
        db=db,
        item_id=item_uuid,
        user_id=current_user.id,
        update_data=item_update.dict(exclude_unset=True)
    )
    
    if not plan_item:
        raise HTTPException(status_code=404, detail="Content plan item not found")
    
    return plan_item


@router.delete("/plan-items/{item_id}", status_code=204)
def delete_plan_item(
    item_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Delete a content plan item."""
    try:
        item_uuid = uuid.UUID(item_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid item ID format")
    
    success = crud.delete_plan_item(db, item_uuid, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Content plan item not found")


@router.get("/calendar", response_model=List[ContentPlanItemResponse])
def get_calendar_view(
    project_id: Optional[int] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Get calendar view of content plan items."""
    return crud.get_calendar_view(
        db=db,
        user_id=current_user.id,
        project_id=project_id,
        start_date=start_date,
        end_date=end_date
    )


@router.post("/calendars", response_model=ContentCalendarResponse, status_code=201)
def create_calendar(
    calendar_in: ContentCalendarCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """Create a new content calendar."""
    calendar = crud.create_calendar(
        db=db,
        user_id=current_user.id,
        **calendar_in.dict()
    )
    return calendar


@router.get("/calendars", response_model=List[ContentCalendarResponse])
def list_calendars(
    project_id: Optional[int] = Query(None),
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """List content calendars."""
    return crud.list_calendars(
        db=db,
        user_id=current_user.id,
        project_id=project_id
    )




