from __future__ import annotations

from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.external_api_payload import ExternalApiPayload


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def cleanup_expired_payloads(db: Session, *, now: Optional[datetime] = None) -> int:
    """Delete expired ExternalApiPayload rows based on ttl_expires_at < now.

    Returns number of rows deleted.
    """
    n = now or now_utc()
    # Normalize naive datetime to UTC for cross-dialect safety
    if n.tzinfo is None:
        n = n.replace(tzinfo=timezone.utc)
    count = (
        db.query(ExternalApiPayload)
        .filter(ExternalApiPayload.ttl_expires_at < n)
        .delete(synchronize_session=False)
    )
    db.commit()
    return int(count)




