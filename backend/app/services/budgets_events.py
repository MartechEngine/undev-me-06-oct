import json
from app.core.logging import get_logger
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from redis import Redis as SyncRedis
from redis.asyncio import Redis as AsyncRedis

from app.core.config import settings
from app.services.metrics import BUDGET_EVENTS
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
import asyncio
from app.services.sse_fallback import send_event_fallback
from app.services.sse_fallback import fallback_event_stream

_CHANNEL_PREFIX = "budget_events:"

logger = get_logger(__name__)
_publisher: Optional[SyncRedis] = None
_subscriber: Optional[AsyncRedis] = None


def _get_publisher() -> SyncRedis:
    global _publisher
    if _publisher is None:
        opts = {"decode_responses": True}
        if settings.DEV_MODE:
            # Keep Redis operations snappy in dev/test to prevent test hangs
            opts.update({
                "socket_connect_timeout": 0.5,
                "socket_timeout": 0.5,
            })
        _publisher = SyncRedis.from_url(settings.REDIS_URL, **opts)
    return _publisher

def _get_subscriber() -> AsyncRedis:
    global _subscriber
    if _subscriber is None:
        opts = {"decode_responses": True}
        if settings.DEV_MODE:
            opts.update({
                "socket_connect_timeout": 0.5,
                "socket_timeout": 0.5,
            })
        _subscriber = AsyncRedis.from_url(settings.REDIS_URL, **opts)
    return _subscriber


def publish_budget_update(
    *,
    project_id: int,
    envelope_id: str,
    payload: Dict[str, Any],
) -> None:
    """Publish a budget envelope update for SSE consumers.

    Payload should include at least: { reserved, committed, refunded, saved, status, timestamp }
    """
    # Metrics should still increment in DEV/test
    try:
        status = str(payload.get("status") or "other")
        BUDGET_EVENTS.labels(status=status).inc()
    except Exception:
        pass
    data = {
        "type": "BUDGET_UPDATED",
        "project_id": project_id,
        "envelope_id": envelope_id,
        **payload,
    }
    # Publish to Redis first (dev and prod); sse_bridge forwards into sse_manager. On failure, fallback to direct SSE.
    channel = f"{_CHANNEL_PREFIX}{project_id}:{envelope_id}"
    try:
        _get_publisher().publish(channel, json.dumps(data))
        return
    except Exception as e:
        logger.warning("Redis publish failed; attempting direct SSE emission as fallback", exc_info=e)
        try:
            asyncio.get_running_loop()
            asyncio.create_task(sse_manager.publish_event(
                project_id=project_id,
                event_type=SSEEventType.BUDGET_UPDATED,
                data=data,
                privacy_level=PrivacyLevel.INTERNAL,
            ))
        except RuntimeError:
            # No event loop available; cannot emit SSE
            try:
                # Last-resort fallback transport (in-memory/DB-based placeholder)
                send_event_fallback(channel, data)
            except Exception:
                pass
        return


async def budget_event_stream(project_id: int, envelope_id: str):
    """Async generator yielding SSE-formatted events for a budget envelope."""
    channel = f"{_CHANNEL_PREFIX}{project_id}:{envelope_id}"
    try:
        sub = _get_subscriber()
        pubsub = sub.pubsub()
        await pubsub.subscribe(channel)
    except Exception as e:
        if settings.DEV_MODE:
            # DEV fallback: stream from in-memory queue if available
            async for ev in fallback_event_stream(channel):
                try:
                    yield f"data: {json.dumps(ev)}\n\n"
                except Exception:
                    continue
            return
        raise

    # Send initial connected event
    init = {
        "type": "connected",
        "project_id": project_id,
        "envelope_id": envelope_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    yield f"data: {json.dumps(init)}\n\n"

    try:
        async for message in pubsub.listen():
            if message is None:
                # small sleep handled inside redis client; keep yielding when messages arrive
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




