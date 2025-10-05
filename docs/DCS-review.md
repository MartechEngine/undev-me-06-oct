# Martech Engine – DCS Technical Audit (CTO Report)

- Author: CTO (Acting)
- Status: Living Document (clean copy)
- Last Updated: 2025-09-29 23:39 IST

---

## Executive Summary

This is the definitive, engineer-grade technical audit of the Domain Citation Score (DCS) engine and its ecosystem. DCS is treated as the system heartbeat: a scan is only considered successful when downstream systems (SEO toolkit, audit pages, content generation, dashboards) are reliably populated.

Top 3 recommended actions (preliminary):
- [Placeholder] Will be finalized after Parts 1–7; initial candidates include: score catalog verification and determinism; credit reservation edge-cases; end-to-end data population validations.

---

## Progress Summary

- **Completed**
  - Phase 0 scaffolds (services, endpoint, FE utils, skipped tests) created.
  - DCS Engine Core fixes:
    - Weighted pillar aggregation in `aggregate_pillar_scores()`.
    - Strengthened checksum includes catalog version + pillar/rule weights + enabled flags.
    - Persisted `catalog_version` and `catalog_checksum` into `metrics_json` during aggregation.
- **In Progress**
  - Credits & Budgets: Reservation TTL extended to 7200s; background reservation extension worker running; SSE fallback improved.
  - Catalogs & Analyzer coverage: Unsupported rules temporarily disabled; analyzer implementations pending.
- **Pending**
  - Orchestration aggregation unification, missing subtasks, FE SSE wiring, budget dashboard FE wiring.

---

## TODO Checklist

### Phase 0  Foundations & Scaffolding
- [✅] Backend scaffolds: `backend/app/services/catalog_versioning.py`, `backend/app/services/evidence_mapping_service.py`, `backend/app/services/sse_fallback.py`, `backend/app/services/progress_weights.py`, `backend/app/services/budget_dashboard_service.py`
- [✅] Endpoint scaffold: `backend/app/api/v1/endpoints/budget_dashboard.py`
- [✅] Frontend utilities: `frontend/src/lib/eventBatcher.ts`, `frontend/src/lib/offlineQueue.ts`, `frontend/src/lib/sseFallback.ts`, `frontend/src/lib/progressWeights.ts`
- [✅] Test scaffolds: `backend/tests/test_dcs_weights.py`, `backend/tests/test_dcs_checksum.py`, `backend/tests/test_budget_dashboard.py`, `backend/tests/test_sse_fallback.py`, `backend/tests/test_evidence_security.py`

This checklist tracks the implementation status of recommended fixes from the DCS technical audit. Each task includes priority level and current status.

**Legend:**
- [✅] = Task completed
- [🔴] = Critical issue identified
- [ ] = Task pending

### High Priority Tasks
- [✅] **DCS Engine Core Fixes**: Apply pillar weights correctly in `aggregate_pillar_scores()`, strengthen checksum to include weights and catalog metadata, persist catalog version/checksum in `metrics_json`
- [✅] **Missing Analyzer Implementations**: Implement missing subtask analyzers: `mobile_friendly`, `content_length`, `backlinks`, `gsc_clicks` (enabled in `backend/app/config/dcs_rules.yaml`; implemented in `backend/app/worker/aggregation.py` with PSI approximation for mobile friendliness and ContentPage avg word count for content length)
- [✅] **Downstream Population**: Evidence mapping service, artifact generation, signed URL security validation (virtual issues mapped and persisted to DB; issue `ScanArtifact` records created with stored JSON summaries/details via `store_page_facts_json`; `backend/app/services/evidence_modals.py` reads artifacts and issues signed URLs (TTL ≤ 300s); FE fallbacks wired in Audit Dashboard and Site Audit)
- [ ] **Testing Coverage**: Add comprehensive test coverage for all recommended fixes across DCS engine, orchestration, credits, frontend, and catalogs

### Medium Priority Tasks
 - [✅] **Progress Weighting**: Enhance progress calculation: Weight progress by estimated credits rather than simple count (implemented in `ScanOrchestrationService._update_orchestration_progress()`)
 - [✅] **Graceful Cancellation**: Implement graceful cancellation: Add worker task cancellation signals and timeout handling (aggregation soft/hard time limits + soft-timeout handler; added cancel checks and soft-timeout handling in `backend/app/worker/crawl.py` and `backend/app/worker/pagespeed.py`; aggregator pre-checks cancel before heavy provider calls; GSC/SERP are invoked via aggregator with cancel guards)
