from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional, Dict, Any

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.credit_reservation import CreditReservation
from app.crud.credit import add_ledger_entry, get_credit_balance


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_by_key(db: Session, *, user_id: int, reservation_key: str) -> Optional[CreditReservation]:
    return (
        db.query(CreditReservation)
        .filter(CreditReservation.user_id == user_id)
        .filter(CreditReservation.reservation_key == reservation_key)
        .first()
    )


def get_active_holds_total(db: Session, *, user_id: int) -> int:
    # Sum of reserved - committed - refunded for active reservations
    total = (
        db.query(
            func.coalesce(func.sum(CreditReservation.reserved_amount - CreditReservation.committed_amount - CreditReservation.refunded_amount), 0)
        )
        .filter(CreditReservation.user_id == user_id)
        .filter(CreditReservation.status == "active")
        .scalar()
    )
    return int(total or 0)


def create_reservation(
    db: Session,
    *,
    user_id: int,
    reservation_key: str,
    reserved_amount: int,
    ttl_seconds: int = 900,
    meta: Optional[Dict[str, Any]] = None,
) -> CreditReservation:
    existing = get_by_key(db, user_id=user_id, reservation_key=reservation_key)
    if existing:
        # Idempotent return if same amount and active
        return existing

    # Enforce available balance (balance - active holds)
    balance_dec: Decimal = get_credit_balance(db, user_id=user_id)
    active_holds = get_active_holds_total(db, user_id=user_id)
    available = int(Decimal(balance_dec)) - int(active_holds)
    if reserved_amount > available:
        raise ValueError("INSUFFICIENT_AVAILABLE_CREDITS")

    expires_at = _now() + timedelta(seconds=ttl_seconds)

    res = CreditReservation(
        user_id=user_id,
        reservation_key=reservation_key,
        reserved_amount=reserved_amount,
        committed_amount=0,
        refunded_amount=0,
        status="active",
        expires_at=expires_at,
        meta=meta or {},
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return res


def commit_reservation(
    db: Session, *, user_id: int, reservation_key: str, amount: Optional[int] = None
) -> CreditReservation:
    res = get_by_key(db, user_id=user_id, reservation_key=reservation_key)
    if not res:
        raise ValueError("RESERVATION_NOT_FOUND")
    if res.status not in ("active",):
        raise ValueError("RESERVATION_NOT_ACTIVE")

    remaining = res.reserved_amount - res.committed_amount - res.refunded_amount
    if remaining <= 0:
        raise ValueError("RESERVATION_ALREADY_FULFILLED")

    to_commit = remaining if amount is None else int(amount)
    if to_commit <= 0 or to_commit > remaining:
        raise ValueError("INVALID_COMMIT_AMOUNT")

    # Ledger consumption (negative amount)
    add_ledger_entry(
        db,
        user_id=user_id,
        amount=Decimal(-to_commit),
        transaction_type="consumption",
        description=f"consumption:reservation:{reservation_key}",
    )

    res.committed_amount += to_commit
    if res.committed_amount + res.refunded_amount >= res.reserved_amount:
        # Terminal: prefer 'committed' if any portion was committed; only 'refunded' when fully refunded with zero commit
        res.status = "committed" if res.committed_amount > 0 else "refunded"
    db.add(res)
    db.commit()
    db.refresh(res)
    return res


def refund_reservation(
    db: Session, *, user_id: int, reservation_key: str, amount: Optional[int] = None
) -> CreditReservation:
    res = get_by_key(db, user_id=user_id, reservation_key=reservation_key)
    if not res:
        raise ValueError("RESERVATION_NOT_FOUND")
    if res.status not in ("active",):
        raise ValueError("RESERVATION_NOT_ACTIVE")

    remaining = res.reserved_amount - res.committed_amount - res.refunded_amount
    if remaining <= 0:
        raise ValueError("RESERVATION_ALREADY_FULFILLED")

    to_refund = remaining if amount is None else int(amount)
    if to_refund <= 0 or to_refund > remaining:
        raise ValueError("INVALID_REFUND_AMOUNT")

    # If any amount was previously committed (and thus debited from ledger),
    # credit the ledger for the refunded portion. For fully uncommitted holds,
    # releasing the hold should not alter ledger balance.
    if res.committed_amount > 0:
        add_ledger_entry(
            db,
            user_id=user_id,
            amount=Decimal(to_refund),
            transaction_type="refund",
            description=f"refund:reservation:{reservation_key}",
        )

    res.refunded_amount += to_refund
    if res.committed_amount + res.refunded_amount >= res.reserved_amount:
        # Terminal: if any portion was committed, overall outcome is 'committed';
        # only fully uncommitted reservations that are entirely refunded are 'refunded'
        res.status = "refunded" if res.committed_amount == 0 else "committed"
    db.add(res)
    db.commit()
    db.refresh(res)
    return res




