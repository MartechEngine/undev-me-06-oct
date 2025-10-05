"""
Enhanced Dashboard SSE API Endpoints

Provides comprehensive Server-Sent Events endpoints for real-time dashboard updates
with privacy redaction, heartbeat mechanism, and correlation IDs.
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, Query, Request, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.crud import project as project_crud
from app.models.user import User
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.core.logging import get_logger
from jose import jwt, JWTError
from app.core.config import settings
from app.auth import actions

router = APIRouter()
logger = get_logger(__name__)


@router.post("/projects/{project_id}/sse/publish")
async def publish_sse_event(
    project_id: int,
    event_type: SSEEventType,
    event_data: dict,
    correlation_id: Optional[str] = None,
    privacy_level: PrivacyLevel = PrivacyLevel.INTERNAL,
    target_user_ids: Optional[List[int]] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Publish an SSE event to connected clients.
    
    This endpoint allows backend services to publish events that will be
    sent to all relevant SSE connections with proper privacy redaction.
    
    Args:
        project_id: Project ID for the event
        event_type: Type of event to publish
        event_data: Event payload data
        correlation_id: Optional correlation ID for tracking
        privacy_level: Privacy level for data redaction
        target_user_ids: Optional list of specific user IDs to target
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Success confirmation
    """
    try:
        # Verify project access
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Publish event
        await sse_manager.publish_event(
            project_id=project_id,
            event_type=event_type,
            data=event_data,
            correlation_id=correlation_id,
            privacy_level=privacy_level,
            target_user_ids=target_user_ids
        )
        
        return {
            "success": True,
            "message": "Event published successfully",
            "event_type": event_type,
            "project_id": project_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to publish SSE event: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to publish event")


def _user_id_from_ticket(ticket: str) -> Optional[int]:
    try:
        payload = jwt.decode(ticket, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "sse_ticket":
            return None
        email: Optional[str] = payload.get("sub")
        if not email:
            return None
    except JWTError:
        return None
    # DB lookup occurs in the endpoint where a session is available
    return email  # temporarily return email; endpoint will resolve to user_id


def _email_from_authorization_header(request: Request) -> Optional[str]:
    try:
        auth = request.headers.get("authorization") or request.headers.get("Authorization")
        if not auth or not auth.lower().startswith("bearer "):
            return None
        token = auth.split(" ", 1)[1].strip()
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: Optional[str] = payload.get("sub")
        return email
    except JWTError:
        return None


@router.get("/projects/{project_id}/dashboard/events")
async def stream_dashboard_events(
    request: Request,
    project_id: int,
    scan_id: Optional[str] = Query(None, description="Optional scan ID filter"),
    event_types: Optional[str] = Query(None, description="Comma-separated event types to filter"),
    last_event_id: Optional[str] = Query(None, description="Last event ID for reconnection"),
    ticket: Optional[str] = Query(None, description="Short-lived SSE ticket (preferred for EventSource)"),
    db: Session = Depends(get_db)
):
    """
    Stream real-time dashboard events via Server-Sent Events with enhanced features.
    
    Features:
    - Privacy redaction for sensitive data
    - Heartbeat mechanism for connection health
    - Correlation IDs for event tracking
    - Reconnection support with last event ID
    - Event type filtering
    
    Args:
        request: FastAPI request object
        project_id: Project ID to stream events for
        scan_id: Optional scan ID to filter events
        event_types: Optional comma-separated event types to filter
        last_event_id: Optional last event ID for reconnection
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        SSE stream of dashboard events
    """
    try:
        # Resolve user identity from ticket (preferred) or Authorization header
        resolved_email: Optional[str] = None
        if ticket:
            email_or_none = _user_id_from_ticket(ticket)
            if isinstance(email_or_none, str):
                resolved_email = email_or_none
        if not resolved_email:
            resolved_email = _email_from_authorization_header(request)

        if not resolved_email:
            return StreamingResponse(
                iter(["event: error\ndata: {\"error\": \"unauthorized\"}\n\n"]),
                media_type="text/event-stream"
            )

        # Map email -> user record
        user = actions.get_user_by_email(db, email=resolved_email)
        if not user:
            return StreamingResponse(
                iter(["event: error\ndata: {\"error\": \"user_not_found\"}\n\n"]),
                media_type="text/event-stream"
            )

        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=user.id)
        if not project:
            return StreamingResponse(
                iter(["event: error\ndata: {\"error\": \"project_not_found\"}\n\n"]),
                media_type="text/event-stream"
            )

        # Parse event type filters
        event_type_list = None
        if event_types:
            event_type_list = [t.strip() for t in event_types.split(",") if t.strip()]
        
        # Prepare connection filters
        filters = {}
        if scan_id:
            filters["scan_id"] = scan_id
        if event_type_list:
            filters["event_types"] = event_type_list
        
        # Start SSE manager if not running
        await sse_manager.start()
        
        # Restrictive CORS: allow only known origins
        from app.core.config import settings
        origin = request.headers.get("origin", "")
        allowed_origins = {
            getattr(settings, "FRONTEND_BASE_URL", "http://localhost:3000"),
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://0.0.0.0:3000",
            "http://[::1]:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://0.0.0.0:5173",
            "http://[::1]:5173",
        }
        headers = {
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Headers": "Cache-Control, Last-Event-ID",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
        if origin in allowed_origins:
            headers["Access-Control-Allow-Origin"] = origin
            headers["Access-Control-Allow-Credentials"] = "true"
        else:
            # In DEV_MODE, allow any origin for ease of local testing when the FE runs on a different host
            try:
                from app.core.config import settings as cfg
                if getattr(cfg, "DEV_MODE", False):
                    headers["Access-Control-Allow-Origin"] = "*"
            except Exception:
                pass

        return StreamingResponse(
            sse_manager.create_connection(
                user_id=user.id,
                project_id=project_id,
                request=request,
                filters=filters,
                last_event_id=last_event_id
            ),
            media_type="text/event-stream",
            headers=headers,
        )
        
    except Exception as e:
        logger.error(f"Failed to start SSE stream for project {project_id}: {str(e)}")
        return StreamingResponse(
            iter([f"event: error\ndata: {{\"error\": \"Failed to start event stream\"}}\n\n"]),
            media_type="text/event-stream"
        )


@router.get("/dashboard/sse/stats")
async def get_sse_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get SSE connection statistics for monitoring and debugging.
    
    Returns comprehensive statistics about active SSE connections,
    event throughput, and system health metrics.
    
    Args:
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        SSE connection statistics and health metrics
    """
    try:
        stats = sse_manager.get_connection_stats()
        
        now = datetime.utcnow()
        uptime_seconds = (now - getattr(sse_manager, 'started_at', now)).total_seconds()
        return {
            "success": True,
            "data": {
                "connection_stats": stats,
                "event_types": [event_type.value for event_type in SSEEventType],
                "privacy_levels": [level.value for level in PrivacyLevel],
                "server_time": now.isoformat(),
                "uptime_seconds": uptime_seconds
            },
            "timestamp": now.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get SSE stats: {str(e)}")
        return {
            "success": False,
            "error": "Failed to retrieve SSE statistics",
            "timestamp": datetime.utcnow().isoformat()
        }




