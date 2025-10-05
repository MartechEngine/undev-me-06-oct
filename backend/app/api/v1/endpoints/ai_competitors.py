from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.core import dependencies as deps
from app.schemas.ai_competitor import AICompetitorSuggestRequest, AICompetitorResponse
from app.services.ai_competitors import suggest_competitors

router = APIRouter()


@router.post("/suggest", response_model=List[AICompetitorResponse])
def suggest_competitors_endpoint(
    request: AICompetitorSuggestRequest,
    db: Session = Depends(deps.get_db),
    current_user: Dict[str, Any] = Depends(deps.get_current_user),
) -> List[Dict[str, Any]]:
    """Suggest competitors for a project based on seed domain and options.

    Feature-flagged; requires project ownership.
    """
    # Verify project ownership
    project = crud.project.get_owned_project(
        db, user_id=current_user["id"], project_id=request.project_id
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found or not owned")

    # Call the service
    competitors = suggest_competitors(
        user_email=current_user["email"],
        project_id=request.project_id,
        seed_domain=request.seed_domain,
        opts={
            "locale": request.locale,
            "device": request.device,
            "max_candidates": request.max_candidates,
            "force_refresh": request.force_refresh,
            "scan_id": request.scan_id,
        }
    )

    return competitors




