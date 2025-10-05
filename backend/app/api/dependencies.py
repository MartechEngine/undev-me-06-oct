from fastapi import Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session

# Re-export current user dependency from core
from app.core.dependencies import get_current_user as get_current_user

# Use the same get_db used by v1 endpoints
from app.core.dependencies import get_db

# CRUD function to verify project ownership
from app.crud.project import get_owned_project as crud_get_owned_project

# Type hints aligned with existing endpoints
from app.models.project import Project
from app.models.user import User


def get_owned_project(
    project_id: int = Path(..., description="Target project ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Project:
    proj = crud_get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found or not owned by user")
    return proj




