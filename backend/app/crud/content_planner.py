"""
Content Planner CRUD Operations

Database operations for content planning and calendar management.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from datetime import datetime, timedelta
import uuid

from app.models.content_planner import ContentPlanItem, ContentCalendar, ContentPlanStatus, ContentPlanType
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_plan_item(
    db: Session,
    user_id: int,
    title: str,
    content_type: str,
    project_id: Optional[int] = None,
    description: Optional[str] = None,
    scheduled_date: Optional[datetime] = None,
    due_date: Optional[datetime] = None,
    target_audience: Optional[str] = None,
    keywords: Optional[List[str]] = None,
    channels: Optional[List[str]] = None,
    priority: str = "medium",
    estimated_hours: Optional[int] = None,
    assigned_to: Optional[int] = None
) -> ContentPlanItem:
    """Create a new content plan item."""
    plan_item = ContentPlanItem(
        user_id=user_id,
        project_id=project_id,
        title=title,
        description=description,
        content_type=content_type,
        scheduled_date=scheduled_date,
        due_date=due_date,
        target_audience=target_audience,
        keywords=keywords or [],
        channels=channels or [],
        priority=priority,
        estimated_hours=estimated_hours,
        assigned_to=assigned_to
    )
    
    db.add(plan_item)
    db.commit()
    db.refresh(plan_item)
    
    logger.info(f"Created content plan item: {plan_item.id}")
    return plan_item


def get_plan_item(db: Session, item_id: uuid.UUID, user_id: int) -> Optional[ContentPlanItem]:
    """Get a content plan item by ID."""
    return db.query(ContentPlanItem).filter(
        and_(
            ContentPlanItem.id == item_id,
            ContentPlanItem.user_id == user_id
        )
    ).first()


def list_plan_items(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    status: Optional[ContentPlanStatus] = None,
    content_type: Optional[ContentPlanType] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0
) -> List[ContentPlanItem]:
    """List content plan items with filters."""
    query = db.query(ContentPlanItem).filter(ContentPlanItem.user_id == user_id)
    
    if project_id:
        query = query.filter(ContentPlanItem.project_id == project_id)
    
    if status:
        query = query.filter(ContentPlanItem.status == status.value)
    
    if content_type:
        query = query.filter(ContentPlanItem.content_type == content_type.value)
    
    if start_date:
        query = query.filter(
            or_(
                ContentPlanItem.scheduled_date >= start_date,
                ContentPlanItem.due_date >= start_date
            )
        )
    
    if end_date:
        query = query.filter(
            or_(
                ContentPlanItem.scheduled_date <= end_date,
                ContentPlanItem.due_date <= end_date
            )
        )
    
    return query.order_by(desc(ContentPlanItem.scheduled_date)).offset(offset).limit(limit).all()


def update_plan_item(
    db: Session,
    item_id: uuid.UUID,
    user_id: int,
    update_data: Dict[str, Any]
) -> Optional[ContentPlanItem]:
    """Update a content plan item."""
    plan_item = get_plan_item(db, item_id, user_id)
    if not plan_item:
        return None
    
    for field, value in update_data.items():
        if hasattr(plan_item, field):
            setattr(plan_item, field, value)
    
    db.commit()
    db.refresh(plan_item)
    
    logger.info(f"Updated content plan item: {plan_item.id}")
    return plan_item


def delete_plan_item(db: Session, item_id: uuid.UUID, user_id: int) -> bool:
    """Delete a content plan item."""
    plan_item = get_plan_item(db, item_id, user_id)
    if not plan_item:
        return False
    
    db.delete(plan_item)
    db.commit()
    
    logger.info(f"Deleted content plan item: {item_id}")
    return True


def get_calendar_view(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> List[ContentPlanItem]:
    """Get calendar view of content plan items."""
    if not start_date:
        start_date = datetime.now().replace(day=1)  # Start of current month
    
    if not end_date:
        # End of current month
        next_month = start_date.replace(day=28) + timedelta(days=4)
        end_date = next_month - timedelta(days=next_month.day)
    
    return list_plan_items(
        db=db,
        user_id=user_id,
        project_id=project_id,
        start_date=start_date,
        end_date=end_date,
        limit=1000  # High limit for calendar view
    )


def create_calendar(
    db: Session,
    user_id: int,
    name: str,
    project_id: Optional[int] = None,
    description: Optional[str] = None,
    color: str = "#3b82f6",
    default_channels: Optional[List[str]] = None,
    default_tags: Optional[List[str]] = None
) -> ContentCalendar:
    """Create a new content calendar."""
    calendar = ContentCalendar(
        user_id=user_id,
        project_id=project_id,
        name=name,
        description=description,
        color=color,
        default_channels=default_channels or [],
        default_tags=default_tags or []
    )
    
    db.add(calendar)
    db.commit()
    db.refresh(calendar)
    
    logger.info(f"Created content calendar: {calendar.id}")
    return calendar


def list_calendars(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None
) -> List[ContentCalendar]:
    """List content calendars for a user."""
    query = db.query(ContentCalendar).filter(ContentCalendar.user_id == user_id)
    
    if project_id:
        query = query.filter(ContentCalendar.project_id == project_id)
    
    return query.order_by(asc(ContentCalendar.name)).all()
