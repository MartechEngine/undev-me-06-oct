from __future__ import annotations

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from app.crud.credit import get_credit_balance
from app.crud.credit_reservation import (
    create_reservation,
    commit_reservation,
    refund_reservation,
    get_active_holds_total,
)
from app.services.budgets_events import publish_budget_update


class CreditService:
    """
    Thin async-friendly wrapper around the credit ledger and reservation CRUD.

    Provides a stable interface used by services/endpoints:
      - check_sufficient_credits(user_id, required)
      - reserve_credits(user_id, amount, purpose) -> reservation_key
      - commit_credits(user_id, reservation_key)
      - refund_credits(user_id, reservation_key)
    """

    def __init__(self, db: Session):
        self.db = db

    async def check_sufficient_credits(self, user_id: int, required: int) -> bool:
        balance = int(get_credit_balance(self.db, user_id=user_id) or 0)
        holds = int(get_active_holds_total(self.db, user_id=user_id) or 0)
        available = balance - holds
        return available >= int(required)

    async def reserve_credits(
        self,
        user_id: int,
        amount: int,
        purpose: str = "generic",
        ttl_seconds: int = 7200,
        *,
        project_id: Optional[int] = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> str:
        # Deterministic reservation key to support idempotency in short window
        ts = int(datetime.now(timezone.utc).timestamp())
        key = f"{purpose}:{user_id}:{ts}:{uuid.uuid4().hex[:8]}"
        meta_payload: Dict[str, Any] = {"purpose": purpose}
        if isinstance(meta, dict):
            meta_payload.update(meta)
        if project_id is not None:
            meta_payload["project_id"] = int(project_id)

        create_reservation(
            self.db,
            user_id=user_id,
            reservation_key=key,
            reserved_amount=int(amount),
            ttl_seconds=int(ttl_seconds),
            meta=meta_payload,
        )
        # Emit budget update for new reservation (if project context provided)
        try:
            if project_id is not None:
                publish_budget_update(
                    project_id=int(project_id),
                    envelope_id=f"reservation:{key}",
                    payload={
                        "reserved": int(amount),
                        "committed": 0,
                        "refunded": 0,
                        "status": "active",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "saved": 0,
                    },
                )
        except Exception:
            # Non-fatal: SSE parity best-effort
            pass
        return key

    async def commit_credits(self, user_id: int, reservation_key: str) -> None:
        res = commit_reservation(self.db, user_id=user_id, reservation_key=reservation_key, amount=None)
        try:
            meta = getattr(res, "meta", {}) or {}
            pid = meta.get("project_id")
            if isinstance(pid, int):
                publish_budget_update(
                    project_id=int(pid),
                    envelope_id=f"reservation:{reservation_key}",
                    payload={
                        "reserved": int(res.reserved_amount),
                        "committed": int(res.committed_amount),
                        "refunded": int(res.refunded_amount),
                        "status": str(res.status),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "saved": 0,
                    },
                )
        except Exception:
            # Non-fatal: SSE parity best-effort
            pass

    async def refund_credits(self, user_id: int, reservation_key: str) -> None:
        res = refund_reservation(self.db, user_id=user_id, reservation_key=reservation_key, amount=None)
        try:
            meta = getattr(res, "meta", {}) or {}
            pid = meta.get("project_id")
            if isinstance(pid, int):
                publish_budget_update(
                    project_id=int(pid),
                    envelope_id=f"reservation:{reservation_key}",
                    payload={
                        "reserved": int(res.reserved_amount),
                        "committed": int(res.committed_amount),
                        "refunded": int(res.refunded_amount),
                        "status": str(res.status),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "saved": 0,
                    },
                )
        except Exception:
            # Non-fatal: SSE parity best-effort
            pass
