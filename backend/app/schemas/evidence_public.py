from __future__ import annotations

from typing import List, Optional, Any
from pydantic import BaseModel, Field


class EvidenceArtifactPublic(BaseModel):
    id: str = Field(..., description="Artifact identifier")
    type: str = Field(..., description="Artifact type (json/html/screenshot/etc)")
    title: str = Field(..., description="Human-friendly title")
    size: Optional[str] = Field(None, description="Optional human-readable size")
    signed_url: Optional[str] = Field(None, description="Short-TTL signed URL for download/viewing")
    expires_at: Optional[str] = Field(None, description="ISO8601 expiry timestamp of the signed URL")


class EvidenceSourcePublic(BaseModel):
    source_type: str = Field(..., description="Source category (crawl/pagespeed/gsc/serp/etc)")
    title: str = Field(..., description="Source title")
    description: Optional[str] = Field(None, description="Source description")
    artifacts: List[EvidenceArtifactPublic] = Field(default_factory=list, description="List of source artifacts with signed URLs")
    screenshots: Optional[List[Any]] = Field(default=None, description="Optional screenshot objects for this source")


class IssueEvidenceResponse(BaseModel):
    issue_id: str = Field(..., description="Issue identifier")
    evidence_sources: List[EvidenceSourcePublic] = Field(default_factory=list, description="Evidence sources for the issue")
    # Back-compat: FE legacy expects 'items' to mirror evidence_sources
    items: List[EvidenceSourcePublic] = Field(default_factory=list, description="Back-compat alias for evidence_sources")
