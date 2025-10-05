from __future__ import annotations

import os
import threading
from datetime import timedelta, datetime, timezone
from typing import Dict, Optional

import yaml  # requires PyYAML in requirements

# Default policy as fallback if config missing
_DEFAULT_TTLS = {
    "psi": "24h",
    "serp": "5d",
    "keywords": "14d",
    "backlinks": "14d",
}

_config_lock = threading.Lock()
_cached_policy: Optional[Dict[str, str]] = None
_cached_path: Optional[str] = None


def _config_path() -> str:
    # Allow override via env; default to backend/config/ttl.yaml (stable, module-relative)
    env = os.environ.get("TTL_CONFIG_PATH")
    if env:
        return env
    # __file__ = backend/app/services/ttl_policy.py → ascend to backend/ then join config/ttl.yaml
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(backend_dir, "config", "ttl.yaml")


def parse_duration(s: str) -> timedelta:
    s = (s or "").strip().lower()
    if s.endswith("ms"):
        return timedelta(milliseconds=int(s[:-2]))
    if s.endswith("s"):
        return timedelta(seconds=int(s[:-1]))
    if s.endswith("m"):
        return timedelta(minutes=int(s[:-1]))
    if s.endswith("h"):
        return timedelta(hours=int(s[:-1]))
    if s.endswith("d"):
        return timedelta(days=int(s[:-1]))
    # default assume seconds
    return timedelta(seconds=int(s))


def _load_policy() -> Dict[str, str]:
    path = _config_path()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            providers = (data.get("providers") or {})
            # Normalize keys to lowercase
            return {str(k).lower(): str(v.get("ttl") if isinstance(v, dict) else v) for k, v in providers.items()}
    return dict(_DEFAULT_TTLS)


def provider_ttl_str(provider: str) -> str:
    global _cached_policy, _cached_path
    with _config_lock:
        path = _config_path()
        if _cached_policy is None or _cached_path != path:
            _cached_policy = _load_policy()
            _cached_path = path
        return _cached_policy.get(provider.lower(), _DEFAULT_TTLS.get(provider.lower(), "24h"))


def provider_ttl(provider: str) -> timedelta:
    return parse_duration(provider_ttl_str(provider))


# ---------- Enforcement helpers ----------

def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def is_fresh(ttl_expires_at: datetime, *, now: Optional[datetime] = None) -> bool:
    """Return True if ttl_expires_at is in the future (fresh)."""
    n = now or now_utc()
    if ttl_expires_at is None:
        return False
    # Normalize potential naive datetimes to UTC for safe comparison (e.g., SQLite returns naive)
    if n.tzinfo is None:
        n = n.replace(tzinfo=timezone.utc)
    if ttl_expires_at.tzinfo is None:
        ttl_expires_at = ttl_expires_at.replace(tzinfo=timezone.utc)
    return ttl_expires_at > n


def remaining_ttl_seconds(ttl_expires_at: datetime, *, now: Optional[datetime] = None) -> int:
    """Return remaining TTL in whole seconds (>= 0)."""
    n = now or now_utc()
    if ttl_expires_at is None:
        return 0
    # Normalize to UTC to avoid naive vs aware arithmetic issues
    if n.tzinfo is None:
        n = n.replace(tzinfo=timezone.utc)
    if ttl_expires_at.tzinfo is None:
        ttl_expires_at = ttl_expires_at.replace(tzinfo=timezone.utc)
    delta = (ttl_expires_at - n).total_seconds()
    return int(delta) if delta > 0 else 0


def iso_utc(dt: datetime) -> str:
    """Format a datetime as ISO-8601 in UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()




