import asyncio
import json
from app.core.logging import get_logger
from datetime import datetime, timezone
from typing import Optional
from redis import Redis as SyncRedis
from redis.asyncio import Redis as AsyncRedis
from app.core.config import settings

logger = get_logger(__name__)
_CHANNEL_PREFIX = "import_events:"

# Synchronous Redis client for publishers (worker/web)
_publisher: Optional[SyncRedis] = None

# Asynchronous Redis client for subscribers (web SSE)
_subscriber: Optional[AsyncRedis] = None


def _get_publisher() -> SyncRedis:
    global _publisher
    if _publisher is None:
        _publisher = SyncRedis.from_url(settings.REDIS_URL, decode_responses=True)
    return _publisher


def _get_subscriber() -> AsyncRedis:
    global _subscriber
    if _subscriber is None:
        _subscriber = AsyncRedis.from_url(settings.REDIS_URL, decode_responses=True)
    return _subscriber


def publish_job_event(job_id: str, data: dict):
    channel = f"{_CHANNEL_PREFIX}{job_id}"
    payload = json.dumps(data)
    try:
        _get_publisher().publish(channel, payload)
    except Exception as e:  # Redis down or misconfigured
        # In dev/test we degrade to no-op so requests/tests don't fail when Redis isn't running.
        if settings.DEV_MODE:
            logger.warning("Redis publish failed; continuing without events", exc_info=e)
            return
        # In non-dev environments, re-raise to surface operational issues.
        raise


async def job_event_stream(job_id: str):
    channel = f"{_CHANNEL_PREFIX}{job_id}"
    try:
        sub = _get_subscriber()
        pubsub = sub.pubsub()
        await pubsub.subscribe(channel)
    except Exception as e:
        # Fallback when Redis is unavailable: emit a single event then stop.
        if settings.DEV_MODE:
            note = {
                "type": "events_unavailable",
                "job_id": job_id,
                "reason": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            yield f"data: {json.dumps(note)}\n\n"
            return
        raise

    # Send initial connected event
    init = {"type": "connected", "job_id": job_id, "timestamp": datetime.now(timezone.utc).isoformat()}
    yield f"data: {json.dumps(init)}\n\n"
    try:
        async for message in pubsub.listen():
            if message is None:
                await asyncio.sleep(0.05)
                continue
            if message.get("type") != "message":
                continue
            data = message.get("data")
            yield f"data: {data}\n\n"
    finally:
        try:
            await pubsub.unsubscribe(channel)
        finally:
            await pubsub.close()




