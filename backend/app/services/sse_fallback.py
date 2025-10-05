"""
SSE fallback utilities (DEV-only helper).

Provides a Redis-less fallback mechanism for emitting events when Redis/pubsub
is unavailable.
"""
from __future__ import annotations

from typing import Any, Dict
import asyncio


_queues: Dict[str, asyncio.Queue] = {}


def _get_queue(channel: str) -> asyncio.Queue:
    q = _queues.get(channel)
    if q is None:
        q = asyncio.Queue()  # unbounded; DEV-only
        _queues[channel] = q
    return q


def send_event_fallback(channel: str, event: Dict[str, Any]) -> bool:
    """Attempt to deliver an event without Redis via in-memory queue."""
    try:
        q = _get_queue(channel)
        q.put_nowait(event)
        return True
    except Exception:
        return False


async def fallback_event_stream(channel: str):
    """Async generator yielding events from the in-memory queue for a channel."""
    q = _get_queue(channel)
    while True:
        data = await q.get()
        yield data
