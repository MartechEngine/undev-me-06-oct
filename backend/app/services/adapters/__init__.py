from typing import Dict

from .base import ProviderAdapter
from .mock_adapter import MockAdapter
from .psi_adapter import PageSpeedAdapter
from .serp_adapter import SerpAdapter
from .gsc_adapter import GSCAdapter
from .crawl_adapter import CrawlAdapter
from .dfs_backlinks_adapter import DFSBacklinksAdapter
from .dfs_keywords_adapter import DFSKeywordsAdapter
from .local_adapter import LocalSeoAdapter
from .ai_citations_adapter import AICitationsAdapter
from .ai_botlogs_adapter import AIBotLogsAdapter
from .crawl_async_adapter import AsyncCrawlAdapter
from app.core.config import settings

_registry: Dict[str, ProviderAdapter] = {
    "mock": MockAdapter(),
    "psi": PageSpeedAdapter(),
    "serp": SerpAdapter(),
    "gsc": GSCAdapter(),
    # 'crawl' will be dynamically switched in get_adapter based on USE_ASYNC_CRAWLER
    "crawl": CrawlAdapter(),
    "dfs_backlinks": DFSBacklinksAdapter(),
    "dfs_keywords": DFSKeywordsAdapter(),
    "local": LocalSeoAdapter(),
    "ai_citations": AICitationsAdapter(),
    "ai_botlogs": AIBotLogsAdapter(),
}


def get_adapter(provider: str) -> ProviderAdapter:
    if provider == "crawl" and getattr(settings, "USE_ASYNC_CRAWLER", False):
        return AsyncCrawlAdapter()
    try:
        return _registry[provider]
    except KeyError:
        raise ValueError(f"Unknown provider: {provider}")




