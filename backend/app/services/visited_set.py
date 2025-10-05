from __future__ import annotations
from typing import Optional
import time

try:
    from redis import Redis as SyncRedis  # type: ignore
except Exception:  # pragma: no cover
    SyncRedis = None  # type: ignore

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# In-process fallback (not shared across processes/containers)
_inproc_store: dict[str, tuple[float, set[str]]] = {}


def _get_redis() -> Optional[SyncRedis]:
    if SyncRedis is None:
        return None
    try:
        return SyncRedis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=0.5, socket_timeout=0.5)
    except Exception as e:
        logger.warning("visited_set: redis unavailable, using in-process fallback", exc_info=e)
        return None


def mark_and_check_visited(scan_id: Optional[str], url: str) -> bool:
    """Mark URL as visited for a scan and return True if this is the first time.

    Uses Redis set with TTL when available, else an in-process set with TTL.
    """
    if not scan_id or not url:
        return True  # treat as new to avoid skipping work unintentionally

    ttl = max(60, int(getattr(settings, "VISITED_DEDUPE_TTL_SECONDS", 86400)))
    key = f"visited:{scan_id}"

    client = _get_redis()
    if client is not None:
        try:
            added = client.sadd(key, url)
            # ensure TTL
            try:
                if client.ttl(key) is None or client.ttl(key) < 0:
                    client.expire(key, ttl)
            except Exception:
                pass
            return bool(added)
        except Exception as e:
            logger.warning("visited_set: redis operation failed, falling back to in-proc", exc_info=e)

    # fallback
    now = time.time()
    bucket, expires = _inproc_store.get(key, (0.0, set()))
    if not isinstance(expires, set):
        expires = set()
    first = url not in expires
    expires.add(url)
    _inproc_store[key] = (now + ttl, expires)

    # Cleanup expired buckets lazily
    for k, (exp, _) in list(_inproc_store.items()):
        if exp < now:
            _inproc_store.pop(k, None)
    return first
