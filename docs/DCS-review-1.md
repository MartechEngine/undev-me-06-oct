# Martech Engine – DCS Technical Audit (CTO Report)

- Author: CTO (Acting)
- Status: Living Document (clean copy)
- Last Updated: 2025-09-29 00:13 IST

---

## Executive Summary

This is the definitive, engineer-grade technical audit of the Domain Citation Score (DCS) engine and its ecosystem. DCS is treated as the system heartbeat: a scan is only considered successful when downstream systems (SEO toolkit, audit pages, content generation, dashboards) are reliably populated.

Top 3 recommended actions (preliminary):
- [Placeholder] Will be finalized after Parts 1–7; initial candidates include: score catalog verification and determinism; credit reservation edge-cases; end-to-end data population validations.

---

## TODO Checklist

### Phase 0  Foundations & Scaffolding
- [] Backend scaffolds: `backend/app/services/catalog_versioning.py`, `backend/app/services/evidence_mapping_service.py`, `backend/app/services/sse_fallback.py`, `backend/app/services/progress_weights.py`, `backend/app/services/budget_dashboard_service.py`
- [] Endpoint scaffold: `backend/app/api/v1/endpoints/budget_dashboard.py`
- [] Frontend utilities: `frontend/src/lib/eventBatcher.ts`, `frontend/src/lib/offlineQueue.ts`, `frontend/src/lib/sseFallback.ts`, `frontend/src/lib/progressWeights.ts`
- [] Test scaffolds: `backend/tests/test_dcs_weights.py`, `backend/tests/test_dcs_checksum.py`, `backend/tests/test_budget_dashboard.py`, `backend/tests/test_sse_fallback.py`, `backend/tests/test_evidence_security.py`


This checklist tracks the implementation status of recommended fixes from the DCS technical audit. Each task includes priority level and current status.

**Legend:**
- [✅] = Task completed
- [ ] = Task pending

### High Priority Tasks
- [] **DCS Engine Core Fixes**: Apply pillar weights correctly in aggregate_pillar_scores(), strengthen checksum to include weights and catalog metadata, persist catalog version/checksum in metrics_json
- [ ] **Missing Analyzer Implementations**: Implement missing subtask analyzers: mobile_friendly, content_length, backlinks, gsc_clicks or disable these rules in catalog (temporarily disabled unsupported rules in dcs_rules.yaml)
- [ ] **Unify Aggregation Logic**: Move aggregation from worker task into orchestrator service _aggregate_results() method
- [ ] **Implement Missing Subtasks**: Replace stub implementations for CONTENT_ANALYSIS, SECURITY_SCAN, COMPETITOR_ANALYSIS subtasks with real functionality
- [ ] **Downstream Population**: Evidence mapping service, artifact generation, signed URL security validation
- [ ] **Testing Coverage**: Add comprehensive test coverage for all recommended fixes across DCS engine, orchestration, credits, frontend, and catalogs

### Medium Priority Tasks
- [ ] **Progress Weighting**: Enhance progress calculation: Weight progress by estimated duration/credits rather than simple count
- [ ] **Graceful Cancellation**: Implement graceful cancellation: Add worker task cancellation signals and timeout handling
- [ ] **Credits Validation Fixes**: Fix Credits & Budgets: Extend reservation TTL to 2hrs, add commit/refund validation, implement robust SSE fallback (default reservation TTL now 7200s)
- [ ] **Budget Dashboard**: Add budget dashboard: Endpoint to list active reservations with filtering by user/project/status
- [ ] **Frontend SSE Reliability**: Improve Frontend SSE: Implement Redis-less fallback, add event batching, offline queue for missed events
- [ ] **Catalog Versioning**: Enhance Catalogs: Implement formula execution, catalog versioning API, integrate AnalyzerCatalog into compute pathway

---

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
- Part 2: Orchestration & Aggregation – pending.
- Part 3: Credits & Budgets – pending.
- Part 4: Frontend Flows & UX – pending.
- Part 5: Scoring Catalogs – pending.
- Part 6: Downstream Population – pending.
- Part 7: Observability & Security – pending.
- Part 8: Scalability & Cost – pending.
- Part 9: Testing & CI/CD – pending.

---

## Part 1 – DCS Engine Core (Backend)

### Findings (Verified)
- [catalog_loaded] `backend/app/config/dcs_rules.yaml` is loaded by `RuleCatalog` via `get_rule_catalog()` in `backend/app/services/rule_catalog.py`. Pillars/weights: technical 0.3, content 0.25, authority 0.25, experience 0.15, schema 0.05. Scoring version: `scoring_v1`.
- [compute_logic] `backend/app/services/score_aggregation.py::compute_dcs()` computes DCS from analyzer results using rule weights; metrics emitted from `backend/app/services/metrics.py`. Returns `dcs`, `per_rule`, `catalog_version`, `catalog_checksum`.
- [pillar_agg] `aggregate_pillar_scores()` averages per-rule badness per pillar and inverts to 0–100; pillar weights not applied.
- [endpoint_contract] `backend/app/api/v1/endpoints/dcs_results.py::get_scan_summary()` recomputes from persisted analyzer_results and returns `DCSScore` + pillar breakdown using `RuleCatalog.get_pillar_weights()` for display.
- [crud_fallback] `backend/app/crud/scan_result.py::update_scan_result()` populates `dcs_score` when only analyzer_results are provided. Covered by `backend/tests/test_crud_scan_result.py`.
- [analyzer_results_source] `backend/app/worker/aggregation.py::ScanAggregates._to_analyzer_results()` emits scores for several rules but not all catalog items (e.g., `mobile_friendly`, `content_length`, `backlinks`, `gsc_clicks`).
- [checksum_behavior] Checksum built from rule IDs and per-rule scores; does not include pillar/rule weights → risk of silent drift.

