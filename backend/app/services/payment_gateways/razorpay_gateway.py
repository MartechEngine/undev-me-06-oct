"""
Razorpay Payment Gateway Integration
Handles payment processing, order creation, and webhook verification for Razorpay.
"""
import hmac
import hashlib
import json
from typing import Dict, Any, Optional
from decimal import Decimal
import razorpay
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.logging import get_logger
from app.services.payment_gateways.base import BasePaymentGateway, PaymentResult, PaymentStatus

logger = get_logger(__name__)


class RazorpayGateway(BasePaymentGateway):
    """Razorpay payment gateway implementation."""
    
    @property
    def gateway_name(self) -> str:
        return "razorpay"

    def __init__(self):
        
        if settings.USE_MOCK_RAZORPAY or not settings.RAZORPAY_KEY_ID:
            self.client = None
            self.mock_mode = True
            logger.info("Razorpay gateway initialized in MOCK mode")
        else:
            self.client = razorpay.Client(
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
            )
            self.mock_mode = False
            logger.info("Razorpay gateway initialized in LIVE mode")
    
    async def create_payment_order(
        self,
        amount_usd: Decimal,
        currency: str,
        order_id: str,
        user_email: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> PaymentResult:
        """Create a payment order with Razorpay."""
        
        try:
            # Convert USD to smallest currency unit (cents)
            amount_cents = int(amount_usd * 100)
            
            if self.mock_mode:
                # Mock response for development
                gateway_order_id = f"order_mock_{order_id}"
                return PaymentResult(
                    success=True,
                    gateway_order_id=gateway_order_id,
                    gateway_payment_url=f"https://checkout.razorpay.com/v1/checkout.js?order_id={gateway_order_id}",
                    status=PaymentStatus.PENDING,
                    gateway_response={
                        "id": gateway_order_id,
                        "amount": amount_cents,
                        "currency": currency,
                        "status": "created",
                        "mock": True
                    }
                )
            
            # Create Razorpay order
            order_data = {
                "amount": amount_cents,
                "currency": currency,
                "receipt": order_id,
                "notes": metadata or {}
            }
            
            razorpay_order = self.client.order.create(data=order_data)
            
            return PaymentResult(
                success=True,
                gateway_order_id=razorpay_order["id"],
                gateway_payment_url=f"https://checkout.razorpay.com/v1/checkout.js?order_id={razorpay_order['id']}",
                status=PaymentStatus.PENDING,
                gateway_response=razorpay_order
            )
            
        except Exception as e:
            logger.error(f"Razorpay order creation failed: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def verify_payment(
        self,
        gateway_order_id: str,
        gateway_payment_id: str,
        signature: str
    ) -> PaymentResult:
        """Verify payment signature from Razorpay."""
        
        try:
            if self.mock_mode:
                # Mock verification for development
                return PaymentResult(
                    success=True,
                    gateway_order_id=gateway_order_id,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.COMPLETED,
                    gateway_response={
                        "order_id": gateway_order_id,
                        "payment_id": gateway_payment_id,
                        "signature": signature,
                        "verified": True,
                        "mock": True
                    }
                )
            
            # Verify signature
            params_dict = {
                'razorpay_order_id': gateway_order_id,
                'razorpay_payment_id': gateway_payment_id,
                'razorpay_signature': signature
            }
            
            self.client.utility.verify_payment_signature(params_dict)
            
            # Fetch payment details
            payment = self.client.payment.fetch(gateway_payment_id)
            
            return PaymentResult(
                success=True,
                gateway_order_id=gateway_order_id,
                gateway_payment_id=gateway_payment_id,
                status=PaymentStatus.COMPLETED if payment["status"] == "captured" else PaymentStatus.PENDING,
                gateway_response=payment
            )
            
        except Exception as e:
            logger.error(f"Razorpay payment verification failed: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def capture_payment(
        self,
        gateway_payment_id: str,
        amount_cents: int
    ) -> PaymentResult:
        """Capture an authorized payment."""
        
        try:
            if self.mock_mode:
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.COMPLETED,
                    gateway_response={
                        "id": gateway_payment_id,
                        "amount": amount_cents,
                        "status": "captured",
                        "mock": True
                    }
                )
            
            payment = self.client.payment.capture(gateway_payment_id, amount_cents)
            
            return PaymentResult(
                success=True,
                gateway_payment_id=gateway_payment_id,
                status=PaymentStatus.COMPLETED,
                gateway_response=payment
            )
            
        except Exception as e:
            logger.error(f"Razorpay payment capture failed: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def refund_payment(
        self,
        gateway_payment_id: str,
        amount_cents: Optional[int] = None,
        reason: Optional[str] = None
    ) -> PaymentResult:
        """Refund a payment."""
        
        try:
            if self.mock_mode:
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.REFUNDED,
                    gateway_response={
                        "id": f"rfnd_mock_{gateway_payment_id}",
                        "payment_id": gateway_payment_id,
                        "amount": amount_cents,
                        "status": "processed",
                        "mock": True
                    }
                )
            
            refund_data = {}
            if amount_cents:
                refund_data["amount"] = amount_cents
            if reason:
                refund_data["notes"] = {"reason": reason}
            
            refund = self.client.payment.refund(gateway_payment_id, refund_data)
            
            return PaymentResult(
                success=True,
                gateway_payment_id=gateway_payment_id,
                status=PaymentStatus.REFUNDED,
                gateway_response=refund
            )
            
        except Exception as e:
            logger.error(f"Razorpay refund failed: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        webhook_secret: Optional[str] = None
    ) -> bool:
        """Verify webhook signature from Razorpay."""
        
        if self.mock_mode:
            return True
        
        secret = webhook_secret or settings.RAZORPAY_WEBHOOK_SECRET
        if not secret:
            logger.error("Razorpay webhook secret not configured")
            return False
        
        try:
            expected_signature = hmac.new(
                secret.encode('utf-8'),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(signature, expected_signature)
            
        except Exception as e:
            logger.error(f"Razorpay webhook signature verification failed: {str(e)}")
            return False
    
    async def process_webhook(
        self,
        payload: Dict[str, Any],
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """Process webhook from Razorpay."""
        
        try:
            event_type = payload.get("event")
            
            if event_type == "payment.captured":
                payment_data = payload.get("payload", {}).get("payment", {}).get("entity", {})
                return {
                    "event_type": "payment_completed",
                    "gateway_order_id": payment_data.get("order_id"),
                    "gateway_payment_id": payment_data.get("id"),
                    "amount_cents": payment_data.get("amount"),
                    "currency": payment_data.get("currency"),
                    "status": "completed",
                    "gateway_data": payment_data
                }
            
            elif event_type == "payment.failed":
                payment_data = payload.get("payload", {}).get("payment", {}).get("entity", {})
                return {
                    "event_type": "payment_failed",
                    "gateway_order_id": payment_data.get("order_id"),
                    "gateway_payment_id": payment_data.get("id"),
                    "error_code": payment_data.get("error_code"),
                    "error_description": payment_data.get("error_description"),
                    "status": "failed",
                    "gateway_data": payment_data
                }
            
            elif event_type == "refund.processed":
                refund_data = payload.get("payload", {}).get("refund", {}).get("entity", {})
                return {
                    "event_type": "refund_processed",
                    "gateway_payment_id": refund_data.get("payment_id"),
                    "refund_id": refund_data.get("id"),
                    "amount_cents": refund_data.get("amount"),
                    "status": "refunded",
                    "gateway_data": refund_data
                }
            
            else:
                logger.info(f"Unhandled Razorpay webhook event: {event_type}")
                return None
                
        except Exception as e:
            logger.error(f"Razorpay webhook processing failed: {str(e)}")
            return None
    
    def get_payment_methods(self) -> Dict[str, Any]:
        """Get supported payment methods for Razorpay."""
        return {
            "gateway": "razorpay",
            "methods": [
                "card",
                "netbanking", 
                "wallet",
                "upi",
                "emi"
            ],
            "currencies": ["USD", "INR"],
            "features": [
                "instant_refunds",
                "partial_refunds", 
                "webhooks",
                "recurring_payments"
            ]
        }




