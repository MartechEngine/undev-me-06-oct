from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime, timezone
import random

from .celery import celery
from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.services.gateway_service import call_provider_internal
from app.models.scan_result import ScanResult
from app.services.data_banks import (
    write_scan_manifest_and_update,
    store_page_asset,
    store_page_facts_json,
)
from app.services.scans_events import publish_scan_update, build_scan_status_event, build_scan_progress_event
from app.services.metrics import SCAN_PROGRESS_EVENTS
import base64
import re
from celery.exceptions import SoftTimeLimitExceeded
from app.crud import scan_orchestration as scan_crud
from app.services.orchestration_bridge import OrchestrationBridge
from app.core.config import settings


class RateLimited(Exception):
    """Raised on 429 Too Many Requests."""
    pass


class TransientError(Exception):
    """Raised on 5xx server errors or network issues."""
    pass


class PermanentError(Exception):
    """Raised on 4xx client errors (except 429) or auth failures."""
    pass


def jittered_backoff(attempt: int, base: float = 1.0, factor: float = 2.0, jitter: float = 0.2, cap: float = 60.0) -> float:
    """Exponential backoff with jitter."""
    delay = base * (factor ** attempt)
    jitter_amount = delay * jitter
    delay_with_jitter = delay + random.uniform(-jitter_amount, jitter_amount)
    return min(delay_with_jitter, cap)