- [✅] **Credits Validation Fixes**: Fix Credits & Budgets: Extend reservation TTL to 2hrs, add commit/refund validation, implement robust SSE fallback (default reservation TTL now 7200s; last-resort SSE fallback added; background reservation-extension worker running; budget SSE parity added for reserve/commit/refund in `backend/app/services/credit_service.py` and for extensions/expirations in `backend/app/services/credit_maintenance.py`; orchestrator passes `project_id` to reservations; content repurpose flow now uses `CreditService` for reserve/commit/refund with project context)
- [✅] **Budget Dashboard**: Add budget dashboard: Endpoint to list active reservations with filtering by user/project/status (API wired; FE panel on Audit Dashboard now has status filter, pagination, client-side sorting by all columns, quick search, and CSV export)
- [✅] **Frontend SSE Reliability**: Improve Frontend SSE: Implement Redis-less fallback, add event batching, offline queue for missed events (event batching and offline queue wired in `frontend/src/lib/sse.ts`; reconnect resync and reservations list invalidation added in dashboard; DEV Redis-less fallback for budgets in `backend/app/services/budgets_events.py`)
- [✅] **Catalog Versioning**: Enhance Catalogs: Implement formula execution, catalog versioning API, integrate AnalyzerCatalog into compute pathway (runtime selection implemented via `backend/app/services/rule_catalog.py` honoring `ACTIVE_CATALOG_PATH` or persisted config; new API at `backend/app/api/v1/endpoints/catalogs.py` exposes GET/POST active version and GET weights; router mounted in `backend/app/main.py`; formula runner integrated in `backend/app/worker/aggregation.py` using `backend/app/services/formula_runner.py` to fill missing rule scores; remaining validation covered under Testing Coverage)

### 🔴 CRITICAL PERFORMANCE ISSUES (2025-09-30)
- [🔴] **Scan Performance Bottleneck**: Scans taking 1.5+ hours due to sequential processing and inefficient configuration
- [🔴] **Crawl Limits Too Restrictive**: `MAX_PAGES=100`, `MAX_DEPTH=3` with `DELAY_BETWEEN_REQUESTS=1.0s` causing severe slowdowns
- [🔴] **PSI Sampling Inefficiency**: Default `psi_sample_size=10` processed sequentially without parallelization
- [🔴] **Sequential External API Calls**: GSC and SERP called for every page without batching or parallelization
- [🔴] **No Async Crawler Enabled**: `USE_ASYNC_CRAWLER=False` despite async implementation existing
---
{{ ... }}
## Files & Evidence Reviewed (Part 0)

- Documentation
  - `docs/sitemap.md`
  - `docs/master-architecture-map.md`
  - `docs/project-improvement.md`
  - `docs/test-agent-log.md`
  - `docs/08_DCS_SCORING_ENGINE.md` (referenced via map)
  - `docs/27_UNIFIED_MONITORING_AND_OBSERVABILITY.md` (referenced)
  - `docs/20_API_ENDPOINTS_SPECIFICATION.md` (referenced)
- Backend: DCS core, orchestration, credits, gateway, SSE, schemas/models
  - `backend/app/services/score_aggregation.py` (DCS computation)
  - `backend/app/worker/aggregation.py` (scan aggregation + SSE)
  - `backend/app/api/v1/endpoints/dcs_results.py` (DCS API)
  - `backend/app/crud/scan_result.py` (CRUD + dcs_score fallback)
  - `backend/app/models/scan_result.py` (schema)
  - `backend/app/models/scan_orchestration.py` (7-stage model)
  - `backend/app/services/scan_orchestration_service.py` (orchestration, planning, credits)
  - `backend/app/api/v1/endpoints/budgets.py` (credit budget API / estimates)
  - `backend/app/services/credit_service.py`, `backend/app/crud/credit_reservation.py`, `backend/app/models/credit_reservation.py`
  - `backend/app/services/gateway_service.py` (provider allowlist, TTL/cache, reservations, SSE budget events)
  - `backend/app/core/sse_manager.py` (unified SSE)
  - `backend/app/schemas/dcs_results.py` (response contracts)
  - `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py` (LLM integration + DEV parity)
  - `backend/app/core/config.py` (feature flags, DEV toggles)
