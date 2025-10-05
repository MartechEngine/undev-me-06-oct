from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime, timezone
import asyncio
from threading import Thread

from .aggregation import aggregate_scan_results
from .celery import celery
from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.services.gateway_service import call_provider_internal
from app.core.config import settings
from app.models.scan_result import ScanResult
from app.services.data_banks import write_scan_manifest_and_update
from app.services.scans_events import publish_scan_update, build_scan_status_event, build_scan_progress_event
from app.crud import credit_reservation as reservation_crud
from app.worker import crawl as crawl_worker
from uuid import uuid4


def _run_scan_workflow(
    *,
    user_email: str,
    project_id: int,
    scan_type: str,
    target: str,
    scan_id: str,
) -> None:
    """Internal helper to execute the full scan workflow synchronously.

    This is invoked either directly (normal path) or from a background thread when
    tests call start_scan from within an asyncio event loop.
    """
    db = SessionLocal()
    reservation = None
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        envelope_id = f"scan:{scan_id}"

        # Reserve credits for the complete scan workflow
        # Estimate: 50 for crawl, 25 for PSI, 25 for aggregation
        estimated_credits = 100
        from app.schemas.scans import ScanType
        reservation = reservation_crud.create_reservation(
            db,
            user_id=user.id,
            reservation_key=envelope_id,
            reserved_amount=estimated_credits,
            meta={"scan_id": scan_id, "scan_type": scan_type, "target": target},
        )

        # Step 1: Crawl the target
        try:
            publish_scan_update(
                project_id=project_id,
                scan_id=scan_id,
                payload=build_scan_status_event(status="crawling"),
            )

            if settings.TEST_SYNC_MODE:
                # Execute synchronously for testing
                crawl_worker.fetch_crawl(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:crawl",
                    url=target,
                    scan_id=scan_id,
                )
            else:
                crawl_worker.fetch_crawl.delay(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:crawl",
                    url=target,
                    scan_id=scan_id,
                )
        except Exception:
            # If crawl fails, still continue with aggregation using available data
            pass

        # Step 2: Get PageSpeed Insights for the target
        try:
            publish_scan_update(
                project_id=project_id,
                scan_id=scan_id,
                payload=build_scan_status_event(status="analyzing_performance"),
            )

            # Use the orchestrator's fetch_external method for PSI
            if settings.TEST_SYNC_MODE:
                # Execute synchronously for testing
                fetch_external(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:psi",
                    provider="psi",
                    endpoint="psi",
                    params={"url": target, "strategy": "desktop"},
                    purpose="scan_psi_desktop",
                    force_refresh=True,
                    scan_id=scan_id,
                )

                fetch_external(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:psi_mobile",
                    provider="psi",
                    endpoint="psi",
                    params={"url": target, "strategy": "mobile"},
                    purpose="scan_psi_mobile",
                    force_refresh=True,
                    scan_id=scan_id,
                )
            else:
                fetch_external.delay(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:psi",
                    provider="psi",
                    endpoint="psi",
                    params={"url": target, "strategy": "desktop"},
                    purpose="scan_psi_desktop",
                    force_refresh=True,
                    scan_id=scan_id,
                )

                fetch_external.delay(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:psi_mobile",
                    provider="psi",
                    endpoint="psi",
                    params={"url": target, "strategy": "mobile"},
                    purpose="scan_psi_mobile",
                    force_refresh=True,
                    scan_id=scan_id,
                )
        except Exception:
            # Continue even if PSI fails
            pass

        # Step 3: Get GSC data if available
        try:
            if settings.TEST_SYNC_MODE:
                fetch_external(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:gsc",
                    provider="gsc",
                    endpoint="searchanalytics",
                    params={"site": target, "dimensions": ["query", "page"]},
                    purpose="scan_gsc",
                    force_refresh=True,
                    scan_id=scan_id,
                )
            else:
                fetch_external.delay(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:gsc",
                    provider="gsc",
                    endpoint="searchanalytics",
                    params={"site": target, "dimensions": ["query", "page"]},
                    purpose="scan_gsc",
                    force_refresh=True,
                    scan_id=scan_id,
                )
        except Exception:
            # Continue even if GSC fails
            pass

        # Step 4: Get SERP data
        try:
            if settings.TEST_SYNC_MODE:
                fetch_external(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:serp",
                    provider="serp",
                    endpoint="serp",
                    params={"query": f"site:{target}", "location": "United States"},
                    purpose="scan_serp",
                    force_refresh=True,
                    scan_id=scan_id,
                )
            else:
                fetch_external.delay(
                    user_email=user_email,
                    project_id=project_id,
                    envelope_id=f"{envelope_id}:serp",
                    provider="serp",
                    endpoint="serp",
                    params={"query": f"site:{target}", "location": "United States"},
                    purpose="scan_serp",
                    force_refresh=True,
                    scan_id=scan_id,
                )
        except Exception:
            # Continue even if SERP fails
            pass

        # Step 5: Schedule aggregation after all tasks complete
        if settings.TEST_SYNC_MODE:
            try:
                publish_scan_update(
                    project_id=project_id,
                    scan_id=scan_id,
                    payload=build_scan_status_event(status="aggregating"),
                )
            except Exception:
                pass
            # Execute immediately for testing
            aggregate_scan_results(
                user_email=user_email,
                project_id=project_id,
                scan_id=scan_id,
                target_url=target,
            )
        else:
            # Use delay for production
            try:
                publish_scan_update(
                    project_id=project_id,
                    scan_id=scan_id,
                    payload=build_scan_status_event(status="aggregating"),
                )
            except Exception:
                pass
            aggregate_scan_results.apply_async(
                kwargs={
                    "user_email": user_email,
                    "project_id": project_id,
                    "scan_id": scan_id,
                    "target_url": target,
                },
                countdown=10,  # Wait 10 seconds for all tasks to complete
            )
    finally:
        # Attempt to refund any remaining portion of the orchestrator-level reservation
        try:
            if reservation is not None:
                try:
                    reservation_crud.refund_reservation(
                        db,
                        user_id=user.id if 'user' in locals() and user is not None else getattr(reservation, 'user_id', 0),
                        reservation_key=getattr(reservation, 'reservation_key', ''),
                        amount=None,
                    )
                except Exception:
                    pass
        finally:
            db.close()

