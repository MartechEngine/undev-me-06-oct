"""
Payment Gateway Manager
Centralized management and routing for multiple payment gateways.
"""
from typing import Dict, Any, Optional, List
from decimal import Decimal

from app.core.config import settings
from app.core.logging import get_logger
from app.services.payment_gateways.base import BasePaymentGateway, PaymentResult, PaymentStatus
from app.services.payment_gateways.razorpay_gateway import RazorpayGateway
from app.services.payment_gateways.paypal_gateway import PayPalGateway

logger = get_logger(__name__)


class PaymentGatewayManager:
    """Manages multiple payment gateways with routing and fallback logic."""
    
    def __init__(self):
        self.gateways: Dict[str, BasePaymentGateway] = {}
        self.default_gateway = "razorpay"
        
        # Initialize available gateways
        self._initialize_gateways()
    
    def _initialize_gateways(self):
        """Initialize all available payment gateways."""
        try:
            # Initialize Razorpay
            razorpay_gateway = RazorpayGateway()
            self.gateways["razorpay"] = razorpay_gateway
            logger.info(
                "Razorpay gateway initialized" + (
                    " in MOCK mode" if getattr(settings, "USE_MOCK_RAZORPAY", False) else ""
                )
            )
            
            # Initialize PayPal only when not mocked in DEV
            if not getattr(settings, "USE_MOCK_PAYPAL", False):
                paypal_gateway = PayPalGateway()
                self.gateways["paypal"] = paypal_gateway
                logger.info("PayPal gateway initialized")
            else:
                logger.info("PayPal gateway disabled in DEV mock mode")
            
        except Exception as e:
            logger.error(f"Gateway initialization failed: {str(e)}")
    
    def get_gateway(self, gateway_name: str) -> Optional[BasePaymentGateway]:
        """Get a specific payment gateway by name."""
        return self.gateways.get(gateway_name)
    
    def get_available_gateways(self) -> List[str]:
        """Get list of available gateway names."""
        return list(self.gateways.keys())
    
    def get_gateway_info(self, gateway_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific gateway."""
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            return None
        
        return gateway.get_payment_methods()
    
    def get_all_gateways_info(self) -> Dict[str, Any]:
        """Get information about all available gateways."""
        return {
            name: gateway.get_payment_methods()
            for name, gateway in self.gateways.items()
        }
    
    async def create_payment_order(
        self,
        gateway_name: str,
        amount_usd: Decimal,
        currency: str,
        order_id: str,
        user_email: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> PaymentResult:
        """Create a payment order using the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            return PaymentResult(
                success=False,
                error_message=f"Gateway '{gateway_name}' not available",
                status=PaymentStatus.FAILED
            )
        
        try:
            result = await gateway.create_payment_order(
                amount_usd=amount_usd,
                currency=currency,
                order_id=order_id,
                user_email=user_email,
                metadata=metadata
            )
            
            logger.info(f"Payment order created via {gateway_name}: {result.gateway_order_id}")
            return result
            
        except Exception as e:
            logger.error(f"Payment order creation failed for {gateway_name}: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def verify_payment(
        self,
        gateway_name: str,
        gateway_order_id: str,
        gateway_payment_id: str,
        signature: str
    ) -> PaymentResult:
        """Verify a payment using the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            return PaymentResult(
                success=False,
                error_message=f"Gateway '{gateway_name}' not available",
                status=PaymentStatus.FAILED
            )
        
        try:
            result = await gateway.verify_payment(
                gateway_order_id=gateway_order_id,
                gateway_payment_id=gateway_payment_id,
                signature=signature
            )
            
            logger.info(f"Payment verified via {gateway_name}: {gateway_payment_id}")
            return result
            
        except Exception as e:
            logger.error(f"Payment verification failed for {gateway_name}: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def capture_payment(
        self,
        gateway_name: str,
        gateway_payment_id: str,
        amount_cents: int
    ) -> PaymentResult:
        """Capture a payment using the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            return PaymentResult(
                success=False,
                error_message=f"Gateway '{gateway_name}' not available",
                status=PaymentStatus.FAILED
            )
        
        try:
            result = await gateway.capture_payment(
                gateway_payment_id=gateway_payment_id,
                amount_cents=amount_cents
            )
            
            logger.info(f"Payment captured via {gateway_name}: {gateway_payment_id}")
            return result
            
        except Exception as e:
            logger.error(f"Payment capture failed for {gateway_name}: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    async def refund_payment(
        self,
        gateway_name: str,
        gateway_payment_id: str,
        amount_cents: Optional[int] = None,
        reason: Optional[str] = None
    ) -> PaymentResult:
        """Refund a payment using the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            return PaymentResult(
                success=False,
                error_message=f"Gateway '{gateway_name}' not available",
                status=PaymentStatus.FAILED
            )
        
        try:
            result = await gateway.refund_payment(
                gateway_payment_id=gateway_payment_id,
                amount_cents=amount_cents,
                reason=reason
            )
            
            logger.info(f"Payment refunded via {gateway_name}: {gateway_payment_id}")
            return result
            
        except Exception as e:
            logger.error(f"Payment refund failed for {gateway_name}: {str(e)}")
            return PaymentResult(
                success=False,
                error_message=str(e),
                status=PaymentStatus.FAILED
            )
    
    def verify_webhook_signature(
        self,
        gateway_name: str,
        payload: bytes,
        signature: str,
        webhook_secret: Optional[str] = None
    ) -> bool:
        """Verify webhook signature for the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            logger.error(f"Gateway '{gateway_name}' not available for webhook verification")
            return False
        
        try:
            return gateway.verify_webhook_signature(
                payload=payload,
                signature=signature,
                webhook_secret=webhook_secret
            )
            
        except Exception as e:
            logger.error(f"Webhook signature verification failed for {gateway_name}: {str(e)}")
            return False
    
    async def process_webhook(
        self,
        gateway_name: str,
        payload: Dict[str, Any],
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """Process webhook for the specified gateway."""
        
        gateway = self.get_gateway(gateway_name)
        if not gateway:
            logger.error(f"Gateway '{gateway_name}' not available for webhook processing")
            return None
        
        try:
            result = await gateway.process_webhook(
                payload=payload,
                signature=signature
            )
            
            if result:
                logger.info(f"Webhook processed via {gateway_name}: {result.get('event_type')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Webhook processing failed for {gateway_name}: {str(e)}")
            return None
    
    def get_recommended_gateway(
        self,
        user_country: Optional[str] = None,
        currency: str = "USD"
    ) -> str:
        """Get recommended gateway based on user location and currency."""
        
        # Simple routing logic - can be enhanced based on requirements
        if user_country in ["IN", "India"]:
            return "razorpay"
        elif currency == "USD":
            return "paypal"
        else:
            return self.default_gateway
    
    def calculate_total_amount(
        self,
        credits: int,
        bonus_percentage: float = 0.0
    ) -> Decimal:
        """Calculate total amount for credit purchase."""
        base_amount = Decimal(str(credits)) * Decimal(str(settings.CREDIT_VALUE_USD))
        return base_amount.quantize(Decimal('0.01'))
    
    def calculate_total_credits(
        self,
        base_credits: int,
        bonus_percentage: float
    ) -> int:
        """Calculate total credits including bonus."""
        bonus_credits = int(base_credits * (bonus_percentage / 100))
        return base_credits + bonus_credits


# Global payment gateway manager instance
payment_gateway_manager = PaymentGatewayManager()




