"""
Worker module initialization.

Imports all Celery workers to ensure they are registered.
"""
from app.worker import crawl, pagespeed, aggregation, orchestrator, ai_enrichment, scoring

__all__ = ["crawl", "pagespeed", "aggregation", "orchestrator", "ai_enrichment", "scoring"]