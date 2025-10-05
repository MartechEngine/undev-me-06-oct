from __future__ import annotations

import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Tuple


def generate_raw_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def expiry_from_now_minutes(minutes: int) -> datetime:
    return now_utc() + timedelta(minutes=minutes)


def expiry_from_now_days(days: int) -> datetime:
    return now_utc() + timedelta(days=days)