### Gaps / Risks
- [pillar_weight_ignored] High. Pillar weights not applied to overall or pillar aggregation.
- [rule_formula_unused] Medium. Catalog `formula` fields unused; analyzer derivation hardcoded.
- [missing_rules_coverage] Medium. Enabled rules without analyzer outputs inflate `SCORING_MISSING_RULES` and skew coverage.
- [checksum_weak] Medium. Checksum insensitive to weight changes.
- [catalog_version_flow] Low. `aggregation.aggregate_scan_results()` does not persist catalog version/checksum into `metrics_json`.
- [analyzer_catalog_unused] Low. `backend/app/services/analyzer_catalog.py` unused in compute path.

### Recommended Fixes
- [apply_pillar_weights] Adopt either pillar-first or rule-first weighting and update `aggregate_pillar_scores()` to weighted averages.
- [strengthen_checksum] Include `scoring_version`, pillar weights, per-rule weights/enabled flags, and optionally catalog file bytes in checksum.
- [persist_catalog_meta] Persist `catalog_version` and `catalog_checksum` in `metrics_json` from aggregation; surface via summary endpoint.
- [close_rule_gaps] Emit analyzer results for `mobile_friendly`, `content_length`, `backlinks`, `gsc_clicks` or set them `enabled: false` until supported.
- [align_with_analyzer_catalog] Centralize derivations through `AnalyzerCatalog` to match catalog intent.

### Tests to Add / Keep
- [test:weights_effect] DCS changes when pillar/rule weights change.
- [test:checksum_drift] Checksum changes when pillar/rule weights change.
- [test:pillar_weighted_avg] `aggregate_pillar_scores()` uses weighted averages.
- [test:catalog_meta_persisted] `metrics_json` contains `catalog_version` and `catalog_checksum` and endpoint returns them.
- [test:missing_rules_visibility] Assert `SCORING_MISSING_RULES` increments with enabled but absent analyzer outputs.

---

## Part 2 – Orchestration & Aggregation (Backend)

### Findings (Verified)
- [state_machine] `backend/app/models/scan_orchestration.py` defines 7-stage state machine: `QUEUED` → `RESERVING_CREDITS` → `RUNNING_SUBTASKS` → `AGGREGATING` → `AI_ENRICHMENT` → `SCORING` → `COMPLETED`|`FAILED`|`CANCELED`. Valid transitions enforced in `backend/app/services/scan_orchestration_service.py::_is_valid_transition()`.
- [subtask_planning] `backend/app/services/scan_orchestration_service.py::_plan_subtasks()` creates dependency graph for `comprehensive` scans (crawl→technical/content/performance/accessibility/security→ai_citation→ai_readiness→faq_snippets) and simpler `quick`/`competitor` flows. Supports parallel execution with `depends_on` arrays.
- [dependency_checking] `_check_subtask_dependencies()` validates all prerequisite subtasks completed before starting dependent ones. Subtasks track `retry_count`, `max_retries=2`, and `timeout_minutes`.
- [progress_tracking] `_update_orchestration_progress()` computes percentage from completed/failed subtasks. Stage transitions emit SSE `STAGE_CHANGED` events with progress data via `_emit_scan_event()`.
- [credit_management] `_reserve_credits()` reserves estimated amount at orchestration start, `_finalize_orchestration()` commits on success or refunds on failure/cancellation. SSE `BUDGET_UPDATED` events track reserved/consumed credits.
- [stage_handlers] Each stage has specific handler: `_start_eligible_subtasks()` for `RUNNING_SUBTASKS`, `_aggregate_results()` for `AGGREGATING`, `_enrich_with_ai()` for `AI_ENRICHMENT` (gated by `USE_VERTEX_AI_ENRICHMENT` flag), `_calculate_scores()` for `SCORING`.
- [error_handling] Subtask failures trigger retry (if `retryable` and under `max_retries`) or orchestration failure (if critical). `_check_orchestration_failure()` fails entire scan on critical subtask failures.
- [sse_events] All stage transitions emit SSE events via `backend/app/core/sse_manager.py`. Events include: `SCAN_STARTED`, `STAGE_CHANGED`, `SUBTASK_STARTED/COMPLETED/FAILED`, `BUDGET_UPDATED`, `AI_RESPONSE_READY`, `AI_ERROR`.
- [aggregation_worker] `backend/app/worker/aggregation.py::aggregate_scan_results()` merges crawled pages, PSI data, GSC/SERP data into analyzer_results, computes DCS via `compute_dcs()`, persists to `scan_results` table, and emits completion SSE event.

