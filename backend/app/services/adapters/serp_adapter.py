from __future__ import annotations
from typing import Dict, Any

from .base import ProviderAdapter


class SerpAdapter(ProviderAdapter):
    """DataForSEO-like SERP adapter stub for Phase 3.

    - estimate: flat cost unless overridden via params["_estimate"].
    - call: deterministic payload echoing params to keep tests hermetic.
    """

    DEFAULT_COST = 20

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint != "serp":
            raise ValueError(f"Unsupported SERP endpoint: {endpoint}")
        query = params.get("q") or params.get("query") or "martech engine"
        engine = params.get("engine") or "google"
        location = params.get("location") or "US"
        # Deterministic stub results for test stability
        results = [
            {"title": f"Result 1 for {query}", "url": "https://example.com/1"},
            {"title": f"Result 2 for {query}", "url": "https://example.com/2"},
            {"title": f"Result 3 for {query}", "url": "https://example.com/3"},
        ]
        return {
            "provider": "serp",
            "endpoint": endpoint,
            "ok": True,
            "input": {"q": query, "engine": engine, "location": location},
            "results": results,
        }




