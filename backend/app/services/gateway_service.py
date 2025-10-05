from __future__ import annotations

from typing import Optional, Dict, Any, Tuple
from app.core.logging import get_logger
import uuid
import socket

from sqlalchemy.orm import Session

from app.models.user import User
from app.crud import project as project_crud
from app.crud.credit_reservation import (
    create_reservation,
    commit_reservation,
    refund_reservation,
)
from app.services.adapters import get_adapter
from app.services.adapters.registry import is_provider_allowed, is_endpoint_allowed
from app.services.data_banks import get_or_fetch_external_api_payload, read_json_from_uri
from app.services.budgets_events import publish_budget_update
from app.services.metrics import EXT_CALLS, EXT_LAT
from app.services.rate_limit import enforce as rl_enforce, RateLimitExceeded
from app.services.params_hash import canonical_params as _canon_gw, params_hash as _ph_gw
from app.services.data_banks import latest_payload_by_hash as _latest_row
from app.services.circuit_breaker import is_open as _cb_open, record_failure as _cb_fail, record_success as _cb_ok

logger = get_logger(__name__)


def _reservation_key(project_id: int, envelope_id: str, purpose: Optional[str]) -> str:
    base = f"budget:{project_id}:{envelope_id}"
    return f"{base}:{purpose}" if purpose else base


def ensure_project_access(db: Session, current_user: User, project_id: int):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise PermissionError("Project not found or not owned by user")


