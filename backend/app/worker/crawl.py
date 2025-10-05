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
    store_page_facts_html,
    latest_payload_by_hash,
)
from app.services.params_hash import canonical_params as _canon_params, params_hash as _params_hash
from app.services.scans_events import publish_scan_update, build_scan_status_event, build_scan_progress_event
from app.models.crawled_page import CrawledPage
from app.services.url_canon import canonicalize
from app.services.robots import (
    is_allowed as robots_allowed,
    list_sitemaps,
    list_host_sitemap_urls,
)
from app.services.metrics import ROBOTS_DECISIONS, SCAN_PROGRESS_EVENTS, SITEMAP_URLS_PARSED, SITEMAP_PAGES_ENQUEUED
from urllib.parse import urlparse
import hashlib
import time
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.postgresql import insert as pg_insert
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
    name="crawl.fetch",
    retry_kwargs={'countdown': jittered_backoff}
)
def fetch_crawl(
    *,
    user_email: str,
    project_id: int,
    envelope_id: str,
    url: str,
    depth: int = 1,
    force_refresh: bool = False,
    purpose: Optional[str] = None,
    idempotency_key: Optional[str] = None,
    # Optional scan management
    scan_id: Optional[str] = None,
    page_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch crawl results via the internal gateway with budgets+TTL.

    Parameters
    - user_email: user identity for RBAC and budget attribution
    - project_id: target project
    - envelope_id: budget envelope identifier
    - url: starting URL to crawl
    - depth: crawl depth (stubbed)
    - force_refresh: bypass TTL cache when True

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
        # Track whether the project had any scans before this invocation
        try:
            _project_had_prior_scan = bool(
                db.query(ScanResult).filter(ScanResult.project_id == project_id).count()
            )
        except Exception:
            _project_had_prior_scan = False
        if scan_id:
            if _is_canceled():
                # Orchestration was canceled before starting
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
            # Notify orchestration that crawl worker started (best-effort)
            try:
                import asyncio
                asyncio.run(OrchestrationBridge.on_worker_start(
                    db=db,
                    scan_id=scan_row.scan_id,
                    worker_type="crawl_discovery",
                    worker_id=fetch_crawl.request.id if hasattr(fetch_crawl, 'request') else None,
                ))
            except Exception:
                pass

        params = {"url": url, "depth": int(depth)}
        # Default: if prior payload exists for the same canonical params, hint conditional reuse.
        # Guard: only if project had a prior scan to avoid global cache interference.
        try:
            if _project_had_prior_scan:
                canon = _canon_params("crawl", "crawl", params)
                ph = _params_hash(canon)
                prior = latest_payload_by_hash(
                    db, provider="crawl", endpoint="crawl", params_hash=ph
                )
                if prior is not None:
                    params["_use_conditional"] = True
        except Exception:
            # Best-effort; ignore conditional hints on error
            pass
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
            # Exponential backoff retries for transient upstream failures
            backoff_base = 0.5
            max_attempts = 3
            last_exc = None
            for attempt in range(max_attempts):
                try:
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
                        provider="crawl",
                        endpoint="crawl",
                        project_id=project_id,
                        envelope_id=envelope_id,
                        params=params,
                        purpose=purpose,
                        idempotency_key=idempotency_key,
                        force_refresh=force_refresh,
                    )
                    last_exc = None
                    break
                except Exception as e:
                    last_exc = e
                    error_msg = str(e).lower()
                    if "429" in error_msg or "rate limit" in error_msg or "too many requests" in error_msg:
                        # Rate limited, retryable
                        if attempt < max_attempts - 1:
                            time.sleep(backoff_base * (2 ** attempt))
                            continue
                        else:
                            raise RateLimited(f"Rate limited: {e}")
                    elif "503" in error_msg or "service unavailable" in error_msg:
                        # Service unavailable, retryable
                        if attempt < max_attempts - 1:
                            time.sleep(backoff_base * (2 ** attempt))
                            continue
                        else:
                            raise TransientError(f"Service unavailable: {e}")
                    elif any(code in error_msg for code in ["400", "401", "403", "404", "client error"]):
                        # Permanent error, emit SSE and raise
                        if scan_row is not None:
                            try:
                                publish_scan_update(
                                    project_id=project_id,
                                    scan_id=scan_row.scan_id,
                                    payload={
                                        "type": "error",
                                        "error": {
                                            "code": "PERMANENT_ERROR",
                                            "message": f"Crawl fetch failed: {str(e)[:200]}",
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
                        if attempt < max_attempts - 1:
                            time.sleep(backoff_base * (2 ** attempt))
                            continue
                        else:
                            raise TransientError(f"Unknown error: {e}")
            if scan_row is not None:
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_progress_event(progress=0.5, page_id=page_id),
                    )
                    try:
                        SCAN_PROGRESS_EVENTS.labels(provider="crawl").inc()
                    except Exception:
                        pass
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
        if scan_row is not None:
            # Persist crawled pages best-effort (dedupe by project_id + url_checksum)
            page_count = 0
            evidence_entries: list[dict[str, Any]] = [
                {
                    "type": "external_payload",
                    "provider": "crawl",
                    "endpoint": "crawl",
                    "gcs_uri": source_uri,
                }
            ]
            try:
                pages = (payload or {}).get("pages") or []
                now_ts = datetime.now(timezone.utc)
                if isinstance(pages, list):
                    seen_checksums = set()
                    batch_rows: list[dict[str, Any]] = []
                    batch_size = 50
                    def flush_batch():
                        if not batch_rows:
                            return
                        try:
                            table = CrawledPage.__table__
                            stmt = pg_insert(table).values(batch_rows)
                            stmt = stmt.on_conflict_do_update(
                                constraint="uq_crawled_pages_project_url",
                                set_={
                                    "http_status": stmt.excluded.http_status,
                                    "last_crawled_at": stmt.excluded.last_crawled_at,
                                    "robots_allowed": stmt.excluded.robots_allowed,
                                },
                            )
                            db.execute(stmt)
                            db.commit()
                        except Exception:
                            db.rollback()
                        finally:
                            batch_rows.clear()
                    for p in pages:
                        if not isinstance(p, dict):
                            continue
                        url_i = p.get("url")
                        if not isinstance(url_i, str) or not url_i:
                            continue
                        url_norm = canonicalize(url_i)
                        status_i = p.get("status")
                        try:
                            status_i = int(status_i) if status_i is not None else None
                        except Exception:
                            status_i = None
                        checksum = hashlib.sha1(url_norm.encode("utf-8")).hexdigest()
                        if checksum in seen_checksums:
                            continue
                        seen_checksums.add(checksum)
                        # robots.txt check
                        try:
                            allowed_local = robots_allowed(url_norm)
                        except Exception:
                            allowed_local = True
                        try:
                            ROBOTS_DECISIONS.labels(result=("allowed" if allowed_local else "disallowed")).inc()
                        except Exception:
                            pass
                        batch_rows.append({
                            "project_id": project_id,
                            "url": url_norm,
                            "url_checksum": checksum,
                            "http_status": status_i,
                            "last_crawled_at": now_ts,
                            "robots_allowed": bool(allowed_local),
                        })
                        if len(batch_rows) >= batch_size:
                            flush_batch()
                        # Persist HTML facts if available and allowed (best-effort, not batched)
                        html_str = p.get("html")
                        if bool(allowed_local) and isinstance(html_str, str) and html_str:
                            html_bytes = html_str.encode("utf-8", errors="ignore")
                            try:
                                # Compute checksum for evidence entry
                                html_sha256 = hashlib.sha256(html_bytes).hexdigest()
                                # Optional HTTP metadata
                                headers_meta = {}
                                try:
                                    headers = p.get("headers") or {}
                                    if isinstance(headers, dict):
                                        # Case-insensitive extraction
                                        lower = {str(k).lower(): v for k, v in headers.items()}
                                        if "etag" in lower:
                                            headers_meta["etag"] = lower.get("etag")
                                        if "last-modified" in lower:
                                            headers_meta["last_modified"] = lower.get("last-modified")
                                        if "content-type" in lower:
                                            headers_meta["content_type_header"] = lower.get("content-type")
                                        if "content-length" in lower:
                                            headers_meta["content_length"] = lower.get("content-length")
                                except Exception:
                                    headers_meta = {}
                                facts_uri = store_page_facts_html(
                                    project_id=project_id,
                                    page_id=page_id or 0,
                                    html_bytes=html_bytes,
                                    meta={
                                        "http_status": status_i,
                                        "url": url_norm,
                                        **headers_meta,
                                    },
                                )
                                evidence_entries.append(
                                    {
                                        "type": "facts_html",
                                        "url": url_norm,
                                        "gcs_uri": facts_uri,
                                        "checksum_sha256": html_sha256,
                                    }
                                )
                            except Exception:
                                pass
                        page_count += 1
                    # Flush remaining rows
                    flush_batch()
                if scan_row is not None:
                    try:
                        publish_scan_update(
                            project_id=project_id,
                            scan_id=scan_row.scan_id,
                            payload=build_scan_progress_event(progress=0.7, page_id=page_id),
                        )
                        try:
                            SCAN_PROGRESS_EVENTS.labels(provider="crawl").inc()
                        except Exception:
                            pass
                    except Exception:
                        pass
            except Exception:
                # Do not fail scan on crawl persistence issues
                page_count = 0
            # Discover sitemaps for the root host of the requested URL
            sitemaps = []
            sitemaps_enqueued = 0
            sitemap_urls_parsed = 0
            sitemap_pages_enqueued = 0
            try:
                sitemaps = list_sitemaps(url)
                if sitemaps:
                    evidence_entries.append(
                        {
                            "type": "sitemaps",
                            "urls": sitemaps,
                        }
                    )
                    # Best-effort enqueue of a few sitemap URLs (same host), unless current URL already seems like a sitemap
                    up = urlparse(url)
                    is_current_sitemap = (up.path or "").lower().endswith(".xml") or ("sitemap" in (up.path or "").lower())
                    if not is_current_sitemap:
                        limit = 5
                        for sm in sitemaps[:limit]:
                            try:
                                sp = urlparse(sm)
                                if sp.netloc and sp.netloc != up.netloc:
                                    continue
                                # Fire-and-forget enqueue; use derived idempotency to avoid dupes
                                try:
                                    from app.services.visited_set import mark_and_check_visited
                                    if not scan_row or mark_and_check_visited(scan_row.scan_id, sm):
                                        fetch_crawl.delay(
                                            user_email=user_email,
                                            project_id=project_id,
                                            envelope_id=envelope_id,
                                            url=sm,
                                            purpose=purpose,
                                            idempotency_key=f"{idempotency_key}:sitemap:{sitemaps_enqueued}",
                                            force_refresh=force_refresh,
                                            scan_id=scan_row.scan_id if scan_row else None,
                                            page_id=None,
                                        )
                                    sitemaps_enqueued += 1
                                except Exception:
                                    pass
                            except Exception:
                                continue
                    # Parse sitemap URLs to page-level URLs and enqueue bounded same-host crawls
                    try:
                        parsed_urls = list_host_sitemap_urls(url, per_sitemap_limit=100, overall_limit=200)
                        sitemap_urls_parsed = len(parsed_urls)
                        try:
                            SITEMAP_URLS_PARSED.labels(provider="crawl").inc(sitemap_urls_parsed)
                        except Exception:
                            pass
                        if parsed_urls:
                            # Include a small sample in evidence for traceability
                            evidence_entries.append(
                                {
                                    "type": "sitemap_urls_sample",
                                    "count": sitemap_urls_parsed,
                                    "sample": parsed_urls[:10],
                                }
                            )
                            # Enqueue up to 50 page URLs after canonicalization + robots allow and de-dupe with respect to current URL
                            enq_cap = 50
                            seen_enq = set()
                            for u in parsed_urls:
                                if len(seen_enq) >= enq_cap:
                                    break
                                try:
                                    u_canon = canonicalize(u)
                                except Exception:
                                    continue
                                if not u_canon or u_canon == canonicalize(url):
                                    continue
                                if u_canon in seen_enq:
                                    continue
                                try:
                                    if not robots_allowed(u_canon):
                                        continue
                                except Exception:
                                    pass
                                try:
                                    from app.services.visited_set import mark_and_check_visited
                                    if not scan_row or mark_and_check_visited(scan_row.scan_id, u_canon):
                                        fetch_crawl.delay(
                                            user_email=user_email,
                                            project_id=project_id,
                                            envelope_id=envelope_id,
                                            url=u_canon,
                                            purpose=purpose,
                                            idempotency_key=f"{idempotency_key}:page:{len(seen_enq)}",
                                            force_refresh=force_refresh,
                                            scan_id=scan_row.scan_id if scan_row else None,
                                            page_id=None,
                                        )
                                        seen_enq.add(u_canon)
                                except Exception:
                                    continue
                            sitemap_pages_enqueued = len(seen_enq)
                            try:
                                SITEMAP_PAGES_ENQUEUED.labels(provider="crawl").inc(sitemap_pages_enqueued)
                            except Exception:
                                pass
                    except Exception:
                        pass
            except Exception:
                pass
            if scan_row is not None:
                try:
                    publish_scan_update(
                        project_id=project_id,
                        scan_id=scan_row.scan_id,
                        payload=build_scan_progress_event(progress=0.9, page_id=page_id),
                    )
                    try:
                        SCAN_PROGRESS_EVENTS.labels(provider="crawl").inc()
                    except Exception:
                        pass
                except Exception:
                    pass
            manifest = {
                "scan_id": scan_row.scan_id,
                "project_id": project_id,
                "page_id": page_id,
                "provider": "crawl",
                "endpoint": "crawl",
                "params": params,
                "ttl": ttl,
                "evidence": evidence_entries,
                "summary": {
                    "crawled_pages": page_count,
                    "sitemaps_found": len(sitemaps),
                    "sitemaps_enqueued": sitemaps_enqueued,
                    "sitemap_urls_parsed": sitemap_urls_parsed,
                    "sitemap_pages_enqueued": sitemap_pages_enqueued,
                },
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
                worker_type="crawl_discovery",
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
                worker_type="crawl_discovery",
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
                worker_type="crawl_discovery",
                error=e,
                error_details={"message": str(e)},
                retryable=True,
            ))
        except Exception:
            pass
        raise
    finally:
        db.close()




