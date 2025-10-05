"""
Development Status API
Provides information about dev mode configuration and service status for frontend development.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.core.config import settings
from app.core.dependencies import get_db
from app.services.payment_gateways import payment_gateway_manager
from app.core.sse_manager import sse_manager
from app.core.orchestrator import scan_orchestrator
from app.core.job_processor import job_processor

router = APIRouter()


@router.get("/status")
async def get_dev_status(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Get comprehensive development mode status for frontend integration."""
    
    return {
        "environment": {
            "dev_mode": settings.DEV_MODE,
            "frontend_url": settings.FRONTEND_BASE_URL,
            "api_base": settings.API_V1_STR,
            "log_level": settings.LOG_LEVEL
        },
        "mock_services": {
            "payments_dev_mode": settings.PAYMENTS_DEV_MODE,
            "use_mock_apis": settings.USE_MOCK_APIS,
            "use_mock_razorpay": settings.USE_MOCK_RAZORPAY,
            "use_mock_paypal": settings.USE_MOCK_PAYPAL,
            "use_mock_google_cloud": settings.USE_MOCK_GOOGLE_CLOUD,
            "use_mock_serp_api": settings.USE_MOCK_SERP_API,
            "use_mock_email_service": settings.USE_MOCK_EMAIL_SERVICE
        },
        "user_experience": {
            "auto_verify_users": settings.AUTO_VERIFY_USERS,
            "skip_email_verification": settings.SKIP_EMAIL_VERIFICATION,
            "grant_welcome_credits": settings.GRANT_WELCOME_CREDITS,
            "welcome_bonus_credits": settings.WELCOME_BONUS_CREDITS
        },
        "payment_system": {
            "currency": settings.PAYMENT_CURRENCY,
            "credit_value_usd": settings.CREDIT_VALUE_USD,
            "available_gateways": payment_gateway_manager.get_available_gateways(),
            "timeout_minutes": settings.PAYMENT_TIMEOUT_MINUTES
        },
        "real_time_services": {
            "sse_manager_active": hasattr(sse_manager, '_connections'),
            "scan_orchestrator_active": len(scan_orchestrator.active_scans),
            "job_processor_stats": job_processor.get_cache_stats()
        },
        "storage": {
            "provider": settings.STORAGE_PROVIDER,
            "upload_dir": settings.UPLOAD_DIR,
            "local_storage_dir": settings.LOCAL_STORAGE_DIR
        },
        "email_testing": {
            "mailhog_host": settings.MAILHOG_HOST,
            "mailhog_port": settings.MAILHOG_PORT,
            "mailhog_web_port": settings.MAILHOG_WEB_PORT,
            "mailhog_web_url": f"http://{settings.MAILHOG_HOST}:{settings.MAILHOG_WEB_PORT}"
        },
        "simulation": {
            "imports_simulate_in_app": settings.IMPORTS_SIMULATE_IN_APP,
            "test_sync_mode": settings.TEST_SYNC_MODE
        }
    }


@router.get("/mock-data")
async def get_mock_data() -> Dict[str, Any]:
    """Get sample mock data for frontend development."""
    
    return {
        "sample_credit_packs": [
            {
                "id": 1,
                "sku": "pack_100",
                "name": "Starter Pack",
                "credits_awarded": 100,
                "bonus_percentage": 0.0,
                "total_credits": 100,
                "price_usd": 10.00,
                "currency": "USD",
                "is_active": True
            },
            {
                "id": 2,
                "sku": "pack_500",
                "name": "Growth Pack", 
                "credits_awarded": 500,
                "bonus_percentage": 10.0,
                "total_credits": 550,
                "price_usd": 50.00,
                "currency": "USD",
                "is_active": True
            }
        ],
        "sample_payment_order": {
            "id": 1,
            "gateway": "razorpay",
            "gateway_order_id": "order_mock_12345",
            "gateway_payment_url": "https://checkout.razorpay.com/v1/checkout.js?order_id=order_mock_12345",
            "credit_pack_id": 1,
            "currency": "USD",
            "amount_usd": 10.00,
            "credits_to_award": 100,
            "status": "created"
        },
        "sample_scan_status": {
            "scan_id": "scan_mock_67890",
            "state": "running_subtasks",
            "progress": 45.0,
            "credits_consumed": 15,
            "credits_reserved": 50,
            "subtasks": [
                {
                    "id": "subtask_1",
                    "name": "Website Crawl",
                    "state": "completed",
                    "credits": 10
                },
                {
                    "id": "subtask_2", 
                    "name": "SEO Analysis",
                    "state": "running",
                    "credits": 5
                }
            ]
        },
        "sample_sse_events": [
            {
                "type": "SCAN_STARTED",
                "data": {
                    "scan_id": "scan_mock_67890",
                    "scan_type": "full_audit",
                    "estimated_credits": 50
                }
            },
            {
                "type": "BALANCE_UPDATE",
                "data": {
                    "balance": 450,
                    "gateway": "razorpay"
                }
            }
        ]
    }


@router.post("/simulate-payment")
async def simulate_payment_completion(
    gateway: str = "razorpay",
    amount_usd: float = 10.00,
    credits: int = 100
) -> Dict[str, Any]:
    """Simulate a payment completion for frontend testing."""
    
    if not settings.PAYMENTS_DEV_MODE:
        return {"error": "Payment simulation only available in dev mode"}
    
    mock_order_id = f"order_mock_{gateway}_{int(amount_usd * 100)}"
    mock_payment_id = f"pay_mock_{gateway}_{credits}"
    
    return {
        "success": True,
        "gateway": gateway,
        "gateway_order_id": mock_order_id,
        "gateway_payment_id": mock_payment_id,
        "amount_usd": amount_usd,
        "credits_awarded": credits,
        "status": "completed",
        "message": f"Mock payment of ${amount_usd} for {credits} credits completed via {gateway}"
    }


@router.post("/simulate-scan")
async def simulate_scan_progress(
    scan_type: str = "full_audit",
    estimated_credits: int = 50
) -> Dict[str, Any]:
    """Simulate a scan execution for frontend testing."""
    
    if not settings.DEV_MODE:
        return {"error": "Scan simulation only available in dev mode"}
    
    mock_scan_id = f"scan_mock_{scan_type}_{estimated_credits}"
    
    # Create mock subtasks
    subtasks = [
        {
            "id": f"subtask_{i}",
            "name": f"Mock Task {i}",
            "type": "mock",
            "estimated_credits": estimated_credits // 5
        }
        for i in range(1, 6)
    ]
    
    try:
        # Start mock scan through orchestrator
        execution = await scan_orchestrator.start_scan(
            scan_id=mock_scan_id,
            project_id=1,  # Mock project ID
            user_id=1,     # Mock user ID
            scan_type=scan_type,
            subtasks=subtasks
        )
        
        return {
            "success": True,
            "scan_id": mock_scan_id,
            "scan_type": scan_type,
            "estimated_credits": estimated_credits,
            "subtasks_count": len(subtasks),
            "correlation_id": execution.correlation_id,
            "message": f"Mock {scan_type} scan started with {len(subtasks)} subtasks"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to start mock scan"
        }


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint for development monitoring."""
    
    return {
        "status": "healthy",
        "dev_mode": settings.DEV_MODE,
        "services": {
            "payment_gateways": len(payment_gateway_manager.get_available_gateways()),
            "active_scans": len(scan_orchestrator.active_scans),
            "job_cache_entries": job_processor.get_cache_stats()["cached_entries"]
        },
        "timestamp": "2025-09-05T14:21:02+05:30"
    }




