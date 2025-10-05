from __future__ import annotations
from typing import Dict, Any, List
from datetime import datetime, timezone

from .base import ProviderAdapter


class AICitationsAdapter(ProviderAdapter):
    """Stub adapter that returns observed citations in a normalized payload.

    In future, this will crawl public AI answer pages (e.g., Perplexity share pages)
    and extract source links. For now, it returns an empty set with metadata.
    """

    DEFAULT_COST = 15

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        try:
            override = params.get("_estimate")
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint not in ("discover", "observed"):
            raise ValueError(f"Unsupported AI citations endpoint: {endpoint}")
        query = params.get("query") or params.get("brand") or ""
        return {
            "provider": "ai_citations",
            "endpoint": endpoint,
            "ok": True,
            "input": {"query": query},
            "observed_citations": [],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
