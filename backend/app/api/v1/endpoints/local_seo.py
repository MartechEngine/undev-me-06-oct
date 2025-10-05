from __future__ import annotations

from typing import Optional, List
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.user import User
from app.models.project import Project
from app.schemas.local_seo import (
    GBPOverviewResponse,
    ReviewsResponse,
    ReviewItem,
    CitationSource,
    CitationsStatusResponse,
    NAPScanResponse,
    LocalRankingsResponse,
    RankingItem,
)
from app.services.gateway_service import call_provider_internal

router = APIRouter()


@router.get("/gbp/overview", response_model=GBPOverviewResponse)
async def get_gbp_overview(
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    force_refresh: bool = Query(False),
):
    payload, headers, source_uri, rkey = call_provider_internal(
        db,
        current_user=current_user,
        provider="local",
        endpoint="gbp_overview",
        project_id=project.id,
        envelope_id=f"local:{project.id}",
        params={"project_id": project.id, "project_name": project.name},
        purpose="gbp_overview",
        idempotency_key=f"local:gbp_overview:{project.id}",
        force_refresh=force_refresh,
    )
    return GBPOverviewResponse(**payload)


@router.get("/reviews", response_model=ReviewsResponse)
async def get_local_reviews(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    min_rating: Optional[int] = Query(None, ge=1, le=5),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    force_refresh: bool = Query(False),
):
    payload, headers, source_uri, rkey = call_provider_internal(
        db,
        current_user=current_user,
        provider="local",
        endpoint="reviews",
        project_id=project.id,
        envelope_id=f"local:{project.id}",
        params={
            "project_id": project.id,
            "project_name": project.name,
            "limit": limit,
            "offset": offset,
            "min_rating": min_rating,
        },
        purpose="reviews",
        idempotency_key=f"local:reviews:{project.id}:{limit}:{offset}:{min_rating}",
        force_refresh=force_refresh,
    )
    return ReviewsResponse(**payload)


@router.get("/citations/status", response_model=CitationsStatusResponse)
async def get_citations_status(
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    force_refresh: bool = Query(False),
):
    payload, headers, source_uri, rkey = call_provider_internal(
        db,
        current_user=current_user,
        provider="local",
        endpoint="citations_status",
        project_id=project.id,
        envelope_id=f"local:{project.id}",
        params={"project_id": project.id, "project_name": project.name},
        purpose="citations_status",
        idempotency_key=f"local:citations:{project.id}",
        force_refresh=force_refresh,
    )
    return CitationsStatusResponse(**payload)


@router.post("/nap/scan", response_model=NAPScanResponse)
async def trigger_nap_scan(
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload, headers, source_uri, rkey = call_provider_internal(
        db,
        current_user=current_user,
        provider="local",
        endpoint="nap_scan",
        project_id=project.id,
        envelope_id=f"local:{project.id}",
        params={"project_id": project.id, "project_name": project.name},
        purpose="nap_scan",
        idempotency_key=f"local:nap_scan:{project.id}",
        force_refresh=True,
    )
    return NAPScanResponse(**payload)


@router.get("/rankings", response_model=LocalRankingsResponse)
async def get_local_rankings(
    location: str = Query("San Francisco, CA", max_length=100),
    limit: int = Query(10, ge=1, le=100),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    force_refresh: bool = Query(False),
):
    payload, headers, source_uri, rkey = call_provider_internal(
        db,
        current_user=current_user,
        provider="local",
        endpoint="local_rankings",
        project_id=project.id,
        envelope_id=f"local:{project.id}",
        params={
            "project_id": project.id,
            "project_name": project.name,
            "limit": limit,
            "location": location,
        },
        purpose="local_rankings",
        idempotency_key=f"local:rankings:{project.id}:{location}:{limit}",
        force_refresh=force_refresh,
    )
    return LocalRankingsResponse(**payload)
