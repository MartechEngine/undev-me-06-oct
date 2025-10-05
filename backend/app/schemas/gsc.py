from __future__ import annotations

from typing import List
from pydantic import BaseModel


class TopKeywordItem(BaseModel):
    query: str
    total_clicks: float
    total_impressions: float
    avg_ctr: float
    avg_position: float


class TopKeywordsResponse(BaseModel):
    keywords: List[TopKeywordItem]