### Gaps / Risks
- [stub_implementations] Medium. Many subtask types (e.g., `CONTENT_ANALYSIS`, `SECURITY_SCAN`, `COMPETITOR_ANALYSIS`) are stubbed and return mock data, potentially misleading users about scan completeness.
- [aggregation_handling] Medium. `_aggregate_results()` is empty in orchestrator service; actual aggregation logic lives in `aggregation.py` worker task, creating potential disconnect between orchestration intent and execution.
- [progress_precision] Low. Progress calculation based on subtask count completion, not actual work done (e.g., large crawl jobs vs small analysis jobs counted equally).
- [cancellation_graceful] Low. Scan cancellation refunds credits but doesn't guarantee in-flight subtasks stop; worker tasks may complete after cancellation.
- [ai_enrichment_failure] Low. AI enrichment failures don't fail the scan; processing continues to scoring regardless of AI success/failure.
- [metrics_consistency] Low. Aggregation worker computes detailed metrics but orchestrator stage handlers don't validate or enrich them.

### Recommended Fixes
- [implement_missing_subtasks] Prioritize implementing real `CONTENT_ANALYSIS`, `SECURITY_SCAN`, `COMPETITOR_ANALYSIS` subtasks to replace stubs and provide meaningful scan results.
- [unify_aggregation] Move aggregation logic from worker task into orchestrator service `_aggregate_results()` method for better encapsulation and testing.
- [progress_weighting] Weight progress by estimated duration/credits rather than simple count: `progress = Σ (completed_subtask_weight / total_weight) * 100`.
- [graceful_cancellation] Implement worker task cancellation signals and timeout handling to ensure cancelled scans stop cleanly.
- [ai_failure_handling] Consider making AI enrichment failures cause scan failure in production (currently always proceeds to scoring).
- [stage_validation] Add pre/post conditions for each stage to ensure data consistency and catch integration issues early.

### Tests to Add / Keep
- [test:state_machine_transitions] All valid/invalid state transitions work correctly, including edge cases like rapid transitions and concurrent operations.
- [test:subtask_dependencies] Dependency chains execute correctly (e.g., AI citation requires crawl completion), failed dependencies block dependent tasks.
- [test:credit_lifecycle] Reserve → commit on success, reserve → refund on failure/cancellation, with correct SSE budget events.
- [test:progress_accuracy] Progress percentage reflects actual work done, not just task count; handles partial failures gracefully.
- [test:sse_event_sequence] Complete scan lifecycle emits correct SSE events in proper order with accurate data.
- [test:orchestration_recovery] Orchestration resumes correctly after restart, handles partial failures, and maintains state consistency.
- [test:stub_replacement] When implementing real subtasks, ensure they integrate seamlessly with existing orchestration framework.

### Evidence
- `backend/app/models/scan_orchestration.py`
- `backend/app/services/scan_orchestration_service.py`
- `backend/app/worker/aggregation.py`
- `backend/app/core/sse_manager.py`
- `backend/app/services/credit_service.py`, `backend/app/crud/credit_reservation.py`
- `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`
- `backend/app/api/v1/endpoints/dcs_results.py`

---

## Part 3 – Credits & Budgets (Backend)

### Findings (Verified)
- [credit_model] `backend/app/models/credit_reservation.py` implements append-only ledger with `reserved_amount`, `committed_amount`, `refunded_amount`, and status transitions (`active` → `committed`/`refunded`/`expired`). Check constraints enforce valid status values.
- [reservation_service] `backend/app/services/credit_service.py` provides async wrapper with idempotency keys for `reserve_credits()`, `commit_credits()`, `refund_credits()`. Uses deterministic reservation keys: `purpose:user_id:timestamp:uuid`.
- [balance_calculation] `check_sufficient_credits()` computes available balance as `balance - active_holds`. Active holds are reservations that haven't been committed or refunded.
- [budget_endpoints] `backend/app/api/v1/endpoints/budgets.py` provides REST API for reserve/commit/refund with single-flight locking and SSE event emission. Supports idempotency via `idempotency_key` in metadata.
- [sse_budget_events] `backend/app/services/budgets_events.py::publish_budget_update()` emits `BUDGET_UPDATED` SSE events via Redis pub/sub with fallback to direct SSE. Events include `reserved`, `committed`, `refunded`, `saved`, `status`.
- [estimation_endpoint] `POST /estimate` uses `ScanOrchestrationService._plan_subtasks()` and `_estimate_credits()` to provide pre-scan cost breakdown matching orchestration planner.
- [sse_streaming] `GET /projects/{project_id}/{envelope_id}/events` provides streaming SSE endpoint for real-time budget updates with Redis-based pub/sub.
- [budget_integration] Orchestration service emits `BUDGET_UPDATED` events on reserve/commit/refund. Gateway service emits on commit/refund for external provider calls.
- [metrics] `BUDGET_EVENTS` Prometheus counter tracks budget event frequency by status. `COST_UNITS`, `COST_CENTS` track external provider costs.

