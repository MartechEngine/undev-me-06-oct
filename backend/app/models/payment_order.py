from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base


class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    gateway = Column(String(20), nullable=False, default="razorpay", index=True)
    gateway_order_id = Column(String(255), nullable=True, index=True)
    gateway_payment_id = Column(String(255), nullable=True)
    gateway_payment_url = Column(String(500), nullable=True)
    credit_pack_id = Column(Integer, ForeignKey("credit_packs.id"), nullable=False, index=True)
    currency = Column(String(3), nullable=False, default="USD")
    amount_subunits = Column(Integer, nullable=False)
    credits_to_award = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="created")
    receipt = Column(String(255))
    idempotency_key = Column(String(64), unique=True)
    webhook_processed_at = Column(DateTime(timezone=True))
    fulfilled_at = Column(DateTime(timezone=True))
    meta = Column("metadata", JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User")
    credit_pack = relationship("CreditPack")
    
    # Legacy compatibility properties
    @property
    def razorpay_order_id(self):
        return self.gateway_order_id if self.gateway == "razorpay" else None
    
    @razorpay_order_id.setter
    def razorpay_order_id(self, value):
        if self.gateway == "razorpay":
            self.gateway_order_id = value
    
    @property
    def razorpay_payment_id(self):
        return self.gateway_payment_id if self.gateway == "razorpay" else None
    
    @razorpay_payment_id.setter
    def razorpay_payment_id(self, value):
        if self.gateway == "razorpay":
            self.gateway_payment_id = value





