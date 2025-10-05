"""
Health Check API Endpoints

Provides health check endpoints for monitoring and observability.
"""
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
import redis
import time
from datetime import datetime

from app.core.dependencies import get_db
from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health")
async def health_check():
    """
    Basic health check endpoint for load balancers and monitoring.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "martech-engine-backend",
        "version": "1.0.0"
    }


@router.get("/health/detailed")
async def detailed_health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Detailed health check with dependency status.
    """
    start_time = time.time()
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "martech-engine-backend",
        "version": "1.0.0",
        "checks": {}
    }
    
    # Database health check
    try:
        db.execute(text("SELECT 1"))
        health_status["checks"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful"
        }
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database connection failed: {str(e)}"
        }
        health_status["status"] = "unhealthy"
    
    # Redis health check
    try:
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
        health_status["checks"]["redis"] = {
            "status": "healthy",
            "message": "Redis connection successful"
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {str(e)}")
        health_status["checks"]["redis"] = {
            "status": "unhealthy",
            "message": f"Redis connection failed: {str(e)}"
        }
        health_status["status"] = "unhealthy"
    
    # Mock services health check (in dev mode)
    if settings.DEV_MODE and settings.USE_MOCK_APIS:
        try:
            # This would check mock services if they were running
            health_status["checks"]["mock_services"] = {
                "status": "healthy",
                "message": "Mock services enabled"
            }
        except Exception as e:
            health_status["checks"]["mock_services"] = {
                "status": "warning",
                "message": f"Mock services check failed: {str(e)}"
            }
    
    # Configuration health check
    config_issues = []
    if not settings.SECRET_KEY or settings.SECRET_KEY == "your-secret-key":
        config_issues.append("SECRET_KEY not properly configured")
    
    if config_issues:
        health_status["checks"]["configuration"] = {
            "status": "warning",
            "message": f"Configuration issues: {', '.join(config_issues)}"
        }
    else:
        health_status["checks"]["configuration"] = {
            "status": "healthy",
            "message": "Configuration validated"
        }
    
    # Add response time
    health_status["response_time_ms"] = round((time.time() - start_time) * 1000, 2)
    
    # Return appropriate HTTP status
    if health_status["status"] == "unhealthy":
        raise HTTPException(status_code=503, detail=health_status)
    
    return health_status


@router.get("/health/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Readiness check for Kubernetes deployments.
    """
    try:
        # Check database connectivity
        db.execute(text("SELECT 1"))
        
        # Check Redis connectivity
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        )


@router.get("/health/live")
async def liveness_check():
    """
    Liveness check for Kubernetes deployments.
    """
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }




