from __future__ import annotations
from typing import Dict, Any, List

from .base import ProviderAdapter


class DFSKeywordsAdapter(ProviderAdapter):
    """DataForSEO-like Keywords adapter stub for Phase 3.

    - estimate: flat cost unless overridden via params["_estimate"].
    - call: deterministic payload for hermetic tests.
    """

    DEFAULT_COST = 35

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint != "keywords":
            raise ValueError(f"Unsupported DFS Keywords endpoint: {endpoint}")
        seed = params.get("seed") or "martech engine"
        limit = int(params.get("limit") or 5)
        suggestions: List[str] = [
            f"{seed} tool",
            f"{seed} platform",
            f"{seed} pricing",
            f"{seed} tutorial",
            f"{seed} features",
        ][: max(1, min(limit, 5))]
        return {
            "provider": "dfs_keywords",
            "endpoint": endpoint,
            "ok": True,
            "input": {"seed": seed, "limit": limit},
            "keywords": suggestions,
        }




