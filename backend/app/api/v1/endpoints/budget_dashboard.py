"""
Budget Dashboard (read-only views).
"""
from __future__ import annotations

from fastapi import APIRouter, Query, Depends
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.services.budget_dashboard_service import list_active_reservations

router = APIRouter(prefix="/api/v1/budgets/dashboard", tags=["budgets"])


@router.get("/reservations", response_model=List[Dict[str, Any]])
def get_active_reservations(
    project_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return active reservations filtered by project/status for the current user."""
    return list_active_reservations(
        db,
        user_id=current_user.id,
        project_id=project_id,
        status=status,
        limit=limit,
        offset=offset,
    )
