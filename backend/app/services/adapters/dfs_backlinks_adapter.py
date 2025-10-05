from __future__ import annotations
from typing import Dict, Any, List

from .base import ProviderAdapter


class DFSBacklinksAdapter(ProviderAdapter):
    """DataForSEO-like Backlinks adapter stub for Phase 3.

    - estimate: flat cost unless overridden via params["_estimate"].
    - call: deterministic payload for hermetic tests.
    """

    DEFAULT_COST = 30

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint != "backlinks":
            raise ValueError(f"Unsupported DFS Backlinks endpoint: {endpoint}")
        domain = params.get("domain") or "example.com"
        limit = int(params.get("limit") or 3)
        rows: List[Dict[str, Any]] = [
            {"source_url": f"https://ref{i}.{domain}/post", "target_url": f"https://{domain}/", "anchor": f"Example {i}", "rel": "nofollow" if i % 2 else "follow"}
            for i in range(1, 6)
        ][: max(1, min(limit, 5))]
        return {
            "provider": "dfs_backlinks",
            "endpoint": endpoint,
            "ok": True,
            "input": {"domain": domain, "limit": limit},
            "rows": rows,
        }




