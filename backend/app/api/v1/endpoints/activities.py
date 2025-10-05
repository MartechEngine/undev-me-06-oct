from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.dependencies import get_db, get_current_user
from app.crud import activity as activity_crud
from app.crud import project as project_crud
from app.models.user import User
from app.schemas.activity import ActivityListResponse, ActivityResponse

router = APIRouter()

@router.get("/projects/{project_id}/activities", response_model=ActivityListResponse)
def read_project_activities(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = 0,
    limit: int = 20,
):
    """Retrieve recent activities for a project."""
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    activities = activity_crud.get_activities_by_project(
        db, project_id=project_id, skip=skip, limit=limit
    )
    total = activity_crud.get_activities_count_by_project(db, project_id=project_id)

    return {"activities": activities, "total": total}




