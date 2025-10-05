from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.crud import project as project_crud
from app.models.page_asset import PageAsset
from app.services.signed_urls import generate_signed_url
from app.services.metrics import SIGNED_URL_ISSUED, SIGNED_URL_ERRORS
from app.services.global_screenshot_viewer import GlobalScreenshotViewerService

router = APIRouter()


@router.get("/projects/{project_id}/screenshots/{screenshot_id}/download", response_model=Dict[str, Any])
async def download_visual_health_screenshot(
    project_id: int,
    screenshot_id: int,
    ttl_seconds: int = Query(300, ge=1, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a short-lived signed URL to download a visual health screenshot.

    Enforces project ownership and restricts to PageAsset rows of type 'screenshot'.
    """
    # Verify project ownership
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    # Load screenshot asset
    asset = (
        db.query(PageAsset)
        .filter(
            PageAsset.id == screenshot_id,
            PageAsset.project_id == project_id,
            PageAsset.asset_type == "screenshot",
        )
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    # Generate signed URL
    try:
        signed_url, expires_at = generate_signed_url(asset.gcs_uri, ttl_seconds=ttl_seconds)
        try:
            SIGNED_URL_ISSUED.labels(asset_type="screenshot").inc()
        except Exception:
            pass
    except Exception:
        try:
            SIGNED_URL_ERRORS.labels(reason="sign_failed").inc()
        except Exception:
            pass
        raise HTTPException(status_code=500, detail="Failed to sign screenshot URL")

    return {
        "project_id": project_id,
        "screenshot_id": screenshot_id,
        "signed_url": signed_url,
        "expires_at": expires_at,
        "meta": {
            "asset_type": asset.asset_type,
            "created_at": getattr(asset, "created_at", None),
            "checksum_sha256": getattr(asset, "checksum_sha256", None),
        },
    }


@router.get("/projects/{project_id}/screenshots/stats", response_model=Dict[str, Any])
async def get_visual_health_screenshot_stats(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return screenshot statistics for a project under the visual-health namespace."""
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    service = GlobalScreenshotViewerService(db)
    data = service.get_screenshot_stats(project_id=project_id)
    return {"success": True, "data": data}


@router.get("/projects/{project_id}/pages/{page_id}/screenshots", response_model=Dict[str, Any])
async def get_visual_health_page_screenshots(
    project_id: int,
    page_id: int,
    include_ai_insights: bool = Query(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return page screenshots (with optional AI insights) under the visual-health namespace."""
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    service = GlobalScreenshotViewerService(db)
    data = service.get_page_screenshots(project_id=project_id, page_id=page_id, include_ai_insights=include_ai_insights)
    return {"success": True, "data": data}


@router.get("/projects/{project_id}/pages/screenshots/bulk", response_model=Dict[str, Any])
async def get_visual_health_bulk_page_screenshots(
    project_id: int,
    page_ids: List[int] = Query(..., max_items=50),
    screenshot_types: Optional[List[str]] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return bulk page screenshots under the visual-health namespace."""
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    service = GlobalScreenshotViewerService(db)
    data = service.get_bulk_screenshots(project_id=project_id, page_ids=page_ids, screenshot_types=screenshot_types)
    return {"success": True, "data": data}
