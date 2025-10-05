from __future__ import annotations

from typing import Optional, Dict, Any

from .celery import celery
from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.services.gateway_service import call_provider_internal


@celery.task(name="dfs.keywords.fetch")
def fetch_dfs_keywords(
    *,
    user_email: str,
    project_id: int,
    envelope_id: str,
    seed: str,
    limit: int = 5,
    force_refresh: bool = False,
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch Keywords suggestions (DataForSEO-like) via internal gateway with budgets+TTL.

    Returns a dict containing payload, ttl headers, and source_uri.
    """
    db = SessionLocal()
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        params = {"seed": seed, "limit": int(limit)}
        payload, ttl, source_uri, reservation_key = call_provider_internal(
            db,
            current_user=user,
            provider="dfs_keywords",
            endpoint="keywords",
            project_id=project_id,
            envelope_id=envelope_id,
            params=params,
            purpose=purpose,
            idempotency_key=idempotency_key,
            force_refresh=force_refresh,
        )

        return {
            "payload": payload,
            "ttl": ttl,
            "source_uri": source_uri,
            "reservation_key": reservation_key,
        }
    finally:
        db.close()




