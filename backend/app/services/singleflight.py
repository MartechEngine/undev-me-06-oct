from __future__ import annotations

import contextlib
from app.core.logging import get_logger
import threading
import time
import uuid
from typing import Dict, Iterator, Optional

from app.core.config import settings

try:
    # Local import to avoid hard dependency at import time for tests without Redis
    from redis import Redis as SyncRedis  # type: ignore
except Exception:  # pragma: no cover - import error path
    SyncRedis = None  # type: ignore

# Simple in-process single-flight locks keyed by string.
# Note: This does NOT coordinate across processes or machines.
# For production per 01.4, use DB unique constraints + Postgres advisory locks.

_lock_map: Dict[str, threading.Lock] = {}
_map_guard = threading.Lock()
_redis_client: Optional[SyncRedis] = None
logger = get_logger(__name__)


def _get_lock(key: str) -> threading.Lock:
    with _map_guard:
        lock = _lock_map.get(key)
        if lock is None:
            lock = threading.Lock()
            _lock_map[key] = lock
        return lock


def _get_redis() -> SyncRedis:
    global _redis_client
    if SyncRedis is None:
        raise RuntimeError("redis library not available")
    if _redis_client is None:
        opts = {"decode_responses": True}
        if settings.DEV_MODE:
            # Keep Redis operations snappy in dev/test to prevent test hangs
            opts.update({
                "socket_connect_timeout": 0.5,
                "socket_timeout": 0.5,
            })
        _redis_client = SyncRedis.from_url(settings.REDIS_URL, **opts)
    return _redis_client


@contextlib.contextmanager
def single_flight(key: str) -> Iterator[None]:
    """Serialize a critical section by key (process-local).

    Example:
        with single_flight(f"{provider}:{endpoint}:{params_hash}"):
            # re-check cache; call provider; write artifact
            ...
    """
    lock = _get_lock(key)
    lock.acquire()
    try:
        yield
    finally:
        lock.release()


@contextlib.contextmanager
def distributed_single_flight(key: str, *, ttl_sec: int = 30, wait_timeout_sec: Optional[int] = None) -> Iterator[None]:
    """Distributed single-flight using Redis lock with safe release.

    - Uses `SET key value NX PX=ttl` to acquire.
    - Blocks (spin-wait) until acquired or until wait_timeout_sec (defaults to ttl_sec).
    - On Redis errors: in DEV_MODE, falls back to process-local lock; in non-dev, re-raises.
    """
    wait_deadline = time.monotonic() + (wait_timeout_sec or ttl_sec)
    token = uuid.uuid4().hex
    lock_key = f"singleflight:{key}"
    acquired = False
    client: Optional[SyncRedis] = None
    try:
        client = _get_redis()
        # Attempt to acquire with spin-wait
        while True:
            try:
                ok = client.set(lock_key, token, nx=True, px=int(ttl_sec * 1000))
            except Exception as e:
                if settings.DEV_MODE:
                    logger.warning("Redis singleflight set failed, falling back to process lock", exc_info=e)
                    break  # fall back below
                raise
            if ok:
                acquired = True
                break
            if time.monotonic() >= wait_deadline:
                # Timed out waiting — degrade in dev, raise in non-dev
                if settings.DEV_MODE:
                    logger.warning("Redis singleflight wait timed out, falling back to process lock", key=key)
                    break
                raise TimeoutError(f"Timeout waiting for distributed_single_flight lock: {key}")
            time.sleep(0.05)

        if acquired:
            try:
                yield
            finally:
                # Safe release via token check (Lua script)
                try:
                    release_script = (
                        "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end"
                    )
                    client.eval(release_script, 1, lock_key, token)
                except Exception as e:
                    # Best-effort; TTL will eventually release
                    logger.warning("Redis singleflight release failed (will expire by TTL)", exc_info=e)
            return
    except Exception:
        # In any unexpected error, if DEV_MODE, just fall back; otherwise propagate
        if not settings.DEV_MODE:
            raise
        logger.warning("Redis singleflight unexpected error, falling back to process lock", exc_info=True)

    # Fallback to process-local serialization
    with single_flight(key):
        yield


@contextlib.contextmanager
def single_flight_auto(key: str, *, ttl_sec: int = 30, wait_timeout_sec: Optional[int] = None) -> Iterator[None]:
    """Prefer distributed Redis lock; gracefully fall back to in-process lock in dev/test.

    This matches the degrade behavior used in `imports_events.publish_job_event` for Redis unavailability.
    """
    # In DEV_MODE, avoid any Redis dependency to keep tests fast and reliable
    if settings.DEV_MODE:
        with single_flight(key):
            yield
        return
    # Non-dev: use distributed lock, with fallback only on unexpected errors
    try:
        with distributed_single_flight(key, ttl_sec=ttl_sec, wait_timeout_sec=wait_timeout_sec):
            yield
    except Exception:
        if settings.DEV_MODE:
            logger.warning("single_flight_auto falling back to process lock due to error", exc_info=True)
            with single_flight(key):
                yield
        else:
            raise




