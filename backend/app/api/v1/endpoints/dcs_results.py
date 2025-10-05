from __future__ import annotations

from typing import Dict, List, Optional, Any
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Path, Body
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, case, cast, String
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from app.core.dependencies import get_db, get_current_user
from app.crud import project as project_crud, scan_result as scan_result_crud
from app.models.user import User
from app.schemas.dcs_results import (
    ScanSummaryResponse,
    IssueListResponse, 
    IssueDetailResponse,
    ActionPlanResponse,
    DCSScore,
    PillarScore,
    FreshnessMap,
    CostSummary,
    Issue,
    IssueMetric,
    AffectedPage,
    ActionStep,
    IssueSeverity,
    FreshnessState
)
from app.services.score_aggregation import compute_dcs, aggregate_pillar_scores
from app.services.freshness_tracker import get_freshness_tracker
from app.services.rule_catalog import get_rule_catalog
from app.services.virtualized_issues import get_virtualized_issues_service
from app.services.evidence_modals import get_evidence_modals_service
from app.services.cost_freshness_chips import get_cost_freshness_chips_service
from app.services.bulk_actions import get_bulk_actions_service
from app.core.logging import get_logger
from app.models.scan_issue import ScanIssue as DBScanIssue, IssueSeverity as DBIssueSeverity
from app.schemas.evidence_public import IssueEvidenceResponse
from app.schemas.acs import ACSOverviewResponse, ACSRecommendationsResponse, ACSReadiness, ACSRecommendation
from app.services.vertex_ai_service import VertexAIService
from app.services.gateway_service import call_provider_internal
from app.crud import scan_orchestration as scan_crud
from app.services.on_page_analysis import OnPageAnalysisService
from app.services.ai_summary_service import AISummaryService
from app.services.schema_validation_service import SchemaValidationService
from app.models.reporting import EvidenceArtifact

router = APIRouter()
alias_router = APIRouter()
logger = get_logger(__name__)


