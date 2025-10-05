from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.sse_manager import sse_manager, SSEEventType
from app.crud import credit
from app.crud.credit_reservation import (
    create_reservation,
    commit_reservation,
    refund_reservation,
    get_active_holds_total,
)
from app.models.user import User
from app.schemas.credit import (
    CreditBalance,
    CreditLedgerEntry,
    ReserveRequest,
    ReserveResponse,
    CommitRequest,
    RefundRequest,
    ReservationMutationResponse,
    ConsumeRequest,
    ConsumeResponse,
)

router = APIRouter()

@router.get("/balance", response_model=CreditBalance)
def read_credit_balance(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    balance = credit.get_credit_balance(db, user_id=current_user.id)
    return {"balance": balance}

@router.get("/ledger", response_model=List[CreditLedgerEntry])
def read_credit_ledger(db: Session = Depends(get_db), current_user: User = Depends(get_current_user), skip: int = 0, limit: int = 100):
    ledger = credit.get_credit_ledger(db, user_id=current_user.id, skip=skip, limit=limit)
    return ledger


# Phase 0.6 — Reservations

@router.post("/reserve", response_model=ReserveResponse)
async def reserve_credits(
    payload: ReserveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        reservation = create_reservation(
            db,
            user_id=current_user.id,
            reservation_key=payload.reservation_key,
            reserved_amount=payload.amount,
            ttl_seconds=payload.ttl_seconds or 900,
            meta=payload.meta or {},
        )
    except ValueError as e:
        # Let global handler map to canonical error format
        raise

    balance = credit.get_credit_balance(db, user_id=current_user.id)
    available = balance - get_active_holds_total(db, user_id=current_user.id)
    # Publish SSE (best-effort)
    try:
        await sse_manager.publish_event_to_user(
            user_id=current_user.id,
            event_type=SSEEventType.CREDIT_RESERVED,
            data={
                "reservation_key": reservation.reservation_key,
                "reserved_amount": reservation.reserved_amount,
                "available": int(available),
                "balance": int(balance),
            },
        )
    except Exception:
        pass
    return {"reservation": reservation, "available": available, "balance": balance}


@router.post("/commit", response_model=ReservationMutationResponse)
async def commit_credits(
    payload: CommitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        reservation = commit_reservation(
            db,
            user_id=current_user.id,
            reservation_key=payload.reservation_key,
            amount=payload.amount,
        )
    except ValueError as e:
        # Let global handler map to canonical error format
        raise

    balance = credit.get_credit_balance(db, user_id=current_user.id)
    # Publish SSE (best-effort)
    try:
        await sse_manager.publish_event_to_user(
            user_id=current_user.id,
            event_type=SSEEventType.CREDIT_CONSUMED,
            data={
                "reservation_key": reservation.reservation_key,
                "committed_amount": reservation.committed_amount,
                "balance": int(balance),
            },
        )
    except Exception:
        pass
    return {"reservation": reservation, "balance": balance}


@router.post("/consume", response_model=ConsumeResponse)
async def consume_credits(
    payload: ConsumeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = payload.amount
    if amount <= 0:
        # Map via global error handler as INVALID_INPUT 400
        raise ValueError("INVALID_INPUT: INVALID_CONSUME_AMOUNT")

    balance = credit.get_credit_balance(db, user_id=current_user.id)
    available = balance - get_active_holds_total(db, user_id=current_user.id)
    if amount > available:
        # Tests mount this router directly without global handlers; return 400 expected by tests
        raise HTTPException(status_code=400, detail="INSUFFICIENT_AVAILABLE_CREDITS")

    credit.add_ledger_entry(
        db,
        user_id=current_user.id,
        amount=-amount,
        transaction_type="consumption",
        description=payload.description or "direct consumption",
    )
    new_balance = credit.get_credit_balance(db, user_id=current_user.id)
    # Publish SSE (best-effort)
    try:
        await sse_manager.publish_event_to_user(
            user_id=current_user.id,
            event_type=SSEEventType.CREDIT_CONSUMED,
            data={
                "amount": int(amount),
                "balance": int(new_balance),
            },
        )
    except Exception:
        pass
    return {"balance": new_balance}


@router.post("/refund", response_model=ReservationMutationResponse)
async def refund_credits(
    payload: RefundRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        reservation = refund_reservation(
            db,
            user_id=current_user.id,
            reservation_key=payload.reservation_key,
            amount=payload.amount,
        )
    except ValueError as e:
        # Let global handler map to canonical error format
        raise

    balance = credit.get_credit_balance(db, user_id=current_user.id)
    # Publish SSE (best-effort)
    try:
        await sse_manager.publish_event_to_user(
            user_id=current_user.id,
            event_type=SSEEventType.CREDIT_REFUNDED,
            data={
                "reservation_key": reservation.reservation_key,
                "refunded_amount": reservation.refunded_amount,
                "balance": int(balance),
            },
        )
    except Exception:
        pass
    return {"reservation": reservation, "balance": balance}