@celery.task(name="orchestrator.fetch_external")
def fetch_external(
    *,
    user_email: str,
    project_id: int,
    envelope_id: str,
    provider: str,
    endpoint: str,
    params: Dict[str, Any],
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    force_refresh: bool = False,
    # Optional Scan management (Phase 2 state + Phase 1.5 manifests)
    scan_id: Optional[str] = None,
    page_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch external data via internal gateway with budgets+TTL.

    Returns a dict containing payload, ttl headers, and source_uri for downstream steps.
    """
    db = SessionLocal()
    reservation = None
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        # If scan_id provided, create a ScanResult row in 'running'
        scan_row: Optional[ScanResult] = None
        if scan_id:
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

            payload, ttl, source_uri, reservation_key = call_provider_internal(
                db,
                current_user=user,
                provider=provider,
                endpoint=endpoint,
                project_id=project_id,
                envelope_id=envelope_id,
                params=params,
                purpose=purpose,
                idempotency_key=idempotency_key,
                force_refresh=force_refresh,
            )
            # Emit a mid-progress heartbeat when scan is managed
            if scan_row is not None:
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_progress_event(progress=0.5, page_id=page_id, extra={"provider": provider}),
                    )
                except Exception:
                    pass
        except Exception:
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
            raise
        manifest_uri: Optional[str] = None
        # If managing a scan, assemble a minimal evidence manifest and mark completed
        if scan_row is not None:
            manifest = {
                "scan_id": scan_row.scan_id,
                "project_id": project_id,
                "page_id": page_id,
                "provider": provider,
                "endpoint": endpoint,
                "params": params,
                "ttl": ttl,
                "evidence": [
                    {
                        "type": "external_payload",
                        "provider": provider,
                        "endpoint": endpoint,
                        "gcs_uri": source_uri,
                    }
                ],
            }
            scan_row = write_scan_manifest_and_update(db, scan_row, manifest)
            scan_row.status = "completed"
            scan_row.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(scan_row)
            manifest_uri = scan_row.evidence_manifest_uri
            # NOTE: Do NOT publish scan-level "completed" status here.
            # Individual workers complete subtasks, but the scan is only truly complete
            # after aggregation runs. Publishing "completed" here causes the frontend
            # to fetch data before aggregation persists it, resulting in empty dashboards.

        return {
            "payload": payload,
            "ttl": ttl,
            "source_uri": source_uri,
            "reservation_key": reservation_key,
            "scan_id": scan_id,
            "page_id": page_id,
            "manifest_uri": manifest_uri,
        }
    finally:
        # Always attempt to refund any remaining amount on the orchestrator-level reservation
        try:
            if reservation is not None:
                try:
                    reservation_crud.refund_reservation(
                        db,
                        user_id=user.id if 'user' in locals() and user is not None else getattr(reservation, 'user_id', 0),
                        reservation_key=getattr(reservation, 'reservation_key', f"scan:{scan_id}"),
                        amount=None,
                    )
                except Exception:
                    pass
        finally:
            db.close()


@celery.task(name="orchestrator.start_scan")
def start_scan(
    *,
    user_email: str,
    project_id: int,
    scan_type: str,
    target: str,
    scan_id: Optional[str] = None,
) -> None:
    """High-level orchestrator to start a complete scan workflow.

    When invoked from within an asyncio event loop (e.g., anyio-based tests), and TEST_SYNC_MODE
    is enabled, offload the heavy workflow to a background thread so the caller's event loop
    is not blocked (allows SSE listeners to receive events).
    """
    scan_id = scan_id or str(uuid4())

    # Emit initial scan status (canonical) ASAP
    try:
        publish_scan_update(
            project_id=project_id,
            scan_id=scan_id,
            payload=build_scan_status_event(status="initializing"),
        )
    except Exception:
        pass

    # If we're inside an event loop and in TEST_SYNC_MODE, run workflow in background
    in_event_loop = True
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        in_event_loop = False

    if settings.TEST_SYNC_MODE and in_event_loop:
        Thread(
            target=_run_scan_workflow,
            kwargs={
                "user_email": user_email,
                "project_id": project_id,
                "scan_type": scan_type,
                "target": target,
                "scan_id": scan_id,
            },
            daemon=True,
        ).start()
        return None

    # Normal path: run synchronously
    _run_scan_workflow(
        user_email=user_email,
        project_id=project_id,
        scan_type=scan_type,
        target=target,
        scan_id=scan_id,
    )




