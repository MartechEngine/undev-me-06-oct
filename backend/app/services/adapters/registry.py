from __future__ import annotations

from typing import Dict, Set

# Central provider/endpoint allowlist used by gateway endpoint and service
ALLOWED: Dict[str, Set[str]] = {
    "psi": {"psi"},
    "serp": {"serp"},
    "gsc": {"gsc", "searchanalytics", "sitemaps"},
    "crawl": {"crawl"},
    "ai_citations": {"discover", "observed"},
    "ai_botlogs": {"parse"},
    "dfs_backlinks": {"backlinks"},
    "dfs_keywords": {"keywords"},
    "mock": {"mock", "search", "fail"},
    "local": {"gbp_overview", "reviews", "citations_status", "nap_scan", "local_rankings"},
}


def is_provider_allowed(provider: str) -> bool:
    return provider in ALLOWED


def is_endpoint_allowed(provider: str, endpoint: str) -> bool:
    return provider in ALLOWED and endpoint in ALLOWED[provider]
