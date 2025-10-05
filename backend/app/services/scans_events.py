from __future__ import annotations

import json
from app.core.logging import get_logger
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from redis import Redis as SyncRedis
from redis.asyncio import Redis as AsyncRedis
from app.db.session import SessionLocal
from app.crud.activity import create_activity
from app.schemas.activity import ActivityCreate
from app.core.config import settings
from app.services.metrics import SCAN_STATUS_EVENTS, SCAN_PROGRESS_EVENTS
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)

_CHANNEL_PREFIX = "scan_events:"

_publisher: Optional[SyncRedis] = None
_subscriber: Optional[AsyncRedis] = None


def _get_publisher() -> SyncRedis:
    global _publisher
    if _publisher is None:
        # Always use short timeouts so tests and SSE don't hang on Redis
        opts = {
            "decode_responses": True,
            "socket_connect_timeout": 1.5,
            "socket_timeout": 1.5,
        }
        _publisher = SyncRedis.from_url(settings.REDIS_URL, **opts)
    return _publisher


def _get_subscriber() -> AsyncRedis:
    global _subscriber
    if _subscriber is None:
        # Always use short timeouts so tests and SSE don't hang on Redis
        opts = {
            "decode_responses": True,
            "socket_connect_timeout": 1.5,
            # Avoid read timeouts on long-lived pubsub; retry if they occur
            "retry_on_timeout": True,
        }
        _subscriber = AsyncRedis.from_url(settings.REDIS_URL, **opts)
    return _subscriber