### Gaps / Risks
- [reservation_ttl] Low. Reservations expire after 900s (15min) default; scans taking longer may fail mid-execution. Orchestration uses 3600s (1hr) TTL for scan reservations.
- [partial_commit] Medium. `commit_reservation()` accepts partial amounts but orchestrator always commits full reserved amount. No validation that committed ≤ reserved.
- [refund_logic] Medium. `refund_credits()` doesn't validate refund amounts against uncommitted portions. Could allow over-refunding if called multiple times.
- [sse_fallback] Low. Redis failure falls back to direct SSE emission but requires event loop; may miss events during Redis outages.
- [idempotency_window] Low. Reservation keys include timestamp but no cleanup of expired keys; potential for key collisions over time.
- [budget_visibility] Low. No endpoint to list all active reservations for a user/project; troubleshooting requires database queries.

### Recommended Fixes
- [extend_reservation_ttl] Increase default reservation TTL to 7200s (2hrs) and add background task to extend active scan reservations.
- [add_commit_validation] Validate `committed_amount ≤ reserved_amount` in `commit_reservation()` and return error if exceeded.
- [add_refund_validation] Track `max_refundable = reserved_amount - committed_amount` and validate refunds don't exceed this amount.
- [robust_sse_fallback] Implement Redis-less SSE fallback using in-memory queues or database polling for high availability.
- [reservation_cleanup] Add background task to clean up expired reservation keys and prevent accumulation.
- [budget_dashboard] Add endpoint to list active reservations with filtering by user/project/status for better visibility.

### Tests to Add / Keep
- [test:reservation_lifecycle] Reserve → commit → refund cycle works correctly with proper balance updates and SSE events.
- [test:partial_operations] Test partial commits/refunds with validation that amounts don't exceed limits.
- [test:concurrent_reservations] Multiple simultaneous reservations for same user work correctly with single-flight locking.
- [test:sse_budget_events] Budget events stream correctly via SSE endpoint and include all required fields.
- [test:estimation_accuracy] Estimate endpoint matches actual orchestration costs for various scan types and configurations.
- [test:reservation_expiry] Reservations expire correctly and prevent further commits/refunds after expiry.
- [test:idempotency] Duplicate requests with same idempotency key return same result without side effects.

### Evidence
- `backend/app/models/credit_reservation.py`
- `backend/app/services/credit_service.py`
- `backend/app/api/v1/endpoints/budgets.py`
- `backend/app/services/budgets_events.py`
- `backend/app/services/scan_orchestration_service.py`
- `backend/app/services/gateway_service.py`
- `backend/app/services/metrics.py`
- `backend/app/crud/credit_reservation.py`
- `backend/tests/test_gateway_budget_sse.py`

---

## Part 4 – Frontend Flows (Audit Dashboard, SSE)

### Findings (Verified)
- [dashboard_structure] `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx` implements comprehensive dashboard with domain selector, scan controls, DCS score gauge, critical issues preview, ACS overview, and real-time budget estimates via `DataReuseChips`.
- [sse_integration] `frontend/src/lib/sse.ts` provides robust SSE client with connection management, automatic reconnection, offline handling, and typed event listeners for `BUDGET_UPDATED`, `STAGE_CHANGED`, `SCAN_STARTED/COMPLETED/FAILED` events.
- [api_hooks] `frontend/src/hooks/useApi.ts` provides React Query hooks for all DCS endpoints: `useLatestScanSummary`, `useLatestDCSIssues`, `useACSOverview`, `useACSRecommendations`, with proper error handling and 404 fallbacks.
- [real_time_updates] Dashboard uses `useDashboardEvents` hook to listen for budget events and invalidate relevant queries. Budget chips show live cost estimates and cache savings with refresh functionality.
- [scan_controls] Dashboard provides "Quick Audit" and "Deep Audit" buttons with disabled states during active scans. Uses `useCreateScan` and `useCancelScan` hooks with proper loading states and toast notifications.
- [domain_selection] Domain selector shows primary/competitor domains with validation states. Integrates with `usePrimaryDomain` and `useProjectDomains` hooks for real-time domain management.
- [progress_tracking] `RecentScanRow` component shows scan status with progress bars. Uses polling queries (`refetchInterval: 4000`) for active scans and SSE events for real-time updates.
- [error_handling] Comprehensive error handling with user-friendly alerts for API failures. Graceful degradation when services are unavailable (e.g., shows "No issues yet" instead of errors).
- [accessibility] Extensive accessibility features: `AccessibilityAnnouncement` for screen readers, proper ARIA labels, keyboard navigation, and loading state announcements.

