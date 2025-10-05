from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.models.credit import CreditLedger
from decimal import Decimal

def get_credit_balance(db: Session, user_id: int) -> int:
    balance = db.query(func.sum(CreditLedger.amount)).filter(CreditLedger.user_id == user_id).scalar()
    return balance or 0

def get_credit_ledger(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    return db.query(CreditLedger).filter(CreditLedger.user_id == user_id).offset(skip).limit(limit).all()

def add_ledger_entry(
    db: Session,
    *,
    user_id: int,
    amount: int,
    transaction_type: str,
    description: str = None,
):
    # SQLite doesn't accept Decimal binding via pysqlite; cast to int for Integer column
    if isinstance(amount, Decimal):
        amount = int(amount)
    entry = CreditLedger(
        user_id=user_id,
        amount=amount,
        transaction_type=transaction_type,
        description=description,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

def get_total_credits_used(db: Session, user_id: int) -> int:
    """Calculates the total credits consumed by a user by summing all negative ledger entries."""
    total_used = (
        db.query(func.sum(CreditLedger.amount))
        .filter(CreditLedger.user_id == user_id, CreditLedger.amount < 0)
        .scalar()
    )
    # The sum will be negative, so we return its absolute value.
    return abs(total_used or 0)

def has_entry_of_type(db: Session, *, user_id: int, transaction_type: str) -> bool:
    q = (
        db.query(CreditLedger)
        .filter(CreditLedger.user_id == user_id)
        .filter(CreditLedger.transaction_type == transaction_type)
    )
    return db.query(q.exists()).scalar()




