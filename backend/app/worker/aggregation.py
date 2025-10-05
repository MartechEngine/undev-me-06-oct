from __future__ import annotations

import json
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from urllib.parse import urlparse
import math

from .celery import celery
from celery import group
from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.core.config import settings
from app.models.scan_result import ScanResult
from app.models.crawled_page import CrawledPage
from app.services.scans_events import publish_scan_update, build_scan_status_event, build_scan_progress_event
from app.services.score_aggregation import compute_dcs, aggregate_pillar_scores
from app.services.gateway_service import call_provider_internal
from app.services.scan_history import create_scan_history_entry
from app.services.evidence_mapping_service import map_evidence
from app.crud import scan_issue as crud_scan_issue
from app.models.scan_issue import ScanIssue
from app.schemas.dcs_results import Issue as IssueSchema, IssueSeverity, FreshnessState
from app.models.content_analysis import ContentAnalysis, ContentPage
from app.core.config import settings
from app.services.vertex_ai_service import VertexAIService
from app.crud import scan_result as scan_result_crud
from app.crud import scan_orchestration as scan_crud
from app.services.params_hash import canonical_params as _canon_params2, params_hash as _params_hash2
from app.services.data_banks import latest_payload_by_hash as _latest_by_hash, read_json_from_uri as _read_uri
from app.services.data_banks import store_page_facts_json as _store_facts_json
from app.services.ttl_policy import is_fresh as _ttl_is_fresh, now_utc as _now_utc
from app.core.logging import get_logger
from celery.exceptions import SoftTimeLimitExceeded
from app.services.formula_runner import fill_missing_rule_scores
from app.services.rule_catalog import get_rule_catalog
from app.services.orchestration_bridge import OrchestrationBridge

logger = get_logger(__name__)