@router.get("/projects/{project_id}/scans/latest/summary", response_model=ScanSummaryResponse)
async def get_latest_scan_summary_for_project(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get the latest completed DCS scan summary for a project.
    """
    # Verify project ownership first
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Find the latest completed scan for this project that has data persisted
    latest_scan = scan_result_crud.get_latest_completed_scan_with_data(db=db, project_id=project_id)
    if not latest_scan:
        # If no scan is found, return a default empty-like response
        # that the frontend can gracefully handle, instead of a 404.
        return ScanSummaryResponse(
            scan_id="not_found",
            project_id=project_id,
            scan_type="unknown",
            status="not_found",
            created_at=datetime.now(timezone.utc),
            completed_at=None,
            dcs_scores=DCSScore(overall_score=0, trend="stable", pillars=[], catalog_version="n/a", catalog_checksum="n/a"),
            freshness_map=FreshnessMap(fresh_percent=0, stale_percent=0, degraded_percent=0, unavailable_percent=100),
            cost_summary=CostSummary(credits_spent=0, credits_saved=0, api_calls_made=0, cache_hits=0),
            total_issues=0,
            critical_issues=0,
            pages_analyzed=0
        )

    # We have the latest scan_id, now we can reuse the existing endpoint logic
    return await get_scan_summary(
        scan_id=latest_scan.scan_id,
        project_id=project_id,
        current_user=current_user,
        db=db,
    )


@router.get("/projects/{project_id}/scans/{scan_id}/summary", response_model=ScanSummaryResponse)
async def get_scan_summary(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get DCS scan summary with scores, pillar breakdown, freshness, and costs.
    
    Args:
        scan_id: Scan identifier
        project_id: Project ID for authorization
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Complete scan summary with DCS analysis
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Always fetch the aggregate scan result (page_id is None). Page-level rows may exist
        # with empty JSON while the aggregate row holds the summary. Selecting a page row can
        # incorrectly report the scan as incomplete.
        scan_result = scan_result_crud.get_by_scan(db=db, project_id=project_id, scan_id=scan_id, page_id=None)
        
        # CRITICAL FIX: Check for None explicitly, not falsy (empty dict {} is falsy but valid)
        if not scan_result:
            raise HTTPException(status_code=404, detail="Scan result not found.")
        
        # Verify data is present (not None and not empty)
        has_scores = scan_result.scores_json is not None and isinstance(scan_result.scores_json, dict) and len(scan_result.scores_json) > 0
        has_metrics = scan_result.metrics_json is not None and isinstance(scan_result.metrics_json, dict) and len(scan_result.metrics_json) > 0
        
        if not has_scores or not has_metrics:
            raise HTTPException(
                status_code=404, 
                detail=f"Scan result incomplete: scores={has_scores}, metrics={has_metrics}"
            )

        analyzer_results = scan_result.scores_json
        metrics = scan_result.metrics_json

        # Compute DCS scores using our scoring engine
        dcs_result = compute_dcs(analyzer_results, catalog_version=metrics.get("catalog_version", "scoring_v1"))
        pillar_scores_dict = aggregate_pillar_scores(dcs_result)
        
        # Build pillar breakdown
        rule_catalog = get_rule_catalog()
        pillar_weights = rule_catalog.get_pillar_weights()

        # Compute issues count per pillar and top issues from DB
        counts_by_pillar = dict(
            db.query(DBScanIssue.pillar, func.count(DBScanIssue.id))
            .filter(DBScanIssue.scan_id == scan_id, DBScanIssue.project_id == project_id)
            .group_by(DBScanIssue.pillar)
            .all()
        )

        # Severity ordering: CRITICAL > HIGH > MEDIUM > LOW
        # Cast enum column to text and compare to lowercase labels to match DB enum values
        severity_order = case(
            (cast(DBScanIssue.severity, String) == DBIssueSeverity.CRITICAL.value, 0),
            (cast(DBScanIssue.severity, String) == DBIssueSeverity.HIGH.value, 1),
            (cast(DBScanIssue.severity, String) == DBIssueSeverity.MEDIUM.value, 2),
            (cast(DBScanIssue.severity, String) == DBIssueSeverity.LOW.value, 3),
            else_=4,
        )

        pillars = []
        for pillar_name, score in pillar_scores_dict.items():
            weight = pillar_weights.get(pillar_name, 0.2)
            # Query top issues (by severity, affected_pages_count, recency)
            top_rows = (
                db.query(DBScanIssue.issue_name)
                .filter(
                    DBScanIssue.scan_id == scan_id,
                    DBScanIssue.project_id == project_id,
                    DBScanIssue.pillar == pillar_name,
                )
                .order_by(severity_order, desc(DBScanIssue.affected_pages_count), desc(DBScanIssue.created_at))
                .limit(3)
                .all()
            )
            top_issues = [r[0] for r in top_rows]
            issues_count = int(counts_by_pillar.get(pillar_name, 0))

            pillars.append(
                PillarScore(
                    name=pillar_name,
                    score=score,
                    weight=weight,
                    trend="up" if score > 75 else "stable",
                    issues_count=issues_count,
                    top_issues=top_issues,
                )
            )
        
        dcs_scores = DCSScore(
            overall_score=dcs_result['dcs'],
            trend="up",
            pillars=pillars,
            catalog_version=dcs_result['catalog_version'],
            catalog_checksum=dcs_result['catalog_checksum']
        )
        
        # Get real freshness data using freshness tracker
        freshness_tracker = get_freshness_tracker(db)
        freshness_summary = freshness_tracker.get_project_freshness_summary(
            project_id=project_id, 
            scan_id=scan_id
        )
        
        freshness_map = FreshnessMap(
            fresh_percent=freshness_summary["fresh_percent"],
            stale_percent=freshness_summary["stale_percent"],
            degraded_percent=freshness_summary["degraded_percent"],
            unavailable_percent=freshness_summary["unavailable_percent"]
        )
        
        cost_summary = CostSummary(
            credits_spent=metrics.get("credits_spent", 0),
            credits_saved=metrics.get("credits_saved", 0),
            api_calls_made=metrics.get("api_calls_made", 0),
            cache_hits=metrics.get("cache_hits", 0)
        )
        
        return ScanSummaryResponse(
            scan_id=scan_id,
            project_id=project_id,
            scan_type=getattr(scan_result, "scan_type", "quick"),
            status=scan_result.status,
            created_at=scan_result.started_at,
            completed_at=scan_result.completed_at,
            dcs_scores=dcs_scores,
            freshness_map=freshness_map,
            cost_summary=cost_summary,
            total_issues=metrics.get("total_issues", 0),
            critical_issues=metrics.get("critical_issues", 0),
            pages_analyzed=metrics.get("pages_analyzed", 0)
        )
        
    except HTTPException:
        # Preserve intended HTTP status codes like 404
        raise
    except Exception as e:
        logger.error(f"Failed to get scan summary for scan {scan_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve scan summary")


# --- Canonical DCS-ACS Aliases (non-breaking) ---

@alias_router.get("/dcs-acs/projects/{project_id}/scans/latest/summary", response_model=ScanSummaryResponse)
async def dcs_acs_get_latest_scan_summary_for_project(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await get_latest_scan_summary_for_project(project_id=project_id, current_user=current_user, db=db)


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/summary", response_model=ScanSummaryResponse)
async def dcs_acs_get_scan_summary(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_scan_summary(scan_id=scan_id, project_id=project_id, current_user=current_user, db=db)


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/issues", response_model=IssueListResponse)
async def dcs_acs_get_scan_issues(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    pillar: Optional[str] = Query(None, description="Filter by pillar"),
    severity: Optional[IssueSeverity] = Query(None, description="Filter by severity"),
    state: Optional[FreshnessState] = Query(None, description="Filter by freshness state"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_scan_issues(
        scan_id=scan_id,
        project_id=project_id,
        pillar=pillar,
        severity=severity,
        state=state,
        page=page,
        page_size=page_size,
        current_user=current_user,
        db=db,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/issues/{issue_id}", response_model=IssueDetailResponse)
async def dcs_acs_get_issue_detail(
    issue_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_issue_detail(issue_id=issue_id, project_id=project_id, current_user=current_user, db=db)


@alias_router.get("/dcs-acs/projects/{project_id}/issues/{issue_id}/evidence")
async def dcs_acs_get_issue_evidence(
    project_id: int = Path(..., description="Project ID"),
    issue_id: str = Path(..., description="Issue ID"),
    evidence_types: Optional[List[str]] = Query(None, description="Filter by evidence types"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_issue_evidence(
        project_id=project_id,
        issue_id=issue_id,
        evidence_types=evidence_types,
        current_user=current_user,
        db=db,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/virtualized")
async def dcs_acs_get_virtualized_issues(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    pillar: Optional[str] = Query(None, description="Filter by pillar"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    freshness_state: Optional[str] = Query(None, description="Filter by freshness state"),
    sort_by: Optional[str] = Query(None, description="Sort by field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_virtualized_issues(
        scan_id=scan_id,
        project_id=project_id,
        page=page,
        page_size=page_size,
        pillar=pillar,
        severity=severity,
        freshness_state=freshness_state,
        sort_by=sort_by,
        sort_order=sort_order,
        current_user=current_user,
        db=db,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/artifacts/{artifact_id}/signed-url")
async def dcs_acs_get_artifact_signed_url(
    artifact_id: str,
    project_id: int = Path(..., description="Project ID"),
    ttl_seconds: int = Query(300, ge=60, le=300, description="TTL for signed URL"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_artifact_signed_url(
        artifact_id=artifact_id,
        project_id=project_id,
        ttl_seconds=ttl_seconds,
        current_user=current_user,
        db=db,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/{issue_id}/chips")
async def dcs_acs_get_issue_chips(
    scan_id: str,
    issue_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_issue_chips(
        scan_id=scan_id,
        issue_id=issue_id,
        project_id=project_id,
        current_user=current_user,
        db=db,
    )


@alias_router.post("/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/bulk-action")
async def dcs_acs_execute_bulk_action(
    scan_id: str,
    action_id: str,
    project_id: int = Path(..., description="Project ID"),
    issue_ids: List[str] = Body(..., embed=True, description="List of issue IDs to act on"),
    action_params: Optional[Dict[str, Any]] = Body(None, embed=True, description="Optional action parameters"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await execute_bulk_action(
        scan_id=scan_id,
        action_id=action_id,
        project_id=project_id,
        issue_ids=issue_ids,
        action_params=action_params,
        current_user=current_user,
        db=db,
    )


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/bulk-action-preview")
async def dcs_acs_get_bulk_action_preview(
    scan_id: str,
    action_id: str,
    project_id: int = Path(..., description="Project ID"),
    issue_ids: List[str] = Query(..., description="List of issue IDs to preview action for"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return await get_bulk_action_preview(
        scan_id=scan_id,
        action_id=action_id,
        project_id=project_id,
        issue_ids=issue_ids,
        current_user=current_user,
        db=db,
    )


# --- ACS Endpoints ---

@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/overview", response_model=ACSOverviewResponse)
async def dcs_acs_get_overview(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the AI Citation Score overview for a scan.

    The response bundles the latest stored metrics (schema coverage + LLM readiness rubric),
    producing a 0.0–5.0 ACS score and readiness indicators for the frontend to display.
    """
    # Verify ownership
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get scan result
    scan_result = scan_result_crud.get_by_scan(db=db, project_id=project_id, scan_id=scan_id, page_id=None)
    if not scan_result or not scan_result.metrics_json:
        raise HTTPException(status_code=404, detail="Scan result not found or is incomplete.")

    metrics = scan_result.metrics_json or {}
    schema_cov = float(metrics.get("schema_coverage", 0.0) or 0.0)
    llm = metrics.get("llm_readiness") or {}
    pages = llm.get("pages") or []
    # LLM readiness uses scores where lower is better (0 good .. 1 bad)
    def _avg(scores, key):
        vals = [float(item.get("scores", {}).get(key, 0.5)) for item in pages if isinstance(item, dict)]
        return (sum(vals) / len(vals)) if vals else 0.5
    avg_ans = _avg(pages, "answerability")
    avg_evd = _avg(pages, "evidence")
    avg_auth = _avg(pages, "author_visibility")
    # Convert to readiness points (1.0 is best)
    readiness_points = max(0.0, min(1.0, 1.0 - ((avg_ans + avg_evd + avg_auth) / 3.0)))
    # Simple ACS score on 0..5 scale using schema coverage and readiness equally
    acs_score = 5.0 * max(0.0, min(1.0, (schema_cov * 0.5) + (readiness_points * 0.5)))

    overview = ACSOverviewResponse(
        project_id=project_id,
        acs_score=round(acs_score, 2),
        readiness=ACSReadiness(
            schema_coverage=round(schema_cov, 3),
            llm_txt=False,  # future: detect via crawl facts
            author_markup=False,  # future: detect via schema scan
            citation_score="B",  # future: derive from observed citations
        ),
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    # Persist a lightweight artifact record for ACS overview
    try:
        orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
        if orchestration:
            scan_crud.create_artifact(
                db=db,
                orchestration_id=orchestration.id,
                subtask_id=None,
                artifact_type="acs_overview",
                artifact_name="ACS Overview",
                artifact_key=f"acs-overview-{scan_id}",
                artifact_metadata={"acs_score": overview.acs_score, "schema_coverage": overview.readiness.schema_coverage},
                tags=["acs"],
            )
    except Exception:
        pass
    return overview


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/recommendations", response_model=ACSRecommendationsResponse)
async def dcs_acs_get_recommendations(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return prioritized ACS recommendations derived from the scan metrics.

    Recommendations target schema coverage gaps, citations, and author markup readiness.
    """
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    scan_result = scan_result_crud.get_by_scan(db=db, project_id=project_id, scan_id=scan_id, page_id=None)
    if not scan_result or not scan_result.metrics_json:
        raise HTTPException(status_code=404, detail="Scan result not found or is incomplete.")
    metrics = scan_result.metrics_json or {}
    schema_cov = float(metrics.get("schema_coverage", 0.0) or 0.0)
    llm = metrics.get("llm_readiness") or {}
    pages = llm.get("pages") or []
    def _avg(scores, key):
        vals = [float(item.get("scores", {}).get(key, 0.5)) for item in pages if isinstance(item, dict)]
        return (sum(vals) / len(vals)) if vals else 0.5
    avg_ans = _avg(pages, "answerability")
    avg_evd = _avg(pages, "evidence")
    avg_auth = _avg(pages, "author_visibility")

    recs: list[ACSRecommendation] = []
    rid = 1
    if schema_cov < 0.6:
        recs.append(ACSRecommendation(id=str(rid), title="Increase schema coverage across templates", priority="high")); rid += 1
    if avg_evd > 0.5:
        recs.append(ACSRecommendation(id=str(rid), title="Add citations and references to key pages", priority="medium")); rid += 1
    if avg_auth > 0.5:
        recs.append(ACSRecommendation(id=str(rid), title="Add author markup and visible bios", priority="medium")); rid += 1
    if avg_ans > 0.5:
        recs.append(ACSRecommendation(id=str(rid), title="Improve above-the-fold answer clarity and headings", priority="low")); rid += 1

    resp = ACSRecommendationsResponse(
        project_id=project_id,
        recommendations=recs,
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    # Persist recommendations artifact
    try:
        orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
        if orchestration:
            scan_crud.create_artifact(
                db=db,
                orchestration_id=orchestration.id,
                subtask_id=None,
                artifact_type="acs_recommendations",
                artifact_name="ACS Recommendations",
                artifact_key=f"acs-recs-{scan_id}",
                artifact_metadata={"count": len(recs)},
                tags=["acs"],
            )
    except Exception:
        pass
    return resp


@alias_router.post("/dcs-acs/projects/{project_id}/llm-txt/generate")
async def dcs_acs_generate_llm_txt(
    project_id: int = Path(..., description="Project ID"),
    domain: Optional[str] = Body(None, embed=True, description="Primary domain for which to generate llm.txt"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate project-specific `llm.txt` advisory content for AI bots.

    Uses `VertexAIService` (routes to local LLM in DEV when `USE_LOCAL_LLM` is enabled) and
    returns plain text suitable for saving as `/llm.txt`.
    """
    # Verify ownership
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    primary = domain or getattr(project, "primary_domain", None) or "example.com"
    prompt = (
        "You are a technical SEO and AI safety expert. Generate an llm.txt policy for the given domain.\n"
        "Follow the IAB/robots.txt-like conventions for AI bot guidance. Include: allowed/disallowed paths, crawl-rate guidance,\n"
        "citation/attribution requirements, contact email, preferred sitemap locations, and a short note on acceptable use.\n"
        f"Domain: {primary}\n"
        "Return plain text suitable for saving as /llm.txt.\n"
    )

    ai = VertexAIService()
    start = time.monotonic()
    try:
        text = await ai.generate_text(prompt=prompt, max_tokens=700)
        elapsed_ms = int((time.monotonic() - start) * 1000)
        provider = "local-llm" if getattr(ai, "local_llm", None) is not None else "vertex-ai"
        size = len(text or "")
        # If provider returned empty/whitespace, treat as upstream failure
        if not text or not str(text).strip():
            raise HTTPException(
                status_code=502,
                detail={
                    "message": "LLM generation returned empty content",
                    "provider": provider,
                    "elapsed_ms": elapsed_ms,
                    "size": size,
                },
            )
        return {
            "project_id": project_id,
            "domain": primary,
            "content": text,
            "provider": provider,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_ms": elapsed_ms,
            "size": size,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate llm.txt: {str(e)[:200]}")


@alias_router.post("/dcs-acs/projects/{project_id}/llm-txt/drafts")
async def dcs_acs_save_llm_txt_draft(
    project_id: int = Path(..., description="Project ID"),
    domain: Optional[str] = Body(None, embed=True, description="Domain context for draft"),
    content: str = Body(..., embed=True, description="llm.txt draft content"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Persist an llm.txt draft as a lightweight EvidenceArtifact row.

    We store the content in the description field to avoid introducing a new table.
    """
    # Verify ownership
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        art = EvidenceArtifact(
            project_id=project_id,
            name=f"llm.txt ({domain})" if domain else "llm.txt",
            description=content,
            artifact_type="document",
            source_type="llm_txt_draft",
            source_id=domain or None,
            metadata_json={"domain": domain} if domain else {},
        )
        db.add(art)
        db.commit()
        db.refresh(art)
        return {
            "draft_id": str(art.id),
            "project_id": project_id,
            "domain": domain or getattr(project, "primary_domain", None),
            "content": content,
            "provider": None,
            "updated_at": getattr(art, "updated_at", datetime.now(timezone.utc)).isoformat(),
            "created_at": getattr(art, "created_at", datetime.now(timezone.utc)).isoformat(),
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save draft: {str(e)[:200]}")


@alias_router.get("/dcs-acs/projects/{project_id}/llm-txt/drafts")
async def dcs_acs_list_llm_txt_drafts(
    project_id: int = Path(..., description="Project ID"),
    limit: int = Query(10, ge=1, le=50, description="Max drafts to return"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List recent llm.txt drafts for the project."""
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    rows = (
        db.query(EvidenceArtifact)
        .filter(EvidenceArtifact.project_id == project_id, EvidenceArtifact.source_type == "llm_txt_draft")
        .order_by(EvidenceArtifact.created_at.desc())
        .limit(limit)
        .all()
    )
    out = []
    for r in rows:
        out.append(
            {
                "draft_id": str(r.id),
                "project_id": project_id,
                "domain": (r.metadata_json or {}).get("domain") if isinstance(r.metadata_json, dict) else None,
                "provider": None,
                "updated_at": getattr(r, "updated_at", datetime.now(timezone.utc)).isoformat(),
                "created_at": getattr(r, "created_at", datetime.now(timezone.utc)).isoformat(),
                "content": r.description or "",
            }
        )
    return {"drafts": out, "total_count": len(out)}


@alias_router.get("/dcs-acs/projects/{project_id}/llm-txt/drafts/{draft_id}")
async def dcs_acs_get_llm_txt_draft(
    draft_id: int,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    r = (
        db.query(EvidenceArtifact)
        .filter(
            EvidenceArtifact.id == draft_id,
            EvidenceArtifact.project_id == project_id,
            EvidenceArtifact.source_type == "llm_txt_draft",
        )
        .first()
    )
    if not r:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {
        "draft_id": str(r.id),
        "project_id": project_id,
        "domain": (r.metadata_json or {}).get("domain") if isinstance(r.metadata_json, dict) else None,
        "provider": None,
        "updated_at": getattr(r, "updated_at", datetime.now(timezone.utc)).isoformat(),
        "created_at": getattr(r, "created_at", datetime.now(timezone.utc)).isoformat(),
        "content": r.description or "",
    }


@alias_router.delete("/dcs-acs/projects/{project_id}/llm-txt/drafts/{draft_id}")
async def dcs_acs_delete_llm_txt_draft(
    draft_id: int,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    r = (
        db.query(EvidenceArtifact)
        .filter(
            EvidenceArtifact.id == draft_id,
            EvidenceArtifact.project_id == project_id,
            EvidenceArtifact.source_type == "llm_txt_draft",
        )
        .first()
    )
    if not r:
        raise HTTPException(status_code=404, detail="Draft not found")
    try:
        db.delete(r)
        db.commit()
        return {"deleted": True, "draft_id": str(draft_id)}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete draft: {str(e)[:200]}")


@alias_router.post("/dcs-acs/projects/{project_id}/bot-logs/parse")
async def dcs_acs_parse_bot_logs(
    project_id: int = Path(..., description="Project ID"),
    log_text: str = Body(..., embed=True, description="Raw access log text to parse for AI bot user agents"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Parse raw access logs for AI bot activity via the `ai_botlogs` adapter.

    Runs through the gateway so reservations, metrics, and logging stay consistent with
    other external provider calls.
    """
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        payload, _ttl, _src, _rkey = call_provider_internal(
            db,
            current_user=current_user,
            provider="ai_botlogs",
            endpoint="parse",
            project_id=project_id,
            envelope_id=f"acs:botlogs:{project_id}",
            params={"log_text": log_text},
            stale_ok=True,
        )
        return payload
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse bot logs: {str(e)[:200]}")


@router.get("/projects/{project_id}/scans/{scan_id}/issues", response_model=IssueListResponse)
async def get_scan_issues(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    pillar: Optional[str] = Query(None, description="Filter by pillar"),
    severity: Optional[IssueSeverity] = Query(None, description="Filter by severity"),
    state: Optional[FreshnessState] = Query(None, description="Filter by freshness state"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of DCS issues for a scan with filtering.
    
    Args:
        scan_id: Scan identifier
        project_id: Project ID for authorization
        pillar: Optional pillar filter
        severity: Optional severity filter
        state: Optional freshness state filter
        page: Page number for pagination
        page_size: Number of items per page
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Paginated list of issues with applied filters
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        filters = {}
        if pillar:
            filters["pillar"] = pillar
        if severity:
            filters["severity"] = severity.value
        if state:
            filters["freshness_state"] = state.value

        virtualized_service = get_virtualized_issues_service(db)
        issues_data = virtualized_service.get_issues_page(
            project_id=project_id,
            scan_id=scan_id,
            page=page,
            page_size=page_size,
            filters=filters
        )

        return IssueListResponse(
            scan_id=scan_id,
            total_count=issues_data["pagination"]["total_count"],
            page=issues_data["pagination"]["page"],
            page_size=issues_data["pagination"]["page_size"],
            issues=issues_data["issues"],
            applied_filters=issues_data["applied_filters"]
        )
        
    except Exception as e:
        logger.error(f"Failed to get issues for scan {scan_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve scan issues")


@router.get("/projects/{project_id}/issues/{issue_id}", response_model=IssueDetailResponse)
async def get_issue_detail(
    issue_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information for a specific issue.
    
    Args:
        issue_id: Issue identifier
        project_id: Project ID for authorization
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Detailed issue information with all affected pages
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Query actual issue from database
        from app.models.scan_issue import ScanIssue
        # Cast issue_id to int for DB lookup
        try:
            issue_pk = int(issue_id)
        except (ValueError, TypeError):
            issue_pk = None

        issue_record = None
        if issue_pk is not None:
            issue_record = (
                db.query(ScanIssue)
                .filter(
                    ScanIssue.id == issue_pk,
                    ScanIssue.project_id == project_id,
                )
                .first()
            )
        
        if not issue_record:
            # Fallback to mock data for development
            if issue_id not in ["issue_1", "issue_2"]:
                raise HTTPException(status_code=404, detail="Issue not found")
        
        # Use real data if available, otherwise mock
        all_affected_pages: List[AffectedPage] = []
        if issue_record:
            # Map DB fields to schema
            sev_value = None
            try:
                # SQLAlchemy Enum may be IssueSeverity enum or its value
                sev_value = getattr(issue_record.severity, "value", issue_record.severity)
            except Exception:
                sev_value = None

            issue = Issue(
                id=str(issue_record.id),
                name=issue_record.issue_name or "Untitled Issue",
                pillar=issue_record.pillar or "Technical",
                severity=IssueSeverity(sev_value) if sev_value else IssueSeverity.MEDIUM,
                freshness_state=FreshnessState.FRESH,
                affected_pages_count=issue_record.affected_pages_count or 0,
                key_metrics=(issue_record.key_metrics or []),
                description=issue_record.description or "No description available",
                why_it_matters=issue_record.why_it_matters or "Impact assessment pending",
                how_calculated="Derived from stored metrics",
                example_pages=[AffectedPage(**p) for p in (issue_record.example_pages or []) if isinstance(p, dict)],
                suggested_actions=[],
            )
        elif issue_id == "issue_1":
            issue = Issue(
                id="issue_1",
                name="Slow Page Load Times",
                pillar="Technical",
                severity=IssueSeverity.HIGH,
                freshness_state=FreshnessState.FRESH,
                affected_pages_count=8,
                key_metrics=[
                    IssueMetric(name="LCP", value=3.2, unit="seconds", threshold=2.5),
                    IssueMetric(name="FCP", value=2.1, unit="seconds", threshold=1.8),
                    IssueMetric(name="CLS", value=0.15, unit="score", threshold=0.1)
                ],
                description="Multiple pages have slow loading times affecting user experience and Core Web Vitals scores",
                why_it_matters="Page speed is a confirmed ranking factor and directly impacts user engagement, bounce rates, and conversion rates",
                how_calculated="Based on PageSpeed Insights Core Web Vitals data collected over the last 28 days",
                example_pages=[],
                suggested_actions=[
                    "Optimize and compress images using WebP format",
                    "Enable gzip/brotli compression",
                    "Minimize and defer JavaScript execution",
                    "Implement critical CSS inlining",
                    "Use a CDN for static assets"
                ],
                estimated_impact="5-8 point DCS increase",
                effort_level="medium"
            )
            
            all_affected_pages = [
                AffectedPage(url="https://example.com/page1", title="Home Page", metric_value=3.2),
                AffectedPage(url="https://example.com/page2", title="About Us", metric_value=2.8),
                AffectedPage(url="https://example.com/page3", title="Services", metric_value=3.5),
                AffectedPage(url="https://example.com/page4", title="Contact", metric_value=2.9),
                AffectedPage(url="https://example.com/page5", title="Blog", metric_value=3.1),
                AffectedPage(url="https://example.com/page6", title="Products", metric_value=3.3),
                AffectedPage(url="https://example.com/page7", title="FAQ", metric_value=2.7),
                AffectedPage(url="https://example.com/page8", title="Support", metric_value=3.0)
            ]
        else:
            issue = Issue(
                id="issue_2",
                name="Missing Meta Descriptions", 
                pillar="Content",
                severity=IssueSeverity.MEDIUM,
                freshness_state=FreshnessState.FRESH,
                affected_pages_count=12,
                key_metrics=[
                    IssueMetric(name="Coverage", value=65, unit="percent", threshold=95),
                    IssueMetric(name="Missing Count", value=12, unit="pages")
                ],
                description="Several important pages are missing meta descriptions, reducing SERP click-through potential",
                why_it_matters="Meta descriptions serve as ad copy in search results and significantly impact click-through rates",
                how_calculated="HTML analysis scanning for meta name='description' tags across all crawled pages",
                example_pages=[],
                suggested_actions=[
                    "Write unique meta descriptions for each page",
                    "Keep descriptions between 150-160 characters",
                    "Include target keywords naturally",
                    "Add compelling call-to-action phrases"
                ],
                estimated_impact="2-3 point DCS increase",
                effort_level="low"
            )
            
            all_affected_pages = [
                AffectedPage(url="https://example.com/blog/post1", title="Blog Post 1"),
                AffectedPage(url="https://example.com/blog/post2", title="Blog Post 2"),
                AffectedPage(url="https://example.com/category/tech", title="Tech Category"),
                AffectedPage(url="https://example.com/category/news", title="News Category")
            ]
        
        return IssueDetailResponse(
            issue=issue,
            all_affected_pages=all_affected_pages,
            trend_data={"last_30_days": [2.8, 3.0, 3.2, 3.1]},
            related_issues=["issue_3", "issue_4"] if issue_id == "issue_1" else ["issue_1"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get issue detail for {issue_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve issue details")


@router.post("/projects/{project_id}/actions/plan", response_model=ActionPlanResponse)
async def create_action_plan(
    issue_ids: List[str],
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate an action plan for fixing specified issues.
    
    Args:
        issue_ids: List of issue IDs to address
        project_id: Project ID for authorization
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Generated action plan with steps, costs, and safety checks
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        if not issue_ids:
            raise HTTPException(status_code=400, detail="At least one issue ID is required")

        # TODO: Replace with actual action plan generation logic
        # For now, generate mock action plan based on issue types
        
        plan_id = str(uuid4())
        
        # Mock action steps based on common issue types
        steps = []
        estimated_cost = 0
        requires_approval = False
        
        for i, issue_id in enumerate(issue_ids):
            if issue_id == "issue_1":  # Performance issues
                steps.extend([
                    ActionStep(
                        id=f"step_{i}_1",
                        title="Audit Current Performance",
                        description="Run comprehensive performance audit to identify bottlenecks",
                        type="automated",
                        estimated_time="5 minutes",
                        risk_level="low",
                        automation_available=True,
                        requires_approval=False
                    ),
                    ActionStep(
                        id=f"step_{i}_2", 
                        title="Optimize Images",
                        description="Convert images to WebP format and implement responsive sizing",
                        type="manual",
                        estimated_time="2-4 hours",
                        risk_level="low",
                        automation_available=False,
                        requires_approval=False
                    ),
                    ActionStep(
                        id=f"step_{i}_3",
                        title="Enable Compression",
                        description="Configure server-side gzip/brotli compression",
                        type="manual",
                        estimated_time="30 minutes",
                        risk_level="medium",
                        automation_available=False,
                        requires_approval=True
                    )
                ])
                estimated_cost += 15
                requires_approval = True
                
            elif issue_id == "issue_2":  # Content issues
                steps.extend([
                    ActionStep(
                        id=f"step_{i}_1",
                        title="Generate Meta Descriptions",
                        description="Create unique meta descriptions for all missing pages",
                        type="automated",
                        estimated_time="10 minutes",
                        risk_level="low",
                        automation_available=True,
                        requires_approval=False
                    ),
                    ActionStep(
                        id=f"step_{i}_2",
                        title="Review and Refine",
                        description="Manual review of generated meta descriptions for quality",
                        type="manual",
                        estimated_time="1-2 hours",
                        risk_level="low",
                        automation_available=False,
                        requires_approval=False
                    )
                ])
                estimated_cost += 5
        
        safety_checks = []
        if requires_approval:
            safety_checks.extend([
                "Backup current configuration before making changes",
                "Test changes in staging environment first",
                "Monitor performance metrics after deployment"
            ])
        
        return ActionPlanResponse(
            plan_id=plan_id,
            issue_ids=issue_ids,
            title=f"Fix {len(issue_ids)} DCS Issues",
            description=f"Comprehensive action plan to address {len(issue_ids)} identified issues and improve DCS score",
            steps=steps,
            estimated_cost=estimated_cost,
            estimated_impact="3-10 point DCS improvement",
            estimated_duration="4-8 hours",
            requires_approval=requires_approval,
            safety_checks=safety_checks,
            created_at=datetime.now(timezone.utc)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create action plan for issues {issue_ids}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate action plan")


 


@router.get("/projects/{project_id}/issues/{issue_id}/evidence", response_model=IssueEvidenceResponse)
async def get_issue_evidence(
    project_id: int = Path(..., description="Project ID"),
    issue_id: str = Path(..., description="Issue ID"),
    evidence_types: Optional[List[str]] = Query(None, description="Filter by evidence types"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get evidence items for a specific DCS issue with optional type filtering."""
    # Verify project ownership
    project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Delegate to EvidenceModalsService to enforce signed URLs and redaction
    evidence_service = get_evidence_modals_service(db)
    data = evidence_service.get_issue_evidence(project_id=project_id, issue_id=issue_id, evidence_types=evidence_types)

    # Return typed response; include issue_id and maintain 'items' alias for back-compat
    return IssueEvidenceResponse(
        issue_id=issue_id,
        evidence_sources=data.get("evidence_sources", []),
        items=data.get("evidence_sources", []),
    )


@router.get("/projects/{project_id}/scans/{scan_id}/issues/virtualized")
async def get_virtualized_issues(
    scan_id: str,
    project_id: int = Path(..., description="Project ID"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    pillar: Optional[str] = Query(None, description="Filter by pillar"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    freshness_state: Optional[str] = Query(None, description="Filter by freshness state"),
    sort_by: Optional[str] = Query(None, description="Sort by field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get virtualized issues for large tables with server-side filtering and pagination.
    
    Args:
        scan_id: Scan identifier
        project_id: Project ID for authorization
        page: Page number for pagination
        page_size: Number of items per page
        pillar: Optional pillar filter
        severity: Optional severity filter
        freshness_state: Optional freshness state filter
        sort_by: Optional sort field
        sort_order: Sort order
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Paginated and filtered issues data optimized for virtualization
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Build filters
        filters = {}
        if pillar:
            filters["pillar"] = pillar
        if severity:
            filters["severity"] = severity
        if freshness_state:
            filters["freshness_state"] = freshness_state

        # Get virtualized issues
        virtualized_service = get_virtualized_issues_service(db)
        issues_data = virtualized_service.get_issues_page(
            project_id=project_id,
            scan_id=scan_id,
            page=page,
            page_size=page_size,
            filters=filters,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        return issues_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get virtualized issues for scan {scan_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve virtualized issues")
 
@router.get("/projects/{project_id}/artifacts/{artifact_id}/signed-url")
async def get_artifact_signed_url(
    artifact_id: str,
    project_id: int = Path(..., description="Project ID"),
    ttl_seconds: int = Query(300, ge=60, le=300, description="TTL for signed URL"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a signed URL for secure artifact access.
    
    Args:
        artifact_id: Artifact identifier
        project_id: Project ID for authorization
        ttl_seconds: TTL for the signed URL (max 300s)
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Signed URL for secure artifact access
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Generate signed URL (url, expires_at)
        evidence_service = get_evidence_modals_service(db)
        pair = evidence_service.get_artifact_signed_url(
            project_id=project_id,
            artifact_id=artifact_id,
            ttl_seconds=ttl_seconds
        )

        if not pair:
            raise HTTPException(status_code=404, detail="Artifact not found or access denied")

        signed_url, expires_at = pair
        return {
            "artifact_id": artifact_id,
            "signed_url": signed_url,
            "expires_at": expires_at,
            "ttl_seconds": ttl_seconds
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate signed URL for artifact {artifact_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate signed URL")


@router.get("/projects/{project_id}/scans/{scan_id}/issues/{issue_id}/chips")
async def get_issue_chips(
    scan_id: str,
    issue_id: str,
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get cost and freshness chips for a specific issue.
    
    Args:
        scan_id: Scan identifier
        issue_id: Issue identifier
        project_id: Project ID for authorization
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Cost and freshness chip data
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get chip data
        chips_service = get_cost_freshness_chips_service(db)
        cost_chip = chips_service.get_issue_cost_chip(project_id, issue_id, scan_id)
        freshness_chip = chips_service.get_issue_freshness_chip(project_id, issue_id, scan_id)
        
        return {
            "issue_id": issue_id,
            "scan_id": scan_id,
            "cost": cost_chip,
            "freshness": freshness_chip
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get chips for issue {issue_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve issue chips")


@router.post("/projects/{project_id}/scans/{scan_id}/issues/bulk-action")
async def execute_bulk_action(
    scan_id: str,
    action_id: str,
    project_id: int = Path(..., description="Project ID"),
    issue_ids: List[str] = Body(..., embed=True, description="List of issue IDs to act on"),
    action_params: Optional[Dict[str, Any]] = Body(None, embed=True, description="Optional action parameters"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Execute bulk action on selected issues.
    
    Args:
        scan_id: Scan identifier
        action_id: Action to execute
        project_id: Project ID for authorization
        action_params: Optional action parameters
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Bulk action execution result
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Execute bulk action
        bulk_service = get_bulk_actions_service(db)
        result = bulk_service.execute_bulk_action(
            project_id=project_id,
            user_id=current_user.id,
            action_id=action_id,
            issue_ids=issue_ids,
            scan_id=scan_id,
            action_params=action_params
        )
        
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "Bulk action failed"))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute bulk action {action_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to execute bulk action")


@router.get("/projects/{project_id}/acs/overview", response_model=ACSOverviewResponse)
async def get_acs_overview(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Minimal ACS overview endpoint to support FE wiring.

    Returns a small payload with an overall ACS score and a few readiness flags.
    This can be expanded later to a formal Pydantic schema and richer data.
    """
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # TODO: Replace with real ACS computation when available
        return ACSOverviewResponse(
            project_id=project_id,
            acs_score=4.2,
            readiness=ACSReadiness(
                schema_coverage=0.68,
                llm_txt=True,
                author_markup=False,
                citation_score="A+",
            ),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get ACS overview for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve ACS overview")


@router.get("/projects/{project_id}/acs/recommendations", response_model=ACSRecommendationsResponse)
async def get_acs_recommendations(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return AI optimization recommendations (placeholder service)."""
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        return ACSRecommendationsResponse(
            project_id=project_id,
            recommendations=[
                ACSRecommendation(id="rec_schema_faq", title="Add FAQPage schema to 15 service pages", priority="high"),
                ACSRecommendation(id="rec_llm_txt", title="Generate and deploy LLM.txt", priority="medium"),
                ACSRecommendation(id="rec_author_schema", title="Implement author schema for blog posts", priority="medium"),
                ACSRecommendation(id="rec_ai_visibility", title="Optimize content for AI parsing", priority="low"),
            ],
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get ACS recommendations for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve ACS recommendations")


@router.get("/projects/{project_id}/performance/core-web-vitals")
async def get_core_web_vitals(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Minimal CWV summary for SiteAudit performance tab.

    Returns recent aggregate metrics; replace with PSI-integrated values later.
    """
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # TODO: Replace with real PSI data source when available
        return {
            "project_id": project_id,
            "lcp_seconds": 2.1,
            "fid_ms": 45,
            "cls_score": 0.08,
            "category": {
                "lcp": "good",
                "fid": "needs_improvement",
                "cls": "good",
            },
            "collected_at": datetime.now(timezone.utc).isoformat(),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Core Web Vitals for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve Core Web Vitals")


@alias_router.get("/dcs-acs/projects/{project_id}/performance/core-web-vitals")
async def dcs_acs_get_core_web_vitals(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """DCS-ACS alias for Core Web Vitals endpoint."""
    return await get_core_web_vitals(project_id=project_id, current_user=current_user, db=db)


@router.get("/projects/{project_id}/scans/{scan_id}/issues/bulk-action-preview")
async def get_bulk_action_preview(
    scan_id: str,
    action_id: str,
    project_id: int = Path(..., description="Project ID"),
    issue_ids: List[str] = Query(..., description="List of issue IDs to preview action for"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get preview of bulk action before execution.
    
    Args:
        scan_id: Scan identifier
        action_id: Action to preview
        issue_ids: List of issue IDs
        project_id: Project ID for authorization
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Bulk action preview with cost estimates
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        # Get action preview
        bulk_service = get_bulk_actions_service(db)
        preview = bulk_service.get_bulk_action_preview(
            project_id=project_id,
            user_id=current_user.id,
            action_id=action_id,
            issue_ids=issue_ids
        )
        
        if not preview.get("success", True):
            raise HTTPException(status_code=400, detail=preview.get("error", "Preview failed"))
        
        return preview
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get bulk action preview: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get action preview")


@alias_router.post("/dcs-acs/projects/{project_id}/on-page-check")
async def dcs_acs_run_on_page_check(
    project_id: int = Path(..., description="Project ID"),
    url: str = Query(..., description="URL to analyze"),
    keyword: Optional[str] = Query(None, description="Target keyword"),
    device: str = Query("desktop", description="Device type (desktop/mobile)"),
    refresh: bool = Query(False, description="Force refresh analysis"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Run on-page SEO analysis for a specific URL.
    
    Analyzes title/meta, headings, canonicals, indexability, CWV, and links.
    Returns comprehensive on-page factors and recommendations.
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Validate URL belongs to project domain
        project_domains = [project.primary_domain] if hasattr(project, 'primary_domain') and project.primary_domain else []
        
        analysis_service = OnPageAnalysisService(db)
        
        if project_domains and not analysis_service.validate_url_domain(url, project_domains):
            raise HTTPException(
                status_code=400,
                detail=f"URL does not belong to project domain(s): {', '.join(project_domains)}"
            )
        
        # Perform analysis using service
        result = analysis_service.analyze_url(
            project_id=project_id,
            url=url,
            keyword=keyword,
            device=device,
            refresh=refresh
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to run on-page check for project {project_id}, URL {url}: {e}")
        raise HTTPException(status_code=500, detail="Failed to run on-page analysis")


@alias_router.get("/dcs-acs/projects/{project_id}/scans/{scan_id}/ai-summary")
async def dcs_acs_get_ai_summary(
    project_id: int = Path(..., description="Project ID"),
    scan_id: str = Path(..., description="Scan ID"),
    include_evidence: bool = Query(True, description="Include evidence citations"),
    compare_with_previous: bool = Query(True, description="Compare with previous scan"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate AI-powered narrative summary of scan results.
    
    Returns:
    - Narrative summary with key findings
    - What improved vs what regressed
    - Top 3 prioritized recommendations
    - Evidence citations
    """
    try:
        # Verify project ownership
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Generate AI summary using service
        summary_service = AISummaryService(db)
        
        result = await summary_service.generate_summary(
            project_id=project_id,
            scan_id=scan_id,
            include_evidence=include_evidence,
            compare_with_previous=compare_with_previous
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate AI summary for scan {scan_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate AI summary")


@alias_router.get("/dcs-acs/projects/{project_id}/schema/detect")
async def dcs_acs_detect_schemas(
    project_id: int = Path(..., description="Project ID"),
    page_id: Optional[int] = Query(None, description="Optional specific page ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Detect schema.org structured data across project pages."""
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        schema_service = SchemaValidationService(db)
        result = schema_service.detect_schemas(project_id=project_id, page_id=page_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to detect schemas for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to detect schemas")


@alias_router.post("/dcs-acs/projects/{project_id}/schema/validate")
async def dcs_acs_validate_schema(
    project_id: int = Path(..., description="Project ID"),
    schema_json: Dict[str, Any] = ...,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Validate a JSON-LD schema object."""
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        schema_service = SchemaValidationService(db)
        result = schema_service.validate_schema(schema_json=schema_json)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate schema for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to validate schema")


@alias_router.get("/dcs-acs/projects/{project_id}/schema/coverage")
async def dcs_acs_get_schema_coverage(
    project_id: int = Path(..., description="Project ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Calculate schema coverage across project."""
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        schema_service = SchemaValidationService(db)
        result = schema_service.calculate_coverage(project_id=project_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to calculate schema coverage for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to calculate schema coverage")


@alias_router.get("/dcs-acs/projects/{project_id}/schema/suggest")
async def dcs_acs_suggest_schema_templates(
    project_id: int = Path(..., description="Project ID"),
    page_url: str = Query(..., description="Page URL to analyze"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Suggest appropriate schema templates for a page."""
    try:
        project = project_crud.get_owned_project(db=db, project_id=project_id, user_id=current_user.id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        schema_service = SchemaValidationService(db)
        suggestions = schema_service.suggest_schema_templates(page_url=page_url)
        
        return {
            "project_id": project_id,
            "page_url": page_url,
            "suggestions": suggestions,
            "total_suggestions": len(suggestions)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to suggest schema templates for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to suggest schema templates")
