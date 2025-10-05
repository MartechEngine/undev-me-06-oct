from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.credit_pack import CreditPack



def ensure_default_credit_packs(db: Session) -> None:
    """Seed default credit_packs if none exist (unified schema)."""
    existing = db.query(CreditPack).count()
    if existing:
        return
    # Create default credit packs with USD pricing at $0.1 per credit
    credit_packs = [
        {
            "sku": "pack_100",
            "name": "Starter Pack",
            "credits_awarded": 100,
            "currency": "USD",
            "price_subunits": 1000,  # $10.00 in cents
            "bonus_percentage": 0.00,
            "is_active": True
        },
        {
            "sku": "pack_500", 
            "name": "Growth Pack",
            "credits_awarded": 500,
            "currency": "USD",
            "price_subunits": 5000,  # $50.00 in cents
            "bonus_percentage": 10.00,  # 10% bonus (50 credits)
            "is_active": True
        },
        {
            "sku": "pack_1000",
            "name": "Professional Pack", 
            "credits_awarded": 1000,
            "currency": "USD",
            "price_subunits": 10000,  # $100.00 in cents
            "bonus_percentage": 20.00,  # 20% bonus (200 credits)
            "is_active": True
        },
        {
            "sku": "pack_5000",
            "name": "Enterprise Pack",
            "credits_awarded": 5000,
            "currency": "USD",
            "price_subunits": 50000,  # $500.00 in cents
            "bonus_percentage": 30.00,  # 30% bonus (1500 credits)
            "is_active": True
        }
    ]
    for d in credit_packs:
        pack = CreditPack(**d)
        db.add(pack)
    db.commit()




