from __future__ import annotations

import asyncio
import json
from typing import Optional

from redis.asyncio import Redis as AsyncRedis

from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)

_redis_subscriber: Optional[AsyncRedis] = None
_bridge_task: Optional[asyncio.Task] = None

SCAN_CHANNEL_PATTERN = "scan_events:*"
BUDGET_CHANNEL_PATTERN = "budget_events:*"
IMPORT_CHANNEL_PATTERN = "import_events:*"


def _map_legacy_payload_to_event(payload: dict) -> SSEEventType:
    t = str(payload.get("type") or "").lower()
    if t == "scan_status":
        status = str(payload.get("status") or "").lower()
        if status == "completed":
            return SSEEventType.SCAN_COMPLETED
        if status == "failed":
            return SSEEventType.SCAN_FAILED
        if status == "canceled":
            return SSEEventType.SCAN_CANCELED
        # For intermediate statuses, standardize as STAGE_CHANGED
        return SSEEventType.STAGE_CHANGED
    if t == "scan_progress":
        return SSEEventType.PROGRESS_UPDATE
    if t == "stage_changed" or t == "stage":
        return SSEEventType.STAGE_CHANGED
    if t == "cache_hit":
        return SSEEventType.CACHE_HIT
    if t == "heartbeat":
        return SSEEventType.HEARTBEAT
    if t in {"connected", "connection_established", "connecting"}:
        return SSEEventType.CONNECTION_ESTABLISHED
    if t == "error":
        return SSEEventType.ERROR
    return SSEEventType.PROGRESS_UPDATE


async def _bridge_loop():
    global _redis_subscriber
    try:
        _redis_subscriber = AsyncRedis.from_url(settings.REDIS_URL, decode_responses=True)
        pubsub = _redis_subscriber.pubsub()
        await pubsub.psubscribe(SCAN_CHANNEL_PATTERN)
        await pubsub.psubscribe(BUDGET_CHANNEL_PATTERN)
        await pubsub.psubscribe(IMPORT_CHANNEL_PATTERN)
        logger.info("SSE bridge subscribed to patterns: %s, %s, %s", SCAN_CHANNEL_PATTERN, BUDGET_CHANNEL_PATTERN, IMPORT_CHANNEL_PATTERN)
        while True:
            try:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if not message:
                    await asyncio.sleep(0.1)
                    continue
                if message.get("type") != "pmessage":
                    continue
                data = message.get("data")
                channel = str(message.get("channel") or "")
                try:
                    payload = json.loads(data)
                except Exception:
                    continue
                project_id = payload.get("project_id")
                if not isinstance(project_id, int):
                    continue
                if channel.startswith("scan_events:"):
                    event_type = _map_legacy_payload_to_event(payload)
                    data_to_send = payload
                elif channel.startswith("budget_events:"):
                    # Budget events are already canonical; forward as BUDGET_UPDATED
                    event_type = SSEEventType.BUDGET_UPDATED
                    data_to_send = payload
                elif channel.startswith("import_events:"):
                    # Import job events mapping to unified SSE
                    # Expect payload: { type: import.queued|import.progress|import.completed|import.failed, job_id, project_id, ... }
                    t = str(payload.get("type") or "").lower()
                    if t == "import.completed":
                        event_type = SSEEventType.JOB_COMPLETED
                    elif t == "import.failed":
                        event_type = SSEEventType.JOB_FAILED
                    elif t == "import.queued":
                        event_type = SSEEventType.JOB_STARTED
                    else:
                        event_type = SSEEventType.PROGRESS_UPDATE
                    data_to_send = payload
                else:
                    continue
                # Republish into unified SSE manager
                await sse_manager.publish_event(
                    project_id=project_id,
                    event_type=event_type,
                    data=data_to_send,
                    privacy_level=PrivacyLevel.INTERNAL,
                )
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.warning("SSE bridge loop error: %s", e)
                await asyncio.sleep(0.5)
    except Exception as e:
        logger.error("SSE bridge failed to start: %s", e)
    finally:
        try:
            if _redis_subscriber is not None:
                await _redis_subscriber.aclose()
        except Exception:
            pass


async def start_scan_events_bridge():
    """Start background task to forward legacy Redis scan events into sse_manager."""
    global _bridge_task
    if _bridge_task and not _bridge_task.done():
        return
    _bridge_task = asyncio.create_task(_bridge_loop())


async def stop_scan_events_bridge():
    global _bridge_task
    if _bridge_task and not _bridge_task.done():
        _bridge_task.cancel()
        try:
            await _bridge_task
        except Exception:
            pass
        _bridge_task = None
