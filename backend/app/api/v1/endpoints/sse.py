from datetime import datetime, timezone, timedelta
import json
import asyncio
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Path, Request
from fastapi.responses import StreamingResponse
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.auth import actions
from app.crud import project as project_crud
from app.services.scans_events import scan_event_stream

router = APIRouter()


# ⚠️ DEPRECATED: This in-process pub/sub registry is deprecated.
# Use app.core.sse_manager.sse_manager for all SSE operations.
# This is kept for backward compatibility only.
_SUBSCRIBERS: Dict[int, List[asyncio.Queue[str]]] = {}


def _add_subscriber(user_id: int, q: asyncio.Queue[str]):
    lst = _SUBSCRIBERS.get(user_id)
    if lst is None:
        _SUBSCRIBERS[user_id] = [q]
    else:
        lst.append(q)


def _remove_subscriber(user_id: int, q: asyncio.Queue[str]):
    lst = _SUBSCRIBERS.get(user_id)
    if not lst:
        return
    try:
        lst.remove(q)
    except ValueError:
        pass
    if not lst:
        _SUBSCRIBERS.pop(user_id, None)


def publish_user_event(user_id: int, data: dict):
    # Can be called from sync contexts
    payload = f"data: {json.dumps(data)}\n\n"
    for q in _SUBSCRIBERS.get(user_id, []):
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            # drop if overwhelmed
            pass


def _user_id_from_token(db: Session, token: str) -> Optional[int]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: Optional[str] = payload.get("sub")
        if not email:
            return None
    except JWTError:
        return None
    
    user = actions.get_user_by_email(db, email=email)
    return user.id if user else None


def _user_id_from_ticket(db: Session, ticket: str) -> Optional[int]:
    """Validate a short-lived SSE ticket and return the associated user_id.

    Tickets are JWTs issued by POST /api/v1/sse/ticket with payload:
      { sub: email, type: 'sse_ticket', iat, exp }
    """
    try:
        payload = jwt.decode(ticket, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "sse_ticket":
            return None
        email: Optional[str] = payload.get("sub")
        if not email:
            return None
    except JWTError:
        return None

    user = actions.get_user_by_email(db, email=email)
    return user.id if user else None


async def _event_stream(user_id: int):
    q: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
    _add_subscriber(user_id, q)
    # Send initial connected event
    init = {
        "type": "connected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    yield f"data: {json.dumps(init)}\n\n"
    try:
        while True:
            item = await q.get()
            yield item
    finally:
        _remove_subscriber(user_id, q)


@router.post("/ticket")
def create_sse_ticket(current_user: User = Depends(get_current_user)):
    """Issue a short-lived SSE ticket bound to current authenticated user.

    The ticket is a signed JWT with a 5 minute expiration and `type: sse_ticket`.
    It can be passed as a `ticket` query parameter to SSE endpoints.
    """
    now = datetime.utcnow()
    exp = now + timedelta(minutes=5)
    payload = {
        "sub": current_user.email,
        "type": "sse_ticket",
        "iat": now,
        "exp": exp,
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return {"ticket": token, "expires_at": exp.isoformat() + "Z"}


@router.get("/stream")
async def stream(ticket: str = Query(""), token: str = Query(""), request: Request = None, db: Session = Depends(get_db)):
    """SSE stream authenticated via short-lived ticket query param.
    JWT token in URL is deprecated and disallowed.
    Use EventSource(`${API_BASE}/api/v1/sse/stream?ticket=${ticket}`)
    """
    # Disallow JWT token in URL for SSE
    if token:
        async def _err_dep():
            err = {"type": "error", "message": "token_query_param_deprecated"}
            yield f"data: {json.dumps(err)}\n\n"
        return StreamingResponse(
            _err_dep(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    user_id = _user_id_from_ticket(db, ticket)
    if not user_id:
        # Return a short stream with an error then close
        async def _err():
            err = {"type": "error", "message": "invalid_ticket"}
            yield f"data: {json.dumps(err)}\n\n"
        return StreamingResponse(
            _err(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    return StreamingResponse(
        _event_stream(user_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _echo_stream(message: str):
    payload = {"message": message, "timestamp": datetime.utcnow().isoformat() + "Z"}
    yield f"data: {json.dumps(payload)}\n\n"


@router.get("/echo")
def echo(msg: str = "ok"):
    return StreamingResponse(_echo_stream(msg), media_type="text/event-stream")


@router.get("/projects/{project_id}/scans/{scan_id}/events")
async def scan_events(
    request: Request,
    project_id: int = Path(..., description="Project ID"),
    scan_id: str = Path(..., description="Scan ID"),
    ticket: str = Query(""),
    token: str = Query(""),
    db: Session = Depends(get_db),
):
    """SSE stream for scan events. Auth via JWT token query param; enforces project ownership."""
    # Disallow JWT token in URL for SSE; require ticket
    if token and not ticket:
        async def _err_dep():
            err = {"type": "error", "message": "token_query_param_deprecated"}
            yield f"data: {json.dumps(err)}\n\n"
        return StreamingResponse(_err_dep(), media_type="text/event-stream")
    user_id: Optional[int] = _user_id_from_ticket(db, ticket) if ticket else None
    if not user_id:
        async def _err():
            err = {"type": "error", "message": "invalid_ticket_or_token"}
            yield f"data: {json.dumps(err)}\n\n"
        return StreamingResponse(_err(), media_type="text/event-stream")

    # Project ownership enforcement using user_id
    proj = project_crud.get_owned_project(db, user_id=user_id, project_id=project_id)
    if not proj:
        async def _err3():
            err = {"type": "error", "message": "project_not_found"}
            yield f"data: {json.dumps(err)}\n\n"
        return StreamingResponse(
            _err3(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # Restrictive CORS: allow only known origins (no reflection)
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
        "X-Accel-Buffering": "no",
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
        scan_event_stream(project_id, scan_id),
        media_type="text/event-stream",
        headers=headers,
    )




