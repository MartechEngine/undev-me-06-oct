# Project Improvement Plan (Clean Copy)

## 1. Purpose & Scope
- Align Projects & Domain Management with existing 80% app foundation.
- Harden multi-domain workflows (primary + competitors) and downstream integrations (scans, GSC, rank tracker, reporting).
- Preserve compatibility with modules documented in `docs/master-architecture-map.md`, `docs/sitemap.md`, `frontend/src/components/settings/ProjectSettings.tsx`, and `backend/app/services/project_service.py`.

## 2. Current State Snapshot
- Projects expose a single `projects.domain` value surfaced via `ProjectSettings.tsx`.
- Competitor domains are stored client-side within generic JSON settings; no dedicated backend persistence.
- `DomainValidationService` validates only the primary domain.
- UI assumes a single canonical domain across dashboards, scans, SEO Toolkit, and reporting.
- GSC/GA integrations are planned (`docs/17_SETTINGS_AND_PREFERENCES.md`, `docs/18_SYSTEM_INTEGRATIONS.md`) but lack domain-scoped linkage.

## 3. Improvement Objectives
1. **Domain-Centric Model**: Single primary domain + up to four competitors, each with validation, integrations, downstream usage.
2. **Guided UX**: Wizard for onboarding, domain management console, AI competitor suggestions.
3. **Operational Resilience**: Scans/rank tracker/reporting auto-select primary domain; warn on invalid domains/integration lapses.
4. **Observability & Auditability**: Track domain lifecycle events, emit SSE/notifications.

## 4. Frontend / UX Enhancements
- **Project Creation Wizard**: Stepper (basics → domains → competitors → integrations); autosave; enforce max projects; primary required.
- **Dashboard Snapshot**: Highlight `primary_domain`, validation badges, competitors, quick actions.
- **Domain Management Panel**: Editable table (primary + competitors) with validation badges and integration chips; AI suggestion drawer (`/api/v1/projects/{id}/competitors/suggestions`).
- **Empty/Warning States**: Block scans/rank refresh without validated primary; reminders for domain-specific GSC connections.

### Frontend Wiring (Primary Domain Auto-Fetch)
- Use `usePrimaryDomain(projectId)` to prefill domain in scans, DCS/ACS quick-audit, and SEO Toolkit modules.
- Ensure competitor-focused modules continue using competitor domains only.

### Product Rules (2025-09-24)
- Primary domain required at project creation; competitors optional (max 4).
- Auto-fetch primary domain for project-centric workflows; competitor domains reserved for competitor analytics.

## 5. Backend Enhancements
- **Schema**: Add `project_domains`; migrate `projects.domain` → `projects.primary_domain` + FK; create `project_events`.
- **Services**: Extend `ProjectService`; add `ProjectDomainService`; adapt `DomainValidationService` (per-domain rules, SSE events); introduce `ProjectContextService`.
- **APIs**: Expand `/api/v1/projects/*` domain CRUD + validation; competitor suggestions endpoint.
- **Integrations**: Domain-scoped GSC/GA credentials; ensure scans resolve domains via `ProjectContextService`.

## 6. Data Flow & Propagation
- Primary domain changes → invalidate/repopulate `ProjectContextService`, regenerate scan payloads, emit notifications.
- Competitor additions → update Market Research/Rank Tracker contexts; emit `COMPETITOR_ADDED` SSE.
- Integration states stored per domain; UI badges reflect sync status.

## 7. Implementation Phases (Projects & Domains)
- **Phase 0 – Prereqs**
  - [✅] ADR summarizing schema changes (ADR-0004).
  - [✅] Update OpenAPI + architecture references.
- **Phase 1 – Backend Foundation**
  - [✅] Migrations (`project_domains`, `project_events`, integration tables).
  - [✅] Service refactors (`ProjectService`, `DomainValidationService`, `ProjectContextService`).
  - [✅] API endpoints, SSE events, unit test scaffolding.
- **Phase 2 – Frontend UX**
  - [✅] Creation wizard, domain management updates, dashboard snapshot, hooks alignment.
- **Phase 3 – Integrations & Automation**
  - [ ] Wire GSC/GA per domain; schedule sync jobs.
  - [ ] Update scans/rank tracker to consume `ProjectContextService`.
  - [ ] Handle archived domains in Project Memory/Data Bank pipelines.
