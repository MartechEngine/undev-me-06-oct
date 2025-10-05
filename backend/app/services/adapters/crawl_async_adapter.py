from __future__ import annotations
from typing import Dict, Any
import asyncio

from .base import ProviderAdapter


class AsyncCrawlAdapter(ProviderAdapter):
    """Async crawl adapter (feature-flag target).

    This stub uses asyncio to simulate async fetch flow while returning a
    deterministic payload. Intended to be swapped for a real httpx/async
    implementation without changing gateway contract.
    """

    DEFAULT_COST = 40

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        try:
            override = params.get("_estimate")
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint != "crawl":
            raise ValueError(f"Unsupported Async Crawl endpoint: {endpoint}")

        async def _simulate() -> Dict[str, Any]:
            url = params.get("url") or "https://example.com/"
            await asyncio.sleep(0)  # yield to loop
            # Minimal deterministic response with same shape as CrawlAdapter
            return {
                "provider": "crawl_async",
                "endpoint": endpoint,
                "ok": True,
                "input": {"url": url, "depth": int(params.get("depth") or 1)},
                "pages": [
                    {
                        "url": url,
                        "status": 200,
                        "title": "",
                        "meta_description": "",
                        "links_internal": 0,
                        "links_external": 0,
                        "has_structured_data": False,
                        "is_canonical": True,
                        "is_indexable": True,
                    }
                ],
                "summary": {
                    "total_pages": 1,
                    "max_depth_reached": 0,
                    "robots_respected": True,
                },
                "etag": "stub-etag",
                "last_modified": "1970-01-01T00:00:00Z",
            }

        try:
            return asyncio.run(_simulate())
        except RuntimeError:
            # If an event loop already running (rare for sync gateway), fallback
            return {
                "provider": "crawl_async",
                "endpoint": endpoint,
                "ok": True,
                "input": {"url": params.get("url")},
                "pages": [],
                "summary": {"total_pages": 0, "max_depth_reached": 0, "robots_respected": True},
                "etag": "stub-etag",
                "last_modified": "1970-01-01T00:00:00Z",
            }
