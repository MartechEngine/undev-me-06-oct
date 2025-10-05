from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timezone
import hmac
import hashlib
import base64

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.crud.credit_pack import get_credit_pack_by_id
from app.crud.payment_order import create_order, get_by_gateway_order_id
from app.schemas.payment import CreatePaymentOrderRequest, PaymentOrderOut, PaymentWebhookRequest
from app.core.config import settings
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.services.payment_gateways import payment_gateway_manager, PaymentStatus
from app.core.sse_manager import sse_manager, SSEEventType

router = APIRouter()


@router.post("/order", response_model=PaymentOrderOut)
async def create_payment_order(
    payload: CreatePaymentOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    idempotency_key_header: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    pack = get_credit_pack_by_id(db, payload.credit_pack_id)
    if not pack or not pack.is_active:
        raise HTTPException(status_code=400, detail="Invalid or inactive credit pack")

    # Validate gateway
    gateway_name = payload.gateway or "razorpay"
    if gateway_name not in payment_gateway_manager.get_available_gateways():
        raise HTTPException(status_code=400, detail=f"Unsupported gateway: {gateway_name}")

    idem = idempotency_key_header or payload.idempotency_key


    try:
        order = create_order(
            db,
            user_id=current_user.id,
            pack=pack,
            gateway=gateway_name,
            receipt=payload.receipt,
            idempotency_key=idem,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    # Calculate amount and create gateway order
    total_credits = payment_gateway_manager.calculate_total_credits(
        pack.credits_awarded, 
        float(pack.bonus_percentage)
    )
    amount_usd = payment_gateway_manager.calculate_total_amount(
        pack.credits_awarded, 
        float(pack.bonus_percentage)
    )
    
    if not settings.PAYMENTS_DEV_MODE:
        try:
            gateway_result = await payment_gateway_manager.create_payment_order(
                gateway_name=gateway_name,
                amount_usd=amount_usd,
                currency="USD",
                order_id=order.receipt,
                user_email=current_user.email,
                metadata={
                    "pack_name": pack.name,
                    "user_id": str(current_user.id),
                    "credit_pack_id": str(pack.id)
                }
            )
            
            if not gateway_result.success:
                raise HTTPException(status_code=500, detail=f"Gateway error: {gateway_result.error_message}")
            
            order.gateway_order_id = gateway_result.gateway_order_id
            order.gateway_payment_url = gateway_result.gateway_payment_url
            db.add(order)
            db.commit()
            db.refresh(order)
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create payment order: {e}")

    # In DEV mode, simulate immediate capture/fulfillment: award credits instantly
    if settings.PAYMENTS_DEV_MODE:
        # Award credits to ledger
        add_ledger_entry(
            db,
            user_id=current_user.id,
            amount=total_credits,
            transaction_type=f"purchase:dev:{gateway_name}",
            description=f"Dev purchase for {pack.name} via {gateway_name}",
        )
        # Mark order as fulfilled
        order.status = "paid"
        order.fulfilled_at = datetime.now(timezone.utc)
        db.add(order)
        db.commit()
        # Publish SSE balance update
        balance = get_credit_balance(db, user_id=current_user.id)
        try:
            await sse_manager.publish_event_to_user(
                user_id=current_user.id,
                event_type=SSEEventType.BUDGET_UPDATED,
                data={"balance": balance, "gateway": gateway_name, "source": "payments_dev"},
            )
        except Exception:
            # SSE is best-effort; ignore failures
            pass

    return PaymentOrderOut(
        id=order.id,
        gateway=gateway_name,
        gateway_order_id=order.gateway_order_id,
        gateway_payment_url=order.gateway_payment_url,
        credit_pack_id=pack.id,
        currency="USD",
        amount_usd=float(amount_usd),
        credits_to_award=total_credits,
        status=order.status,
    )


@router.post("/webhook/{gateway}")
async def webhook(
    gateway: str,
    request: Request,
    db: Session = Depends(get_db),
    x_razorpay_signature: Optional[str] = Header(None, alias="X-Razorpay-Signature"),
    paypal_transmission_id: Optional[str] = Header(None, alias="PAYPAL-TRANSMISSION-ID"),
):
    # Dev mode: accept blindly
    if settings.PAYMENTS_DEV_MODE:
        return {"status": "ok", "mode": "dev", "gateway": gateway}

    # Validate gateway
    if gateway not in payment_gateway_manager.get_available_gateways():
        raise HTTPException(status_code=400, detail=f"Unsupported gateway: {gateway}")

    # Get raw body and signature
    body = await request.body()
    
    # Get signature based on gateway
    signature = None
    if gateway == "razorpay":
        signature = x_razorpay_signature
    elif gateway == "paypal":
        signature = paypal_transmission_id
    
    if not signature:
        raise HTTPException(status_code=400, detail="Missing webhook signature")

    # Verify webhook signature
    if not payment_gateway_manager.verify_webhook_signature(gateway, body, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    # Parse payload
    try:
        import json as _json
        payload = _json.loads(body.decode("utf-8")) if isinstance(body, (bytes, bytearray)) else body
    except Exception:
        payload = {}

    # Process webhook
    webhook_result = await payment_gateway_manager.process_webhook(gateway, payload, signature)
    
    if webhook_result and webhook_result.get("event_type") == "payment_completed":
        gateway_order_id = webhook_result.get("gateway_order_id")
        
        if gateway_order_id:
            order = get_by_gateway_order_id(db, gateway_order_id)
            if order and order.status != "paid":
                # Award credits and mark as fulfilled
                add_ledger_entry(
                    db,
                    user_id=order.user_id,
                    amount=order.credits_to_award,
                    transaction_type=f"purchase:{gateway}",
                    description=f"{gateway.title()} order {gateway_order_id}",
                )
                order.status = "paid"
                order.fulfilled_at = datetime.now(timezone.utc)
                order.gateway_payment_id = webhook_result.get("gateway_payment_id")
                db.add(order)
                db.commit()
                
                # Publish SSE balance update (best-effort)
                try:
                    balance = get_credit_balance(db, user_id=order.user_id)
                    await sse_manager.publish_event_to_user(
                        user_id=order.user_id,
                        event_type=SSEEventType.BUDGET_UPDATED,
                        data={
                            "balance": balance,
                            "gateway": gateway,
                            "order_id": gateway_order_id,
                            "source": "payments_webhook",
                        },
                    )
                except Exception:
                    pass

    # Acknowledge
    return {"status": "ok", "mode": "prod", "verified": True, "gateway": gateway}


@router.get("/gateways")
async def get_payment_gateways():
    """Get available payment gateways and their information."""
    return {
        "available_gateways": payment_gateway_manager.get_available_gateways(),
        "gateway_info": payment_gateway_manager.get_all_gateways_info(),
        "default_currency": "USD",
        "credit_value_usd": settings.CREDIT_VALUE_USD
    }


@router.post("/verify/{gateway}")
async def verify_payment(
    gateway: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Verify a payment with the specified gateway."""
    
    # Validate gateway
    if gateway not in payment_gateway_manager.get_available_gateways():
        raise HTTPException(status_code=400, detail=f"Unsupported gateway: {gateway}")
    
    try:
        result = await payment_gateway_manager.verify_payment(
            gateway_name=gateway,
            gateway_order_id=payload.get("gateway_order_id"),
            gateway_payment_id=payload.get("gateway_payment_id"),
            signature=payload.get("signature", "")
        )
        
        if result.success and result.status == PaymentStatus.COMPLETED:
            # Find and update order
            order = get_by_gateway_order_id(db, result.gateway_order_id)
            if order and order.user_id == current_user.id and order.status != "paid":
                # Award credits
                add_ledger_entry(
                    db,
                    user_id=current_user.id,
                    amount=order.credits_to_award,
                    transaction_type=f"purchase:{gateway}:verified",
                    description=f"Verified {gateway.title()} payment {result.gateway_payment_id}",
                )
                order.status = "paid"
                order.fulfilled_at = datetime.now(timezone.utc)
                order.gateway_payment_id = result.gateway_payment_id
                db.add(order)
                db.commit()
                
                # Publish SSE update
                try:
                    balance = get_credit_balance(db, user_id=current_user.id)
                    await sse_manager.publish_event_to_user(
                        user_id=current_user.id,
                        event_type=SSEEventType.BUDGET_UPDATED,
                        data={
                            "balance": balance,
                            "gateway": gateway,
                            "order_id": result.gateway_order_id,
                            "source": "payments_verify",
                        },
                    )
                except Exception:
                    pass
        
        return {
            "success": result.success,
            "status": result.status,
            "gateway_order_id": result.gateway_order_id,
            "gateway_payment_id": result.gateway_payment_id,
            "error_message": result.error_message
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Payment verification failed: {str(e)}")




