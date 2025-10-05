from __future__ import annotations

import json
import time
from typing import Optional

from redis import Redis

from app.core.config import settings


class RateLimitExceeded(Exception):
    pass


_redis_client: Optional[Redis] = None
_overrides: Optional[dict] = None


def _get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


def _get_overrides() -> dict:
    global _overrides
    if _overrides is None:
        try:
            _overrides = json.loads(settings.RATE_LIMIT_OVERRIDES_JSON or "{}")
        except Exception:
            _overrides = {}
    return _overrides


def get_provider_rps(provider: str) -> int:
    overrides = _get_overrides()
    try:
        return int(overrides.get(provider, settings.RATE_LIMIT_RPS_DEFAULT))
    except Exception:
        return settings.RATE_LIMIT_RPS_DEFAULT


def allow(provider: str) -> bool:
    """Fixed-window per-second limiter using Redis INCR/EXPIRE.

    Key: rate:{provider}:{epoch_second}
    """
    # In DEV_MODE (tests/dev), bypass rate limiting entirely to avoid
    # nondeterministic failures due to shared Redis counters across tests.
    if settings.DEV_MODE:
        return True
    rps = get_provider_rps(provider)
    if rps <= 0:
        # 0 or negative disables provider calls
        return False
    now_sec = int(time.time())
    key = f"rate:{provider}:{now_sec}"
    r = _get_redis()
    cur = r.incr(key)
    if cur == 1:
        # first hit in window, set TTL to 2s to cover clock drift
        r.expire(key, 2)
    return cur <= rps


def enforce(provider: str) -> None:
    if not allow(provider):
        raise RateLimitExceeded(f"RATE_LIMIT_EXCEEDED provider={provider}")