### Gaps / Risks
- [sse_reliability] Low. SSE connection depends on Redis backend; fallback to direct SSE may miss events during Redis outages. No offline queue for missed events.
- [progress_accuracy] Medium. Progress calculation shows percentage but doesn't account for actual work complexity (e.g., large sites vs small sites counted equally).
- [real_time_consistency] Low. Dashboard relies on query invalidation for real-time updates; rapid SSE events may cause UI thrashing or missed updates.
- [cache_invalidation] Medium. Budget estimate queries use `staleTime: 60_000` but may show stale data if underlying scan data changes frequently.
- [error_recovery] Low. No automatic retry for failed API calls; users must manually refresh or retry actions.
- [loading_states] Low. Some components show loading states but don't handle partial failures gracefully (e.g., partial API responses).

### Recommended Fixes
- [robust_sse_fallback] Implement Redis-less SSE fallback using database polling or WebSocket upgrade for high availability.
- [event_batching] Batch rapid SSE events to prevent UI thrashing; use debouncing for budget estimate updates.
- [progress_weighting] Weight progress by actual work done (e.g., pages processed, API calls made) rather than just task count.
- [offline_queue] Implement offline event queue for SSE events when connection is lost; sync when reconnected.
- [retry_mechanism] Add automatic retry with exponential backoff for failed API calls, especially for scan operations.
- [partial_failure_handling] Handle partial API responses gracefully; show available data with warnings for missing portions.

### Tests to Add / Keep
- [test:sse_reconnection] SSE client reconnects correctly after network interruptions with proper event replay.
- [test:budget_estimate_accuracy] Budget estimates match actual scan costs within reasonable variance.
- [test:scan_controls_disabled] Scan controls are properly disabled during active scans and re-enabled when complete.
- [test:real_time_budget_updates] Budget chips update in real-time via SSE events with correct invalidation.
- [test:domain_selection_validation] Domain selector shows correct primary/competitor status and validation states.
- [test:accessibility_compliance] Dashboard meets WCAG guidelines with proper screen reader support and keyboard navigation.
- [test:error_recovery] Graceful handling of partial failures and network issues with user-friendly error messages.
- [test:progress_tracking] Scan progress reflects actual work done, not just task completion percentage.

### Evidence
- `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`
- `frontend/src/lib/sse.ts`
- `frontend/src/hooks/useApi.ts`
- `frontend/src/components/dashboard/DCSScoreGauge.tsx`
- `frontend/src/components/common/DataReuseChips.tsx`
- `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/__tests__/page.test.tsx`
- `frontend/src/lib/api/scans.ts`, `frontend/src/lib/api/dcs.ts`
- `frontend/src/hooks/useDcs.ts`

---

## Part 5 – Catalogs (Rules/Analyzers) Versioning & Determinism

### Findings (Verified)
- [catalog_structure] `backend/app/config/dcs_rules.yaml` defines versioned catalog with `scoring_version: "scoring_v1"` and 5 pillars (technical 0.3, content 0.25, authority 0.25, experience 0.15, schema 0.05) with rule definitions including weights, types, and formulas.
- [rule_catalog_service] `backend/app/services/rule_catalog.py` loads YAML catalog with validation, provides `get_pillar_weights()`, `get_rules_for_pillar()`, `get_rule()`, and `get_rule_by_name()` methods with global singleton pattern.
- [analyzer_catalog] `backend/app/services/analyzer_catalog.py` provides registry of analyzer functions with built-in implementations for each rule type, but is not currently integrated into the compute pathway.
- [versioning_scheme] Catalog supports versioning via `scoring_version` field but lacks version history or migration support. No automatic catalog updates or A/B testing capabilities.
- [determinism_factors] Current `compute_dcs()` checksum only includes rule IDs and per-rule scores, excluding pillar weights, rule weights, enabled flags, and catalog file content.
- [rule_formula_unused] Catalog `formula` fields are defined but unused; analyzer logic is hardcoded in `ScanAggregates._to_analyzer_results()` instead of using declarative formulas.
- [rule_coverage_gaps] Catalog defines rules not implemented by aggregators (e.g., `mobile_friendly`, `content_length`, `backlinks`, `gsc_clicks`), causing `SCORING_MISSING_RULES` metric increments.
- [global_singleton] `get_rule_catalog()` returns singleton instance; no support for multiple concurrent catalog versions or runtime catalog switching.

### Gaps / Risks
- [version_drift] High. No mechanism to track catalog changes or ensure backward compatibility when rules are modified.
- [checksum_incomplete] High. Checksum doesn't capture rule/pillar weights or enabled flags, allowing silent scoring changes.
- [formula_unused] Medium. Declarative formulas in catalog are ignored; analyzer logic hardcoded and potentially divergent.
- [analyzer_disconnected] Medium. AnalyzerCatalog exists but unused; risk of analyzer implementations drifting from catalog intent.
- [rule_gaps] Medium. Missing analyzer implementations for several catalog rules reduces scoring accuracy and inflates missing rules metrics.
- [version_management] Low. No catalog versioning API or migration support; manual updates only.