- **Phase 4 – Polish & QA**
  - [ ] Observability dashboards & alerts (validation success/failure).
  - [ ] Refresh documentation/runbooks.
  - [ ] End-to-end regression tests (backend + frontend).

## 8. Open Questions
- Credit usage for competitors? → **No** separate quota; use existing project-level budget.
- AI competitor suggestion approval? → **Auto-add** high-confidence with audit logs.
- Domain validation retention? → Keep 12–18 months; purge during archival jobs.
- Deleted domains in reports? → **Retain metrics**; mark as `archived` to exclude from new analyses.

## 9. Progress Checklist (Projects & Domains)
- **Phase 0: Docs & Alignment**
  - [✅] Finalize `docs/project-improvement.md`, architecture map, system docs.
  - [✅] Record ADR-0004.
  - [✅] Produce backend checklist (`docs/project-backend-checklist.md`).
- **Stakeholder Inputs & Policies**
  - [✅] Credit usage stance (shared pool).
  - [✅] AI competitor auto-add approved.
  - [✅] Validation retention + archived policy defined.
- **Phase 1A: Schema & ORM**
  - [✅] Draft Alembic migrations (`project_domains`, `primary_domain_id`).
  - [✅] Backfill + verification steps (staging dry run, production checklist).
  - [✅] Update ORM models (`Project`, `ProjectDomain`, `DomainValidationResult`, `ProjectEvent`).
- **Phase 1B: Services & Context Layer**
  - [✅] Implement `ProjectDomainService` CRUD + limits.
  - [✅] Add `ProjectContextService` cache + pub/sub.
  - [✅] Refactor `DomainValidationService` for domain IDs + SSE events.
  - [✅] Introduce `ProjectEventService` for lifecycle events.
- **Phase 1C: API & Schema Updates**
  - [✅] Extend `/projects` router with domain CRUD.
  - [✅] Add competitor suggestion endpoint + SSE wiring.
  - [✅] Update Pydantic schemas + OpenAPI export.
    - [✅] Regenerate OpenAPI (`backend/docs/openapi.{json,yaml}`).
    - [✅] Publish spec updates (`docs/20_API_ENDPOINTS_SPECIFICATION.md`).
- **Phase 2: Frontend Enhancements**
  - [✅] Creation wizard (primary + competitor steps).
  - [✅] Domain management console.
  - [✅] Dashboard snapshot improvements.
- **Phase 3: Integrations & Automation**
  - [ ] Wire GSC/GA credentials per domain.
  - [ ] Update scan orchestration / rank tracker domain resolution.
  - [ ] Implement archived-domain handling in downstream pipelines.
  > Deferred: Revisit in the next planning cycle (week of 2025-10-06) once current testing backlog and Phase 4 items are addressed.
- **Phase 4: Polish & QA**
  - [ ] Observability dashboards + alerts.
  - [ ] Updated docs/runbooks.
  - [ ] Regression testing (post TODO backlog).

---

## 10. DCS & ACS Improvement Plan (Phased)
All tasks reference concrete files. Vertex AI is leveraged via `backend/app/services/vertex_ai_service.py`. DataForSEO Content Analysis is **explicitly excluded**; we continue using existing SERP/Backlinks APIs only.

### Phase 1 – Foundations & Quick Wins (Backend)
- [✅] Brainstorming doc (`docs/DCS-ACS improvement.md`).
- [✅] PSI sampling (reduce per-page PSI)
  - Code: `backend/app/worker/aggregation.py`.
  - Action: Homepage + top-N sample (config `scan_config["psi_sample_size"]`). Update FE credit estimates.
- [✅] Default conditional fetch + stale-OK cache
  - Code: `backend/app/worker/crawl.py`, `backend/app/services/gateway_service.py`.
  - Action: Use conditional headers by default; add `stale_ok=true` to `call_provider_internal(...)`; track cache metrics.
- [✅] Batch DB writes for crawl persistence
  - Code: `backend/app/worker/crawl.py`.
  - Action: Batch upserts/facts (e.g., 50 items); commit once per batch; use SQLAlchemy Core `ON CONFLICT`.
- [✅] Unify SSE emissions
  - Code: `backend/app/core/sse_manager.py`, `backend/app/worker/{crawl.py,pagespeed.py,aggregation.py,orchestrator.py}`.
  - Action: Route all worker updates through `sse_manager.publish_event(...)`.
