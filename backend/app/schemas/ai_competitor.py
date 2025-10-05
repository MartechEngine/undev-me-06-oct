from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class AICompetitorSuggestRequest(BaseModel):
    project_id: int
    seed_domain: str
    locale: Optional[str] = "en-US"
    device: Optional[str] = "desktop"
    max_candidates: Optional[int] = 50
    force_refresh: Optional[bool] = False
    scan_id: Optional[str] = None


class AICompetitorResponse(BaseModel):
    candidate_domain: str
    score: float
    scoring_version: str
    rationale_json: Dict[str, Any]
    provenance_json: Dict[str, Any]
    expires_at: str  # ISO format