- Frontend: initiation, status, and visualization flows
  - `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`
  - `frontend/src/lib/api/scans.ts`
  - `frontend/src/lib/api/dcs.ts`
  - `frontend/src/hooks/useDcs.ts`
  - `frontend/src/lib/sse.ts`
  - Supporting: `frontend/src/app/[projectId]/scans/[id]/page.tsx`, projects pages (for DCS card data)

---

## Findings (Part 0 – Setup, Initial Reading)

- [scope_alignment]
  - DCS is clearly positioned as the heartbeat in docs and code. The canonical orchestration model and unified SSE pipeline exist, and the FE flows are wired to latest scan summary + SSE progress.
  - Evidence:
    - `docs/master-architecture-map.md` §DCS & ACS (lines 175–183): 7‑stage model, SSE events, idempotency, budgets.
    - `backend/app/models/scan_orchestration.py`: `ScanStage` enum with 7 states.
    - `backend/app/core/sse_manager.py`: comprehensive SSE event set including `STAGE_CHANGED`, `BUDGET_UPDATED`.

- [dcs_compute_presence]
  - DCS scoring exists and is deterministic from analyzer outputs with a rule catalog.
  - Evidence:
    - `backend/app/services/score_aggregation.py::compute_dcs()` computes weighted contributions from `analyzer_results` and returns `dcs`, `per_rule`, `catalog_version`, `catalog_checksum`.
    - `backend/app/crud/scan_result.py::update_scan_result()` notes fallback to compute and populate `dcs_score` when only `analyzer_results` are persisted.

- [orchestration_pipeline]
  - Orchestration service plans subtasks, estimates credits, manages reservations, and emits SSE; aggregation task merges data and computes DCS.
  - Evidence:
    - `backend/app/services/scan_orchestration_service.py` (planning, estimates, credit service usage, SSE).
    - `backend/app/worker/aggregation.py` emits `stage_changed` to `aggregating`, collects pages, samples PSI per config, and composes aggregate outputs including DCS.

- [credits_and_budgets]
  - Credit reservations and budgets are first-class with reservation, commit, refund, and budget SSE events. An estimate endpoint exists.
  - Evidence:
    - `backend/app/api/v1/endpoints/budgets.py` with `ScanOrchestrationService` estimator integration.
    - `backend/app/crud/credit_reservation.py`, model `CreditReservation` implementing append-only style with status transitions.

- [gateway_alignment]
  - Gateway enforces allowlist, TTL reuse, rate limiting, reservations, and budget SSE on commit/refund; circuit breaker stale fallback is present.
  - Evidence:
    - `backend/app/services/gateway_service.py::call_provider_internal()`.

- [frontend_flows]
  - FE Audit Dashboard initiates scans, shows estimates/progress, and consumes latest summary. FE SSE utilities support ticket/cookie auth and typed events.
  - Evidence:
    - `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx` uses `useLatestScanSummary`, `useLatestDCSIssues`, `useRecentScans`, and control to start/cancel.
    - `frontend/src/lib/sse.ts` handles reconnects and typed events.

- [llm_integration_parity]
  - Vertex service prefers Local LLM in DEV based on flags; embeddings and text are routed accordingly.
  - Evidence:
    - `backend/app/services/vertex_ai_service.py` uses `LocalLLMService` when `USE_LOCAL_LLM`.
    - `backend/app/services/local_llm_service.py` (Ollama/OpenAI-compatible client).

---

## Preliminary Gaps Identified (to be validated in Parts 1–7)

- [gap:scoring_catalog_evidence]
  - Rule catalog and analyzer catalog implementations are referenced but not yet verified for: versioning, determinism, and pillar weight integrity under edge cases.
  - Files to inspect next: `app/services/rule_catalog.py`, `app/services/analyzer_catalog.py`, catalog assets (e.g., YAML).

- [gap:downstream_population_contracts]
  - Need to validate that a completed DCS aggregate row triggers consistent population of: issues lists, evidence artifacts with signed URLs, dashboards, and SEO toolkit surfaces.
  - Files to inspect next: `app/services/virtualized_issues.py`, `app/services/evidence_modals.py`, reporting/visual health routes.

- [gap:credits_edge_cases]
  - Validate reservation commit/refund correctness on partial failures, retries, cancellations, and idempotency across orchestration restarts.
  - Verify that `saved` credits reporting and SSE budget events match ledger outcomes.

