from typing import Optional, Dict, Any
from app.core.logging import get_logger
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.crud import project as project_crud
from app.services.gateway_service import call_provider_internal
from app.services.data_banks import read_json_from_uri
from app.core.errors import AppError
from app.services.adapters import registry
from app.services import rate_limit
from app.services.rate_limit import RateLimitExceeded

router = APIRouter()
logger = get_logger(__name__)


class GatewayRequest(BaseModel):
    project_id: int
    envelope_id: str
    params: Dict[str, Any]
    purpose: Optional[str] = None
    idempotency_key: Optional[str] = None
    force_refresh: bool = False


class GatewayResponse(BaseModel):
    payload: Dict[str, Any]
    ttl: Dict[str, Any]
    source_uri: str
    reservation_key: Optional[str] = None


def _ensure_project_access(db: Session, current_user: User, project_id: int):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise AppError("PROJECT_NOT_FOUND", 404, "Project not found")


def _validate_allowlist(provider: str, endpoint: str) -> None:
    if not registry.is_provider_allowed(provider):
        raise AppError("PROVIDER_NOT_ALLOWED", 400, f"Unsupported provider: {provider}")
    if not registry.is_endpoint_allowed(provider, endpoint):
        raise AppError("ENDPOINT_NOT_ALLOWED", 400, f"Unsupported endpoint for {provider}: {endpoint}")


@router.post("/providers/{provider}/{endpoint}", response_model=GatewayResponse)
async def call_provider(
    provider: str,
    endpoint: str,
    req: GatewayRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Gateway that applies TTL cache and budgets (reserve/commit/refund) around provider calls.

    - Uses data_banks orchestrator for TTL/params hashing/single-flight on cache miss.
    - On cache hit, no budget mutation occurs.
    - On miss, reserve -> call adapter -> commit (or refund on failure).
    - Emits budget SSE updates on commit/refund.
    """
    _ensure_project_access(db, current_user, req.project_id)
    # HTTP-level RL guard (service also enforces RL)
    try:
        rate_limit.enforce(provider)
    except RateLimitExceeded as e:
        raise AppError("RATE_LIMIT_EXCEEDED", 429, str(e))
    _validate_allowlist(provider, endpoint)

    try:
        payload, ttl_headers, source_uri, reservation_key = call_provider_internal(
            db,
            current_user=current_user,
            provider=provider,
            endpoint=endpoint,
            project_id=req.project_id,
            envelope_id=req.envelope_id,
            params=req.params,
            purpose=req.purpose,
            idempotency_key=req.idempotency_key,
            force_refresh=req.force_refresh,
        )
    except ValueError as e:
        # Surface canonical credit errors via AppError mapping
        raise e

    # Hardened read - only allow whitelisted storage URIs
    data = read_json_from_uri(source_uri)
    return GatewayResponse(payload=data, ttl=ttl_headers, source_uri=source_uri, reservation_key=reservation_key)




