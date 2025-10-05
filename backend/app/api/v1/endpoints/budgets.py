from decimal import Decimal
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.models.user import User
from app.schemas.budgets import (
    BudgetReserveRequest,
    BudgetCommitRequest,
    BudgetRefundRequest,
    BudgetEnvelopeOut,
    BudgetMutationResponse,
)
from app.crud import project as project_crud
from app.crud.credit import get_credit_balance
from app.crud.credit_reservation import (
    create_reservation,
    commit_reservation,
    refund_reservation,
    get_by_key,
)
from app.services.singleflight import single_flight_auto
from app.services.budgets_events import publish_budget_update, budget_event_stream
from app.core.errors import AppError
from pydantic import BaseModel, Field
from app.services.scan_orchestration_service import ScanOrchestrationService
from app.models.scan_orchestration import SubtaskType

router = APIRouter()


# --- Helpers ---

def _reservation_key(project_id: int, envelope_id: str, purpose: Optional[str]) -> str:
    base = f"budget:{project_id}:{envelope_id}"
    return f"{base}:{purpose}" if purpose else base


def _to_envelope_out(rec) -> BudgetEnvelopeOut:
    reserved = int(rec.reserved_amount)
    committed = int(rec.committed_amount)
    refunded = int(rec.refunded_amount)
    saved = max(0, reserved - committed)  # heuristic; may be refined later
    pid = int(rec.meta.get("project_id")) if isinstance(rec.meta, dict) and rec.meta.get("project_id") is not None else 0
    env_id = str(rec.meta.get("envelope_id")) if isinstance(rec.meta, dict) and rec.meta.get("envelope_id") is not None else rec.reservation_key
    return BudgetEnvelopeOut(
        envelope_id=env_id or rec.reservation_key,
        project_id=pid or rec.user_id,  # fallback; project_id should be in meta
        reservation_key=rec.reservation_key,
        reserved=reserved,
        committed=committed,
        refunded=refunded,
        saved=saved,
        status=rec.status,
        expires_at=rec.expires_at,
    )


def _ensure_project_access(db: Session, current_user: User, project_id: int):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        # Tests mount this router directly without global handlers; return plain 404
        raise HTTPException(status_code=404, detail="Project not found")


# --- Endpoints ---

