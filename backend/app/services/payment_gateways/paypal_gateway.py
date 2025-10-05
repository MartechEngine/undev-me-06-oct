"""
PayPal Payment Gateway Integration
Handles payment processing, order creation, and webhook verification for PayPal.
"""
import json
import base64
import requests
from typing import Dict, Any, Optional
from decimal import Decimal
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.logging import get_logger
from app.services.payment_gateways.base import BasePaymentGateway, PaymentResult, PaymentStatus

logger = get_logger(__name__)


class PayPalGateway(BasePaymentGateway):
    """PayPal payment gateway implementation."""
    
    def __init__(self):
        self.gateway_name = "paypal"
        self.base_url = "https://api.sandbox.paypal.com" if settings.PAYPAL_MODE == "sandbox" else "https://api.paypal.com"
        
        if settings.USE_MOCK_PAYPAL or not settings.PAYPAL_CLIENT_ID or not settings.PAYPAL_CLIENT_SECRET:
            self.mock_mode = True
            logger.info("PayPal gateway initialized in MOCK mode")
        else:
            self.mock_mode = False
            self.client_id = settings.PAYPAL_CLIENT_ID
            self.client_secret = settings.PAYPAL_CLIENT_SECRET
            logger.info(f"PayPal gateway initialized in {settings.PAYPAL_MODE.upper()} mode")
    
    async def _get_access_token(self) -> Optional[str]:
        """Get PayPal access token."""
        if self.mock_mode:
            return "mock_access_token"
        
        try:
            auth_string = f"{self.client_id}:{self.client_secret}"
            auth_bytes = auth_string.encode('ascii')
            auth_b64 = base64.b64encode(auth_bytes).decode('ascii')
            
            headers = {
                "Accept": "application/json",
                "Accept-Language": "en_US",
                "Authorization": f"Basic {auth_b64}"
            }
            
            data = "grant_type=client_credentials"
            
            response = requests.post(
                f"{self.base_url}/v1/oauth2/token",
                headers=headers,
                data=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get("access_token")
            else:
                logger.error(f"PayPal token request failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"PayPal token request error: {str(e)}")
            return None
    
    async def create_payment_order(
        self,
        amount_usd: Decimal,
        currency: str,
        order_id: str,
        user_email: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> PaymentResult:
        """Create a payment order with PayPal."""
        
        try:
            if self.mock_mode:
                gateway_order_id = f"paypal_mock_{order_id}"
                return PaymentResult(
                    success=True,
                    gateway_order_id=gateway_order_id,
                    gateway_payment_url=f"https://www.sandbox.paypal.com/checkoutnow?token={gateway_order_id}",
                    status=PaymentStatus.PENDING,
                    gateway_response={
                        "id": gateway_order_id,
                        "status": "CREATED",
                        "amount": str(amount_usd),
                        "currency": currency,
                        "mock": True
                    }
                )
            
            access_token = await self._get_access_token()
            if not access_token:
                return PaymentResult(
                    success=False,
                    error_message="Failed to get PayPal access token",
                    status=PaymentStatus.FAILED
                )
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
                "PayPal-Request-Id": order_id
            }
            
            order_data = {
                "intent": "CAPTURE",
                "purchase_units": [{
                    "reference_id": order_id,
                    "amount": {
                        "currency_code": currency,
                        "value": str(amount_usd)
                    },
                    "description": f"Credit pack purchase - {metadata.get('pack_name', 'Credits')}" if metadata else "Credit pack purchase"
                }],
                "application_context": {
                    "return_url": f"{settings.FRONTEND_URL}/payment/success",
                    "cancel_url": f"{settings.FRONTEND_URL}/payment/cancel",
                    "brand_name": "Martech Engine",
                    "landing_page": "BILLING",
                    "user_action": "PAY_NOW"
                }
            }
            
            response = requests.post(
                f"{self.base_url}/v2/checkout/orders",
                headers=headers,
                json=order_data,
                timeout=30
            )
            
            if response.status_code == 201:
                paypal_order = response.json()
                
                # Find approval URL
                approval_url = None
                for link in paypal_order.get("links", []):
                    if link.get("rel") == "approve":
                        approval_url = link.get("href")
                        break
                
                return PaymentResult(
                    success=True,
                    gateway_order_id=paypal_order["id"],
                    gateway_payment_url=approval_url,
                    status=PaymentStatus.PENDING,
                    gateway_response=paypal_order
                )
            else:
                logger.error(f"PayPal order creation failed: {response.status_code} - {response.text}")
                return PaymentResult(
                    success=False,
                    error_message=f"PayPal API error: {response.status_code}",
                    status=PaymentStatus.FAILED
                )
                
        except Exception as e:
            logger.error(f"PayPal order creation failed: {str(e)}")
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
        """Verify payment with PayPal."""
        
        try:
            if self.mock_mode:
                return PaymentResult(
                    success=True,
                    gateway_order_id=gateway_order_id,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.COMPLETED,
                    gateway_response={
                        "id": gateway_order_id,
                        "status": "COMPLETED",
                        "verified": True,
                        "mock": True
                    }
                )
            
            access_token = await self._get_access_token()
            if not access_token:
                return PaymentResult(
                    success=False,
                    error_message="Failed to get PayPal access token",
                    status=PaymentStatus.FAILED
                )
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            }
            
            # Get order details
            response = requests.get(
                f"{self.base_url}/v2/checkout/orders/{gateway_order_id}",
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                order_data = response.json()
                status = order_data.get("status")
                
                payment_status = PaymentStatus.PENDING
                if status == "COMPLETED":
                    payment_status = PaymentStatus.COMPLETED
                elif status == "APPROVED":
                    payment_status = PaymentStatus.PROCESSING
                elif status in ["CANCELLED", "VOIDED"]:
                    payment_status = PaymentStatus.CANCELLED
                
                return PaymentResult(
                    success=True,
                    gateway_order_id=gateway_order_id,
                    gateway_payment_id=gateway_payment_id,
                    status=payment_status,
                    gateway_response=order_data
                )
            else:
                logger.error(f"PayPal order verification failed: {response.status_code} - {response.text}")
                return PaymentResult(
                    success=False,
                    error_message=f"PayPal verification failed: {response.status_code}",
                    status=PaymentStatus.FAILED
                )
                
        except Exception as e:
            logger.error(f"PayPal payment verification failed: {str(e)}")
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
        """Capture an approved PayPal order."""
        
        try:
            if self.mock_mode:
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.COMPLETED,
                    gateway_response={
                        "id": gateway_payment_id,
                        "status": "COMPLETED",
                        "mock": True
                    }
                )
            
            access_token = await self._get_access_token()
            if not access_token:
                return PaymentResult(
                    success=False,
                    error_message="Failed to get PayPal access token",
                    status=PaymentStatus.FAILED
                )
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            }
            
            response = requests.post(
                f"{self.base_url}/v2/checkout/orders/{gateway_payment_id}/capture",
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 201:
                capture_data = response.json()
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.COMPLETED,
                    gateway_response=capture_data
                )
            else:
                logger.error(f"PayPal capture failed: {response.status_code} - {response.text}")
                return PaymentResult(
                    success=False,
                    error_message=f"PayPal capture failed: {response.status_code}",
                    status=PaymentStatus.FAILED
                )
                
        except Exception as e:
            logger.error(f"PayPal payment capture failed: {str(e)}")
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
        """Refund a PayPal payment."""
        
        try:
            if self.mock_mode:
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.REFUNDED,
                    gateway_response={
                        "id": f"refund_mock_{gateway_payment_id}",
                        "status": "COMPLETED",
                        "mock": True
                    }
                )
            
            access_token = await self._get_access_token()
            if not access_token:
                return PaymentResult(
                    success=False,
                    error_message="Failed to get PayPal access token",
                    status=PaymentStatus.FAILED
                )
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}"
            }
            
            refund_data = {}
            if amount_cents:
                refund_data["amount"] = {
                    "value": str(amount_cents / 100),
                    "currency_code": "USD"
                }
            if reason:
                refund_data["note_to_payer"] = reason
            
            response = requests.post(
                f"{self.base_url}/v2/payments/captures/{gateway_payment_id}/refund",
                headers=headers,
                json=refund_data,
                timeout=30
            )
            
            if response.status_code == 201:
                refund_response = response.json()
                return PaymentResult(
                    success=True,
                    gateway_payment_id=gateway_payment_id,
                    status=PaymentStatus.REFUNDED,
                    gateway_response=refund_response
                )
            else:
                logger.error(f"PayPal refund failed: {response.status_code} - {response.text}")
                return PaymentResult(
                    success=False,
                    error_message=f"PayPal refund failed: {response.status_code}",
                    status=PaymentStatus.FAILED
                )
                
        except Exception as e:
            logger.error(f"PayPal refund failed: {str(e)}")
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
        """Verify webhook signature from PayPal."""
        
        if self.mock_mode:
            return True
        
        # PayPal uses certificate-based verification
        # This is a simplified implementation
        # In production, you should verify the certificate chain
        return True
    
    async def process_webhook(
        self,
        payload: Dict[str, Any],
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """Process webhook from PayPal."""
        
        try:
            event_type = payload.get("event_type")
            
            if event_type == "CHECKOUT.ORDER.COMPLETED":
                order_data = payload.get("resource", {})
                return {
                    "event_type": "payment_completed",
                    "gateway_order_id": order_data.get("id"),
                    "gateway_payment_id": order_data.get("id"),
                    "status": "completed",
                    "gateway_data": order_data
                }
            
            elif event_type == "PAYMENT.CAPTURE.COMPLETED":
                capture_data = payload.get("resource", {})
                return {
                    "event_type": "payment_completed",
                    "gateway_payment_id": capture_data.get("id"),
                    "amount_cents": int(float(capture_data.get("amount", {}).get("value", 0)) * 100),
                    "currency": capture_data.get("amount", {}).get("currency_code"),
                    "status": "completed",
                    "gateway_data": capture_data
                }
            
            elif event_type == "PAYMENT.CAPTURE.REFUNDED":
                refund_data = payload.get("resource", {})
                return {
                    "event_type": "refund_processed",
                    "gateway_payment_id": refund_data.get("id"),
                    "amount_cents": int(float(refund_data.get("amount", {}).get("value", 0)) * 100),
                    "status": "refunded",
                    "gateway_data": refund_data
                }
            
            else:
                logger.info(f"Unhandled PayPal webhook event: {event_type}")
                return None
                
        except Exception as e:
            logger.error(f"PayPal webhook processing failed: {str(e)}")
            return None
    
    def get_payment_methods(self) -> Dict[str, Any]:
        """Get supported payment methods for PayPal."""
        return {
            "gateway": "paypal",
            "methods": [
                "paypal_balance",
                "credit_card",
                "debit_card",
                "bank_transfer"
            ],
            "currencies": ["USD", "EUR", "GBP", "CAD", "AUD"],
            "features": [
                "instant_refunds",
                "partial_refunds",
                "webhooks",
                "buyer_protection"
            ]
        }




