from __future__ import annotations

from typing import Optional, Dict, Any, List
from datetime import datetime

from app.core.config import settings


class ExternalAPIGateway:
    """
    Lightweight async gateway for external providers (SERP, etc.).
    In dev, returns mocked data when USE_MOCK_APIS is enabled.
    """

    def __init__(self):
        pass

    async def get_keyword_rankings(
        self,
        *,
        keyword: str,
        search_engine: str = "google",
        location: Optional[str] = None,
        device: str = "desktop",
        target_domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        # Mocked path for local/dev without calling external APIs
        if settings.USE_MOCK_APIS or settings.USE_MOCK_SERP_API:
            return {
                "position": 5,
                "serp_features": {
                    "featured_snippet": {"our_presence": False},
                    "local_pack": {"our_presence": False},
                },
                "competitors": {
                    "example.com": {
                        "position": 3,
                        "title": f"{keyword} - Example",
                        "description": "Example SERP result",
                        "url": "https://example.com/page"
                    }
                },
                "search_volume": 2400,
                "cpc": 1.25,
                "competition": 0.52,
                "ranking_url": f"https://{(target_domain or 'yoursite.com')}/sample",
                "title": f"{keyword} | YourSite",
                "description": f"Information about {keyword}",
                "source": "mock-serp",
                "checked_at": datetime.utcnow().isoformat()
            }

        # TODO: Implement real provider call(s) with retries and rate limiting
        # For now, return a deterministic stub similar to the mock above
        return {
            "position": 7,
            "serp_features": {},
            "competitors": {},
            "search_volume": None,
            "cpc": None,
            "competition": None,
            "ranking_url": None,
            "title": None,
            "description": None,
            "source": "stub",
            "checked_at": datetime.utcnow().isoformat()
        }

    # --- Additional mocked methods used by keyword research service ---

    async def get_domain_keywords(self, *, domain: str, limit: int = 500, min_position: int = 1, max_position: int = 50) -> List[Dict[str, Any]]:
        if settings.USE_MOCK_APIS:
            results = []
            for i in range(min(limit, 50)):
                results.append({
                    "keyword": f"sample keyword {i} for {domain}",
                    "position": min_position + (i % max(1, (max_position - min_position + 1))),
                    "search_volume": 1000 - i * 10,
                    "cpc": round(1.0 + (i * 0.05), 2),
                    "competition": round(0.2 + (i * 0.01), 2),
                    "url": f"https://{domain}/page-{i}",
                })
            return results
        return []

    async def get_keyword_metrics(self, keyword: str) -> Dict[str, Any]:
        if settings.USE_MOCK_APIS:
            import random
            return {
                "search_volume": random.randint(100, 5000),
                "cpc": round(random.uniform(0.2, 5.0), 2),
                "competition": round(random.uniform(0.1, 0.9), 2),
                "trend": [round(random.uniform(0, 1), 2) for _ in range(12)],
                "difficulty": random.randint(1, 10),
            }
        return {"search_volume": 0, "cpc": 0, "competition": 0, "trend": [], "difficulty": 0}

    async def get_related_keywords(self, keyword: str, limit: int = 20) -> List[str]:
        if settings.USE_MOCK_APIS:
            return [f"{keyword} idea {i}" for i in range(1, min(limit, 20) + 1)]
        return []

    async def get_trending_topics(self, *, industry: Optional[str], keywords: List[str], timeframe: str = "30d") -> List[Dict[str, Any]]:
        if settings.USE_MOCK_APIS:
            return [
                {"topic": f"trend {i}", "score": 50 + i, "timeframe": timeframe, "industry": industry}
                for i in range(1, 11)
            ]
        return []

    async def get_batch_keyword_metrics(self, keywords: List[str]) -> List[Dict[str, Any]]:
        results = []
        for kw in keywords:
            m = await self.get_keyword_metrics(kw)
            results.append({"keyword": kw, **m})
        return results

    # -- Additional helpers used by keyword_research endpoints --

    async def get_question_keywords(self, keyword: str, limit: int = 20) -> List[str]:
        if settings.USE_MOCK_APIS:
            return [f"why {keyword} {i}", f"how {keyword} {i}", f"what {keyword} {i}"][: min(limit, 20)]
        return []

    async def get_preposition_keywords(self, keyword: str, limit: int = 20) -> List[str]:
        if settings.USE_MOCK_APIS:
            return [f"{keyword} for beginners", f"{keyword} with examples", f"{keyword} without code"][: min(limit, 20)]
        return []

    async def get_comparison_keywords(self, keyword: str, limit: int = 20) -> List[str]:
        if settings.USE_MOCK_APIS:
            return [f"{keyword} vs alternative {i}" for i in range(1, min(limit, 20) + 1)]
        return []

    async def get_keyword_trends(self, keyword: str, timeframe: str = "12m") -> List[int]:
        if settings.USE_MOCK_APIS:
            # simple synthetic trend values
            return [max(0, min(100, 50 + ((i % 6) * 5))) for i in range(12)]
        return []

    async def get_trending_keywords(self, *, industry: Optional[str], region: str, timeframe: str = "7d", limit: int = 50) -> List[Dict[str, Any]]:
        if settings.USE_MOCK_APIS:
            return [
                {"keyword": f"trending {industry or 'general'} {i}", "region": region, "score": 80 - i, "timeframe": timeframe}
                for i in range(1, min(limit, 50) + 1)
            ]
        return []
