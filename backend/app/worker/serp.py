from __future__ import annotations

from typing import Optional, Dict, Any
import random

from .celery import celery
from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.services.gateway_service import call_provider_internal


class RateLimited(Exception):
    """Raised on 429 Too Many Requests."""
    pass


class TransientError(Exception):
    """Raised on 5xx server errors or network issues."""
    pass


class PermanentError(Exception):
    """Raised on 4xx client errors (except 429) or auth failures."""
    pass


def jittered_backoff(attempt: int, base: float = 1.0, factor: float = 2.0, jitter: float = 0.2, cap: float = 60.0) -> float:
    """Exponential backoff with jitter."""
    delay = base * (factor ** attempt)
    jitter_amount = delay * jitter
    delay_with_jitter = delay + random.uniform(-jitter_amount, jitter_amount)
    return min(delay_with_jitter, cap)


@celery.task(
    name="serp.fetch",
    autoretry_for=(TransientError,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=2,
    retry_kwargs={'countdown': jittered_backoff}
)
def fetch_serp(
    *,
    user_email: str,
    project_id: int,
    envelope_id: str,
    q: str,
    engine: str = "google",
    location: str = "US",
    force_refresh: bool = False,
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch SERP data (DataForSEO-like) via the internal gateway with budgets+TTL.

    Returns a dict containing payload, ttl headers, and source_uri.
    """
    db = SessionLocal()
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        params = {"q": q, "engine": engine, "location": location}
        try:
            payload, ttl, source_uri, reservation_key = call_provider_internal(
                db,
                current_user=user,
                provider="serp",
                endpoint="serp",
                project_id=project_id,
                envelope_id=envelope_id,
                params=params,
                purpose=purpose,
                idempotency_key=idempotency_key,
                force_refresh=force_refresh,
            )
        except Exception as e:
            error_msg = str(e).lower()
            if any(code in error_msg for code in ["500", "502", "503", "504", "server error", "timeout"]):
                raise TransientError(f"Transient error: {e}")
            elif any(code in error_msg for code in ["400", "401", "403", "404", "client error"]):
                raise PermanentError(f"Permanent error: {e}")
            else:
                raise TransientError(f"Unknown error: {e}")

        return {
            "payload": payload,
            "ttl": ttl,
            "source_uri": source_uri,
            "reservation_key": reservation_key,
        }
    finally:
        db.close()




