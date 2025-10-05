from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.credit_pack import CreditPack


def list_credit_packs(db: Session, only_active: bool = True) -> List[CreditPack]:
    q = db.query(CreditPack)
    if only_active:
        q = q.filter(CreditPack.is_active.is_(True))
    return q.order_by(CreditPack.price_subunits.asc()).all()


def get_credit_pack_by_id(db: Session, id: int) -> Optional[CreditPack]:
    return db.query(CreditPack).filter(CreditPack.id == id).first()