- [gap:observability_signals]
  - Confirm Prometheus metrics for scoring runs, cache hits, budget events, and external calls are exported and visible in dashboards; validate log redaction.

- [gap:security_privacy_surface]
  - Check SSE and evidence links for privacy redaction (no vendor identifiers or raw storage URIs); confirm short TTLs across all artifacts.

- [gap:performance_costing]
  - Reconcile PSI sampling configuration with cost estimates and ensure large sites do not regress; confirm TTL reuse rates via Data Reuse Chips and gateway cache headers.

- [gap:testing_coverage_alignment]
  - Cross-check test coverage for: DCS recompute determinism, budgets estimate endpoint, evidence signing, SSE contracts, and project ownership on all DCS endpoints.
  - Reference baseline: `docs/test-agent-log.md` (multiple full-suite passes and targeted tests noted).

---

## Audit Areas (Structure for Parts 1–7)

Each area will include Severity, Description, Evidence (paths, excerpts, logs), Impact Analysis, Recommended Fix (with test cases), and Open Questions.

1) DCS Engine Core (Algorithm correctness, dependencies, performance)
2) LLM Integration & Usage (prompts, token efficiency, cost tracking, retry/fallback)
3) Database Model & Integrity (schemas, indexing, race conditions)
4) Downstream Data Population (completeness, signed URLs, dashboard hydration)
5) Scoring Logic & Accuracy (weights, edge cases, determinism, versioning)
6) Frontend Flows & UX (scan initiation → dashboards → toolkit, SSE UX)
7) Credits & Billing (deduction paths, refunds, idempotency, SSE budget)
8) Observability, Security & Scalability (metrics/logs/traces, redaction, cost)
9) Testing & CI/CD (unit/integration/e2e, coverage, artifacts)

---

## Prioritized Next Steps (Initiation)
1) Collect and pin rule/analyzer catalogs; validate `compute_dcs()` against catalog weights and dependency gating.
2) Trace end-to-end for a sample scan_id through `scan_results`, issues, artifacts, dashboards; verify signed URL issuance TTL <= 300s.
3) Exercise budgets: reserve → commit → refund on forced-refresh vs cache-hit paths; verify SSE budget event parity.
4) Validate SSE contracts end-to-end (ticket/cookie auth, typed events, retries) on Audit Dashboard and Scan Details page.
5) Inventory observability metrics and logs; confirm useful troubleshooting breadcrumbs for DCS incidents.
6) Map current automated tests to audit areas; identify missing high-value tests; plan additions.

Notes:
- Critical/High issues identified in Parts 1–7 will be created as GitHub issues and linked back to this document at the specific finding line.

## Phase Findings Index

- Part 0: Setup & Mapping – completed (see 'Findings (Part 0)' above).
- Part 1: DCS Engine Core – completed (see section below).
- Part 2: Orchestration & Aggregation – **CRITICAL ISSUES FOUND** (see Part 2 below).
- Part 3: Credits & Budgets – in progress.
- Part 4: Frontend Flows & UX – pending.
- Part 5: Scoring Catalogs – in progress.
- Part 6: Downstream Population – pending.
- Part 7: Observability & Security – pending.
- Part 8: Scalability & Cost – **CRITICAL ISSUES FOUND** (see Part 8 below).
- Part 9: Testing & CI/CD – pending.

---

## Part 2: Orchestration & Aggregation - CRITICAL PERFORMANCE ISSUES

### 🔴 CRITICAL: Scan Performance Bottleneck (1.5+ Hours)

**Severity**: CRITICAL  
**Impact**: User-facing scans taking 1.5+ hours, making the product unusable  
**Status**: Identified 2025-09-30

#### Root Causes Identified

1. **Sequential Crawling with Artificial Delays**
   - File: `backend/app/services/adapters/crawl_adapter.py`
   - `DELAY_BETWEEN_REQUESTS = 1.0` (line 30)
   - `MAX_PAGES = 100` (line 27)
   - `MAX_DEPTH = 3` (line 28)
   - **Impact**: 100 pages × 1 second delay = minimum 100 seconds just for delays
   - **Issue**: Synchronous crawling with hardcoded delays, no parallelization

