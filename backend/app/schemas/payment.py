from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal


class CreatePaymentOrderRequest(BaseModel):
    credit_pack_id: int = Field(..., description="The ID of the credit pack to purchase.")
    gateway: Optional[Literal["razorpay", "paypal"]] = Field("razorpay", description="Payment gateway to use")
    receipt: Optional[str] = None
    idempotency_key: Optional[str] = Field(None, max_length=64)


class PaymentOrderOut(BaseModel):
    id: int
    gateway: str = Field(..., description="Payment gateway used")
    gateway_order_id: Optional[str] = Field(None, description="Gateway-specific order ID")
    gateway_payment_url: Optional[str] = Field(None, description="Payment URL for redirect")
    credit_pack_id: int
    currency: str = Field("USD", description="Payment currency")
    amount_usd: float = Field(..., description="Amount in USD")
    credits_to_award: int
    status: str
    model_config = ConfigDict(from_attributes=True)


class PaymentWebhookRequest(BaseModel):
    gateway: str = Field(..., description="Payment gateway name")
    event_type: str = Field(..., description="Webhook event type")
    payload: dict = Field(..., description="Webhook payload")
    signature: str = Field(..., description="Webhook signature")


class PaymentVerificationRequest(BaseModel):
    gateway_order_id: str = Field(..., description="Gateway order ID")
    gateway_payment_id: str = Field(..., description="Gateway payment ID")
    signature: str = Field(..., description="Payment signature")


class PaymentGatewayInfo(BaseModel):
    gateway: str = Field(..., description="Gateway name")
    methods: list[str] = Field(..., description="Supported payment methods")
    currencies: list[str] = Field(..., description="Supported currencies")
    features: list[str] = Field(..., description="Gateway features")


class CreditPackResponse(BaseModel):
    id: int
    sku: str
    name: str
    credits_awarded: int
    bonus_percentage: float
    total_credits: int = Field(..., description="Credits + bonus")
    currency: str = Field("USD")
    price_usd: float = Field(..., description="Price in USD")
    is_active: bool
    model_config = ConfigDict(from_attributes=True)




