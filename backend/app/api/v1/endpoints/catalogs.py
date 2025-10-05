from __future__ import annotations

from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.models.user import User
from app.services.rule_catalog import (
    get_rule_catalog,
    activate_catalog_path,
    get_active_catalog_info,
)

router = APIRouter()


@router.get("/api/v1/catalogs/active")
async def get_active_catalog(
    _db: Session = Depends(get_db),  # reserved for future use
    _user: User = Depends(get_current_user),
):
    """Return information about the currently active scoring catalog.

    Includes the config path and scoring_version resolved by the loader.
    """
    return get_active_catalog_info()


@router.post("/api/v1/catalogs/active")
async def set_active_catalog(
    payload: Dict[str, Any] = Body(..., description="Payload with field 'config_path' to YAML"),
    _db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Activate a specific catalog YAML file.

    Security: only allowed when DEV_MODE is enabled to avoid unsafe mutations in prod.
    """
    if not settings.DEV_MODE:
        raise HTTPException(status_code=403, detail="Catalog activation is only allowed in DEV mode")
    config_path = payload.get("config_path")
    if not isinstance(config_path, str) or not config_path.strip():
        raise HTTPException(status_code=400, detail="Missing or invalid 'config_path'")
    info = activate_catalog_path(config_path)
    # Return the now-active catalog info (ensures cache reload on next access)
    return get_active_catalog_info()


@router.get("/api/v1/catalogs/weights")
async def get_catalog_weights(
    _db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Return pillar weights and per-pillar rule stubs for the active catalog.

    Useful for UI/debugging to inspect the currently active catalog.
    """
    rc = get_rule_catalog()
    pillar_weights = rc.get_pillar_weights()
    rules_map: Dict[str, Dict[str, Any]] = {}
    for pillar in pillar_weights.keys():
        rules_map[pillar] = rc.get_rules_for_pillar(pillar)
    return {"pillar_weights": pillar_weights, "rules": rules_map}