2. **PSI Sampling Without Parallelization**
   - File: `backend/app/worker/aggregation.py`
   - Default `psi_sample_size = 10` (line 108)
   - Sequential processing in loop (lines 142-196)
   - Each PSI call via `call_provider_internal()` is synchronous
   - **Impact**: 10 pages × ~5-10 seconds per PSI call = 50-100 seconds minimum
   - **Issue**: No batch processing or concurrent execution

3. **Sequential External API Calls Per Page**
   - File: `backend/app/worker/aggregation.py`
   - GSC call for every page (lines 197-228)
   - SERP call for every page (lines 230-260)
   - **Impact**: 100 pages × (GSC + SERP) = 200+ sequential API calls
   - **Issue**: No batching, no parallelization, no intelligent sampling

4. **Async Crawler Disabled**
   - File: `backend/app/core/config.py`
   - `USE_ASYNC_CRAWLER: bool = False` (line 141)
   - Async implementation exists in `crawl_async_adapter.py` but not used
   - **Impact**: Missing 10-50x speedup from concurrent requests

5. **Aggregation Task Timeout Too Long**
   - File: `backend/app/worker/aggregation.py`
   - `soft_time_limit=900` (15 minutes), `time_limit=1200` (20 minutes) (line 40)
   - **Issue**: Allows tasks to run for 20 minutes before killing

#### Evidence

```python
# crawl_adapter.py - Sequential crawling
class CrawlAdapter(ProviderAdapter):
    MAX_PAGES = 100
    MAX_DEPTH = 3
    REQUEST_TIMEOUT = 30
    DELAY_BETWEEN_REQUESTS = 1.0  # 🔴 1 second delay per request

# aggregation.py - Sequential PSI processing
for page in crawled_pages:
    if page.url in psi_selected_urls:
        payload, _ttl, _src, _rkey = call_provider_internal(...)  # 🔴 Synchronous
        if payload:
            aggregates.merge_psi_data(page.url, payload)
```

#### Recommended Fixes (Priority Order)

**IMMEDIATE (Deploy Today)**

1. **Enable Async Crawler**
   ```python
   # backend/app/core/config.py
   USE_ASYNC_CRAWLER: bool = True  # Change from False
   ```
   - Expected speedup: 10-20x for crawling phase
   - Risk: Low (implementation already exists and tested)

2. **Reduce Crawl Limits for Quick Scans**
   ```python
   # backend/app/services/adapters/crawl_adapter.py
   MAX_PAGES = 50  # Reduce from 100
   MAX_DEPTH = 2   # Reduce from 3
   DELAY_BETWEEN_REQUESTS = 0.3  # Reduce from 1.0
   ```
   - Expected speedup: 2-3x
   - Add scan_type parameter: "quick" vs "deep"

3. **Reduce PSI Sample Size**
   ```python
   # backend/app/worker/aggregation.py
   psi_sample_size = int(cfg.get("psi_sample_size", 5))  # Reduce from 10
   ```
   - Expected speedup: 2x for PSI phase

4. **Batch External API Calls**
   - Don't call GSC/SERP for every page
   - Call once per domain with aggregated query
   - Expected speedup: 10-50x for external API phase

**SHORT TERM (This Week)**

5. **Implement Parallel PSI Processing**
   ```python
   # Use asyncio.gather() or Celery group for parallel PSI calls
   from celery import group
   psi_tasks = group(fetch_pagespeed.s(...) for url in psi_selected_urls)
   results = psi_tasks.apply_async()
   ```
   - Expected speedup: 5-10x for PSI phase

6. **Add Scan Type Configuration**
   - "quick": 25 pages, depth 1, 3 PSI samples
   - "standard": 50 pages, depth 2, 5 PSI samples
   - "deep": 100 pages, depth 3, 10 PSI samples

7. **Reduce Aggregation Timeout**
   ```python
   @celery.task(name="aggregation.aggregate_scan_results", 
                soft_time_limit=300,  # 5 minutes
                time_limit=600)       # 10 minutes
   ```

**MEDIUM TERM (Next Sprint)**

8. **Implement Smart Sampling**
   - Homepage + top 5 high-traffic pages (from GSC)
   - Skip low-value pages
   - Adaptive sampling based on site size

9. **Add Progress Caching**
   - Cache crawl results for 24 hours
   - Incremental scans (only new/changed pages)

10. **Implement Request Pooling**
    - Connection pooling for HTTP requests
    - Reuse sessions across requests

#### Testing Plan