### Recommended Fixes
- [enhance_checksum] Include `scoring_version`, pillar weights, per-rule weights, enabled flags, and optionally catalog file hash in checksum computation.
- [implement_formulas] Use catalog `formula` fields in analyzer logic; support parameterized formulas with variable substitution.
- [catalog_versioning] Add catalog version tracking with API endpoints for listing versions, setting active version, and migration support.
- [rule_implementation] Implement missing analyzers for `mobile_friendly`, `content_length`, `backlinks`, `gsc_clicks` or disable these rules in catalog until supported.
- [integrate_analyzer_catalog] Wire `AnalyzerCatalog` into compute pathway to centralize analyzer logic and ensure catalog consistency.
- [validation_schema] Add JSON schema validation for catalog files to catch structural errors early.

### Tests to Add / Keep
- [test:checksum_completeness] Checksum changes when pillar weights, rule weights, or enabled flags change (not just scores).
- [test:catalog_versioning] Catalog versions are properly tracked and can be switched at runtime.
- [test:formula_execution] Catalog formulas produce correct results when executed with test data.
- [test:rule_coverage] All enabled catalog rules have corresponding analyzer implementations.
- [test:backward_compatibility] Older scan results can be recomputed with newer catalog versions.
- [test:analyzer_catalog_integration] AnalyzerCatalog provides consistent results with hardcoded implementations.

### Evidence
- `backend/app/config/dcs_rules.yaml`
- `backend/app/services/rule_catalog.py`
- `backend/app/services/analyzer_catalog.py`
- `backend/app/services/score_aggregation.py`
- `backend/app/worker/aggregation.py`
- `backend/app/services/metrics.py`

---

## Part 6 – Downstream Population (Issues, Artifacts, Dashboards)

### Findings (Verified)
- [issues_model] `backend/app/models/scan_issue.py` defines `ScanIssue` model with fields for issue metadata, affected pages, metrics, and relationships to scans/projects. Supports severity levels and freshness states.
- [virtualized_issues] `backend/app/services/virtualized_issues.py` provides paginated, server-side filtered/sorted issue retrieval with `get_issues_page()` method. Handles large issue tables with performance optimization.
- [evidence_service] `backend/app/services/evidence_modals.py` generates signed URLs for secure artifact access with 300s TTL limit. Supports multiple evidence types: crawl, PSI, GSC, SERP data with screenshots.
- [signed_urls] `backend/app/services/signed_urls.py` implements secure URL generation for GCS artifacts with configurable TTL and access validation.
- [artifact_storage] `backend/app/models/scan_orchestration.py` includes `ScanArtifact` model for tracking generated artifacts with storage URIs, metadata, and access tracking.
- [dashboard_integration] `backend/app/api/v1/endpoints/dcs_results.py` provides comprehensive endpoints for scan summaries, issue lists, evidence access, and artifact signed URLs with proper authorization.
- [bulk_actions] `backend/app/services/bulk_actions.py` enables bulk operations on issues (action plans, CSV export, marking ignored) with preview functionality.
- [real_time_updates] Issues and evidence data flows through SSE events when scans complete, triggering frontend cache invalidation and UI updates.
- [dashboard_performance] Low. Dashboard queries may not scale for projects with thousands of issues; needs database query optimization.
- [evidence_freshness] Low. Evidence freshness states are hardcoded; no real-time tracking of data staleness.

### Recommended Fixes
- [implement_evidence_mapping] Create service to automatically generate issues from analyzer results and map evidence artifacts to issues.
- [artifact_generation] Implement actual artifact generation and storage during aggregation phase (JSON reports, CSV exports, screenshots).
- [signed_url_security] Add artifact existence validation and user permission checks before generating signed URLs.
- [evidence_freshness_tracking] Implement real freshness tracking based on data source TTL and last update timestamps.
- [dashboard_optimization] Add database indexes and query optimization for large issue tables; implement issue archiving for old scans.
- [bulk_action_execution] Implement actual bulk action execution beyond preview (CSV generation, issue status updates).

### Tests to Add / Keep
- [test:issue_generation] Issues are correctly generated from analyzer results with proper severity mapping and affected page identification.
- [test:evidence_signed_urls] Signed URLs provide secure access with proper TTL enforcement and access logging.
- [test:virtualized_pagination] Issue pagination works correctly with filtering, sorting, and large datasets.
- [test:artifact_persistence] Artifacts are properly generated and stored during aggregation with correct metadata.
- [test:bulk_actions] Bulk actions execute correctly with proper validation and error handling.
- [test:dashboard_performance] Dashboard loads efficiently with thousands of issues and proper caching.

### Evidence
- `backend/app/models/scan_issue.py`
- `backend/app/services/virtualized_issues.py`
- `backend/app/services/evidence_modals.py`
- `backend/app/services/signed_urls.py`
- `backend/app/models/scan_orchestration.py`
- `backend/app/api/v1/endpoints/dcs_results.py`
- `backend/app/services/bulk_actions.py`
- `backend/app/core/sse_manager.py`
- `backend/tests/test_dcs_results_endpoints.py`

---

## Part 7 – Observability, Security & Testing Coverage

