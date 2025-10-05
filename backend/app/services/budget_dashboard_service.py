"""
Budget dashboard utilities.

Read-only helpers to fetch active reservations per user/project/status.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.credit_reservation import CreditReservation


def list_active_reservations(
    db: Session,
    *,
    user_id: int,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """Return reservations for the user, optionally filtered by project/status.

    Filters by `user_id` to enforce ownership. Project filter is applied in-Python
    to avoid DB-specific JSON operators for `metadata`.
    """
    q = db.query(CreditReservation).filter(CreditReservation.user_id == int(user_id))
    if status:
        q = q.filter(CreditReservation.status == status)
    q = q.order_by(CreditReservation.created_at.desc()).offset(int(offset)).limit(int(limit))
    rows = q.all()

    out: List[Dict[str, Any]] = []
    for r in rows:
        meta = r.meta if isinstance(r.meta, dict) else {}
        pid = int(meta.get("project_id")) if meta.get("project_id") is not None else None
        if project_id is not None and pid != int(project_id):
            continue
        out.append(
            {
                "reservation_key": r.reservation_key,
                "project_id": pid or r.user_id,
                "envelope_id": str(meta.get("envelope_id") or r.reservation_key),
                "reserved": int(r.reserved_amount),
                "committed": int(r.committed_amount),
                "refunded": int(r.refunded_amount),
                "status": r.status,
                "expires_at": r.expires_at,
                "purpose": meta.get("purpose"),
                "created_at": r.created_at,
                "updated_at": r.updated_at,
            }
        )

    return out

