"""
Base Payment Gateway Interface
Defines the common interface for all payment gateway implementations.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass


class PaymentStatus(str, Enum):
    """Payment status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


@dataclass
class PaymentResult:
    """Standard payment result structure."""
    success: bool
    status: PaymentStatus
    gateway_order_id: Optional[str] = None
    gateway_payment_id: Optional[str] = None
    gateway_payment_url: Optional[str] = None
    amount_cents: Optional[int] = None
    currency: Optional[str] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    gateway_response: Optional[Dict[str, Any]] = None


class BasePaymentGateway(ABC):
    """Abstract base class for payment gateway implementations."""
    
    @property
    @abstractmethod
    def gateway_name(self) -> str:
        """Return the gateway name identifier."""
        pass
    
    @abstractmethod
    async def create_payment_order(
        self,
        amount_usd: Decimal,
        currency: str,
        order_id: str,
        user_email: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> PaymentResult:
        """Create a payment order."""
        pass
    
    @abstractmethod
    async def verify_payment(
        self,
        gateway_order_id: str,
        gateway_payment_id: str,
        signature: str
    ) -> PaymentResult:
        """Verify a payment."""
        pass
    
    @abstractmethod
    async def capture_payment(
        self,
        gateway_payment_id: str,
        amount_cents: int
    ) -> PaymentResult:
        """Capture an authorized payment."""
        pass
    
    @abstractmethod
    async def refund_payment(
        self,
        gateway_payment_id: str,
        amount_cents: Optional[int] = None,
        reason: Optional[str] = None
    ) -> PaymentResult:
        """Refund a payment."""
        pass
    
    @abstractmethod
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        webhook_secret: Optional[str] = None
    ) -> bool:
        """Verify webhook signature."""
        pass
    
    @abstractmethod
    async def process_webhook(
        self,
        payload: Dict[str, Any],
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """Process webhook payload."""
        pass
    
    @abstractmethod
    def get_payment_methods(self) -> Dict[str, Any]:
        """Get supported payment methods."""
        pass