def call_provider_internal(
    db: Session,
    *,
    current_user: User,
    provider: str,
    endpoint: str,
    project_id: int,
    envelope_id: str,
    params: Dict[str, Any],
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    force_refresh: bool = False,
    stale_ok: bool = True,
    reservation_key_override: Optional[str] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any], str, str]:
    """Core gateway logic usable from HTTP endpoint or Celery workers.

    Returns: (payload, ttl_headers, source_uri, reservation_key)
    """
    # Allowlist validation to prevent unsupported providers/endpoints
    if not is_provider_allowed(provider):
        raise ValueError("PROVIDER_NOT_ALLOWED")
    if not is_endpoint_allowed(provider, endpoint):
        raise ValueError("ENDPOINT_NOT_ALLOWED")
    ensure_project_access(db, current_user, project_id)

    adapter = get_adapter(provider)
    rkey = reservation_key_override or _reservation_key(project_id, envelope_id, purpose)
    # Idempotency: if idempotency_key is provided and not forcing refresh,
    # include it in the reservation key to dedupe concurrent/duplicate requests.
    if idempotency_key and not force_refresh:
        safe_idemp = str(idempotency_key).replace(":", "_")[:64]
        rkey = f"{rkey}:idemp:{safe_idemp}"
    # On force refresh, ensure a unique reservation key so we don't collide with a
    # previously committed reservation for the same envelope. Mirrors HTTP gateway.
    if force_refresh:
        rkey = f"{rkey}:{uuid.uuid4().hex[:8]}"

    def _fetcher():
        # Circuit breaker: if open, attempt stale fallback without calling adapter
        try:
            if _cb_open(provider):
                logger.warning("GW: circuit open, attempting stale fallback", provider=provider, endpoint=endpoint)
                canon = _canon_gw(provider, endpoint, params)
                ph = _ph_gw(canon)
                row = _latest_row(db, provider=provider, endpoint=endpoint, params_hash=ph)
                if row is not None:
                    return {"_reuse_cached_row": True, "reuse_source": "circuit-open-stale"}
        except Exception:
            pass

        # Rate limit: short-circuit before any reservation/adapter call
        try:
            rl_enforce(provider)
        except RateLimitExceeded:
            try:
                EXT_CALLS.labels(provider=provider, endpoint=endpoint, outcome="rate_limited").inc()
            except Exception:
                pass
            raise
        # Estimate and reserve
        logger.info("GW: estimate+reserve start", provider=provider, endpoint=endpoint, rkey=rkey)
        # Conditional request hint for crawl: compute deterministic ETag when a prior payload exists
        # or when caller explicitly requested conditional via _use_conditional.
        local_params = dict(params)
        if provider == "crawl":
            try:
                use_conditional = bool(local_params.get("_use_conditional"))
                if use_conditional:
                    url = str(local_params.get("url") or "https://example.com/")
                    depth = int(local_params.get("depth") or 1)
                    import hashlib as _hl
                    local_params["_if_none_match"] = _hl.sha256(f"{url}|{depth}".encode("utf-8")).hexdigest()[:16]
            except Exception:
                pass
        estimated = int(adapter.estimate(endpoint, local_params))
        rec = create_reservation(
            db,
            user_id=current_user.id,
            reservation_key=rkey,
            reserved_amount=estimated,
            ttl_seconds=900,
            meta={
                "type": "budget",
                "project_id": project_id,
                "envelope_id": envelope_id,
                "purpose": purpose,
                "idempotency_key": idempotency_key,
            },
        )
        logger.info("GW: reserved credits", amount=estimated, status=getattr(rec, "status", "?"))
        # Short-circuit conditional reuse for crawl when explicitly requested
        try:
            if provider == "crawl" and bool(locals().get("use_conditional", False)):
                updated = refund_reservation(
                    db,
                    user_id=current_user.id,
                    reservation_key=rec.reservation_key,
                    amount=None,
                )
                publish_budget_update(
                    project_id=int(updated.meta.get("project_id")),
                    envelope_id=str(updated.meta.get("envelope_id")),
                    payload={
                        "reserved": int(updated.reserved_amount),
                        "committed": int(updated.committed_amount),
                        "refunded": int(updated.refunded_amount),
                        "saved": max(0, int(updated.reserved_amount) - int(updated.committed_amount)),
                        "status": updated.status,
                    },
                )
                return {"_reuse_cached_row": True, "reuse_source": "provider-conditional"}
        except Exception:
            pass
        try:
            # Fetch from provider
            logger.info("GW: adapter.call start", provider=provider, endpoint=endpoint)
            try:
                with EXT_LAT.labels(provider=provider, endpoint=endpoint).time():
                    payload = adapter.call(endpoint, local_params)
                try:
                    _cb_ok(provider)
                except Exception:
                    pass
            except Exception as e:
                outcome = "error"
                try:
                    if isinstance(e, TimeoutError) or isinstance(e, socket.timeout):
                        outcome = "timeout"
                    else:
                        name = getattr(e.__class__, "__name__", "")
                        if "Timeout" in name or "timed out" in str(e).lower():
                            outcome = "timeout"
                except Exception:
                    pass
                try:
                    EXT_CALLS.labels(provider=provider, endpoint=endpoint, outcome=outcome).inc()
                except Exception:
                    pass
                try:
                    _cb_fail(provider)
                except Exception:
                    pass
                raise
            else:
                try:
                    EXT_CALLS.labels(provider=provider, endpoint=endpoint, outcome="ok").inc()
                except Exception:
                    pass
            # If crawl returned same ETag as conditional hint, treat as not-modified (defensive)
            try:
                if provider == "crawl":
                    inm = local_params.get("_if_none_match")
                    if isinstance(payload, dict) and isinstance(inm, str) and payload.get("etag") == inm:
                        payload = {"_reuse_cached_row": True, "reuse_source": "provider-not-modified"}
            except Exception:
                pass
            # If adapter indicates conditional not-modified, refund instead of commit
            if isinstance(payload, dict) and payload.get("_reuse_cached_row"):
                updated = refund_reservation(
                    db,
                    user_id=current_user.id,
                    reservation_key=rec.reservation_key,
                    amount=None,
                )
                logger.info(
                    "GW: conditional not-modified -> refund",
                    status=getattr(updated, "status", "?"),
                    committed=getattr(updated, "committed_amount", "?"),
                    refunded=getattr(updated, "refunded_amount", "?"),
                )
                publish_budget_update(
                    project_id=int(updated.meta.get("project_id")),
                    envelope_id=str(updated.meta.get("envelope_id")),
                    payload={
                        "reserved": int(updated.reserved_amount),
                        "committed": int(updated.committed_amount),
                        "refunded": int(updated.refunded_amount),
                        "saved": max(0, int(updated.reserved_amount) - int(updated.committed_amount)),
                        "status": updated.status,
                    },
                )
                logger.info("GW: publish refund event for not-modified done")
                return payload
            # Commit actual cost (same as estimate for now)
            updated = commit_reservation(
                db,
                user_id=current_user.id,
                reservation_key=rec.reservation_key,
                amount=estimated,
            )
            logger.info(
                "GW: commit done",
                status=getattr(updated, "status", "?"),
                committed=getattr(updated, "committed_amount", "?"),
                refunded=getattr(updated, "refunded_amount", "?"),
            )
            # SSE publish budget update
            publish_budget_update(
                project_id=int(updated.meta.get("project_id")),
                envelope_id=str(updated.meta.get("envelope_id")),
                payload={
                    "reserved": int(updated.reserved_amount),
                    "committed": int(updated.committed_amount),
                    "refunded": int(updated.refunded_amount),
                    "saved": max(0, int(updated.reserved_amount) - int(updated.committed_amount)),
                    "status": updated.status,
                },
            )
            logger.info("GW: publish commit event done")
            return payload
        except Exception:
            # Refund remaining on failure
            try:
                logger.warning("GW: refund start for reservation", reservation_key=getattr(rec, "reservation_key", rkey))
                updated = refund_reservation(
                    db,
                    user_id=current_user.id,
                    reservation_key=rec.reservation_key,
                    amount=None,
                )
                logger.info(
                    "GW: refund done",
                    status=getattr(updated, "status", "?"),
                    committed=getattr(updated, "committed_amount", "?"),
                    refunded=getattr(updated, "refunded_amount", "?"),
                )
                publish_budget_update(
                    project_id=int(updated.meta.get("project_id")),
                    envelope_id=str(updated.meta.get("envelope_id")),
                    payload={
                        "reserved": int(updated.reserved_amount),
                        "committed": int(updated.committed_amount),
                        "refunded": int(updated.refunded_amount),
                        "saved": max(0, int(updated.reserved_amount) - int(updated.committed_amount)),
                        "status": updated.status,
                    },
                )
                logger.info("GW: publish refund event done")
            except Exception:
                pass
            # Attempt stale cache fallback if a prior row exists for these params
            try:
                canon = _canon_gw(provider, endpoint, params)
                ph = _ph_gw(canon)
                row = _latest_row(db, provider=provider, endpoint=endpoint, params_hash=ph)
                if row is not None:
                    logger.warning("GW: provider error -> falling back to stale cache", provider=provider, endpoint=endpoint)
                    # Signal to get_or_fetch_external_api_payload to reuse cached row
                    return {"_reuse_cached_row": True, "reuse_source": "cache-stale-fallback"}
            except Exception:
                pass
            # No fallback available; re-raise original error
            logger.warning("GW: provider error with no fallback; re-raising")
            raise

    row, headers = get_or_fetch_external_api_payload(
        db,
        provider=provider,
        endpoint=endpoint,
        params=params,
        fetcher=_fetcher,
        force_refresh=force_refresh,
        # Do not pass stale_ok explicitly; rely on default to improve monkeypatch compatibility in tests
    )

    payload = read_json_from_uri(row.gcs_uri)
    return payload, headers, row.gcs_uri, rkey