@celery.task(
    name="pagespeed.fetch",
    autoretry_for=(RateLimited, TransientError),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
    retry_kwargs={'countdown': jittered_backoff}
)
def fetch_pagespeed(
    *,
    user_email: str,
    project_id: int,
    envelope_id: str,
    url: str,
    strategy: str = "desktop",
    force_refresh: bool = False,
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    # Optional scan management
    scan_id: Optional[str] = None,
    page_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch PageSpeed Insights data via the internal gateway with budgets+TTL.

    Parameters
    - user_email: user identity for RBAC and budget attribution
    - project_id: target project
    - envelope_id: budget envelope identifier
    - url: page URL to analyze
    - strategy: "desktop" or "mobile"
    - force_refresh: bypass TTL cache when True (costs will be re-consumed)

    Returns a dict containing payload, ttl headers, and source_uri.
    """
    db = SessionLocal()
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            # DEV fallback: resolve project owner when the provided email is not found
            if getattr(settings, "DEV_MODE", False) or getattr(settings, "TEST_SYNC_MODE", False):
                try:
                    from app.models.project import Project
                    from app.models.user import User as UserModel
                    proj = db.get(Project, project_id)
                    if proj and proj.owner_id:
                        owner = db.get(UserModel, proj.owner_id)
                        if owner:
                            user = owner
                except Exception:
                    user = None
            if not user:
                raise ValueError("USER_NOT_FOUND")
        # Cancellation helper: check orchestration state best-effort
        def _is_canceled() -> bool:
            try:
                if not scan_id:
                    return False
                orch = scan_crud.get_orchestration_by_scan_id(db, scan_id)
                return bool(orch and str(getattr(orch, "current_stage", "")).upper() == "CANCELED")
            except Exception:
                return False
        # Optional scan row
        scan_row: Optional[ScanResult] = None
        if scan_id:
            if _is_canceled():
                return {
                    "payload": {},
                    "ttl": 0,
                    "source_uri": None,
                    "reservation_key": None,
                    "scan_id": scan_id,
                    "page_id": page_id,
                    "manifest_uri": None,
                }
            scan_row = ScanResult(
                project_id=project_id,
                scan_id=scan_id,
                page_id=page_id,
                status="running",
                scores_json={},
                metrics_json={},
            )
            db.add(scan_row)
            db.commit()
            db.refresh(scan_row)
            # Notify orchestration that pagespeed worker started (best-effort)
            try:
                import asyncio
                asyncio.run(OrchestrationBridge.on_worker_start(
                    db=db,
                    scan_id=scan_row.scan_id,
                    worker_type="performance_check",
                    worker_id=fetch_pagespeed.request.id if hasattr(fetch_pagespeed, 'request') else None,
                ))
            except Exception:
                pass

        params = {"url": url, "strategy": strategy}
        try:
            if scan_row is not None:
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_status_event(status="running", page_id=page_id),
                    )
                except Exception:
                    pass
            if _is_canceled():
                return {
                    "payload": {},
                    "ttl": 0,
                    "source_uri": None,
                    "reservation_key": None,
                    "scan_id": scan_id,
                    "page_id": page_id,
                    "manifest_uri": None,
                }
            payload, ttl, source_uri, reservation_key = call_provider_internal(
                db,
                current_user=user,
                provider="psi",
                endpoint="psi",
                project_id=project_id,
                envelope_id=envelope_id,
                params=params,
                purpose=purpose,
                idempotency_key=idempotency_key,
                force_refresh=force_refresh,
            )
            if scan_row is not None:
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_progress_event(progress=0.5, page_id=page_id),
                    )
                    try:
                        SCAN_PROGRESS_EVENTS.labels(provider="psi").inc()
                    except Exception:
                        pass
                except Exception:
                    pass
        except Exception as e:
            # Classify the error and determine if retryable
            error_msg = str(e).lower()
            if "429" in error_msg or "rate limit" in error_msg or "too many requests" in error_msg:
                raise RateLimited(f"Rate limited: {e}")
            elif any(code in error_msg for code in ["500", "502", "503", "504", "server error", "timeout"]):
                raise TransientError(f"Transient error: {e}")
            elif any(code in error_msg for code in ["400", "401", "403", "404", "client error"]):
                # Emit SSE error for permanent failures
                if scan_row is not None:
                    try:
                        publish_scan_update(
                            project_id=project_id,
                            scan_id=scan_row.scan_id,
                            payload={
                                "type": "error",
                                "error": {
                                    "code": "PERMANENT_ERROR",
                                    "message": f"PSI fetch failed: {str(e)[:200]}",
                                    "trace_id": None
                                },
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                            }
                        )
                    except Exception:
                        pass
                raise PermanentError(f"Permanent error: {e}")
            else:
                # Unknown error, treat as transient
                raise TransientError(f"Unknown error: {e}")

            # Update scan status to failed
            if scan_row is not None:
                try:
                    scan_row.status = "failed"
                    db.commit()
                    db.refresh(scan_row)
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_status_event(status="failed", page_id=page_id),
                    )
                except Exception:
                    pass

        manifest_uri: Optional[str] = None
        if scan_row is not None:
            # Collect evidence entries, starting with the external payload URI
            evidence_entries: list[dict[str, Any]] = [
                {
                    "type": "external_payload",
                    "provider": "psi",
                    "endpoint": "psi",
                    "gcs_uri": source_uri,
                }
            ]

            # Helper: decode data URL to (bytes, content_type)
            def _decode_data_url(data_url: str) -> Optional[tuple[bytes, str]]:
                try:
                    m = re.match(r"^data:([^;]+);base64,(.+)$", data_url)
                    if not m:
                        return None
                    ctype, b64 = m.group(1), m.group(2)
                    return base64.b64decode(b64), ctype
                except Exception:
                    return None

            # Enrichment: persist final screenshot and filmstrip thumbnails (if available)
            if isinstance(page_id, int):
                try:
                    if scan_row is not None:
                        try:
                            publish_scan_update(
                                project_id=project_id,
                                scan_id=scan_row.scan_id,
                                payload=build_scan_progress_event(progress=0.6, page_id=page_id),
                            )
                            try:
                                SCAN_PROGRESS_EVENTS.labels(provider="psi").inc()
                            except Exception:
                                pass
                        except Exception:
                            pass
                    lr = payload.get("lighthouseResult") or {}
                    audits = lr.get("audits") or {}
                    categories = (lr.get("categories") or {})

                    # Final screenshot
                    final_details = (audits.get("final-screenshot") or {}).get("details") or {}
                    final_data_url = final_details.get("data")
                    if isinstance(final_data_url, str):
                        decoded = _decode_data_url(final_data_url)
                        if decoded is not None:
                            img_bytes, ctype = decoded
                            asset = store_page_asset(
                                db,
                                project_id=project_id,
                                page_id=page_id,
                                asset_type="psi-final-screenshot",
                                data=img_bytes,
                                content_type=ctype,
                            )
                            evidence_entries.append(
                                {
                                    "type": "page_asset",
                                    "asset_type": asset.asset_type,
                                    "gcs_uri": asset.gcs_uri,
                                    "checksum_sha256": asset.checksum_sha256,
                                }
                            )

                    # Filmstrip thumbnails
                    thumbs_details = (audits.get("screenshot-thumbnails") or {}).get("details") or {}
                    items = thumbs_details.get("items") or []
                    if isinstance(items, list):
                        for idx, it in enumerate(items):
                            if not isinstance(it, dict):
                                continue
                            data_url = it.get("data")
                            if not isinstance(data_url, str):
                                continue
                            decoded = _decode_data_url(data_url)
                            if decoded is None:
                                continue
                            img_bytes, ctype = decoded
                            asset = store_page_asset(
                                db,
                                project_id=project_id,
                                page_id=page_id,
                                asset_type=f"psi-filmstrip-{idx}",
                                data=img_bytes,
                                content_type=ctype,
                            )
                            evidence_entries.append(
                                {
                                    "type": "page_asset",
                                    "asset_type": asset.asset_type,
                                    "gcs_uri": asset.gcs_uri,
                                    "checksum_sha256": asset.checksum_sha256,
                                }
                            )

                    # Compact LHR facts (core category scores and fetch time)
                    try:
                        core = {}
                        for key in ("performance", "seo", "accessibility", "best-practices"):
                            c = categories.get(key) or {}
                            sc = c.get("score")
                            if sc is not None:
                                core[key] = sc
                        if core:
                            facts_uri = store_page_facts_json(
                                project_id=project_id,
                                page_id=page_id,
                                data={
                                    "lhr_core": core,
                                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                                },
                                meta={"source": "psi"},
                            )
                            evidence_entries.append(
                                {
                                    "type": "facts_json",
                                    "kind": "psi-lhr-core",
                                    "gcs_uri": facts_uri,
                                }
                            )
                    except Exception:
                        pass
                except Exception:
                    # Asset enrichment is best-effort; do not fail scan on enrichment errors
                    pass
                finally:
                    if scan_row is not None:
                        try:
                            publish_scan_update(
                                project_id=project_id,
                                scan_id=scan_row.scan_id,
                                payload=build_scan_progress_event(progress=0.8, page_id=page_id),
                            )
                            try:
                                SCAN_PROGRESS_EVENTS.labels(provider="psi").inc()
                            except Exception:
                                pass
                        except Exception:
                            pass

            manifest = {
                "scan_id": scan_row.scan_id,
                "project_id": project_id,
                "page_id": page_id,
                "provider": "psi",
                "endpoint": "psi",
                "params": params,
                "ttl": ttl,
                "evidence": evidence_entries,
            }
            scan_row = write_scan_manifest_and_update(db, scan_row, manifest)
            scan_row.status = "completed"
            scan_row.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(scan_row)
            manifest_uri = scan_row.evidence_manifest_uri
            # In DEV/TEST modes, emit a scan-level completed status for smoke tests
            if getattr(settings, "DEV_MODE", False) or getattr(settings, "TEST_SYNC_MODE", False):
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_status_event(status="completed", page_id=page_id),
                    )
                except Exception:
                    pass

        result = {
            "payload": payload,
            "ttl": ttl,
            "source_uri": source_uri,
            "reservation_key": reservation_key,
            "scan_id": scan_id,
            "page_id": page_id,
            "manifest_uri": manifest_uri,
        }
        # Notify orchestration of completion (best-effort)
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_complete(
                db=db,
                scan_id=scan_id,
                worker_type="performance_check",
                results=result,
                credits_consumed=0,
                api_calls_made=0,
            ))
        except Exception:
            pass
        return result
    except SoftTimeLimitExceeded:
        # Gracefully exit on worker soft time limit
        try:
            if scan_id:
                publish_scan_update(
                    project_id=project_id,
                    scan_id=scan_id,
                    payload={
                        "type": "stage_changed",
                        "stage": "canceled",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "reason": "soft_time_limit_exceeded",
                    },
                )
        except Exception:
            pass
        # Notify orchestration of failure/cancel (best-effort)
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_fail(
                db=db,
                scan_id=scan_id,
                worker_type="performance_check",
                error=SoftTimeLimitExceeded(),
                error_details={"reason": "soft_time_limit_exceeded"},
                retryable=False,
            ))
        except Exception:
            pass
        return {
            "payload": {},
            "ttl": 0,
            "source_uri": None,
            "reservation_key": None,
            "scan_id": scan_id,
            "page_id": page_id,
            "manifest_uri": None,
        }
    except Exception as e:
        # Notify orchestration of failure (best-effort) and re-raise
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_fail(
                db=db,
                scan_id=scan_id or "",
                worker_type="performance_check",
                error=e,
                error_details={"message": str(e)},
                retryable=True,
            ))
        except Exception:
            pass
        raise
    finally:
        db.close()




