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

# In-process fallback
_state: dict[str, dict[str, float]] = {}
# keys: provider -> {"open_until": ts, "fail_count": n, "last_fail": ts}

FAIL_THRESHOLD = 3
OPEN_SECONDS = 30
DECAY_SECONDS = 60


def _redis() -> Optional[SyncRedis]:
    if SyncRedis is None:
        return None
    try:
        return SyncRedis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=0.5, socket_timeout=0.5)
    except Exception:
        return None


def is_open(provider: str) -> bool:
    now = time.time()
    client = _redis()
    key = f"cb:{provider}:open_until"
    if client is not None:
        try:
            val = client.get(key)
            if val is None:
                return False
            return now < float(val)
        except Exception:
            pass
    # fallback
    s = _state.get(provider) or {}
    return now < float(s.get("open_until", 0.0))


def record_failure(provider: str) -> None:
    now = time.time()
    client = _redis()
    if client is not None:
        try:
            fkey = f"cb:{provider}:fail_count"
            lkey = f"cb:{provider}:last_fail"
            n = client.incr(fkey)
            client.set(lkey, str(now), ex=DECAY_SECONDS)
            if n >= FAIL_THRESHOLD:
                client.set(f"cb:{provider}:open_until", str(now + OPEN_SECONDS), ex=OPEN_SECONDS)
            return
        except Exception:
            pass
    s = _state.setdefault(provider, {})
    s["fail_count"] = float(s.get("fail_count", 0.0)) + 1.0
    s["last_fail"] = now
    if s["fail_count"] >= FAIL_THRESHOLD:
        s["open_until"] = now + OPEN_SECONDS


def record_success(provider: str) -> None:
    client = _redis()
    if client is not None:
        try:
            # reset counters
            client.delete(f"cb:{provider}:fail_count")
            return
        except Exception:
            pass
    s = _state.setdefault(provider, {})
    s["fail_count"] = 0.0