### Findings (Verified)
- [logging_setup] `backend/app/core/logging.py` provides structured logging with structlog, supporting both console (dev) and JSON (prod) formats with contextual information and proper log levels.
- [metrics_comprehensive] `backend/app/services/metrics.py` defines extensive Prometheus metrics including: external API calls, cache performance, budget events, scoring runs, worker errors, and feature extractor metrics.
- [sse_privacy] `backend/app/core/sse_manager.py` implements privacy redaction with configurable levels (`PUBLIC`, `INTERNAL`, `SENSITIVE`, `CONFIDENTIAL`). Automatically redacts sensitive keys, vendor data, and URL parameters.
- [sse_security] SSE connections require authentication via cookies or tickets; supports project-scoped filtering and user authorization. Heartbeat mechanism with 30s interval and 5min timeout.
- [error_tracking] Comprehensive error handling with structured logging and proper HTTP status code mapping. Global error handlers provide consistent API responses.
- [rate_limiting] Gateway service includes rate limiting for external API calls with circuit breaker patterns and provider allowlist enforcement.
- [test_coverage] Targeted tests present for DCS API endpoints and budgets SSE; full backend suite passes as per `docs/test-agent-log.md`.
- [security_headers] FastAPI includes security middleware with CORS configuration, CSRF protection, and secure headers.
- [auth_middleware] JWT-based authentication with refresh token rotation and secure token storage. User lockout mechanism for failed login attempts.

### Gaps / Risks
- [log_redaction] Medium. Logging doesn't consistently redact sensitive data (API keys, tokens, PII) across all services; relies on manual redaction patterns.
- [metrics_export] Medium. Prometheus metrics are defined but may not be properly exported to monitoring systems; no alerting rules configured.
- [error_monitoring] Low. No integration with error monitoring services (Sentry, Rollbar); errors are logged but not aggregated or alerted on.
- [security_scanning] Low. No automated security scanning (SAST/DAST) or dependency vulnerability monitoring in CI/CD pipeline.
- [audit_logging] Low. No comprehensive audit trail for user actions, data changes, or security events.
- [performance_monitoring] Low. No end-to-end performance monitoring or user experience metrics tracking.

### Recommended Fixes
- [enhance_log_redaction] Implement automatic PII/API key detection and redaction across all log statements using structured logging processors.
- [metrics_alerting] Set up Prometheus alerting rules for key metrics (error rates, latency, cache hit rates) with proper thresholds.
- [error_monitoring_integration] Integrate with error monitoring service for automatic error aggregation, alerting, and debugging.
- [security_scanning_pipeline] Add SAST/DAST scanning and dependency vulnerability checks to CI/CD pipeline.
- [audit_trail] Implement comprehensive audit logging for user actions, data modifications, and security events.
- [performance_monitoring] Add real user monitoring (RUM) and synthetic monitoring for end-to-end performance tracking.

### Tests to Add / Keep
- [test:log_redaction] Sensitive data is properly redacted in logs across all services.
- [test:sse_privacy_levels] Different privacy levels properly redact appropriate data in SSE events.
- [test:metrics_export] Prometheus metrics are correctly exported and can be scraped by monitoring systems.
- [test:security_middleware] Security headers, CORS, and authentication middleware work correctly.
- [test:error_handling] Error responses are properly formatted and don't leak sensitive information.
- [test:rate_limiting] Rate limiting and circuit breaker patterns work correctly under load.
- [test:auth_security] Authentication and authorization work correctly with proper token validation.

### Evidence
- `backend/app/core/logging.py`
- `backend/app/services/metrics.py`
- `backend/app/core/sse_manager.py`
- `backend/app/core/errors.py`
- `backend/app/services/gateway_service.py`
- `backend/app/middleware/`
- `backend/tests/test_dcs_results_endpoints.py`
- `backend/tests/test_gateway_budget_sse.py`
- `backend/tests/test_score_aggregation.py`
- `backend/tests/test_crud_scan_result.py`

---

## Appendix A – Core Data Flow, Caching & Hashing (Findings Only)
- [data_banks:ttl_cache_headers] `backend/app/services/data_banks.py::ttl_response_headers()` standardizes `x-cache-source`, `x-ttl-expires-at`, `x-ttl-remaining-seconds` for UI freshness; `cached_payload_decision()` returns `cache`|`cache-stale`|`miss` with metrics.
- [data_banks:singleflight_and_reuse] `get_or_fetch_external_api_payload()` uses canonical params + params_hash, TTL decision, and distributed single-flight; supports conditional reuse via special `_reuse_cached_row` paths and records source in CACHE_SRC metrics.
- [read_json_from_uri_security] `read_json_from_uri()` allows `gs://` and local files under `settings.LOCAL_STORAGE_DIR` only; path-hardened.
- [params_hash:normalization] `backend/app/services/params_hash.py` blocklists secrets/internal flags and normalizes provider params (psi url, serp query/location/device, keywords, backlinks); produces stable 32-char sha256 prefix.
- [rate_limit:redis_fixed_window] `backend/app/services/rate_limit.py` uses Redis INCR/EXPIRE per-second window with overrides via `RATE_LIMIT_OVERRIDES_JSON`; bypassed in DEV_MODE.