@router.post("/reserve", response_model=BudgetMutationResponse)
def reserve_budget(
    payload: BudgetReserveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_project_access(db, current_user, payload.project_id)
    rkey = _reservation_key(payload.project_id, payload.envelope_id, payload.purpose)
    lock_key = f"budget:{current_user.id}:{rkey}"
    with single_flight_auto(lock_key):
        try:
            rec = create_reservation(
                db,
                user_id=current_user.id,
                reservation_key=rkey,
                reserved_amount=int(payload.estimated_credits),
                ttl_seconds=payload.ttl_seconds or settings.CREDIT_RESERVATION_TTL_SECONDS,
                meta={
                    "type": "budget",
                    "project_id": payload.project_id,
                    "envelope_id": payload.envelope_id,
                    "purpose": payload.purpose,
                    "idempotency_key": payload.idempotency_key,
                },
            )
        except ValueError as e:
            # Let global handler map ValueErrors to canonical responses
            raise

        env = _to_envelope_out(rec)
        balance = get_credit_balance(db, user_id=current_user.id)
        # Emit SSE
        publish_budget_update(
            project_id=payload.project_id,
            envelope_id=payload.envelope_id,
            payload={
                "reserved": env.reserved,
                "committed": env.committed,
                "refunded": env.refunded,
                "saved": env.saved,
                "status": env.status,
            },
        )
        return BudgetMutationResponse(envelope=env, balance=Decimal(balance))


@router.post("/commit", response_model=BudgetMutationResponse)
def commit_budget(
    payload: BudgetCommitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Ensure reservation exists and belongs to this user
    rkey = payload.reservation_key
    rec = get_by_key(db, user_id=current_user.id, reservation_key=rkey)
    if not rec:
        raise AppError("RESERVATION_NOT_FOUND", 404, "Reservation not found")
    # RBAC: ensure user owns the project stored in meta
    try:
        project_id = int(rec.meta.get("project_id"))
    except Exception:
        raise AppError("INVALID_INPUT", 400, "RESERVATION_META_MISSING_PROJECT")
    _ensure_project_access(db, current_user, project_id)
    lock_key = f"budget:{current_user.id}:{rkey}"
    with single_flight_auto(lock_key):
        try:
            updated = commit_reservation(
                db,
                user_id=current_user.id,
                reservation_key=rkey,
                amount=int(payload.actual_credits) if payload.actual_credits is not None else None,
            )
        except ValueError as e:
            # Let global handler map to canonical response
            raise

        env = _to_envelope_out(updated)
        balance = get_credit_balance(db, user_id=current_user.id)
        publish_budget_update(
            project_id=int(updated.meta.get("project_id")),
            envelope_id=str(updated.meta.get("envelope_id")),
            payload={
                "reserved": env.reserved,
                "committed": env.committed,
                "refunded": env.refunded,
                "saved": env.saved,
                "status": env.status,
            },
        )
        return BudgetMutationResponse(envelope=env, balance=Decimal(balance))


@router.post("/refund", response_model=BudgetMutationResponse)
def refund_budget(
    payload: BudgetRefundRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rkey = payload.reservation_key
    rec = get_by_key(db, user_id=current_user.id, reservation_key=rkey)
    if not rec:
        raise AppError("RESERVATION_NOT_FOUND", 404, "Reservation not found")
    try:
        project_id = int(rec.meta.get("project_id"))
    except Exception:
        raise AppError("INVALID_INPUT", 400, "RESERVATION_META_MISSING_PROJECT")
    _ensure_project_access(db, current_user, project_id)

    lock_key = f"budget:{current_user.id}:{rec.reservation_key}"
    with single_flight_auto(lock_key):
        try:
            updated = refund_reservation(
                db,
                user_id=current_user.id,
                reservation_key=rec.reservation_key,
                amount=int(payload.refund_credits) if payload.refund_credits is not None else None,
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        env = _to_envelope_out(updated)
        balance = get_credit_balance(db, user_id=current_user.id)
        publish_budget_update(
            project_id=int(updated.meta.get("project_id")),
            envelope_id=str(updated.meta.get("envelope_id")),
            payload={
                "reserved": env.reserved,
                "committed": env.committed,
                "refunded": env.refunded,
                "saved": env.saved,
                "status": env.status,
            },
        )
        return BudgetMutationResponse(envelope=env, balance=Decimal(balance))


@router.get("/projects/{project_id}/{envelope_id}/events")
async def budget_events(
    project_id: int,
    envelope_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _ensure_project_access(db, current_user, project_id)
    return StreamingResponse(
        budget_event_stream(project_id, envelope_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# --- Credit Estimation ---

class BudgetEstimateRequest(BaseModel):
    project_id: int = Field(..., description="Project ID")
    scan_type: str = Field(..., description="Scan type: quick|comprehensive|competitor")
    max_pages: Optional[int] = Field(None, ge=1, le=2000, description="Max pages for crawl discovery (affects estimate)")
    include_acs: bool = Field(True, description="Include ACS-related subtasks in estimate")
    include_faq_snippets: bool = Field(True, description="Include FAQ/snippet generation task in estimate")


class BudgetEstimateResponse(BaseModel):
    project_id: int
    scan_type: str
    estimated_credits: int
    breakdown: List[Dict[str, Any]]


@router.post("/estimate", response_model=BudgetEstimateResponse)
def estimate_budget(
    payload: BudgetEstimateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Estimate credits for a prospective scan using orchestration planning.

    This endpoint mirrors the planner used by the canonical orchestrator so estimates
    match what will later be reserved at run time. Frontend can call this to show
    pre-scan credit guidance on the Audit Dashboard.
    """
    _ensure_project_access(db, current_user, payload.project_id)

    scan_type = (payload.scan_type or "").strip().lower()
    if scan_type not in {"quick", "comprehensive", "competitor"}:
        raise HTTPException(status_code=400, detail="Invalid scan_type. Use quick|comprehensive|competitor")

    service = ScanOrchestrationService(db)
    scan_config: Dict[str, Any] = {}
    if payload.max_pages is not None:
        scan_config["max_pages"] = payload.max_pages

    # Plan subtasks and filter based on feature toggles
    plan = service._plan_subtasks(scan_type, scan_config)

    def _keep(subtask_type) -> bool:
        if not payload.include_acs and subtask_type in {SubtaskType.AI_CITATION_DISCOVERY, SubtaskType.AI_READINESS_AUDIT}:
            return False
        if not payload.include_faq_snippets and subtask_type in {SubtaskType.FAQ_SNIPPET_RECOMMENDATIONS}:
            return False
        return True

    filtered_plan = [p for p in plan if _keep(p.get("type"))]

    # Total estimate
    estimated_credits = service._estimate_credits(filtered_plan)

    # Per-subtask breakdown by invoking the same estimator on singletons
    breakdown: List[Dict[str, Any]] = []
    for p in filtered_plan:
        est = service._estimate_credits([p])
        breakdown.append({
            "type": str(p.get("type")),
            "name": p.get("name"),
            "order": p.get("order", 0),
            "estimated_credits": est,
        })

    # Sort breakdown by execution order for readability
    breakdown.sort(key=lambda x: x.get("order", 0))

    return BudgetEstimateResponse(
        project_id=payload.project_id,
        scan_type=scan_type,
        estimated_credits=estimated_credits,
        breakdown=breakdown,
    )




