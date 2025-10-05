import os
from celery import Celery


def _normalize_redis_url(url: str) -> str:
    # Ensure a DB suffix is present; default to /0
    if not url:
        return "redis://redis:6379/0"
    if url.startswith("redis://"):
        # If there's no path after host:port, append /0
        # e.g., redis://redis:6379 -> redis://redis:6379/0
        without_scheme = url[len("redis://") :]
        if "/" not in without_scheme.split("?", 1)[0]:
            return url.rstrip("/") + "/0"
    return url


_broker = os.getenv("CELERY_BROKER_URL") or os.getenv("REDIS_URL") or "redis://redis:6379/0"
_broker = _normalize_redis_url(_broker)
_backend = os.getenv("CELERY_RESULT_BACKEND") or _broker

# Include our task modules so the worker registers them at startup.
celery = Celery(
    "martech_engine",
    broker=_broker,
    backend=_backend,
    include=[
        "app.worker.imports",
        "app.worker.orchestrator",
        "app.worker.aggregation",
        "app.worker.pagespeed",
        "app.worker.crawl",
        "app.worker.serp",
        "app.worker.gsc",
        "app.worker.dfs_backlinks",
        "app.worker.dfs_keywords",
    ],
)

@celery.task
def ping():
    return "pong"




