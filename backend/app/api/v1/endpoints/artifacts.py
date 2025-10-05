from __future__ import annotations

from typing import Optional
import time
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.scan_result import ScanResult
from app.models.page_asset import PageAsset
from app.services.data_banks import read_json_from_uri
from app.services.signed_urls import generate_signed_url
from app.crud import project as project_crud
from app.services.metrics import SIGNED_URL_ISSUED, SIGNED_URL_ERRORS, MANIFEST_GEN

router = APIRouter()


@router.get("/projects/{project_id}/scans/{scan_id}/manifest")
def get_scan_manifest(
    project_id: int,
    scan_id: str,
    page_id: Optional[int] = None,
    ttl_seconds: int = Query(300, ge=1, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    t0 = time.perf_counter()
    # Enforce ownership
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    # Ownership/tenancy: ensure the project belongs to current_user at higher layers (projects router does this).
    # For now we enforce by filtering on project_id and assuming RBAC in get_current_user routes.
    q = db.query(ScanResult).filter(ScanResult.project_id == project_id, ScanResult.scan_id == scan_id)
    if page_id is not None:
        q = q.filter(ScanResult.page_id == page_id)
    scan = q.order_by(ScanResult.id.desc()).first()
    if not scan or not scan.evidence_manifest_uri:
        raise HTTPException(status_code=404, detail="Manifest not found")

    manifest = read_json_from_uri(scan.evidence_manifest_uri)

    # Inline signed URLs for each evidence ref if gcs/file URI present
    evid = manifest.get("evidence") or []
    out_evid = []
    for item in evid:
        uri = item.get("gcs_uri") or item.get("uri")
        redact = dict(item)
        # Remove any raw storage references from API response
        redact.pop("gcs_uri", None)
        redact.pop("uri", None)
        if uri:
            try:
                signed_url, expires_at = generate_signed_url(uri, ttl_seconds=ttl_seconds)
                redact["signed_url"] = signed_url
                redact["expires_at"] = expires_at
                # scheme-based asset_type metric label for manifests
                if isinstance(uri, str) and uri.startswith("gs://"):
                    lbl = "gs"
                elif isinstance(uri, str) and uri.startswith("file://"):
                    lbl = "file"
                else:
                    lbl = "file"
                SIGNED_URL_ISSUED.labels(asset_type=lbl).inc()
            except Exception:
                # Do not leak URIs on failure; record metric and proceed with redacted item
                SIGNED_URL_ERRORS.labels(reason="sign_failed").inc()
        out_evid.append(redact)
    manifest["evidence"] = out_evid
    # Observe manifest assembly time
    MANIFEST_GEN.observe(time.perf_counter() - t0)

    return manifest


@router.get("/projects/{project_id}/assets/{asset_id}/signed-url")
def get_asset_signed_url(
    project_id: int,
    asset_id: int,
    ttl_seconds: int = Query(300, ge=1, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Enforce ownership
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    asset = (
        db.query(PageAsset)
        .filter(PageAsset.id == asset_id, PageAsset.project_id == project_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    try:
        signed_url, expires_at = generate_signed_url(asset.gcs_uri, ttl_seconds=ttl_seconds)
        # Use real asset_type from row
        SIGNED_URL_ISSUED.labels(asset_type=asset.asset_type or "unknown").inc()
    except Exception:
        SIGNED_URL_ERRORS.labels(reason="sign_failed").inc()
        raise HTTPException(status_code=500, detail="Failed to sign asset URL")
    return {
        "asset_id": asset_id,
        "project_id": project_id,
        "signed_url": signed_url,
        "expires_at": expires_at,
    }




