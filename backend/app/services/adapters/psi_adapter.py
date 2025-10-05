from __future__ import annotations
from typing import Dict, Any

from .base import ProviderAdapter


class PageSpeedAdapter(ProviderAdapter):
    """Simple PSI adapter stub for Phase 3.

    - estimate: flat cost unless overridden via params["_estimate"].
    - call: returns deterministic payload echoing params to keep tests hermetic.
    """

    DEFAULT_COST = 15

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        # We don't hit real PSI in tests; return a stable payload
        if endpoint != "psi":
            raise ValueError(f"Unsupported PSI endpoint: {endpoint}")
        url = params.get("url") or "https://example.com/"
        strategy = params.get("strategy") or "mobile"
        return {
            "provider": "psi",
            "endpoint": endpoint,
            "ok": True,
            "input": {"url": url, "strategy": strategy},
            "lighthouse": {
                "performance": 0.91,
                "accessibility": 0.98,
                "best_practices": 0.93,
                "seo": 0.88,
            },
        }