## Appendix B – Aggregation Specifics (Findings Only)
- [psi_sampling_strategy] `backend/app/worker/aggregation.py::aggregate_scan_results()` samples PSI pages using homepage_plus_topN with `psi_sample_size` from orchestration; ranks by homepage, structured data, title, path-length.
- [psi_merge_expected_shape] `ScanAggregates.merge_psi_data()` expects `lighthouseResult.categories.*.score` and audit metrics; current `psi_adapter.py` returns lighthouse flat scores (mismatch).
- [gsc_merge_expected_shape] `merge_gsc_data()` matches rows where `keys[0] == url`; `gsc_adapter.py` searchanalytics returns query-keyed rows by default (mismatch unless `dimensions: ["page"]`).
- [serp_merge_expected_shape] `merge_serp_data()` reads DFS-like `result[0].organic[]`; `serp_adapter.py` returns simple `results` list (mismatch).
- [serp_request_params] Aggregator calls SERP with `params={"keyword": target_url, "location_code": 2840}` which is unusual (keyword=URL); indicates placeholder wiring for Phase 3.
- [scores_persistence] Aggregation persists `scores_json=analyzer_results` and `metrics_json=stats` via `scan_result_crud.update_scan_result()`; does not persist catalog version/checksum.
- [stats_extras] Stats include PSI/GSC/SERP coverage summaries and optional LLM-readiness, content clusters, E-E-A-T, and FAQ recommendations; some are mock/heuristic in current phase.

## Appendix C – Catalogs/Compute/Determinism Consolidated Findings
- [duplicate_catalog_implementations] `backend/app/services/rule_catalog.py` (canonical) and `backend/app/services/dcs_scoring_service.py` both define RuleCatalog loaders (remove duplicate in the latter).
- [determinism_checksum_scope] `_generate_checksum()` in `score_aggregation.py` uses only rule IDs and per-rule scores; excludes pillar weights, rule weights, enabled flags, and catalog file hash.
- [pillar_weights_unused_in_overall] Overall DCS in `compute_dcs()` does not apply pillar weights; `aggregate_pillar_scores()` averages per pillar without pillar-weighting.
- [analyzer_catalog_not_in_compute_path] `analyzer_catalog.py` exists but analyzer derivations occur in `worker/aggregation.py::ScanAggregates._to_analyzer_results()`; catalog `formula` fields unused.
- [catalog_rule_coverage_mismatch] Rules present in `backend/app/config/dcs_rules.yaml` (e.g., `technical.mobile_friendly`, `content.content_length`) lack analyzer outputs.
- [catalog_version_usage] `dcs_results.py::get_scan_summary()` can accept catalog_version, but `worker/aggregation.py::aggregate_scan_results()` does not persist it into `metrics_json`.

## Appendix D – Gateway, Adapters, and Data Quality
- [provider_allowlist] `backend/app/services/adapters/registry.py` restricts providers/endpoints (psi, gsc, serp, crawl, dfs_backlinks, etc.).
- [gateway_core_resilience] `gateway_service.py::call_provider_internal()` enforces allowlist, project access, rate limiting, credit reserve/commit/refund, circuit-breaker-aware stale fallback, conditional ETag for crawl, and Prometheus metrics.
- [circuit_breaker_manager] `api_resilience/circuit_breaker.py` implements CLOSED/OPEN/HALF_OPEN; stats available.
- [fallback_manager_available_not_wired] `api_resilience/fallback_manager.py` provides multi-tier fallback and cache; not integrated into DCS data path.
- [adapter_schema_mismatch:*] PSI/GSC/SERP adapters return shapes that do not match aggregator expectations; backlinks path not yet consumed by aggregation.
- [reservation_ttl_mismatch] Gateway reserves TTL=900s which may be shorter than scan durations observed by orchestration.

## Appendix E – Frontend & SSE
- [dashboard_flows_verified] `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx` consumes latest summary, SSE events via `frontend/src/lib/sse.ts`.
- [sse_privacy_security] `backend/app/core/sse_manager.py` enforces privacy redaction levels and auth; heartbeat present.

## Appendix F – Observability & Tests
- [metrics_defined] `backend/app/services/metrics.py` includes external calls, cache, budget events, scoring runs, worker errors.
- [tests_present] `backend/tests/test_dcs_results_endpoints.py`, `test_gateway_budget_sse.py`, `test_score_aggregation.py`, `test_crud_scan_result.py` cover core paths; gaps persist for adapter↔aggregator contracts.

---

## Change Log / Notes
- This `DCS-review-1.md` is a cleaned, de-duplicated copy of `DCS-review.md` with non-printable characters removed and repeated sections consolidated.
- Duplicated sections removed:
  - "Repo-wide Findings (No Fixes)" duplicate block
  - Repeated "Core Data Flow, Caching & Hashing" and "Aggregation Specifics" blocks
- Corruption fixed: stray control characters in words like "backend", "aggregate", "formula", "results", etc., normalized.

