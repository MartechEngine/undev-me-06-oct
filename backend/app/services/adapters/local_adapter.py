from __future__ import annotations

from typing import Dict, Any, List
from datetime import datetime, timedelta, timezone

from .base import ProviderAdapter
from app.core.config import settings


class LocalSeoAdapter(ProviderAdapter):
    """Adapter for Local SEO providers (GBP, citations, local rankings).

    In dev, returns synthetic but structured data. In prod, integrate with
    real providers via this adapter and keep the gateway contract unchanged.
    """

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        # Very rough estimates per call type (credits). Tune as needed.
        if endpoint == "gbp_overview":
            return 2
        if endpoint == "reviews":
            # charged per page of reviews
            return 3
        if endpoint == "citations_status":
            return 4
        if endpoint == "nap_scan":
            return 5
        if endpoint == "local_rankings":
            return 3
        return 1

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        # Switch between mock vs real integration
        use_mock = bool(getattr(settings, "USE_MOCK_APIS", True))
        if not use_mock:
            try:
                return self._call_real(endpoint, params)
            except Exception:
                # Fail open to mock data in dev if real call fails
                pass
        if endpoint == "gbp_overview":
            business_name = params.get("business_name") or params.get("project_name") or ""
            return {
                "business_name": business_name,
                "total_views": 4200,
                "search_views": 2600,
                "maps_views": 1600,
                "calls": 48,
                "direction_requests": 35,
                "website_clicks": 120,
                "photo_views": 980,
                "reviews_count": 124,
                "rating_avg": 4.3,
                "updated_at": now.isoformat(),
                "_source": "mock",
            }

        if endpoint == "reviews":
            limit = int(params.get("limit", 10))
            offset = int(params.get("offset", 0))
            min_rating = params.get("min_rating")
            items: List[Dict[str, Any]] = []
            for i in range(limit):
                created = (now - timedelta(days=i + offset)).isoformat()
                rating = 5 - (i % 5)
                if min_rating is not None:
                    try:
                        mr = int(min_rating)
                    except Exception:
                        mr = None
                    if mr is not None and rating < mr:
                        continue
                items.append({
                    "id": f"rev_{offset+i}",
                    "author": f"Author {offset+i}",
                    "rating": rating,
                    "text": "Great service and quick turnaround!",
                    "created_at": created,
                    "source": "google",
                    "response": None,
                })
            avg = sum([r["rating"] for r in items]) / len(items) if items else 0.0
            return {
                "total_count": 500,
                "rating_avg": round(avg, 2),
                "recent": items,
                "_source": "mock",
            }

        if endpoint == "citations_status":
            sources = [
                {"name": "Google Business Profile", "url": None, "status": "found"},
                {"name": "Bing Places", "url": None, "status": "missing"},
                {"name": "Yelp", "url": None, "status": "inconsistent"},
                {"name": "Facebook", "url": None, "status": "found"},
                {"name": "Apple Maps", "url": None, "status": "missing"},
            ]
            found = len([s for s in sources if s["status"] == "found"])
            missing = len([s for s in sources if s["status"] == "missing"])
            inconsistent = len([s for s in sources if s["status"] == "inconsistent"])
            return {
                "total_sources": len(sources),
                "found": found,
                "missing": missing,
                "inconsistent": inconsistent,
                "sources": sources,
                "updated_at": now.isoformat(),
                "_source": "mock",
            }

        if endpoint == "nap_scan":
            job_id = f"nap_{now.strftime('%Y%m%d%H%M%S')}"
            return {
                "job_id": job_id,
                "status": "queued",
                "estimated_completion": (now + timedelta(minutes=5)).isoformat(),
                "_source": "mock",
            }

        if endpoint == "local_rankings":
            limit = int(params.get("limit", 10))
            location = str(params.get("location", "San Francisco, CA"))
            project_name = params.get("project_name", "Business")
            items = []
            for i in range(limit):
                items.append({
                    "keyword": f"{project_name} service {i+1}",
                    "location": location,
                    "position": (i + 1) if i < 3 else None,
                    "in_map_pack": i < 3,
                    "competitors": ["competitor1", "competitor2"],
                    "last_checked": now.isoformat(),
                })
            return {
                "items": items,
                "total": 250,
                "updated_at": now.isoformat(),
                "_source": "mock",
            }

        # Unknown endpoint: return minimal payload
        return {"_unknown_endpoint": endpoint, "updated_at": now.isoformat(), "_source": "mock"}

    # ---- Real provider call stubs (to be implemented with actual APIs) ----
    def _call_real(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch to real provider implementations. Returns data shape compatible with mocks."""
        if endpoint == "gbp_overview":
            return self._call_real_gbp_overview(params)
        if endpoint == "reviews":
            return self._call_real_reviews(params)
        if endpoint == "citations_status":
            return self._call_real_citations_status(params)
        if endpoint == "nap_scan":
            return self._call_real_nap_scan(params)
        if endpoint == "local_rankings":
            return self._call_real_local_rankings(params)
        raise ValueError(f"Unknown local endpoint: {endpoint}")

    def _call_real_gbp_overview(self, params: Dict[str, Any]) -> Dict[str, Any]:
        # TODO: Integrate Google Business Profile API
        now = datetime.now(timezone.utc)
        return {
            "business_name": params.get("project_name") or "",
            "total_views": 0,
            "search_views": 0,
            "maps_views": 0,
            "calls": 0,
            "direction_requests": 0,
            "website_clicks": 0,
            "photo_views": 0,
            "reviews_count": 0,
            "rating_avg": 0.0,
            "updated_at": now.isoformat(),
            "_source": "provider",
        }

    def _call_real_reviews(self, params: Dict[str, Any]) -> Dict[str, Any]:
        # TODO: Integrate GBP Reviews or aggregator API
        return {"total_count": 0, "rating_avg": 0.0, "recent": [], "_source": "provider"}

    def _call_real_citations_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        # TODO: Integrate citation networks audit
        now = datetime.now(timezone.utc)
        return {
            "total_sources": 0,
            "found": 0,
            "missing": 0,
            "inconsistent": 0,
            "sources": [],
            "updated_at": now.isoformat(),
            "_source": "provider",
        }

    def _call_real_nap_scan(self, params: Dict[str, Any]) -> Dict[str, Any]:
        # TODO: Enqueue long-running NAP scan job; return job id immediately
        now = datetime.now(timezone.utc)
        return {
            "job_id": f"nap_{now.strftime('%Y%m%d%H%M%S')}",
            "status": "queued",
            "estimated_completion": (now + timedelta(minutes=5)).isoformat(),
            "_source": "provider",
        }

    def _call_real_local_rankings(self, params: Dict[str, Any]) -> Dict[str, Any]:
        # TODO: Integrate local SERP/map provider
        now = datetime.now(timezone.utc)
        return {"items": [], "total": 0, "updated_at": now.isoformat(), "_source": "provider"}
