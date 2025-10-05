from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Any

from app.core.dependencies import get_db, get_current_user
from app.crud import project as project_crud, gsc as gsc_crud
from app.models.user import User
from app.schemas.gsc import TopKeywordsResponse, TopKeywordItem

router = APIRouter()


@router.get("/projects/{project_id}/gsc/top-keywords", response_model=TopKeywordsResponse)
def get_top_keywords(
    *,
    project_id: int,
    days: int = Query(28, ge=1, le=90),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """Get top performing keywords from GSC."""
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    top_keywords_data = gsc_crud.get_top_keywords(
        db=db, project_id=project_id, days=days, limit=limit
    )

    # Manually construct the response to match the Pydantic model
    keywords = [
        TopKeywordItem(
            query=row.query,
            total_clicks=row.total_clicks or 0,
            total_impressions=row.total_impressions or 0,
            avg_ctr=row.avg_ctr or 0,
            avg_position=row.avg_position or 0,
        )
        for row in top_keywords_data
    ]

    return TopKeywordsResponse(keywords=keywords)