def build_scan_status_event(*, status: str, page_id: Optional[int] = None, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Canonicalize scan status event payloads.

    Result keys: { type: "scan_status", status, page_id?, timestamp, ...extra }
    """
    payload: Dict[str, Any] = {
        "type": "scan_status",
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if page_id is not None:
        payload["page_id"] = page_id
    if extra:
        payload.update(extra)
    return payload


def build_scan_progress_event(*, progress: float, page_id: Optional[int] = None, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Canonicalize scan progress event payloads.

    Result keys: { type: "scan_progress", progress: 0..1, page_id?, timestamp, ...extra }
    """
    try:
        p = float(progress)
    except Exception:
        p = 0.0
    p = max(0.0, min(1.0, p))
    payload: Dict[str, Any] = {
        "type": "scan_progress",
        "progress": p,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if page_id is not None:
        payload["page_id"] = page_id
    if extra:
        payload.update(extra)
    return payload

def publish_scan_update(*, project_id: int, scan_id: str, payload: Dict[str, Any]) -> None:
    # Log scan completion to the activity stream
    if payload.get("type") == "scan_status" and payload.get("status") == "completed":
        with SessionLocal() as db:
            try:
                activity_payload = {
                    "event_type": "scan",
                    "message": "Full site audit completed",
                    "project_id": project_id,
                    "event_metadata": {"scan_id": scan_id, **payload.get("extra", {})},
                }
                create_activity(db, ActivityCreate(**activity_payload))
            except Exception as e:
                logger.error("Failed to log scan completion activity", exc_info=e)

    """Publish a scan state/progress update for SSE consumers.

    Payload example: { type, status, page_id?, progress?, timestamp }
    """
    # Metrics should increment regardless of DEV mode
    try:
        t = payload.get("type")
        if t == "scan_status":
            status = str(payload.get("status") or "other")
            SCAN_STATUS_EVENTS.labels(status=status).inc()
        elif t == "scan_progress":
            # label by provider if present in extra; else "generic"
            provider = str(payload.get("provider") or "generic")
            SCAN_PROGRESS_EVENTS.labels(provider=provider).inc()
    except Exception:
        pass
    channel = f"{_CHANNEL_PREFIX}{project_id}:{scan_id}"
    data = {
        "project_id": project_id,
        "scan_id": scan_id,
        **payload,
    }
    # Unify: always emit via sse_manager (async when loop available)
    try:
        loop = asyncio.get_running_loop()
        ev_type = str(payload.get("type") or "")
        if ev_type == "scan_status":
            status = str(payload.get("status") or "").lower()
            if status == "completed":
                event = SSEEventType.SCAN_COMPLETED
            elif status == "failed":
                event = SSEEventType.SCAN_FAILED
            elif status == "canceled":
                event = SSEEventType.SCAN_CANCELED
            elif status in {"initializing", "running", "crawling", "analyzing_performance", "aggregating"}:
                event = SSEEventType.STAGE_CHANGED
            else:
                event = SSEEventType.PROGRESS_UPDATE
        elif ev_type == "scan_progress":
            event = SSEEventType.PROGRESS_UPDATE
        else:
            event = SSEEventType.PROGRESS_UPDATE
        loop.create_task(sse_manager.publish_event(
            project_id=project_id,
            event_type=event,
            data={"scan_id": scan_id, **payload},
            privacy_level=PrivacyLevel.INTERNAL,
        ))
    except RuntimeError:
        # No loop; skip direct sse_manager emission in sync contexts
        pass

    # Publish to Redis (dev and prod); sse_bridge forwards into sse_manager. On failure, do nothing (already emitted above if loop available).
    try:
        logger.warning("SSE: publishing event", project_id=project_id, scan_id=scan_id, channel=channel, payload=payload)
        _get_publisher().publish(channel, json.dumps(data))
    except Exception:
        # Already unified via sse_manager above; no-op
        pass
    
    # ALSO publish scan completion events to project-level dashboard channel
    # so the audit dashboard can refresh when any scan completes
    if payload.get("type") == "stage_changed" and payload.get("stage") == "completed":
        try:
            dashboard_channel = f"dashboard:{project_id}"
            dashboard_data = {
                "project_id": project_id,
                "scan_id": scan_id,
                "type": "scan_completed",
                "timestamp": payload.get("timestamp"),
                "scores": payload.get("scores", {}),
            }
            logger.warning("SSE: publishing to dashboard channel", project_id=project_id, channel=dashboard_channel)
            _get_publisher().publish(dashboard_channel, json.dumps(dashboard_data))
        except Exception as e:
            logger.warning(f"Failed to publish to dashboard channel: {e}")


async def scan_event_stream(project_id: int, scan_id: str):
    """Async generator yielding SSE-formatted events for a scan.

    Robust to Redis hiccups: retries subscription and keeps the stream alive.
    """
    channel = f"{_CHANNEL_PREFIX}{project_id}:{scan_id}"

    # Inform client that stream is starting
    connecting = {
        "type": "connecting",
        "project_id": project_id,
        "scan_id": scan_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    logger.warning("SSE: connecting start", project_id=project_id, scan_id=scan_id)
    yield f"event: connecting\n" f"data: {json.dumps(connecting)}\n\n"
    # Yield control to ensure the first chunk flushes promptly to the client
    await asyncio.sleep(0)
    # Emit a bootstrap scan_status event early to avoid client hangs even if Redis subscribe fails
    bootstrap = {
        "type": "scan_status",
        "status": "initializing",
        "project_id": project_id,
        "scan_id": scan_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    logger.warning("SSE: bootstrap initializing sent", project_id=project_id, scan_id=scan_id)
    yield f"event: {bootstrap['type']}\n" f"data: {json.dumps(bootstrap)}\n\n"
    await asyncio.sleep(0)

    pubsub = None
    last_heartbeat = datetime.now(timezone.utc)
    try:
        while True:
            # Ensure we have a pubsub subscribed to the channel
            if pubsub is None:
                try:
                    sub = _get_subscriber()
                    pubsub = sub.pubsub()
                    await pubsub.subscribe(channel)
                    # Send connected event once after successful subscribe
                    init = {
                        "type": "connected",
                        "project_id": project_id,
                        "scan_id": scan_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    logger.warning("SSE: subscribed and connected", project_id=project_id, scan_id=scan_id, channel=channel)
                    yield f"event: connected\n" f"data: {json.dumps(init)}\n\n"
                    # Encourage immediate delivery of the connected event
                    await asyncio.sleep(0)
                    # Subscribed successfully
                except Exception as e:
                    note = {
                        "type": "events_unavailable",
                        "project_id": project_id,
                        "scan_id": scan_id,
                        "reason": str(e),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    # Emit a note and retry after a short delay
                    yield f"event: events_unavailable\n" f"data: {json.dumps(note)}\n\n"
                    await asyncio.sleep(0.5)
                    pubsub = None
                    continue

            # If we are subscribed, poll for messages with short timeout
            try:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.5)
            except Exception as e:
                # On errors (including timeouts), drop pubsub and retry subscribe
                logger.warning("SSE: pubsub get_message error, will retry", project_id=project_id, scan_id=scan_id, exc_info=e)
                warn = {
                    "type": "events_unavailable",
                    "project_id": project_id,
                    "scan_id": scan_id,
                    "reason": str(e),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                yield f"event: events_unavailable\n" f"data: {json.dumps(warn)}\n\n"
                try:
                    await pubsub.unsubscribe(channel)
                except Exception:
                    pass
                try:
                    await pubsub.aclose()
                except Exception:
                    pass
                pubsub = None
                await asyncio.sleep(0.2)
                continue

            if not message:
                # No message; occasionally emit a heartbeat to keep connection alive
                now = datetime.now(timezone.utc)
                if (now - last_heartbeat).total_seconds() >= 5:
                    hb = {
                        "type": "heartbeat",
                        "project_id": project_id,
                        "scan_id": scan_id,
                        "timestamp": now.isoformat(),
                    }
                    logger.warning("SSE: heartbeat", project_id=project_id, scan_id=scan_id)
                    yield f"event: heartbeat\n" f"data: {json.dumps(hb)}\n\n"
                    last_heartbeat = now
                await asyncio.sleep(0.05)
                continue
            if message.get("type") != "message":
                continue
            data = message.get("data")
            logger.warning("SSE: delivering message", project_id=project_id, scan_id=scan_id, data=data)
            # Determine event type from payload JSON
            event_type = "message"
            try:
                parsed = json.loads(data)
                t = parsed.get("type")
                if isinstance(t, str) and t:
                    event_type = t
            except Exception:
                pass
            yield f"event: {event_type}\n" f"data: {data}\n\n"
    finally:
        if pubsub is not None:
            try:
                await pubsub.unsubscribe(channel)
            finally:
                await pubsub.aclose()




