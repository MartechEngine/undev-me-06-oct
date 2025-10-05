from typing import Optional
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.payment_order import PaymentOrder
from app.models.credit_pack import CreditPack


def get_by_id(db: Session, order_id: int, user_id: int) -> Optional[PaymentOrder]:
    return (
        db.query(PaymentOrder)
        .filter(PaymentOrder.id == order_id, PaymentOrder.user_id == user_id)
        .first()
    )


def get_by_idempotency_key(db: Session, idempotency_key: str) -> Optional[PaymentOrder]:
    if not idempotency_key:
        return None
    return db.query(PaymentOrder).filter(PaymentOrder.idempotency_key == idempotency_key).first()


def create_order(
    db: Session,
    *,
    user_id: int,
    pack: CreditPack,
    gateway: str = "razorpay",
    receipt: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> PaymentOrder:
    if idempotency_key:
        existing = get_by_idempotency_key(db, idempotency_key)
        if existing:
            # If same user and same pack, return existing, else signal conflict
            if existing.user_id == user_id and existing.credit_pack_id == pack.id:
                return existing
            raise ValueError("Idempotency key already used for a different order")

    order = PaymentOrder(
        user_id=user_id,
        credit_pack_id=pack.id,
        gateway=gateway,
        currency="USD",
        amount_subunits=pack.price_subunits,
        credits_to_award=pack.credits_awarded,
        status="created",
        receipt=receipt or f"{gateway}_{uuid4().hex}",
        idempotency_key=idempotency_key,
    )
    db.add(order)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # In case of rare race on idempotency, try to surface existing
        if idempotency_key:
            existing = get_by_idempotency_key(db, idempotency_key)
            if existing:
                return existing
        raise
    db.refresh(order)
    return order


def get_by_razorpay_order_id(db: Session, rp_order_id: str) -> Optional[PaymentOrder]:
    """Legacy function for Razorpay compatibility."""
    return get_by_gateway_order_id(db, rp_order_id)


def get_by_gateway_order_id(db: Session, gateway_order_id: str) -> Optional[PaymentOrder]:
    """Get payment order by gateway order ID."""
    if not gateway_order_id:
        return None
    return (
        db.query(PaymentOrder)
        .filter(PaymentOrder.gateway_order_id == gateway_order_id)
        .first()
    )


def get_user_orders(db: Session, user_id: int, limit: int = 10) -> list[PaymentOrder]:
    """Get user's payment orders."""
    return (
        db.query(PaymentOrder)
        .filter(PaymentOrder.user_id == user_id)
        .order_by(PaymentOrder.created_at.desc())
        .limit(limit)
        .all()
    )