- [✅] Robust provider failure handling (PSI/DataForSEO)
  - Code: `backend/app/worker/pagespeed.py`, `backend/app/worker/aggregation.py`, `backend/app/services/gateway_service.py`, `backend/app/services/metrics.py`.
  - Action: Circuit breaker, stale cache fallback, SSE `PARTIAL_RESULTS_AVAILABLE`, credit refunds.
- [✅] AI enrichment via Vertex AI (feature flag)
  - Code: `backend/app/services/scan_orchestration_service.py` (`_enrich_with_ai()`), `backend/app/services/vertex_ai_service.py`.
  - Action: Use `VertexAIService.generate_text(...)` in `AI_ENRICHMENT` to produce 5–10 prioritized actions (schema gaps, PSI sample, backlinks). Gate with `USE_VERTEX_AI_ENRICHMENT`; estimate credits.
- [✅] Local AI parity for enrichment (DEV)
  - Code: `backend/app/services/scan_orchestration_service.py`, `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`.
  - Action: Ensure enrichment respects `USE_LOCAL_LLM`/`USE_RAG_API` flags and routes to local LLM via rag-api Docker when in DEV, falling back to Vertex AI otherwise; log provider choice for auditing.
- [✅] LLM-readiness rubric for top pages
  - Code: `backend/app/worker/aggregation.py`, `backend/app/services/vertex_ai_service.py`.
  - Action: Score homepage + sampled pages on answerability, evidence, author visibility via Vertex (JSON rubric). Persist as facts; fallback to heuristics if AI unavailable.
- [✅] Local AI parity for LLM-readiness rubric (DEV)
  - Code: `backend/app/worker/aggregation.py`, `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`.
  - Action: Compute rubric using local LLM when `USE_LOCAL_LLM` is enabled in DEV; ensure identical JSON schema and fall back to Vertex AI on failure.
- [✅] Frontend: Audit dashboard UX parity
  - Code: `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`, `frontend/src/hooks/useApi.ts`.
  - Action: Add loading/error states, disable scan buttons when orchestration running, surface credit estimates from new PSI sampling/budget APIs, and show SSE-driven progress chips.
  - Status: Implemented credit estimates via `POST /api/v1/budgets/estimate` and displayed on Quick Actions card; loading/error/disable states and SSE chips already in place.
- [✅] Frontend: Navigation & empty states
  - Code: `frontend/src/app/[projectId]/dcs-acs/page.tsx`, `frontend/src/components/dashboard/*`.
  - Action: Ensure cards reflect enabled modules, add "coming soon" or disabled states for backend-gated features, and respect project feature flags.
  - Status: Implemented. Added `ModuleGridClient` that fetches `/projects/{id}/settings` and gates modules using `settings.modules` (`dcs-acs/page.tsx`).

- [✅] Frontend: DCS & ACS route casing fix (Issues) and navigation alignment
  - Code: `frontend/next.config.ts`, `frontend/src/components/layout/navigation.ts`, `frontend/src/app/[projectId]/dcs-acs/page.tsx`.
  - Action: Disabled redirect causing loop on Windows (ERR_TOO_MANY_REDIRECTS); aligned links to uppercase `Issues` to match folder. Stable routing restored.

- [✅] Frontend: Audit Dashboard Scan Control defaults to project's primary_domain
  - Code: `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`, `frontend/src/hooks/useProjects.ts`.
  - Action: Prefer `project.primary_domain` over domain list; sort primary first; added "Primary"/"Competitor" badges and helper text. Quick/Deep audits use the correct default.

- [✅] Frontend: ACS API client alignment and hooks
  - Code: `frontend/src/lib/api/dcs.ts`, `frontend/src/hooks/useApi.ts`.
  - Action: `acsOverview`/`acsRecommendations` pull by latest `scan_id`; added `generateLlmTxt()` and `parseBotLogs()` with React Query hooks.

- [✅] Docs: DCS & ACS UI/UX enhancements in sitemap
  - Code: `docs/sitemap.md`.
  - Action: Appended "Notes: Proposed UI/UX Enhancements for DCS & ACS" capturing submenus, patterns, and backend integration notes.

### Phase 2 – Orchestration & Async Crawler
- [✅] Implement `_start_eligible_subtasks()`
  - Code: `backend/app/services/scan_orchestration_service.py`.
  - Action: Enqueue Celery tasks per `ScanSubtask` dependencies; emit canonical SSE.
