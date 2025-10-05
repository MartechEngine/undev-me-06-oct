from __future__ import annotations
from typing import Dict, Any

from .base import ProviderAdapter


class GSCAdapter(ProviderAdapter):
    """Google Search Console adapter stub for Phase 3.

    - estimate: flat cost unless overridden via params["_estimate"].
    - call: deterministic payload echoing params to keep tests hermetic.
    """

    DEFAULT_COST = 25

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        # Support legacy/default endpoint name used by gateway tests: "gsc"
        if endpoint in ("searchanalytics", "gsc"):
            return self._call_searchanalytics(params)
        elif endpoint == "sitemaps":
            return self._call_sitemaps(params)
        else:
            raise ValueError(f"Unsupported GSC endpoint: {endpoint}")

    def _call_searchanalytics(self, params: Dict[str, Any]) -> Dict[str, Any]:
        site = params.get("site") or "https://example.com/"
        start = params.get("start_date") or "2024-01-01"
        end = params.get("end_date") or "2024-01-31"
        dimensions = params.get("dimensions") or ["query"]
        rows = [
            {"keys": ["example"], "clicks": 10, "impressions": 100, "ctr": 0.1, "position": 5.0},
            {"keys": ["engine"], "clicks": 5, "impressions": 50, "ctr": 0.1, "position": 8.0},
        ]
        return {
            "provider": "gsc",
            "endpoint": "searchanalytics",
            "ok": True,
            "input": {"site": site, "start_date": start, "end_date": end, "dimensions": dimensions},
            "rows": rows,
        }

    def _call_sitemaps(self, params: Dict[str, Any]) -> Dict[str, Any]:
        site = params.get("site") or "https://example.com/"
        sitemaps = [
            {"path": "/sitemap.xml", "lastSubmitted": "2024-01-01T00:00:00Z", "lastDownloaded": "2024-01-01T00:00:00Z", "status": "INDEXED"},
        ]
        return {
            "provider": "gsc",
            "endpoint": "sitemaps",
            "ok": True,
            "input": {"site": site},
            "sitemap": sitemaps,
        }




