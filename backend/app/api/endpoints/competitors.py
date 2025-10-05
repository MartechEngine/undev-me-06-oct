from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .... import crud
from ....dependencies import get_db
from ....schemas.competitor import CompetitorInsight

router = APIRouter()

@router.get("/{project_id}/competitors/insights", response_model=List[CompetitorInsight])
def read_competitor_insights(
    project_id: int,
    db: Session = Depends(get_db),
):
    """
    Retrieve competitor insights for a project.
    """
    # Project ownership would be validated by a dependency in a real scenario
    insights = crud.competitor.get_competitor_insights(db=db, project_id=project_id)
    if not insights:
        return []
    return insights