- [✅] Async crawler adapter (feature flag)
  - Code: new `backend/app/services/adapters/crawl_async_adapter.py`.
  - Action: `aiohttp`/`httpx.AsyncClient` with per-host concurrency; reuse robots/sitemaps.
- [✅] Global visited-set / dedupe
  - Code: `backend/app/worker/crawl.py`, `backend/app/services/robots.py`.
  - Action: Redis/Bloom filter per scan to avoid duplicate enqueues.
- [✅] Aggregation gating by freshness/TTL
  - Code: `backend/app/worker/aggregation.py`, `backend/app/services/freshness_tracker.py`.
  - Action: Skip provider calls within TTL; rely on sampled PSI results.
- [✅] Content clustering via Vertex embeddings
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/worker/aggregation.py`.
  - Action: Generate embeddings for page titles/descriptions; cluster to identify category hubs; use hubs to prioritize PSI/ACS sampling and recommendations.
- [✅] Local AI parity for embeddings (DEV)
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`, `backend/app/services/adapters/*`.
  - Action: Support routing embedding generation through local LLM/RAG adapter when `USE_LOCAL_LLM` is enabled; maintain consistent vector shape with fallback to Vertex in other environments.
- [✅] FAQ/snippet block generator (recommendations only)
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/worker/aggregation.py`.
  - Action: Propose concise FAQ/snippet candidates for key pages; store as recommendations (no auto-publish).
- [✅] Local AI parity for FAQ/snippet generator (DEV)
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`, `backend/app/worker/aggregation.py`.
  - Action: Generate recommendations via local LLM under DEV flag, mirror Vertex output format to keep frontend stable.
- [✅] Frontend: Replace mock ACS visuals with live data
  - Code: `frontend/src/app/[projectId]/dcs-acs/acs-deep-dive/page.tsx`, `frontend/src/hooks/useApi.ts`.
  - Action: Wired `useACSOverview()`/`useACSRecommendations()` output into Deep Dive UI; added loading/error states, schema breakdown, observed citations, bot activity, and competitor sections with graceful fallbacks.
- [✅] Frontend: AI Summary & recommendations wiring
  - Code: `frontend/src/app/[projectId]/dcs-acs/ai-summary/page.tsx`, `frontend/src/hooks/useApi.ts`.
  - Action: Replaced static copy with live ACS overview/recommendation data (loading/error/empty states, readiness badges, backlog cards).
- [✅] Frontend: Visual Health Check integration
  - Code: `frontend/src/app/[projectId]/dcs-acs/visual-health-check/page.tsx`, `frontend/src/hooks/useApi.ts`, `frontend/src/lib/api/dcs.ts`.
  - Action: Wired Core Web Vitals, screenshot stats, and gallery views to live APIs with loading/empty/error states, device filtering, and page-level selection.

- [✅] Frontend: Visual Health – explicit download fallback
  - Code: `frontend/src/app/[projectId]/dcs-acs/visual-health-check/page.tsx`
  - Action: If a `screenshot_id` is present, call `GET /api/v1/visual-health/projects/{project_id}/screenshots/{screenshot_id}/download`; otherwise use `shot.url`.
  - Status: Implemented click handler using `asset_id`/`screenshot_id` fallback to `/download`; defaults to `shot.url` when ID not available.

### Phase 3 – ACS Expansion (AI Citation Score)
- [✅] Define ACS subtasks + planning
  - Code: `backend/app/models/scan_orchestration.py`, `backend/app/services/scan_orchestration_service.py`.
  - Action: Add `AI_CITATION_DISCOVERY`, `AI_READINESS_AUDIT`; plan for quick/comprehensive scans with budgets.
- [✅] AI citations adapter (observed citations)
  - Code: `backend/app/services/adapters/ai_citations_adapter.py` (new).
  - Action: Crawl public AI answer pages (Perplexity share pages) for brand/keyword seeds; parse sources; respect robots/ToS.
- [✅] Optional: AI bot logs adapter
  - Code: `backend/app/services/adapters/ai_botlogs_adapter.py` (new).
  - Action: Parse uploaded access 로그 for AI bot UAs (GPTBot, ClaudeBot, PerplexityBot) to compute discoverability signals.
- [✅] Compute ACS overview + recommendations
  - Code: `backend/app/worker/aggregation.py`, `backend/app/schemas/acs.py`.
  - Action: Merge observed citations, bot detections, readiness rubric, schema signals to compute `ACSOverviewResponse` and `ACSRecommendationsResponse`.
