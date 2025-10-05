from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric
from sqlalchemy.sql import func
from app.db.base import Base


class CreditPack(Base):
    __tablename__ = "credit_packs"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    credits_awarded = Column(Integer, nullable=False)  # integer credits
    currency = Column(String(3), nullable=False)
    price_subunits = Column(Integer, nullable=False)  # e.g., cents
    bonus_percentage = Column(Numeric(5, 2), nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())





