from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.activity import Activity
from app.schemas.activity import ActivityCreate


def create_activity(db: Session, activity: ActivityCreate) -> Activity:
    db_activity = Activity(**activity.dict())
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    return db_activity

def get_activities_by_project(
    db: Session, project_id: int, skip: int = 0, limit: int = 100
) -> List[Activity]:
    return (
        db.query(Activity)
        .filter(Activity.project_id == project_id)
        .order_by(Activity.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

def get_activities_count_by_project(db: Session, project_id: int) -> int:
    return db.query(Activity).filter(Activity.project_id == project_id).count()