- [✅] Expose ACS endpoints under `/dcs-acs/*`
  - Code: extend `backend/app/api/v1/endpoints/dcs_results.py` (or new module).
  - Action: Return ACS overview + recommendations; reuse existing schemas.
- [✅] Vertex-driven E-E-A-T extraction
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/worker/aggregation.py`.
  - Action: Use Vertex to extract/verify authorship, credentials, citations; incorporate into ACS readiness.
- [✅] Local AI parity for ACS pipelines (DEV)
  - Code: `backend/app/services/vertex_ai_service.py`, `backend/app/services/local_llm_service.py`, `backend/app/services/adapters/ai_citations_adapter.py` (new).
  - Action: Mirror ACS enrichment, E-E-A-T extraction, and `llm.txt` drafting through local LLM when DEV flags are active, with seamless fallback to Vertex AI in staging/prod.
- [✅] `llm.txt` advisory generator
  - Code: `backend/app/services/vertex_ai_service.py`.
  - Action: Generate project-specific `llm.txt` guidance as advisory recommendation.
- [✅] Scope decision
  - Decision: Defer DataForSEO Content Analysis integration; reassess later for ROI (decision logged 2025-09-24).
- [✅] Frontend: `llm.txt` generator backend integration
  - Code: `frontend/src/app/[projectId]/dcs-acs/llm-txt-generator/page.tsx`, `frontend/src/lib/api/dcs.ts`.
  - Action: Replace local mock with backend Vertex AI endpoint; wire generator UI and download.
  - Status: Implemented via `POST /api/v1/dcs-acs/projects/{id}/llm-txt/generate`; history now persisted via drafts endpoints with localStorage fallback.
  - New Endpoints:
    - `POST /api/v1/dcs-acs/projects/{project_id}/llm-txt/drafts` (save draft)
    - `GET /api/v1/dcs-acs/projects/{project_id}/llm-txt/drafts` (list drafts)
    - `GET /api/v1/dcs-acs/projects/{project_id}/llm-txt/drafts/{draft_id}` (get draft)
    - `DELETE /api/v1/dcs-acs/projects/{project_id}/llm-txt/drafts/{draft_id}` (delete draft)
- [✅] Frontend: Observed citations & bot logs UI
  - Code: `frontend/src/app/[projectId]/dcs-acs/acs-deep-dive/page.tsx`, new components under `frontend/src/components/acs/`.
  - Action: Visualize observed citations, bot detections, and trends; include filters and source links.
  - Status: Completed — added filters and 30-day citations sparkline, plus bot activity horizontal bar chart (`acs-deep-dive/page.tsx`).
- [✅] Frontend: Competitive snapshot alignment
  - Code: `frontend/src/app/[projectId]/dcs-acs/competitive-snapshot/page.tsx`.
  - Action: Replaced static dashboard with live ACS competitive snapshot (leaderboard, gap analysis, keyword overlap) sourced from overview payload; added filtering, loading/error states, and cross-navigation.

### Notes & Anchors
- Crawler: `backend/app/services/adapters/crawl_adapter.py`, `backend/app/worker/crawl.py`, `backend/app/services/robots.py`.
- PSI: `backend/app/worker/pagespeed.py`, `backend/app/services/adapters/psi_adapter.py`.
- Orchestrator: `backend/app/core/canonical_orchestrator.py`, `backend/app/services/scan_orchestration_service.py`, `backend/app/worker/orchestrator.py`.
- Aggregation & Scoring: `backend/app/worker/aggregation.py`, `backend/app/services/score_aggregation.py`, `backend/app/config/dcs_rules.yaml`.
- Vertex AI Service: `backend/app/services/vertex_ai_service.py` (supports local mocks under DEV + feature flags).
- SSE: `backend/app/core/sse_manager.py`.

# Next Task
- **Hardening**: Add DCS/ACS ownership & validation security tests; verify rate-limits for new domain-scoped routes
- **QA & Spec**: Regenerate OpenAPI; refresh docs for new endpoints and flags
- **Testing**: Finish remaining backend/frontend scenarios below (security + CI wiring)

## DCS & ACS Testing Plan (Scaffold)
- Backend
  - [✅] DCS Results: summary, issues, detail, evidence, chips, bulk actions (`backend/tests/test_dcs_results_endpoints.py` – latest run recorded 2025-09-17)
  - [✅] Visual Health: screenshots stats/page/bulk, screenshot download (signed URL issuance) — covered via `backend/tests/test_dcs_acs_phase16.py::test_visual_health_screenshot_download` (Docker run 2025-09-27)
  - [✅] Budgets: POST `/budgets/estimate` scenarios (quick/comprehensive/flags) — `test_budget_estimate_*` in `backend/tests/test_dcs_acs_phase16.py` (Docker run 2025-09-27)
  - [✅] ACS: overview, recommendations, `llm.txt` generation, bot logs parse — `test_acs_*`, `test_llm_txt_*`, `test_bot_logs_parse_*` in `backend/tests/test_dcs_acs_phase16.py` (Docker run 2025-09-27)
  - [ ] Security: ownership checks, validation errors, rate limits (gateway-specific for new domain context)
- Frontend
  - [✅] Audit Dashboard: estimates visible, loading/error states, disable during orchestration (`frontend/src/app/[projectId]/dcs-acs/audit-dashboard/__tests__/page.test.tsx`)
  - [✅] DCS/ACS Hub: module flags gating via project settings (`frontend/src/app/[projectId]/dcs-acs/__tests__/ModuleGridClient.test.tsx`)
  - [✅] Visual Health: gallery load, device filter, download behavior (`visual-health-check/__tests__/page.test.tsx`, `page.smoke.test.tsx`, `page.integration.test.tsx`)
  - [✅] LLM.txt: generate, preview/download, local history list (and backend history once added)
  - [✅] ACS Deep Dive: observed citations/bot logs UI interactions (`frontend/src/app/[projectId]/dcs-acs/acs-deep-dive/__tests__/page.test.tsx`)

## Agent Comment
Reserved for AI agent scaffolding notes and change logs during implementation.

- 2025-09-25: Backend scaffolding added for DCS/ACS Phase 1 (Local AI parity)
  - Added feature flag `USE_VERTEX_AI_ENRICHMENT` in `backend/app/core/config.py`.
  - Implemented `_enrich_with_ai()` in `backend/app/services/scan_orchestration_service.py` to route to Local LLM in DEV (`USE_LOCAL_LLM`) and fall back to Vertex AI; emits SSE `AI_RESPONSE_READY`/`AI_ERROR` with provider info and records an `ai_enrichment` artifact.
  - Extended `backend/app/worker/aggregation.py` with `compute_llm_readiness()` that attempts AI-assisted rubric via `VertexAIService` (DEV routes to local), with heuristic fallback; included in `metrics_json` when enrichment flag enabled.
  - Updated Section 10 checklists to add Local AI parity tasks for enrichment, embeddings, rubric, FAQ/snippet generator, and ACS pipelines.
  - Frontend tasks deferred: we will brainstorm UI/UX flows and screens before wiring the FE; proceeding with backend-only tasks for Phases 1–3.

- 2025-09-26: ACS orchestration enhancements
  - Added `FAQ_SNIPPET_RECOMMENDATIONS` subtask type with budgeting and sequencing in `backend/app/models/scan_orchestration.py` and `_plan_subtasks()`.
  - Implemented `_execute_ai_readiness()` and `_execute_faq_snippet_generation()` in `backend/app/services/scan_orchestration_service.py`, using aggregated metrics with heuristics when AI output unavailable.
  - Captured FAQ artifacts and AI usage metadata for downstream UI, keeping heuristics ready for DEV/local parity work.

- 2025-09-26: Local AI parity pass
  - Verified `VertexAIService` + `LocalLLMService` routing for ACS readiness, FAQ/snippet, and citation flows via aggregation helpers, ensuring provider metadata reports `local-llm` under DEV flags.
  - Confirmed aggregation metrics persist `used_ai`/`provider` details so orchestrator fallbacks operate uniformly across environments.

- 2025-09-25: Frontend DCS/ACS fixes and scaffolding
  - Fixed DCS & ACS `Issues` redirect loop by disabling conflicting redirect and aligning navigation links.
  - Updated Scan Control to prefer `primary_domain`, sort domains, and show badges/helper text.
  - Aligned ACS API client with backend (overview/recs by latest scan_id) and added hooks for `llm.txt` generation and bot logs parsing.
  - Appended DCS & ACS UI/UX enhancement notes to `docs/sitemap.md` for upcoming implementation.

- 2025-09-26: TODO – Visual evidence download endpoint
  - Backend gap: no dedicated REST route to issue signed URLs for visual health screenshots (front-end currently shows placeholders).
  - Requested follow-up: add `/api/v1/visual-health/projects/{project_id}/screenshots/{screenshot_id}/download` (or equivalent) that returns a short-lived signed URL plus metadata. Wire the Visual Health Check Download button once available.

- 2025-09-26: Credit estimate API pending
  - Blocked hooking real scan credit estimates into `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx` until the PSI sampling/budget endpoint contract is confirmed (fields, route, feature flags).
  - Once the backend spec is available, update React Query hooks and replace `summary.cost_summary` usage accordingly.

- 2025-09-26: Project settings module map
  - Extending `project_settings` schema to capture module availability flags before we can drive the DCS/ACS navigation grid dynamically.
  - Backend changes in progress: need to broaden `ALLOWED_SETTINGS_KEYS`, persist defaults, and expose merged module metadata for the frontend.
 
- 2025-09-26: Implemented – Visual evidence download endpoint (see implemented section above)
- 2025-09-26: Implemented – Credit estimate API (see implemented section above)
- 2025-09-26: Implemented – Project settings module map (see implemented section above)
 
- 2025-09-26: Implemented – Visual evidence download endpoint
  - Added endpoint: `GET /api/v1/visual-health/projects/{project_id}/screenshots/{screenshot_id}/download`
  - Behavior: returns a short-lived `signed_url` and `expires_at` plus basic metadata; enforces project ownership; counts Prometheus metrics.
  - Files: `backend/app/api/v1/endpoints/visual_health.py`, registered in `app/main.py` under prefix `/api/v1/visual-health`.

- 2025-09-26: Implemented – Credit estimate API
  - Added endpoint: `POST /api/v1/budgets/estimate`
  - Behavior: uses `ScanOrchestrationService` planning and estimators to return `estimated_credits` with subtask `breakdown`; supports `scan_type`, optional `max_pages`, `include_acs`, and `include_faq_snippets` toggles.
  - Files: `backend/app/api/v1/endpoints/budgets.py` (new request/response models and endpoint).
  - Frontend action: Update Audit Dashboard to replace `summary.cost_summary` with this endpoint for pre-scan credit guidance.

- 2025-09-26: Implemented – Audit Dashboard estimates & module flags
  - FE: Added `frontend/src/lib/api/budgets.ts`, registered in `api.ts`, and wired estimates in `audit-dashboard/page.tsx`.
  - FE: Created `ModuleGridClient.tsx` to gate module cards with `settings.modules` and updated `dcs-acs/page.tsx` to use it.

- 2025-09-26: Implemented – Project settings module flags (defaults + merging)
  - Schema: extended `ALLOWED_SETTINGS_KEYS` and added nested `settings.modules` with flags: `dcs`, `acs`, `visual_health`, `ai_summary`.
  - Defaults: `DEFAULT_SETTINGS` introduced; server merges defaults with stored values on GET/PATCH so FE always receives a complete map.
  - Files: `backend/app/schemas/project_settings.py`, `backend/app/api/v1/endpoints/projects.py` (merge defaults in responses).

- 2025-09-27: Frontend Visual Health test coverage pass
  - Added unit, smoke, and integration Jest suites around `visual-health-check` download flow; `npm test` (frontend) now green end-to-end.
  - Key files: `frontend/src/app/[projectId]/dcs-acs/visual-health-check/download.ts`, `__tests__/page.test.tsx`, `__tests__/page.smoke.test.tsx`, `__tests__/page.integration.test.tsx`, shared harness `src/test/test-utils.tsx`, test config (`jest.setup.ts`, `jest.config.js`).
  - Follow-up: integrate `npm test` into CI after remaining TODOs; lint overrides for test-only mocks pending.

- 2025-09-27: Backend Visual Health signed URL test (Docker)
  - Command: `docker compose -f docker-compose.dev.yml run --rm backend sh -lc "pytest tests/test_dcs_acs_phase16.py::test_visual_health_screenshot_download -q --disable-warnings"`
  - Result: `1 passed, 38 warnings` (LocalLLMService routed through `rag-api` with `USE_RAG_API=true`).
  - Coverage: Confirms `GET /api/v1/visual-health/projects/{project_id}/screenshots/{screenshot_id}/download` issues signed URLs for seeded `PageAsset` rows.
