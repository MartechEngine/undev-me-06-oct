from __future__ import annotations

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class GBPOverviewResponse(BaseModel):
    business_name: Optional[str] = None
    total_views: int = 0
    search_views: int = 0
    maps_views: int = 0
    calls: int = 0
    direction_requests: int = 0
    website_clicks: int = 0
    photo_views: int = 0
    reviews_count: int = 0
    rating_avg: float = 0.0
    updated_at: str


class ReviewItem(BaseModel):
    id: str
    author: str
    rating: int = Field(..., ge=1, le=5)
    text: Optional[str] = None
    created_at: str
    source: str = "google"
    response: Optional[str] = None


class ReviewsResponse(BaseModel):
    total_count: int
    rating_avg: float
    recent: List[ReviewItem] = Field(default_factory=list)


class CitationSource(BaseModel):
    name: str
    url: Optional[str] = None
    status: str = Field(..., description="found|missing|inconsistent")
    last_checked: Optional[str] = None
    notes: Optional[str] = None


class CitationsStatusResponse(BaseModel):
    total_sources: int
    found: int
    missing: int
    inconsistent: int
    sources: List[CitationSource] = Field(default_factory=list)
    updated_at: str


class NAPScanResponse(BaseModel):
    job_id: str
    status: str
    estimated_completion: Optional[str] = None


class RankingItem(BaseModel):
    keyword: str
    location: str
    position: Optional[int]
    in_map_pack: bool
    competitors: List[str] = Field(default_factory=list)
    last_checked: str


class LocalRankingsResponse(BaseModel):
    items: List[RankingItem] = Field(default_factory=list)
    total: int
    updated_at: str