# PERFORMANCE FIX 2025-09-30: Reduced timeout from 15min/20min to 5min/10min
@celery.task(name="aggregation.aggregate_scan_results", soft_time_limit=300, time_limit=600)
def aggregate_scan_results(
    *,
    user_email: str,
    project_id: int,
    scan_id: str,
    target_url: str,
) -> Dict[str, Any]:
    """Aggregate worker outputs into scan results with progress events.

    Merges data from:
    - Crawled pages (from crawl worker)
    - PSI payloads (from pagespeed worker)
    - GSC snapshots (from gsc worker)
    - DataForSEO SERP data (from serp worker)

    Emits SSE events for STAGE_CHANGED and periodic SCAN_PROGRESS.
    """
    db = SessionLocal()
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        # Notify orchestration that aggregation worker started
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_start(
                db=db,
                scan_id=scan_id,
                worker_type="aggregation",
                worker_id=aggregate_scan_results.request.id if hasattr(aggregate_scan_results, 'request') else None
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of worker start: {e}")

        # Cancellation helper (best-effort): check if orchestration was canceled
        def _is_canceled() -> bool:
            try:
                orch = scan_crud.get_orchestration_by_scan_id(db, scan_id)
                return bool(orch and str(getattr(orch, "current_stage", "")).upper() == "CANCELED")
            except Exception:
                return False

        # Emit stage change to aggregating
        try:
            publish_scan_update(
                project_id=project_id,
                scan_id=scan_id,
                payload={
                    "type": "stage_changed",
                    "stage": "aggregating",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
        except Exception:
            pass

        # Allow cancellation before heavy work
        if _is_canceled():
            result = {"scan_id": scan_id, "status": "canceled", "scores": {}, "stats": {}}
            # Notify orchestration of cancellation
            try:
                import asyncio
                asyncio.run(OrchestrationBridge.on_worker_fail(
                    db=db,
                    scan_id=scan_id,
                    worker_type="aggregation",
                    error=Exception("Scan canceled"),
                    error_details={"reason": "canceled_before_start"},
                    retryable=False
                ))
            except Exception:
                pass
            return result

        # Get crawled pages for this project (CrawledPage has no scan_id field)
        crawled_pages = db.query(CrawledPage).filter(
            CrawledPage.project_id == project_id,
        ).all()

        total_pages = len(crawled_pages)
        processed_pages = 0

        # Initialize aggregates
        aggregates = ScanAggregates()

        # Determine PSI sampling strategy: homepage + top-N sample from orchestration.scan_config
        psi_selected_urls: set[str] = set()
        psi_sample_size: int = 0
        psi_sampling_strategy = "homepage_plus_topN"
        scan_type = "standard"  # default
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            if orchestration:
                # Read scan_type from orchestration, not scan_config
                scan_type = orchestration.scan_type.lower() if orchestration.scan_type else "standard"
            cfg = (orchestration.scan_config or {}) if orchestration else {}
            
            # PHASE 2: Dynamic PSI sample size based on scan type
            if scan_type == "quick":
                psi_sample_size = int(cfg.get("psi_sample_size", settings.PSI_SAMPLE_SIZE_QUICK))
            elif scan_type == "deep":
                psi_sample_size = int(cfg.get("psi_sample_size", settings.PSI_SAMPLE_SIZE_DEEP))
            else:  # standard
                psi_sample_size = int(cfg.get("psi_sample_size", settings.PSI_SAMPLE_SIZE_STANDARD))
        except Exception:
            psi_sample_size = settings.PSI_SAMPLE_SIZE_STANDARD

        if total_pages > 0 and psi_sample_size > 0:
            # Rank pages: prefer homepage, then pages with structured data/title, then by shorter path
            def _is_home(url: str) -> int:
                try:
                    up = urlparse(url)
                    return 0 if (up.path or "/").strip() in ("", "/") else 1
                except Exception:
                    return 1

            def _rank_key(p: CrawledPage):
                return (
                    _is_home(p.url),
                    0 if bool(getattr(p, "has_structured_data", False)) else 1,
                    0 if bool(getattr(p, "title", None)) else 1,
                    len(p.url or ""),
                )

            sorted_pages = sorted(crawled_pages, key=_rank_key)
            # Always include first (homepage/canonical)
            selected = []
            for pg in sorted_pages:
                if pg.url not in psi_selected_urls:
                    selected.append(pg.url)
                    psi_selected_urls.add(pg.url)
                if len(selected) >= max(1, psi_sample_size):
                    break
        else:
            psi_selected_urls = set()

        # Process each crawled page (merge page data)
        for page in crawled_pages:
            if _is_canceled():
                return {"scan_id": scan_id, "status": "canceled", "scores": {}, "stats": {"pages_processed": processed_pages}}
            processed_pages += 1
            aggregates.merge_crawled_page(page)

        # PHASE 2: Parallel PSI processing for selected URLs
        if psi_selected_urls:
            try:
                # Check cache first for all URLs
                psi_cache_hits = {}
                psi_urls_to_fetch = []
                
                for url in psi_selected_urls:
                    try:
                        canon = _canon_params2("psi", "psi", {"url": url})
                        ph = _params_hash2(canon)
                        row = _latest_by_hash(db, provider="psi", endpoint="psi", params_hash=ph)
                        if row is not None and _ttl_is_fresh(row.ttl_expires_at, now=_now_utc()):
                            cached = _read_uri(row.gcs_uri)
                            if cached:
                                psi_cache_hits[url] = cached
                            else:
                                psi_urls_to_fetch.append(url)
                        else:
                            psi_urls_to_fetch.append(url)
                    except Exception:
                        psi_urls_to_fetch.append(url)
                
                # Merge cached results immediately
                for url, payload in psi_cache_hits.items():
                    try:
                        aggregates.merge_psi_data(url, payload)
                    except Exception:
                        pass
                
                # DISABLED: Parallel PSI execution causes Celery deadlock
                # Cannot call result.get() within a Celery task
                # Using cached data only for now - parallel execution will be implemented
                # via orchestration subtasks in a future phase
                if psi_urls_to_fetch:
                    logger.info(f"Skipping parallel PSI for {len(psi_urls_to_fetch)} URLs, using cached data only")
            except Exception as e:
                # Fallback: continue without PSI data
                logger.error(f"PSI processing failed: {str(e)[:180]}")
                pass

        # PERFORMANCE FIX 2025-09-30: Temporarily disabled per-page GSC calls
        # TODO: Replace with single domain-level GSC call in Phase 3
        
        # PERFORMANCE FIX 2025-09-30: Temporarily disabled per-page SERP calls
        # TODO: Replace with batched SERP calls for top keywords in Phase 3
        
        # Emit final progress
        try:
            publish_scan_update(
                project_id=project_id,
                scan_id=scan_id,
                payload=build_scan_progress_event(
                    progress=1.0,
                    extra={
                        "stage": "aggregating",
                        "processed_pages": processed_pages,
                        "total_pages": total_pages,
                        "psi_processed": len(psi_selected_urls) if psi_selected_urls else 0
                    }
                )
            )
        except Exception:
            pass

        # Compute final scores
        # Build analyzer_results first, then compute DCS and pillar scores
        # Content length (average word count) from ContentPage if available
        try:
            rows = (
                db.query(ContentPage.word_count)
                .join(ContentAnalysis, ContentPage.analysis_id == ContentAnalysis.id)
                .filter(ContentAnalysis.project_id == project_id)
                .filter(ContentPage.word_count != None)
                .all()
            )
            if rows:
                avg_wc = sum(int(r[0] or 0) for r in rows) / max(1, len(rows))
                aggregates.overall_stats["avg_content_length"] = float(avg_wc)
        except Exception:
            pass

        analyzer_results = aggregates._to_analyzer_results()
        # Fill any missing analyzer rule scores using catalog formulas and aggregated context
        try:
            context = aggregates.build_formula_context()
            fill_missing_rule_scores(analyzer_results, context=context, catalog=get_rule_catalog())
        except Exception:
            pass
        dcs_result = compute_dcs(analyzer_results)
        pillar_scores = aggregate_pillar_scores(dcs_result)

        scores = {
            "overall": dcs_result["dcs"],
            "pillars": pillar_scores,
        }
        stats = aggregates.compute_stats()
        # Persist catalog metadata for determinism/debug
        try:
            stats["catalog_version"] = dcs_result.get("catalog_version")
            stats["catalog_checksum"] = dcs_result.get("catalog_checksum")
        except Exception:
            pass

        # Record PSI sampling metadata for FE and auditing
        try:
            stats["psi_sampling"] = {
                "strategy": psi_sampling_strategy,
                "sample_size": (len(psi_selected_urls) if psi_selected_urls else 0),
                "total_pages": total_pages,
            }
        except Exception:
            pass

        # Optional: compute LLM-readiness rubric for homepage + sampled pages
        # DISABLED: LLM calls are blocking aggregation (40+ seconds per call)
        # Will be moved to a separate AI enrichment worker in future phase
        try:
            if getattr(settings, "USE_VERTEX_AI_ENRICHMENT", False):
                # Use heuristic-only version for now
                stats["llm_readiness"] = aggregates.compute_llm_readiness_heuristic()
        except Exception:
            # Heuristic fallback is handled inside; ignore outer failures
            pass

        # Map analyzer results to virtual issues/artifacts for downstream consumption
        try:
            issues, artifacts = map_evidence(analyzer_results)
            stats["virtual_issues"] = issues
            if artifacts:
                stats["artifacts"] = artifacts
            # Persist a minimal set of issues to DB to power virtualized issues tables
            # Idempotency: avoid duplicates by (scan_id, project_id, issue_name)
            for i in (issues or []):
                try:
                    name = str(i.get("name") or i.get("id") or "Analyzer Issue")
                    exists = (
                        db.query(ScanIssue)
                        .filter(ScanIssue.scan_id == scan_id, ScanIssue.project_id == project_id, ScanIssue.issue_name == name)
                        .first()
                    )
                    if exists:
                        continue
                    sev_str = str(i.get("severity", "medium")).lower()
                    try:
                        sev = IssueSeverity(sev_str)
                    except Exception:
                        sev = IssueSeverity.MEDIUM
                    issue_schema = IssueSchema(
                        id=name,
                        name=name,
                        pillar=str(i.get("pillar") or "unknown"),
                        severity=sev,
                        freshness_state=FreshnessState.FRESH,
                        affected_pages_count=int(i.get("affected_pages_count") or 0),
                        key_metrics=[],
                        description=str(i.get("description") or "High analyzer score"),
                        why_it_matters="Automatically mapped from analyzer results",
                        how_calculated="Derived from analyzer rule score",
                        example_pages=[],
                        suggested_actions=i.get("suggested_actions") or [],
                        estimated_impact=None,
                        effort_level=None,
                    )
                    crud_scan_issue.create_scan_issue(db, issue_in=issue_schema, scan_id=scan_id, project_id=project_id)
                    # Persist lightweight artifact metadata for evidence modals
                    try:
                        orch = scan_crud.get_orchestration_by_scan_id(db, scan_id)
                        if orch:
                            # Persist lightweight JSON content and use returned URI for artifact storage
                            summary_uri = _store_facts_json(
                                project_id=project_id,
                                page_id=0,
                                data={
                                    "issue_id": name,
                                    "pillar": issue_schema.pillar,
                                    "severity": sev.value,
                                    "affected_pages_count": issue_schema.affected_pages_count,
                                    "why_it_matters": issue_schema.why_it_matters,
                                },
                                meta={"source": "virtual_issue", "kind": "summary"},
                            )
                            scan_crud.create_artifact(
                                db,
                                orchestration_id=orch.id,
                                artifact_type="issue",
                                artifact_name=f"{name}_summary",
                                artifact_key=f"issue:{name}:summary",
                                storage_uri=summary_uri,
                                artifact_metadata={"pillar": issue_schema.pillar, "severity": sev.value},
                                tags=[name],
                            )
                            details_uri = _store_facts_json(
                                project_id=project_id,
                                page_id=0,
                                data={"issue": i},
                                meta={"source": "virtual_issue", "kind": "details"},
                            )
                            scan_crud.create_artifact(
                                db,
                                orchestration_id=orch.id,
                                artifact_type="issue",
                                artifact_name=f"{name}_details",
                                artifact_key=f"issue:{name}:details",
                                storage_uri=details_uri,
                                artifact_metadata={"pillar": issue_schema.pillar, "severity": sev.value},
                                tags=[name],
                            )
                    except Exception:
                        pass
                except Exception:
                    # Continue on individual persistence errors
                    continue
        except Exception:
            pass

        # CRITICAL FIX: Validate analyzer_results before persisting
        # If analyzer_results is empty, mark scan as failed instead of completed
        if not analyzer_results or not isinstance(analyzer_results, dict) or len(analyzer_results) == 0:
            logger.error(
                f"Aggregation failed for scan {scan_id}: analyzer_results is empty",
                extra={
                    "scan_id": scan_id,
                    "project_id": project_id,
                    "analyzer_results_type": type(analyzer_results).__name__,
                    "analyzer_results_len": len(analyzer_results) if isinstance(analyzer_results, dict) else 0,
                }
            )
            # Mark scan as failed with diagnostic info
            scan_result = scan_result_crud.update_scan_result(
                db=db,
                scan_id=scan_id,
                project_id=project_id,
                scores_json={"error": "No analyzer results generated"},
                metrics_json={"error": "aggregation_failed", "reason": "empty_analyzer_results"},
                status="failed"
            )
            # Notify orchestration of failure
            try:
                asyncio.run(OrchestrationBridge.on_worker_fail(
                    db=db,
                    scan_id=scan_id,
                    worker_type="aggregation",
                    error_message="No analyzer results generated - scan produced no data",
                ))
            except Exception as bridge_err:
                logger.warning(f"Failed to notify orchestration of aggregation failure: {bridge_err}")
            return {
                "status": "failed",
                "scan_id": scan_id,
                "error": "No analyzer results generated",
            }

        # Validate stats has required fields
        if not stats or not isinstance(stats, dict):
            logger.warning(
                f"Stats dict is empty or invalid for scan {scan_id}, using defaults",
                extra={"scan_id": scan_id, "stats_type": type(stats).__name__}
            )
            stats = {
                "credits_spent": 0,
                "credits_saved": 0,
                "api_calls_made": 0,
                "cache_hits": 0,
                "total_issues": 0,
                "critical_issues": 0,
                "pages_analyzed": 0,
            }

        logger.info(
            f"Persisting scan results for {scan_id}",
            extra={
                "scan_id": scan_id,
                "analyzer_results_count": len(analyzer_results),
                "stats_keys": list(stats.keys()),
            }
        )

        # Update scan result
        scan_result = scan_result_crud.update_scan_result(
            db=db,
            scan_id=scan_id,
            project_id=project_id,
            # Persist analyzer_results so downstream summary endpoint can recompute DCS deterministically
            scores_json=analyzer_results,
            metrics_json=stats,
            status="completed"
        )

        # CRITICAL FIX: Verify data in the returned scan_result object
        # The update_scan_result function already commits and refreshes the row
        # We should verify the returned object directly instead of re-querying
        try:
            # Verify the returned scan_result object has data
            has_scores = isinstance(scan_result.scores_json, dict) and len(scan_result.scores_json) > 0
            has_metrics = isinstance(scan_result.metrics_json, dict) and len(scan_result.metrics_json) > 0
            
            if not has_scores or not has_metrics:
                logger.error(
                    f"CRITICAL: Scan result object has empty data after update_scan_result for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "project_id": project_id,
                        "row_id": scan_result.id,
                        "has_scores": has_scores,
                        "has_metrics": has_metrics,
                        "scores_len": len(scan_result.scores_json) if isinstance(scan_result.scores_json, dict) else 0,
                        "metrics_len": len(scan_result.metrics_json) if isinstance(scan_result.metrics_json, dict) else 0,
                        "analyzer_results_len": len(analyzer_results),
                        "stats_len": len(stats),
                    }
                )
                raise Exception("Scan result object has empty data after update")
            
            logger.info(
                f"Scan result verification passed for {scan_id}",
                extra={
                    "scan_id": scan_id,
                    "row_id": scan_result.id,
                    "scores_count": len(scan_result.scores_json),
                    "metrics_count": len(scan_result.metrics_json),
                    "status": scan_result.status,
                }
            )
        except Exception as verify_err:
            logger.error(
                f"Scan result verification failed for {scan_id}: {verify_err}",
                exc_info=verify_err,
                extra={"scan_id": scan_id, "project_id": project_id}
            )
            # Mark scan as failed since data wasn't properly persisted
            try:
                scan_result_crud.update_scan_result(
                    db=db,
                    scan_id=scan_id,
                    project_id=project_id,
                    scores_json={"error": "persistence_verification_failed"},
                    metrics_json={"error": "persistence_verification_failed", "original_error": str(verify_err)},
                    status="failed"
                )
            except Exception:
                pass
            
            # Notify orchestration of failure
            try:
                asyncio.run(OrchestrationBridge.on_worker_fail(
                    db=db,
                    scan_id=scan_id,
                    worker_type="aggregation",
                    error_message=f"Data persistence verification failed: {str(verify_err)}",
                ))
            except Exception:
                pass
            
            return {
                "status": "failed",
                "scan_id": scan_id,
                "error": f"Persistence verification failed: {str(verify_err)}",
            }

        # Create historical data entry for dashboard trends (Phase 5.0)
        try:
            # dcs_result and pillar_scores computed above
            
            # Extract issue counts from per-rule scores in dcs_result (score in [0,1], higher = worse)
            per_rule_scores = [r.get("score", 0.0) for r in dcs_result.get("per_rule", [])]
            issue_counts = {
                "total": sum(1 for v in per_rule_scores if v > 0.5),
                "critical": sum(1 for v in per_rule_scores if v > 0.8),
                "high": sum(1 for v in per_rule_scores if v > 0.6),
                "medium": sum(1 for v in per_rule_scores if v > 0.4),
                "low": sum(1 for v in per_rule_scores if v > 0.2),
            }
            
            # Mock cost and freshness data (will be real when integrated)
            cost_summary = {
                "credits_spent": stats.get("credits_spent", 25),
                "credits_saved": stats.get("credits_saved", 15),
                "api_calls_made": stats.get("api_calls_made", 8),
                "cache_hits": stats.get("cache_hits", 5)
            }
            
            freshness_summary = {
                "fresh_percent": 75.0,
                "stale_percent": 15.0,
                "degraded_percent": 8.0,
                "unavailable_percent": 2.0
            }
            
            create_scan_history_entry(
                db=db,
                project_id=project_id,
                scan_id=scan_id,
                scan_type=scan_type,  # PHASE 2: Use actual scan type
                dcs_result=dcs_result,
                pillar_scores=pillar_scores,
                issue_counts=issue_counts,
                cost_summary=cost_summary,
                freshness_summary=freshness_summary,
                pages_analyzed=stats.get("total_pages", 0)
            )
        except Exception as e:
            # Don't fail the scan if history creation fails
            logger.error(
                "Failed to create scan history entry",
                exc_info=e,
                project_id=project_id,
                scan_id=scan_id
            )

        # Emit completion event
        try:
            publish_scan_update(
                project_id=project_id,
                scan_id=scan_id,
                payload={
                    "type": "stage_changed",
                    "stage": "completed",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "scores": scores,
                    "stats": stats
                }
            )
        except Exception:
            pass

        result = {
            "scan_id": scan_id,
            "status": "completed",
            "scores": scores,
            "stats": stats,
            "pages_processed": total_pages
        }

        # Notify orchestration that aggregation completed
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_complete(
                db=db,
                scan_id=scan_id,
                worker_type="aggregation",
                results=result,
                credits_consumed=stats.get("credits_spent", 0),
                api_calls_made=stats.get("api_calls_made", 0)
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of worker completion: {e}")

        return result

    except SoftTimeLimitExceeded as e:
        # Graceful cancel on soft time limit
        try:
            # Mark orchestration canceled if available
            try:
                orch = scan_crud.get_orchestration_by_scan_id(db, scan_id)
                if orch:
                    scan_crud.update_orchestration_stage(db, orch.id, "CANCELED", previous_stage="AGGREGATING")
            except Exception:
                pass
            # Update scan result as canceled
            try:
                scan_result_crud.update_scan_result(
                    db=db,
                    scan_id=scan_id,
                    project_id=project_id,
                    scores_json={},
                    metrics_json={"error": "soft_time_limit_exceeded"},
                    status="canceled",
                )
            except Exception:
                pass
            # Emit canceled event
            try:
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
        finally:
            return {"scan_id": scan_id, "status": "canceled", "scores": {}, "stats": {}}
    finally:
        db.close()


class ScanAggregates:
    """Aggregates data from multiple sources into final scan results."""

    def __init__(self):
        self.pages = {}
        self.psi_data = {}
        self.gsc_data = {}
        self.serp_data = {}
        self.overall_stats = {
            "total_pages": 0,
            "crawlable_pages": 0,
            "indexable_pages": 0,
            "pages_with_issues": 0,
            "avg_page_size": 0,
            "total_internal_links": 0,
            "total_external_links": 0
        }

    def merge_crawled_page(self, page: CrawledPage):
        """Merge crawled page data using available fields from CrawledPage model."""
        page_data = {
            "url": page.url,
            "status_code": page.http_status,
            "robots_allowed": bool(getattr(page, "robots_allowed", True)),
            "last_crawled": page.last_crawled_at.isoformat() if getattr(page, "last_crawled_at", None) else None,
            # Optional fields with safe defaults
            "title": getattr(page, "title", None),
            "meta_description": getattr(page, "meta_description", None),
            "has_structured_data": bool(getattr(page, "has_structured_data", False)),
        }

        self.pages[page.url] = page_data

        # Update overall stats
        self.overall_stats["total_pages"] += 1
        if page.http_status and page.http_status < 400:
            self.overall_stats["crawlable_pages"] += 1

    def merge_psi_data(self, url: str, payload: Dict[str, Any]):
        """Merge PageSpeed Insights data."""
        if "lighthouseResult" in payload:
            # Standard PSI v5 Web API shape
            lighthouse = payload["lighthouseResult"]
            categories = lighthouse.get("categories", {})
            audits = lighthouse.get("audits", {})

            self.psi_data[url] = {
                "performance_score": categories.get("performance", {}).get("score", 0) * 100,
                "accessibility_score": categories.get("accessibility", {}).get("score", 0) * 100,
                "best_practices_score": categories.get("best-practices", {}).get("score", 0) * 100,
                "seo_score": categories.get("seo", {}).get("score", 0) * 100,
                # Approximate mobile friendliness from viewport and tap-targets audits (0..1)
                "mobile_friendly_score": (
                    ((audits.get("viewport", {}) or {}).get("score", 0)) + ((audits.get("tap-targets", {}) or {}).get("score", 0))
                ) / 2.0,
                "pwa_score": categories.get("pwa", {}).get("score", 0) * 100,
                "fcp": self._extract_metric(lighthouse, "first-contentful-paint"),
                "lcp": self._extract_metric(lighthouse, "largest-contentful-paint"),
                "cls": self._extract_metric(lighthouse, "cumulative-layout-shift"),
                "fid": self._extract_metric(lighthouse, "max-potential-fid"),
                "ttfb": self._extract_metric(lighthouse, "server-response-time"),
            }
        elif "lighthouse" in payload:
            # Adapter-simplified PSI shape (e.g., from pagespeed.fetch):
            # { "lighthouse": { "performance": 0.91, "accessibility": 0.98, "best_practices": 0.93, "seo": 0.88 } }
            lh = payload.get("lighthouse", {}) or {}
            self.psi_data[url] = {
                "performance_score": float(lh.get("performance", 0.0)) * 100.0,
                "accessibility_score": float(lh.get("accessibility", 0.0)) * 100.0,
                "best_practices_score": float(lh.get("best_practices", 0.0)) * 100.0,
                "seo_score": float(lh.get("seo", 0.0)) * 100.0,
                # No detailed audits in this shape; leave mobile/pwa/time metrics unspecified
                "mobile_friendly_score": None,
                "pwa_score": None,
                "fcp": None,
                "lcp": None,
                "cls": None,
                "fid": None,
                "ttfb": None,
            }
        else:
            # Fallback: try to read category-like fields directly at payload root
            categories = payload.get("categories", {}) if isinstance(payload, dict) else {}
            audits = payload.get("audits", {}) if isinstance(payload, dict) else {}
            if categories:
                self.psi_data[url] = {
                    "performance_score": categories.get("performance", {}).get("score", 0) * 100,
                    "accessibility_score": categories.get("accessibility", {}).get("score", 0) * 100,
                    "best_practices_score": categories.get("best-practices", {}).get("score", 0) * 100,
                    "seo_score": categories.get("seo", {}).get("score", 0) * 100,
                    "mobile_friendly_score": (
                        ((audits.get("viewport", {}) or {}).get("score", 0)) + ((audits.get("tap-targets", {}) or {}).get("score", 0))
                    ) / 2.0,
                    "pwa_score": categories.get("pwa", {}).get("score", 0) * 100,
                    "fcp": None,
                    "lcp": None,
                    "cls": None,
                    "fid": None,
                    "ttfb": None,
                }

    def merge_gsc_data(self, url: str, payload: Dict[str, Any]):
        """Merge Google Search Console data."""
        if "rows" in payload:
            for row in payload["rows"]:
                if row.get("keys", [None])[0] == url:
                    self.gsc_data[url] = {
                        "clicks": row.get("clicks", 0),
                        "impressions": row.get("impressions", 0),
                        "ctr": row.get("ctr", 0),
                        "position": row.get("position", 0)
                    }
                    break

    def merge_serp_data(self, url: str, payload: Dict[str, Any]):
        """Merge DataForSEO SERP data."""
        if "result" in payload and len(payload["result"]) > 0:
            organic_results = payload["result"][0].get("organic", [])
            for result in organic_results:
                if result.get("url") == url:
                    self.serp_data[url] = {
                        "position": result.get("position", 0),
                        "title": result.get("title", ""),
                        "description": result.get("description", ""),
                        "domain_authority": result.get("domain_authority", 0),
                        "backlinks": result.get("backlinks", 0),
                        "rank": result.get("rank", 0)
                    }
                    break

    def _extract_metric(self, lighthouse: Dict[str, Any], metric_id: str) -> Optional[float]:
        """Extract numeric metric value from PSI lighthouse result."""
        audits = lighthouse.get("audits", {})
        audit = audits.get(metric_id, {})
        if "numericValue" in audit:
            # PSI returns numericValue in milliseconds for time-based audits.
            # Convert to seconds for known time metrics; keep unitless metrics (e.g., CLS) as-is.
            ms_based_ids = [
                "first-contentful-paint",
                "largest-contentful-paint",
                "max-potential-fid",
                "server-response-time",
            ]
            return audit["numericValue"] / 1000 if metric_id in ms_based_ids else audit["numericValue"]
        return None

    def compute_scores(self) -> Dict[str, Any]:
        """Compute final DCS scores using rule-based aggregation."""
        # Convert self data to analyzer_results format
        analyzer_results = self._to_analyzer_results()

        # Use new score aggregation
        dcs_result = compute_dcs(analyzer_results)

        # Convert to pillar scores
        pillar_scores = aggregate_pillar_scores(dcs_result)

        return {
            "overall": dcs_result["dcs"],
            "pillars": pillar_scores
        }

    def _to_analyzer_results(self) -> Dict[str, Any]:
        """Convert internal data to analyzer results format."""
        results = {}

        # Technical pillar rules
        if self.pages:
            crawlable_ratio = self.overall_stats["crawlable_pages"] / self.overall_stats["total_pages"]
            results["crawlable_pages"] = {"score": 1.0 - crawlable_ratio}  # 0=good, 1=bad

        if self.psi_data:
            avg_performance = sum(d.get("performance_score", 0) for d in self.psi_data.values()) / len(self.psi_data)
            results["performance_score"] = {"score": 1.0 - (avg_performance / 100.0)}

        # Content pillar rules
        if self.pages:
            pages_with_title = sum(1 for p in self.pages.values() if p.get("title"))
            title_ratio = pages_with_title / len(self.pages)
            results["title_presence"] = {"score": 1.0 - title_ratio}

            pages_with_meta = sum(1 for p in self.pages.values() if p.get("meta_description"))
            meta_ratio = pages_with_meta / len(self.pages)
            results["meta_description"] = {"score": 1.0 - meta_ratio}

        # Content length analyzer (average word count across analyzed content pages)
        try:
            avg_len_val = self.overall_stats.get("avg_content_length")
            if avg_len_val is not None:
                avg_len = float(avg_len_val)
                if avg_len > 0:
                    # Normalize: min(1.0, avg_len/1000). We use lower-is-better (badness), so invert.
                    results["content_length"] = {"score": 1.0 - min(1.0, (avg_len / 1000.0))}
        except Exception:
            # Safe to ignore; rule will be skipped by scorer if missing
            pass

        # Authority pillar rules
        if self.gsc_data:
            avg_position = sum(d.get("position", 0) for d in self.gsc_data.values()) / len(self.gsc_data)
            results["serp_position"] = {"score": min(1.0, avg_position / 100.0)}  # Higher position = worse score
            # Implement gsc_clicks analyzer: more clicks is better => lower score
            total_clicks = sum(d.get("clicks", 0) for d in self.gsc_data.values())
            # Catalog formula was min(100, total_clicks/100); our score is in 0..1 where lower is better
            results["gsc_clicks"] = {"score": 1.0 - min(1.0, (total_clicks / 100.0))}

        if self.serp_data:
            positions = [d.get("position", 0) for d in self.serp_data.values()]
            if positions:
                avg_pos = sum(positions) / len(positions)
                results["serp_position"] = {"score": min(1.0, avg_pos / 100.0)}
            # Implement backlinks analyzer using SERP backlinks counts if present
            bl_values = [d.get("backlinks", 0) for d in self.serp_data.values() if d.get("backlinks", 0) > 0]
            if bl_values:
                avg_bl = sum(bl_values) / len(bl_values)
                # Catalog formula min(100, backlinks_count/10) -> normalize to 0..1, lower = better
                # Approximate: min(1.0, avg_bl/1000.0)
                results["backlinks"] = {"score": 1.0 - min(1.0, (avg_bl / 1000.0))}

        # Experience pillar rules
        if self.psi_data:
            avg_accessibility = sum(d.get("accessibility_score", 0) for d in self.psi_data.values()) / len(self.psi_data)
            results["accessibility"] = {"score": 1.0 - (avg_accessibility / 100.0)}

            avg_best_practices = sum(d.get("best_practices_score", 0) for d in self.psi_data.values()) / len(self.psi_data)
            results["best_practices"] = {"score": 1.0 - (avg_best_practices / 100.0)}

        # Technical/mobile-friendly rule approximation from PSI audits
        if self.psi_data:
            mf_values = [float(d.get("mobile_friendly_score", 0)) for d in self.psi_data.values() if d.get("mobile_friendly_score") is not None]
            if mf_values:
                avg_mf = sum(mf_values) / len(mf_values)
                # Our rule score is 0..1 where lower is better; PSI audit scores are 0..1 where higher is better
                results["mobile_friendly"] = {"score": 1.0 - max(0.0, min(1.0, avg_mf))}

        # Schema pillar rules
        if self.pages:
            schema_ratio = sum(1 for p in self.pages.values() if p.get("has_structured_data", False)) / len(self.pages)
            results["structured_data"] = {"score": 1.0 - schema_ratio}

        return results

    def compute_stats(self) -> Dict[str, Any]:
        """Compute statistical summary."""
        stats = self.overall_stats.copy()

        # Add PSI stats
        if self.psi_data:
            psi_scores = [data["performance_score"] for data in self.psi_data.values()]
            stats["avg_performance_score"] = sum(psi_scores) / len(psi_scores)
            stats["psi_pages_count"] = len(self.psi_data)

        # Add GSC stats
        if self.gsc_data:
            gsc_clicks = sum(data["clicks"] for data in self.gsc_data.values())
            gsc_impressions = sum(data["impressions"] for data in self.gsc_data.values())
            stats["gsc_total_clicks"] = gsc_clicks
            stats["gsc_total_impressions"] = gsc_impressions
            stats["gsc_avg_ctr"] = (gsc_clicks / gsc_impressions * 100) if gsc_impressions > 0 else 0
            stats["gsc_pages_count"] = len(self.gsc_data)

        # Add SERP stats
        if self.serp_data:
            serp_positions = [data["position"] for data in self.serp_data.values() if data["position"] > 0]
            if serp_positions:
                stats["avg_serp_position"] = sum(serp_positions) / len(serp_positions)
            stats["serp_pages_count"] = len(self.serp_data)

        # Schema coverage ratio across pages
        try:
            if self.pages:
                total = len(self.pages)
                covered = sum(1 for p in self.pages.values() if bool(p.get("has_structured_data", False)))
                stats["schema_coverage"] = (covered / total) if total > 0 else 0.0
        except Exception:
            pass

        # Content clusters summary - DISABLED: Blocking LLM calls
        # Will be moved to separate AI enrichment worker
        try:
            stats["content_clusters"] = {"cluster_count": 0, "top_clusters": []}
        except Exception:
            pass

        # E-E-A-T extraction summary - DISABLED: Blocking LLM calls
        # Using fast heuristic version only
        try:
            eeat = self.compute_e_e_a_t_heuristic()
            if isinstance(eeat, dict) and eeat.get("summary") is not None:
                stats["e_e_a_t"] = eeat
        except Exception:
            pass

        # FAQ/snippet recommendations - DISABLED: Blocking LLM calls
        # Using fast heuristic version only
        try:
            faq = self.compute_faq_snippets_heuristic()
            if isinstance(faq, dict) and faq.get("recommendations") is not None:
                stats["faq_recommendations"] = faq
        except Exception:
            pass

        return stats

    def build_formula_context(self) -> Dict[str, Any]:
        """Build a numeric context for catalog formulas (0..100 scale variables).

        Provides variables referenced by formulas in `dcs_rules.yaml`, falling back to 0.
        """
        ctx: Dict[str, Any] = {}
        total_pages = int(self.overall_stats.get("total_pages", 0) or 0)
        ctx["total_pages"] = float(total_pages)

        # Title/meta counts from merged pages
        pages_with_title = sum(1 for p in self.pages.values() if p.get("title")) if self.pages else 0
        pages_with_meta = sum(1 for p in self.pages.values() if p.get("meta_description")) if self.pages else 0
        pages_with_schema = sum(1 for p in self.pages.values() if bool(p.get("has_structured_data"))) if self.pages else 0
        ctx["pages_with_title"] = float(pages_with_title)
        ctx["pages_with_meta"] = float(pages_with_meta)
        ctx["pages_with_schema"] = float(pages_with_schema)

        # Avg content length (words) already computed into overall_stats where available
        avg_len = float(self.overall_stats.get("avg_content_length") or 0.0)
        ctx["avg_content_length"] = avg_len

        # PSI mobile friendliness (0..1) -> 0..100 scale
        if self.psi_data:
            mf_vals = [float(d.get("mobile_friendly_score", 0)) for d in self.psi_data.values() if d.get("mobile_friendly_score") is not None]
            if mf_vals:
                ctx["psi_mobile_score"] = float(sum(mf_vals) / len(mf_vals) * 100.0)
            else:
                ctx["psi_mobile_score"] = 0.0
        else:
            ctx["psi_mobile_score"] = 0.0

        # SERP average position and backlinks
        if self.serp_data:
            positions = [float(d.get("position", 0)) for d in self.serp_data.values()]
            ctx["avg_position"] = float(sum(positions) / len(positions)) if positions else 0.0
            bl_vals = [float(d.get("backlinks", 0)) for d in self.serp_data.values() if d.get("backlinks") is not None]
            # Use average backlinks as count proxy
            ctx["backlinks_count"] = float(sum(bl_vals) / len(bl_vals)) if bl_vals else 0.0
        else:
            ctx["avg_position"] = 0.0
            ctx["backlinks_count"] = 0.0

        # GSC total clicks
        if self.gsc_data:
            total_clicks = sum(int(d.get("clicks", 0) or 0) for d in self.gsc_data.values())
            ctx["total_clicks"] = float(total_clicks)
        else:
            ctx["total_clicks"] = 0.0

        return ctx

    def compute_llm_readiness(self) -> Dict[str, Any]:
        """Compute a lightweight LLM-readiness rubric.

        Attempts an AI-assisted rubric via VertexAIService (which routes to local LLM in DEV
        when configured). Falls back to a deterministic heuristic if AI is unavailable.
        """
        pages = list(self.pages.keys())
        if not pages:
            return {"used_ai": False, "provider": None, "pages": [], "summary": {}}

        # Prefer homepage (root path) and sample up to 5 pages total
        def _is_home(url: str) -> int:
            try:
                p = urlparse(url)
                return 0 if (p.path or "/").strip() in ("", "/") else 1
            except Exception:
                return 1

        sorted_pages = sorted(pages, key=lambda u: (_is_home(u), len(u)))
        sample = sorted_pages[:5]

        provider = "vertex-ai"
        used_ai = False
        results: List[Dict[str, Any]] = []

        # Try AI-assisted rubric best-effort
        try:
            ai = VertexAIService()
            prompt_lines = [
                "Return JSON only. For each URL, score: answerability, evidence, author_visibility in [0,1] where 0 is good.",
                "Fields: url, scores:{answerability, evidence, author_visibility}, notes (short).",
            ]
            for u in sample:
                page_info = self.pages.get(u) or {}
                title = page_info.get("title") or ""
                meta = page_info.get("meta_description") or ""
                sd = bool(page_info.get("has_structured_data", False))
                prompt_lines.append(f"URL: {u}\nTitle: {title}\nMeta: {meta[:160]}\nHasStructuredData: {sd}")
            prompt_lines.append("Output: {\"pages\":[...]} with numbers in 0..1")
            text = ""
            try:
                text = asyncio.run(ai.generate_text(prompt="\n\n".join(prompt_lines), max_tokens=500))
                used_ai = True
                # Provider is resolved within service; infer local vs vertex from DEV flag
                if getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False):
                    provider = "local-llm"
            except Exception:
                used_ai = False
                text = ""

            if used_ai and text:
                try:
                    data = json.loads(text)
                    pages_out = data.get("pages") or []
                    # Normalize
                    for it in pages_out:
                        if not isinstance(it, dict):
                            continue
                        url = it.get("url") or ""
                        sc = (it.get("scores") or {}) if isinstance(it.get("scores"), dict) else {}
                        results.append({
                            "url": url,
                            "scores": {
                                "answerability": float(sc.get("answerability", 0.5)),
                                "evidence": float(sc.get("evidence", 0.5)),
                                "author_visibility": float(sc.get("author_visibility", 0.5)),
                            },
                            "notes": (it.get("notes") or "")[:200],
                        })
                except Exception:
                    used_ai = False  # fall back to heuristic
        except Exception:
            used_ai = False

        # Heuristic fallback
        if not results:
            for u in sample:
                info = self.pages.get(u) or {}
                has_meta = bool(info.get("meta_description"))
                has_sd = bool(info.get("has_structured_data", False))
                results.append({
                    "url": u,
                    "scores": {
                        "answerability": 0.2 if has_meta else 0.7,
                        "evidence": 0.2 if has_sd else 0.7,
                        "author_visibility": 0.5,  # unknown -> neutral
                    },
                    "notes": "heuristic",
                })

        # Summary averages
        if results:
            avg_ans = sum(r["scores"]["answerability"] for r in results) / len(results)
            avg_evd = sum(r["scores"]["evidence"] for r in results) / len(results)
            avg_auth = sum(r["scores"]["author_visibility"] for r in results) / len(results)
        else:
            avg_ans = avg_evd = avg_auth = 0.0

        return {
            "used_ai": used_ai,
            "provider": ("local-llm" if (getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False)) else provider) if used_ai else None,
            "pages": results,
            "summary": {
                "avg_answerability": avg_ans,
                "avg_evidence": avg_evd,
                "avg_author_visibility": avg_auth,
                "count": len(results),
            },
        }

    def compute_content_clusters(self) -> Dict[str, Any]:
        """Compute simple content clusters using embeddings of titles/descriptions.

        Greedy clustering by cosine similarity. Threshold tuned conservatively.
        """
        texts: List[str] = []
        keys: List[str] = []
        for url, info in list(self.pages.items())[:200]:  # cap to 200 pages to keep it light
            title = str(info.get("title") or "").strip()
            meta = str(info.get("meta_description") or "").strip()
            if not title and not meta:
                continue
            keys.append(url)
            texts.append((title + "\n" + meta)[:512])
        if not texts:
            return {"cluster_count": 0, "top_clusters": []}

        try:
            ai = VertexAIService()
            embs = asyncio.run(ai.generate_embeddings(texts=texts))
        except Exception:
            # Fallback: no embeddings, cluster by title prefixes
            buckets: Dict[str, List[str]] = {}
            for i, t in enumerate(texts):
                prefix = (t[:20] or "").lower()
                buckets.setdefault(prefix, []).append(keys[i])
            clusters = sorted((len(v), v) for v in buckets.values())[::-1]
            return {
                "cluster_count": len(clusters),
                "top_clusters": [
                    {"size": sz, "sample_urls": urls[:3]} for sz, urls in clusters[:5]
                ],
            }

        # Normalize embeddings and greedy cluster with cosine threshold
        def _norm(v: List[float]) -> List[float]:
            s = math.sqrt(sum(x * x for x in v) or 1.0)
            return [x / s for x in v]

        vecs = [_norm(v) for v in embs]
        threshold = 0.85
        cluster_ids: List[int] = [-1] * len(vecs)
        centroids: List[List[float]] = []
        members: List[List[int]] = []

        def cos(a: List[float], b: List[float]) -> float:
            return sum(x * y for x, y in zip(a, b))

        for i, v in enumerate(vecs):
            assigned = False
            for cid, c in enumerate(centroids):
                if cos(v, c) >= threshold:
                    cluster_ids[i] = cid
                    members[cid].append(i)
                    # update centroid (simple running mean)
                    m = len(members[cid])
                    centroids[cid] = [((c[j] * (m - 1)) + v[j]) / m for j in range(len(v))]
                    assigned = True
                    break
            if not assigned:
                cluster_ids[i] = len(centroids)
                centroids.append(v[:])
                members.append([i])

        pairs = sorted(((len(m), m) for m in members), reverse=True)
        top = []
        for sz, m in pairs[:5]:
            sample_idx = m[:3]
            sample_urls = [keys[j] for j in sample_idx]
            top.append({"size": sz, "sample_urls": sample_urls})
        return {"cluster_count": len(members), "top_clusters": top}

    def compute_e_e_a_t(self) -> Dict[str, Any]:
        """Extract a minimal E-E-A-T signal summary using Vertex/local LLM with heuristics fallback.

        Returns a dict with keys: { used_ai, provider?, pages: [...], summary: {...} }
        """
        pages = list(self.pages.items())[:10]
        if not pages:
            return {"used_ai": False, "provider": None, "pages": [], "summary": {}}
        provider = "vertex-ai"
        used_ai = False
        result_pages: List[Dict[str, Any]] = []

        # Build prompt
        lines = [
            "Return JSON only. For each page below, set booleans: has_author, has_credentials, has_citations.",
            "Fields: url, has_author, has_credentials, has_citations.",
        ]
        for url, info in pages:
            title = str(info.get("title") or "")
            meta = str(info.get("meta_description") or "")
            sd = bool(info.get("has_structured_data", False))
            lines.append(f"URL: {url}\nTitle: {title}\nMeta: {meta[:140]}\nHasStructuredData: {sd}")
        lines.append("Output: {\"pages\":[...]} with booleans")

        text = ""
        try:
            ai = VertexAIService()
            text = asyncio.run(ai.generate_text(prompt="\n\n".join(lines), max_tokens=400))
            used_ai = True
            if getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False):
                provider = "local-llm"
            data = json.loads(text) if text else {}
            for it in data.get("pages", []) or []:
                if not isinstance(it, dict):
                    continue
                result_pages.append({
                    "url": it.get("url"),
                    "has_author": bool(it.get("has_author", False)),
                    "has_credentials": bool(it.get("has_credentials", False)),
                    "has_citations": bool(it.get("has_citations", False)),
                })
        except Exception:
            used_ai = False
            # Heuristic fallback: use structured data as proxy for author/citations
            for url, info in pages:
                sd = bool(info.get("has_structured_data", False))
                result_pages.append({
                    "url": url,
                    "has_author": sd,
                    "has_credentials": False,
                    "has_citations": sd,
                })

        # Summarize
        n = len(result_pages) or 1
        summary = {
            "author_markup_ratio": sum(1 for p in result_pages if p.get("has_author")) / n,
            "credentials_ratio": sum(1 for p in result_pages if p.get("has_credentials")) / n,
            "citations_ratio": sum(1 for p in result_pages if p.get("has_citations")) / n,
        }
        return {"used_ai": used_ai, "provider": (provider if used_ai else None), "pages": result_pages, "summary": summary}

    def compute_faq_snippets(self) -> Dict[str, Any]:
        """Generate FAQ/snippet candidates for key pages (recommendations only)."""
        # Choose up to 5 representative pages: home + highest PSI scores (if any) else by title presence
        urls = list(self.pages.keys())
        if not urls:
            return {"recommendations": []}
        def _is_home(u: str) -> int:
            try:
                p = urlparse(u)
                return 0 if (p.path or "/").strip() in ("", "/") else 1
            except Exception:
                return 1
        urls = sorted(urls, key=lambda u: (_is_home(u), 0 if (self.pages.get(u) or {}).get("title") else 1, len(u)))
        sample = urls[:5]
        items = []
        used_ai = False
        provider = "vertex-ai"
        try:
            ai = VertexAIService()
            prompt_lines = [
                "Return JSON with an array 'items', each: {url, questions:[...], snippet:string}.",
                "Generate 3 concise FAQ questions and a one-sentence snippet per URL.",
            ]
            for u in sample:
                info = self.pages.get(u) or {}
                title = str(info.get("title") or "")
                meta = str(info.get("meta_description") or "")
                prompt_lines.append(f"URL: {u}\nTitle: {title}\nMeta: {meta[:160]}")
            txt = asyncio.run(ai.generate_text(prompt="\n\n".join(prompt_lines), max_tokens=500))
            used_ai = True
            if getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False):
                provider = "local-llm"
            data = json.loads(txt) if txt else {}
            for it in data.get("items", []) or []:
                if not isinstance(it, dict):
                    continue
                url = it.get("url")
                qs = it.get("questions") or []
                sn = it.get("snippet") or ""
                if isinstance(url, str) and url:
                    items.append({"url": url, "questions": qs[:3], "snippet": sn[:200]})
        except Exception:
            # Heuristic fallback
            for u in sample:
                info = self.pages.get(u) or {}
                title = str(info.get("title") or "Your page")
                items.append({
                    "url": u,
                    "questions": [
                        f"What is {title}?",
                        f"How does {title} help me?",
                        f"Where can I learn more about {title}?",
                    ],
                    "snippet": f"Learn about {title} and how it can help you.",
                })
        return {"used_ai": used_ai, "provider": (provider if used_ai else None), "recommendations": items}

    def compute_llm_readiness_heuristic(self) -> Dict[str, Any]:
        """Fast heuristic-only LLM readiness computation without blocking AI calls."""
        pages = list(self.pages.keys())
        if not pages:
            return {"used_ai": False, "provider": None, "pages": [], "summary": {}}

        def _is_home(url: str) -> int:
            try:
                p = urlparse(url)
                return 0 if (p.path or "/").strip() in ("", "/") else 1
            except Exception:
                return 1

        sorted_pages = sorted(pages, key=lambda u: (_is_home(u), len(u)))
        sample = sorted_pages[:5]
        results = []

        for u in sample:
            info = self.pages.get(u) or {}
            has_meta = bool(info.get("meta_description"))
            has_sd = bool(info.get("has_structured_data", False))
            results.append({
                "url": u,
                "scores": {
                    "answerability": 0.7 if has_meta else 0.3,
                    "evidence": 0.7 if has_sd else 0.3,
                    "author_visibility": 0.5,
                },
                "notes": "heuristic",
            })

        avg_ans = sum(r["scores"]["answerability"] for r in results) / len(results) if results else 0.0
        avg_evd = sum(r["scores"]["evidence"] for r in results) / len(results) if results else 0.0
        avg_auth = sum(r["scores"]["author_visibility"] for r in results) / len(results) if results else 0.0

        return {
            "used_ai": False,
            "provider": None,
            "pages": results,
            "summary": {
                "avg_answerability": avg_ans,
                "avg_evidence": avg_evd,
                "avg_author_visibility": avg_auth,
                "count": len(results),
            },
        }

    def compute_e_e_a_t_heuristic(self) -> Dict[str, Any]:
        """Fast heuristic-only E-E-A-T computation without blocking AI calls."""
        pages = list(self.pages.items())[:10]
        if not pages:
            return {"used_ai": False, "provider": None, "pages": [], "summary": {}}

        result_pages = []
        for url, info in pages:
            sd = bool(info.get("has_structured_data", False))
            result_pages.append({
                "url": url,
                "has_author": sd,
                "has_credentials": False,
                "has_citations": sd,
            })

        n = len(result_pages) or 1
        summary = {
            "author_markup_ratio": sum(1 for p in result_pages if p.get("has_author")) / n,
            "credentials_ratio": sum(1 for p in result_pages if p.get("has_credentials")) / n,
            "citations_ratio": sum(1 for p in result_pages if p.get("has_citations")) / n,
        }
        return {"used_ai": False, "provider": None, "pages": result_pages, "summary": summary}

    def compute_faq_snippets_heuristic(self) -> Dict[str, Any]:
        """Fast heuristic-only FAQ generation without blocking AI calls."""
        urls = list(self.pages.keys())
        if not urls:
            return {"used_ai": False, "provider": None, "recommendations": []}

        def _is_home(u: str) -> int:
            try:
                p = urlparse(u)
                return 0 if (p.path or "/").strip() in ("", "/") else 1
            except Exception:
                return 1

        urls = sorted(urls, key=lambda u: (_is_home(u), 0 if (self.pages.get(u) or {}).get("title") else 1, len(u)))
        sample = urls[:5]
        items = []

        for u in sample:
            info = self.pages.get(u) or {}
            title = str(info.get("title") or "Your page")
            items.append({
                "url": u,
                "questions": [
                    f"What is {title}?",
                    f"How does {title} help me?",
                    f"Where can I learn more about {title}?",
                ],
                "snippet": f"Learn about {title} and how it can help you.",
            })

        return {"used_ai": False, "provider": None, "recommendations": items}