1. **Baseline Measurement**
   - Run scan with current config, measure time
   - Expected: 1.5+ hours

2. **After Quick Wins (1-4)**
   - Expected: 10-15 minutes
   - Target: < 5 minutes for quick scan

3. **After Parallelization (5-7)**
   - Expected: 3-5 minutes
   - Target: < 2 minutes for quick scan

4. **After Optimization (8-10)**
   - Expected: 1-2 minutes
   - Target: < 1 minute for quick scan

---

## Part 8: Scalability & Cost - Performance Configuration Issues

### Configuration Audit

**Current Settings (backend/app/core/config.py)**

```python
# Async crawler disabled
USE_ASYNC_CRAWLER: bool = False  # 🔴 Should be True

# Scan orchestration
SCAN_SUBTASK_TIMEOUT_SECONDS: int = 1800  # 30 minutes - too long
SCAN_MAX_CONCURRENT_SUBTASKS: int = 5     # Could be higher

# No crawl-specific timeouts configured
```

**Current Adapter Settings (crawl_adapter.py)**

```python
MAX_PAGES = 100                    # 🔴 Too high for quick scans
MAX_DEPTH = 3                      # 🔴 Too deep for quick scans
REQUEST_TIMEOUT = 30               # Reasonable
DELAY_BETWEEN_REQUESTS = 1.0       # 🔴 Too slow, no parallelization
```

### Recommended Configuration Changes

**Immediate Changes**

```python
# backend/app/core/config.py
USE_ASYNC_CRAWLER: bool = True
SCAN_SUBTASK_TIMEOUT_SECONDS: int = 600  # 10 minutes
SCAN_MAX_CONCURRENT_SUBTASKS: int = 10

# Add new settings
CRAWL_MAX_PAGES_QUICK: int = 25
CRAWL_MAX_PAGES_STANDARD: int = 50
CRAWL_MAX_PAGES_DEEP: int = 100
CRAWL_DELAY_SECONDS: float = 0.3
PSI_SAMPLE_SIZE_QUICK: int = 3
PSI_SAMPLE_SIZE_STANDARD: int = 5
PSI_SAMPLE_SIZE_DEEP: int = 10
```

### Cost Impact Analysis

**Current State**
- 100 pages crawled
- 10 PSI calls
- 100 GSC calls (one per page)
- 100 SERP calls (one per page)
- **Total**: ~210 external API calls per scan
- **Time**: 1.5+ hours
- **Credits**: High consumption

**Optimized State (Quick Scan)**
- 25 pages crawled (parallel)
- 3 PSI calls (parallel)
- 1 GSC call (domain-level)
- 1 SERP call (domain-level)
- **Total**: ~30 external API calls
- **Time**: < 5 minutes (target: 2 minutes)
- **Credits**: 85% reduction

**Optimized State (Deep Scan)**
- 100 pages crawled (parallel)
- 10 PSI calls (parallel batch)
- 1 GSC call (domain-level)
- 3 SERP calls (top keywords)
- **Total**: ~15 external API calls
- **Time**: < 15 minutes (target: 10 minutes)
- **Credits**: 93% reduction

---

## Implementation Roadmap

### Phase 1: Emergency Performance Fixes (Today)
**Goal**: Reduce scan time from 1.5 hours to < 15 minutes

1. Enable async crawler (1 line change)
2. Reduce crawl limits (3 line changes)
3. Reduce PSI sample size (1 line change)
4. Remove per-page GSC/SERP calls (comment out loops)

**Estimated Time**: 30 minutes  
**Risk**: Low  
**Impact**: 80% time reduction

### Phase 2: Parallelization (This Week)
**Goal**: Reduce scan time to < 5 minutes

1. Implement parallel PSI processing with Celery groups
2. Add scan type configuration (quick/standard/deep)
3. Reduce aggregation timeout
4. Add progress indicators for each phase

**Estimated Time**: 4 hours  
**Risk**: Medium  
**Impact**: 90% time reduction from baseline

### Phase 3: Smart Optimization (Next Sprint)
**Goal**: Reduce scan time to < 2 minutes, reduce costs by 90%

1. Implement smart sampling (GSC-driven)
2. Add progress caching
3. Batch external API calls
4. Connection pooling

**Estimated Time**: 2 days  
**Risk**: Medium  
**Impact**: 95% time reduction, 90% cost reduction
