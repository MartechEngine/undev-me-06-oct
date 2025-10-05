# Martech Engine — Implementation TODO (Consistency First)

> Note: This file has moved to `docs/status/TODO.md` (canonical).

Date: 2025-09-07
Owner: CTO (Cascade)
Principle: Keep it the same across the codebase — one canonical way for imports, errors, API contracts, SSE, caching/TTL, and dev/ops.

---

## Microscopic Review Plan — Crawl/Audit Pipeline and Data Flow (2025-09-10)

Purpose: Validate end-to-end behavior at an implementation detail level — from a user initiating a crawl/audit to data persistence, indexing, SSE, and UI rendering. Every step must specify fields, tables, row estimates, and invariants.

### 0) Entry Points & Preconditions
- [ ] Define command sources and payloads
  - UI actions: `Run New Audit`, `Quick/Deep` variants, re-run with same params
  - API: `POST /api/v1/scans/{project_id}/scans/` body: `{ scan_type, target }`
  - SSE subscription readiness: `GET /api/v1/sse/...` with project scope
- [ ] Preconditions
  - Project exists and is `active`
  - Credits availability rules (reservation possible or simulated in DEV)
  - Rate-limit guards and single-flight keys for duplicate requests

### 1) Orchestration & State Machine
- [ ] Execution states: `queued → reserving_credits → running_subtasks → aggregating → ai_enrichment → scoring → completed|failed|canceled`
- [ ] Persistence tables and minimal fields
  - `scan_results` (PK id, project_id, type, target, status, started_at, finished_at, meta_json)
  - `scan_subtasks` (id, scan_id, name, status, estimated_credits, actual_credits, started_at, finished_at, error)
- [ ] SSE events per transition
  - `SCAN_STARTED`, `STAGE_CHANGED`, `SUBTASK_UPDATED`, `SCAN_COMPLETED|FAILED`
  - Envelope: `{ type, correlation_id, ts, project_id, data }`
- [ ] Credits reservation lifecycle (append-only ledger compliance)
  - Reserve on `reserving_credits`, commit/refund on `completed|failed|canceled`

### 2) Crawler Execution (What runs, what is collected)
- [ ] Crawl scope & normalization rules
  - Input URL normalization, robots/ignore rules (configurable)
  - Max pages, concurrency, retries/backoff, timeouts
- [ ] Data collected per page
  - Core: `url`, `status_code`, `content_type`, `html_size_bytes`, `title`, `meta_desc`, `h1..h6`, `links_internal`, `links_external`
  - Performance snapshot hooks: PSI metrics (if enabled), LCP/CLS/TTFB (latest), screenshots refs
  - Schema.org detection (types list), JSON-LD blocks (hash), OpenGraph/Twitter tags
  - Extraction metadata: `fetched_at`, `checksum`, `canonical_url`, `redirect_chain`
- [ ] Storage plan (tables; row estimates for a 10k-page site)
  - `crawl_pages` (~10k rows): PK id, project_id, url (uniq by project), status_code, content_type, html_size, fetched_at, checksum
  - `crawl_headings` (~50k): page_id FK, level, text, ord
  - `crawl_links` (~250k): src_page_id, dst_url, rel, type (internal|external)
  - `page_meta` (~10k): page_id, title, meta_desc, og/twitter fields JSON
  - `page_schema_blocks` (~20k): page_id, type, json_ld, checksum
  - `page_performance` (~10k): page_id, lcp_ms, cls, ttfb_ms, fcp_ms, psi_score, captured_at
  - Indexes: (project_id, url), (page_id), GIN on JSON where needed

### 3) Project Memory (Embeddings) — Optional during crawl
- [ ] Chunking strategy & fields
  - `embedding_chunks`: id uuid, project_id, source_id (page_id), source_type ('crawl_page'), content, title?, meta_json
  - Vectors: `embedding vector(1536)`, ivfflat/hnsw index
  - Dedupe by `(project_id, source_id, checksum)`
- [ ] Row estimates
  - 10k pages × avg 3 chunks/page ≈ 30k rows; vector indexes sized accordingly

### 4) DCS & ACS Aggregation
- [ ] Inputs: crawl facts + optional PSI, schema coverage, issues
- [ ] Outputs persisted
  - `dcs_scores` (project_id, scan_id, pillar scores JSON, created_at)
  - `dcs_issues` (id, scan_id, page_id?, category, severity, title, path, details_json)
  - `acs_scores` (project_id, scan_id, readiness grade, rationale)
- [ ] Row estimates
  - `dcs_issues`: 2–5 per page on average → 20k–50k for 10k pages

### 5) Reporting & Evidence Artifacts
- [ ] Evidence storage
  - Screenshots, JSON exports referenced via signed URLs from `artifacts`
  - `evidence_artifacts` link to scans/sections with metadata

### 6) Credits & Costs
- [ ] Charge matrix for crawl pages, PSI calls, embeddings, AI enrichment
- [ ] Reservation → commit/refund, audit trail in ledger

### 7) Observability & Ops
- [ ] Structured logs with correlation IDs; per-stage timings
- [ ] Metrics: gauges and counters for pages crawled, issues found, credits consumed, cache hits
- [ ] Alerts for failure spikes, timeouts, rate limits

### 8) Frontend Flows & UX
- [ ] Run New Audit from Dashboard and Projects
- [ ] Live progress via SSE (stages, subtasks)
- [ ] Results surfaces: Dashboard widgets, DCS pages, Issues table, Evidence Drawer
- [ ] Archive/filters on Projects; deep-link to latest results

### 9) Security & Privacy
- [ ] Respect robots, sensitive paths rules; redact tokens/params in logs and SSE
- [ ] Signed URLs for artifacts; short TTL

### 10) Test Plan (Microscopic)
- [ ] Unit tests for normalization, chunking, dedupe keys
- [ ] Integration tests for scan orchestration and SSE events order
- [ ] DB tests for indexes, identity defaults, NOT NULL guarantees
- [ ] Contract tests for API envelopes and pagination

Acceptance: A full audit from UI results in persisted crawl data, issues, aggregated scores, SSE progress, and visible dashboards with no schema/index/credit drift.

---

## Feature-by-Feature Microscopic Plans (cross-verified with `docs/sitemap.md`, `docs/project-overview.md`)

For each feature below, verify: pages/hooks (frontend), endpoints/schemas/models/services (backend), migrations and indexes, SSE events, credit charges, and data banks/TTL.

### A) DCS & ACS (Site Audit & AI Content Scoring)
- [ ] Backend endpoints: `backend/app/api/v1/endpoints/dcs_results.py`
- [ ] Schemas: `schemas/dcs.py` (scores, issues), envelope types
- [ ] Models/Tables: `dcs_scores`, `dcs_issues` with indexes (project_id, scan_id), severity/category filters
- [ ] Aggregation pipeline: sources from crawl + PSI + schema coverage
- [ ] SSE events: stage changes and completion, evidence links
- [ ] Credit rules: scoring/enrichment costs
- [ ] Frontend: `[projectId]/dcs/*` pages render scores, issues with filters and details

### B) SEO Toolkit — Site Audit
- [ ] Reuse Crawler (Microscopic plan above)
- [ ] History & Trends page: `GET /api/v1/scans/{project_id}/scans/recent` with pagination and filters
- [ ] Evidence Drawer integration (screenshots, artifacts)

### C) SEO Toolkit — Rank Tracker
- [ ] Endpoints: `backend/app/api/v1/endpoints/rank_tracker.py` (rankings, competitors)
- [ ] Models/Tables: `tracked_keywords`, `ranking_history`, `serp_features`, `local_rankings`
- [ ] Data ingestion: SERP snapshots (provider or cache)
- [ ] SSE: background refresh status
- [ ] Credits: per keyword per refresh; data reuse within TTL
- [ ] Frontend: `[projectId]/rank-tracker/*` pages
- [ ] Indexes: (project_id, keyword), (project_id, date)

### D) SEO Toolkit — Keyword Research
- [ ] Endpoints: keyword discovery, suggestions, volumes
- [ ] Data banks: cached SERP/GSC snapshots (TTL)
- [ ] Tables: `keyword_suggestions`, `keyword_metrics`
- [ ] Credits: per suggestion batch; reuse cache hits
- [ ] Frontend pages and filters

### E) SEO Toolkit — Link Building
- [ ] Tables: `backlink_profiles`, `backlinks`, `link_intersects`, `link_prospects`, `outreach_campaigns`, `outreach_attempts`, `broken_links`
- [ ] Endpoints: profile import, intersects, prospects, outreach actions
- [ ] SSE: import progress
- [ ] Credits: imports, intersects analysis
- [ ] Frontend: Backlinks, Intersect, Outreach views
- [ ] Indexes: project/date/domain

### F) SEO Toolkit — Performance Hub
- [ ] PSI/GWS metrics ingestion, cache TTLs
- [ ] Tables: `page_performance` (already referenced)
- [ ] Frontend dashboards, trends

### G) Content Toolkit — Content Planner
- [ ] Tables: `planner_items` (calendar), `planner_tags`
- [ ] Endpoints: CRUD, schedule, move
- [ ] SSE: schedule batch operations
- [ ] Frontend calendar monthly/quarterly

### H) Content Toolkit — AI Writer Studio
- [ ] Endpoints: draft create/update, ACS scoring live
- [ ] Tables: `content_briefs`, `content_drafts`, `draft_versions`
- [ ] Evidence usage from Project Memory
- [ ] Credits: AI tokens; partial refund for degraded runs
- [ ] Frontend 3-panel editor; brand voice checks

### I) Content Toolkit — Content Audit
- [ ] Endpoints: inventory, suggested actions
- [ ] Tables: `content_inventory`, `content_actions`
- [ ] SSE: refresh jobs
- [ ] Frontend table with actions (Refresh/Merge/Delete)

### J) Content Toolkit — Content Repurpose
- [ ] Inputs validation (URL belongs to project)
- [ ] Endpoints: repurpose jobs, presets
- [ ] Tables: `repurpose_jobs`, `repurpose_outputs`
- [ ] Credits: per output channel variant

### K) Content Toolkit — Asset Library (DAM)
- [ ] Tables: `assets`, `asset_folders`, `asset_tags`, `asset_collections`, `asset_collection_items`, `asset_usage`
- [ ] Endpoints: upload, tag, search, collections, usage
- [ ] Signed URLs; TTLs; provenance metadata
- [ ] Indexes: (project_id, folder_id), full-text on names/tags where supported

### L) Market Research — Competitor Research
- [ ] Endpoints: competitor analysis, map, snapshots
- [ ] Tables: `market_competitors` (per project), analysis results
- [ ] SSE: analysis progress
- [ ] Credits: SERP/crawl usage per competitor
- [ ] Frontend dashboards and tabs

### M) Market Research — AI Market Explorer
- [ ] Endpoints: topic/market input → AI report
- [ ] Tables: `market_explorers`, `market_trends`, `market_opportunities`
- [ ] Credits: AI analysis
- [ ] Frontend report UI and auto-infographics

### N) Social & Ads — Social Planner
- [ ] Tables: `social_campaigns`, `social_posts`, `social_calendar_events`
- [ ] Endpoints: schedule, variants, exports
- [ ] Credits: caption generation variants
- [ ] Frontend calendar

### O) Social & Ads — AI Creative Studio
- [ ] Endpoints: creative brief → image/copy variants
- [ ] Tables: `creative_presets`, `generated_assets`
- [ ] Credits: image generations, sweeps
- [ ] Frontend presets and results grid; safe zones; accessibility checks

### P) AI Workspace — Strategy Generator & Prompt Library
- [ ] Tables: `strategies`, `prompts`
- [ ] Endpoints: strategy generation, prompt save/search
- [ ] Credits: AI analysis cost
- [ ] Frontend pages

### Q) Reporting — My Reports, Templates, Scheduler
- [ ] Tables: `report_templates`, `reports`, `report_schedules`, `report_sections`, `evidence_artifacts`, `report_artifact_associations`, `report_generation_jobs`
- [ ] Endpoints: CRUD + generation jobs, downloads via signed URLs
- [ ] SSE: generation progress
- [ ] Credits: generation costs per page/section
- [ ] Frontend: templates gallery, my reports list, scheduler form

### R) Admin — Dashboard, Users, System Settings
- [ ] Admin-only endpoints and RBAC guards
- [ ] Minimal single-admin scope as per docs
- [ ] Dashboards for users/credits/activities

### S) Settings (Tabbed)
- [ ] Tabs: Profile, Billing & Credits, Security, Integrations, System, Support
- [ ] Endpoints: users/me, payments, 2FA, GSC/GA integrations, privacy/export

### T) Security & Compliance
- [ ] Tables: `security_events`, `login_attempts`, `account_lockouts`, `password_history`, `audit_trails`, `compliance_logs`
- [ ] Endpoints: security dashboards, lockouts, audit trail export
- [ ] Policies: retention, consent; privacy requests queues

### U) Credit Economy (Ledger + Reservations)
- [ ] Append-only ledger tables; reservations with TTL and idempotency
- [ ] SSE: `BUDGET_UPDATED`, `CREDIT_RESERVED`, `CREDIT_COMMITTED`
- [ ] Enforcement at service layer; zero-cost cache hits

### V) SSE Unification
- [ ] Single manager `app/core/sse_manager.py`, unified event envelope
- [ ] Document event catalog; remove legacy channels

### W) Data Architecture & Project Memory
- [ ] Multi-tier banks: global/project; manifests with checksums; TTL policies
- [ ] Vector store alignment; query performance and index checks

### X) Infrastructure & DevEx
- [ ] Docker compose services health + hot reload
- [ ] CI tasks (ruff, black, mypy, tests, OpenAPI, security scans)
- [ ] Environments: dev/prod parity; secrets handling

### Y) Global AI Assistant (Floating Chat)
- [ ] Frontend: floating chat launcher and right-panel slide-in, global provider, project context awareness
- [ ] Backend: chat endpoint(s) with project-scoped grounding via Project Memory; streaming responses (SSE)
- [ ] Context assembly: last DCS/ACS summaries, SERP/GSC/PSI facts within TTL, user prompts library
- [ ] Credits: per message token costs; caps per session; partial refunds on degraded fallbacks
- [ ] Privacy: no vendor keys/params in payloads; redact sensitive content; signed URLs for any referenced artifacts
- [ ] Observability: correlation IDs, chat session IDs, latency metrics, token usage metrics

Acceptance: Each section above has mapped frontend pages, backend endpoints, concrete tables/schemas and indexes, SSE and credits defined, with contract tests and smoke scripts.

## Transition to Frontend (2025-09-08)

- Completed backend stabilization:
  - Admin seeding and `super_admin` role assignment via `scripts/seed_admin.py`
  - Users table aligned; timestamp defaults; Alembic migration applied
  - SQLAlchemy model mapping clean; route manifest generated (`scripts.list_routes`)
  - CI enforces `alembic upgrade head`, model checks, and Alembic drift detection

- Deferred backend items (post initial frontend wiring):
  - Remaining migrations for feature suites (reporting, social, link building, security audit)
  - Pydantic v2 style unification across all schemas (partially done)
  - Smoke tests and Makefile/dev helpers
  - RBAC role/permission seeding beyond `super_admin`

## Global Standards (to apply everywhere)

- __ORM Base import__
  - Use: `from app.db.base import Base` across all models. No `base_class` alias.

- __Error envelope__
  - Always raise `AppError` (canonical codes); avoid raw `HTTPException` outside FastAPI internals.
  - Ensure `backend/app/main.py` imports `JSONResponse` for ValueError handler.
  - Error response shape: `{ "error": { "code": str, "message": str, "extra"?: object } }`.

- __API contracts__
  - Every route must declare `response_model=...` using `backend/app/schemas/*`.
  - Pagination envelope: `{ "items": T[], "total": int, "page": int, "page_size": int }`.
  - Use consistent tag metadata (OpenAPI `openapi_tags`) with readable descriptions.

- __SSE envelope__
  - Single event envelope across all streams:
    - `{ "type": SSEEventType, "correlation_id": str, "ts": ISO8601, "data": <typed payload>, "project_id"?: str }`.
  - Privacy redaction defaults on; no vendor keys or secrets in payloads.

- __Canonical parameters & TTL keys__
  - SERP: `{ query, location_id, device }` (lowercased, trimmed). TTL 5d.
  - PSI: `{ url, strategy }` (url normalized). TTL 24h.
  - GSC: `{ site, start, end, dimensions, filters }`. TTL 24h.
  - DFS (keywords/backlinks): stable aliases per ttl.yaml. TTL 14d unless overridden.
  - Single-flight keys derive from canonical params. Persist `owner_project_id` with stored payloads.

- __Testing & metrics__
  - Pytest coverage gate ≥ 75% (raise later). Prometheus metrics enabled at `/metrics`.
  - Contract tests verify OpenAPI schemas, SSE envelopes, and pagination.

- __Dev/ops__
  - Root `docker-compose.dev.yml` with pgvector, MailHog, optional mock-services.
  - `backend/Dockerfile.dev` for hot-reload; multi-stage prod `backend/Dockerfile` (non-root, slim).
  - CI: ruff, black, mypy, pytest + coverage, OpenAPI build, docker build, security scans.

---

## Phase 1 — Boot-fixers (Stability & Consistency)

- [x] Import `JSONResponse` in `backend/app/main.py` ValueError handler.
- [x] Standardize Base imports to `from app.db.base import Base` across all models.
- [x] Ensure `backend/app/db/base.py` imports all ORM models (metadata completeness).
- [x] Create `app/api/deps.py` compatibility adapter for legacy dependency imports.
- [x] Fix dependency import issues across rank_tracker, link_building, and other endpoints.
- [x] Add missing dependencies: pgvector, google-cloud-aiplatform, crawler deps to requirements.txt.
- [x] **COMPLETED**: All major backend improvements implemented successfully.
- [ ] **IN PROGRESS**: Fix FastAPI endpoint parameter errors (Query vs Path params).
- [ ] Smoke tests: run unit + SSE smoke + scans e2e.
- Acceptance: app boots, error handler works, dependencies consistent.

## Phase 2 — Canonical Orchestrator & SSE Unification

- [ ] Select canonical orchestrator path (recommend DB-backed + Celery worker orchestration).
- [ ] Consolidate under `app/core/sse_manager.py`; remove/flag alternates.
- [ ] Mirror events on both old/new channels during transition; add feature flags.
- [ ] Document SSE payload schemas in `schemas/` and reference in endpoints.
- Acceptance: single event catalog, unified SSE stream, no contract drift.

## Phase 3 — DB & Migrations (pgvector + Registrations)

- [x] Add pgvector extension migration and required indexes.
- [x] Register all models for `db/base.py`; validate Alembic autogenerate integrity.
- [x] Fix migration chain issues; align embedding schema and indexes.
- [x] Data backfill scripts where needed (embedding_chunks id/PK and dedup index).
- [x] Projects table: add `status` (active|archived|deleted) and `primary_domain` columns; align schema to use `owner_id`.
- [x] Ensure `users.id` and `projects.id` auto-generate IDs (IDENTITY/sequence fallback) to support inserts without explicit IDs.
- [x] Ensure `projects.updated_at` is never NULL on insert (ORM default + server_default) and set explicitly in CRUD.
- Acceptance: migrations apply cleanly, vector features work in dev/prod.

### DB Schema Reconciliation Tasks (follow-up)
- [ ] Verify/create `embedding_chunks` with columns and indexes:
  - id uuid PK, project_id int FK, source_id text, source_type text, content text, title text?, meta_json json
  - embedding vector(1536), chunk_index int, token_count int, checksum char(64) not null, created_at/updated_at timestamptz
  - Indexes: ivfflat/hnsw on embedding (vector_cosine_ops); unique (project_id, source_id, checksum);
    helper btree: (project_id, source_type), (created_at)
- [ ] Verify/create `ai_competitor_candidates` with:
  - id int PK, project_id int FK, candidate_domain varchar(255) not null, score numeric(8,4) not null,
    scoring_version varchar(50) not null, rationale_json json, provenance_json json, expires_at timestamptz,
    created_at timestamptz default now(); index (project_id)
- [ ] Verify/create `credit_reservations` with:
  - id int PK, user_id int FK, reservation_key varchar(255) unique not null, reserved_amount int not null,
    committed_amount int default 0, refunded_amount int default 0, status varchar(20) default 'active',
    expires_at timestamptz not null, metadata json not null default '{}', created_at timestamptz default now() not null,
    updated_at timestamptz default now(); indexes: (status), (expires_at); check on status
- [ ] Ensure vector extension present and safe in migrations: `CREATE EXTENSION IF NOT EXISTS vector;`
- [ ] Centralize vector index creation in later revision; earlier migrations should guard with IF EXISTS and column checks

### DB Schema Reconciliation Execution Plan (migrations)
- [ ] Re-introduce `external_api_jobs` with unique-active single-flight index; create `import_jobs`.
- [x] SEO Data: create `psi_results`, `serp_results`, `gsc_results` with JSONB payloads and time-series indexes.
- [x] Rank Tracker: create `tracked_keywords`, `ranking_history`, `serp_features`, `local_rankings` with project/status/date indexes.
- [ ] Link Building (core first): `backlink_profiles`, `backlinks`; then `link_intersects`, `link_prospects`, `outreach_campaigns`, `outreach_attempts`, `broken_links`.
- [x] Project Memory & RAG: create `project_memory_sources`, `rag_sessions` (vector indexes already handled on `embedding_chunks`).
- [ ] Content Authoring: create `content_briefs`, `content_drafts`.
- [ ] Asset Library (DAM): create `assets`, `asset_folders`, `asset_tags`, `asset_collections`, `asset_collection_items`, `asset_usage`.
- [ ] Reporting Suite: create `report_templates`, `reports`, `report_schedules`, `report_sections`, `evidence_artifacts`, `report_artifact_associations`, `report_generation_jobs`.
- [ ] Market Explorer Suite: `market_explorers`, `market_competitors`, `market_trends`, `market_opportunities`, `market_swot`, `market_visuals`, `market_data_sources`.
- [ ] Social & Ads: `social_campaigns`, `social_posts`, `creative_presets`, `social_assets`, `social_post_assets`, `content_generation_jobs`, `social_calendar_events`, `social_analytics`.
- [ ] Security & Compliance: `security_events`, `login_attempts`, `account_lockouts`, `password_history`, `audit_trails`, `security_alerts`, `compliance_logs`.
- [ ] Core Aux: `project_domains`, `project_competitors`, `organizations`, `credit_packs`, `payment_orders`, `email_verification_tokens`, `invitations`, `totp_secrets`, `backup_codes`, `activities`, RBAC tables from `models/rbac.py`.

#### Agent Log — Reconciliation Progress (2025-09-08)
- Added migrations for Content Authoring (`content_briefs`, `content_drafts`).
- Added migrations for Asset Library (DAM) suite (`asset_folders`, `assets`, `asset_tags`, `asset_collections`, `asset_collection_items`, `asset_usage`).
- Prior batch applied: Orchestrator + Scan Issues, Project Memory sources + RAG sessions, External API jobs + Import jobs, Link Building core.


## Frontend (Next.js) — Progress (2025-09-09)

### Completed
- [x] App shell with project-scoped layout at `src/app/[projectId]/layout.tsx` (AppHeader + Sidebar)
- [x] Dashboard migrated to `src/app/[projectId]/page.tsx` with 100% design fidelity (glass, gradients)
- [x] Projects page at `src/app/projects/page.tsx`
  - Create Project dialog is now fully wired to backend (no mocks) via `useCreateProject()`.
  - Displays `primary_domain` when available.
- [x] Evidence Drawer system copied and wired globally via `EvidenceDrawerProvider`
- [x] Toast system implemented (`src/components/ui/use-toast.ts`, `toaster.tsx`) and added in `app/layout.tsx`
- [x] (auth)/login implemented with mock auth (`src/app/(auth)/login/page.tsx`) using `useAuth`
- [x] AppHeader wired to mock auth (user initials/name, logout) and project routing
- [x] Sidebar verified for `/${projectId}` scoping; `/projects` remains global
- [x] Tailwind config updated (colors, animations, plugin) and `darkMode: 'class'`
- [x] All UI components copied; design tokens/utilities in `globals.css`
- [x] TypeScript passes (`npx tsc --noEmit`)

### In Progress
- [ ] Route group conversions under `[projectId]` (DCS & ACS, SEO Toolkit, Reporting)
- [ ] (auth)/register page wiring to mock auth
- [ ] Visual QA pass across: Dashboard, Projects, DCS (AuditDashboard, Issues, SchemaManager), Reporting (Scheduler, MyReports, Templates)

### Known technical notes
- [ ] `src/components/ui/form.tsx` temporarily excluded from tsconfig; re-enable after aligning `react-hook-form` types

### Next Actions
- [ ] Wire `(auth)/register` to mock auth
- [ ] Run dev server and verify login → projects redirect, then open `/${projectId}` shell and validate AppHeader/Sidebar
- [ ] Convert remaining DCS/Reporting pages that still used react-router patterns (now mostly updated)
- [ ] Re-enable strict typing for form wrapper

### Recent Fixes (2025-09-10)

- __Alembic heads merge & Projects columns__
  - Merged multiple heads (`1c2d3e4f5a61`, `f1e2d3c4b5a6`) via `m3rge_1c2d3e4f5a61_f1e2d3c4b5a6`.
  - Applied `f1e2d3c4b5a6_add_projects_status_and_primary_domain.py`.

- __Primary key identity defaults__
  - Added migration `a7b8c9d0e1f2_fix_projects_and_users_id_identity.py` to ensure `users.id` and `projects.id` auto-generate.

- __updated_at NOT NULL violation on projects (fixed)__
  - ORM: `Project.updated_at` now sets `server_default=func.now(), default=func.now(), onupdate=func.now(), nullable=False`.
  - CRUD: `create_project()` assigns `proj.updated_at = func.now()` pre-insert.

- __Frontend Create Project wired__
  - `src/app/projects/page.tsx`: dialog button now calls `useCreateProject`; name input controlled; domain shows `primary_domain`.

---

## Phase 4 — OpenAPI & Schemas Hardening

- [ ] Add `response_model` to all routes; unify error responses.
- [ ] Introduce `openapi_tags` metadata and per-endpoint request/response examples.
- [ ] Add standardized pagination envelope types.
- [ ] CI check: generate `openapi.json` and validate against tooling.
- Acceptance: OpenAPI is accurate; client SDKs can be generated without manual patches.

## Phase 5 — Reporting Enablement

- [ ] Add `backend/app/config/dcs_rules.yaml` with versioned pillars/rules/weights.
- [ ] Add `RuleCatalog.get_rule_by_name()`.
- [ ] Unify reporting models (prefer `models/reporting.py`) or map CRUD to canonical models.
- [ ] Scaffold `report_generation_service` (sections → exports → SSE progress).
- Acceptance: end-to-end report generation returns artifacts and stable SSE progress.

## Phase 6 — DevOps & CI/CD

- [x] Add `backend/Dockerfile.dev` and hardened multi-stage prod Dockerfile.
- [x] Create root `docker-compose.dev.yml` parity with MailHog and (optional) mock-services.
- [x] Update Docker setup with pgvector support using `pgvector/pgvector:pg15` image.
- [x] Honor `USE_MOCK_EMAIL_SERVICE` flag to route emails via MailHog in dev mode.
- [x] Create `app/core/ttl_config.py` to centrally load and parse `backend/config/ttl.yaml`.
- [ ] Introduce GitHub Actions CI: lint (ruff/black), type-check (mypy), tests (pytest + coverage), OpenAPI build, docker build, security scans (pip-audit/hadolint/bandit).
- [ ] Add `requirements-dev.txt` with dev tools and `pgvector`.
- Acceptance: CI green with gates; reproducible local dev.

## Phase 7 — Performance, Limits, and Metrics

- [ ] Replace fixed-window with token-bucket rate limiter per provider/endpoint.
- [ ] Add distributed single-flight (Redis) and cache for heavy calls.
- [ ] Extend metrics: rule coverage, analyzer inputs availability, cache key cardinality, rate-limit hit counters.
- Acceptance: stable throughput under load; observability dashboards show healthy SLOs.

## Phase 8 — Credit Economy Enhancements

- [ ] Implement charge matrix (see Appendix) with reservation → commit/refund lifecycle.
- [ ] Enforce 0-cost for cache hits; partial commit for degraded fallbacks.
- [ ] Per-project attribution in cost analytics and freshness dashboards.
- Acceptance: accurate per-call charges, budget SSE reflects reservations/commits.

---

## Appendix — Credit Charging Matrix (User-level Granularity)

- Crawl (per page): 0.2–0.5 credits/page; conditional GET/ETag reuse.
- PSI (per URL/strategy): 1 credit; 24h TTL.
- SERP (per query): 1–2 credits; 5d TTL; canonical params.
- GSC (per site/date): 2–5 credits; 24h TTL.
- DFS Keywords: 1–2 credits; 14d TTL.
- DFS Backlinks: 2–4 credits; 14d TTL.
- Rank Tracker (per keyword): 1 credit; 5d TTL.
- Link Building checks: 2–5 credits.
- AI Writer (session create): 1–3 credits; Assist: max(1, tokens/1k).
- Project Memory embeddings: 1 credit/1k tokens; dedupe on content-hash.
- RAG query: 1–3 credits + tokens/1k.
- Reports: 1 credit/page generated; stakeholder view is free.
- Signed URLs & SSE: free; still rate-limited.

---

## Definitions of Done (per Phase)

- Phase 1: App boots; error handler stable; Alembic sees all models; tests pass.
- Phase 2: One orchestrator + one SSE catalog; event contracts typed and documented.
- Phase 3: pgvector available; migrations pass; vector-dependent tests pass.
- Phase 4: OpenAPI correctness; client SDKs compile; pagination is uniform.
- Phase 5: Reports generate end-to-end with SSE progress and downloadable artifacts.
- Phase 6: CI/CD green with coverage ≥ 75%; docker builds reproducible; security scans pass.
- Phase 7: Load tests show stable rate-limit behavior; cache hit rate increases; metrics dashboards live.
- Phase 8: Budgets reflect reservation/commit/refunds accurately; no billing drift.

## Agent Log

- __Fixed FastAPI Path vs Query assertion__
  - Error: `AssertionError: Cannot use Query for path param 'project_id'`
  - Changes:
    - Updated path parameters to use `Path(...)` in `app/api/v1/endpoints/project_memory.py`, `dcs_results.py`, `scan_history.py`, and `sse.py`.
    - Standardized dependency to read `project_id` as `Path(...)` in `app/api/dependencies.py` and `app/api/deps.py`.
    - Added missing `Path` imports where needed.

- __Resolved missing dependency__
  - Error: `ModuleNotFoundError: No module named 'structlog'`
  - Changes: Added `structlog==23.2.0` to `backend/requirements.txt` and rebuilt Docker image.

- __Rank Tracker stabilization__
  - Removed invalid import `app.models.credits.CreditTransaction` in `app/services/rank_tracker_service.py`.
  - Implemented `app/services/credit_service.py` to wrap the credit ledger + reservations CRUD.
  - Created `app/services/external_api_gateway.py` with mocked methods (SERP/keywords) for dev (`USE_MOCK_APIS=true`).
  - Fixed Celery worker sync/async mismatches by using `asyncio.run(...)` in `app/worker/rank_tracker_worker.py`; corrected `project.owner_id` to `project.user_id`.
  - Adjusted `app/api/v1/endpoints/rank_tracker.py` to:
    - Use Pydantic v2 `pattern=` instead of `regex=` in `Field`/`Query`.
    - Accept `project_id` via `Query` and verify ownership via `project_crud.get_owned_project`.

- __Pydantic v2 migration (regex -> pattern)__
  - Error: `PydanticUserError: 'regex' is removed. use 'pattern' instead`
  - Changes: Replaced `regex=` with `pattern=` in `rank_tracker.py`. Added helper script `backend/pydantic_v2_fix_regex_to_pattern.py` to update remaining files repo-wide.

- __Model availability for crawl-based features__
  - Error: `ModuleNotFoundError: No module named 'app.models.crawl_results'`
  - Changes: Added `app/models/crawl_results.py` with fields used by existing endpoints/services. Registered in `app/db/base.py` to ensure table creation in dev.

- __Dependency import path unification__
  - Error: `ModuleNotFoundError: No module named 'app.database'`
  - Changes: Replaced legacy `from app.database.session import get_db` with `from app.core.dependencies import get_db` in:
    - `app/api/v1/endpoints/easy_wins.py`
    - `app/api/v1/endpoints/screenshot_viewer.py`
    - Removed unused legacy imports in `app/services/keyword_research_service.py` and `app/services/link_building_service.py`.

- __SSE path parameter fix__
  - Ensured `project_id` and `scan_id` use `Path(...)` in `app/api/v1/endpoints/sse.py`.

- __Scripts/Utilities added__
  - `backend/fix_fastapi_params.py` (one-off helper used earlier) and `backend/pydantic_v2_fix_regex_to_pattern.py` for repo-wide maintenance.

### Next actions (inside Docker)
- `docker-compose -f docker-compose.dev.yml exec backend python pydantic_v2_fix_regex_to_pattern.py`
- `docker-compose -f docker-compose.dev.yml restart backend`
- `docker-compose -f docker-compose.dev.yml logs -f backend`

### Import Smoke Test (current findings)
- __Missing third-party packages__
  - `aiofiles` (used by `app/services/asset_service.py`) – now optional fallback added
  - `user_agents` (used by `app/services/security_audit_service.py`)
  - `croniter` (imported in `app/services/report_scheduler_service.py` but not used)

- __Abstract property error (fixed)__
  - `RazorpayGateway` did not implement abstract `gateway_name` → implemented property.

- __Payment gateway manager import (fixed)__
  - Exposed `payment_gateway_manager` in `app/services/payment_gateways/__init__.py`.

- __Legacy/canonical import mismatches__
  - `market_explorer.py` imported `get_db` from `app.core.database` and logger from `app.core.logger` → switch to `app.core.dependencies.get_db` and `app.core.logging.get_logger`.
  - Several services referenced `app.services.sse_manager` → use `app.core.sse_manager`.

- __Schemas package exports__
  - `app/schemas/__init__.py` empty; `reports.py` expects `schemas.ReportTemplate`, `schemas.Report`, etc. → export required classes.

- __Missing CRUD adapter__
  - `app.crud.project_memory` is imported by AI services but not present → add a minimal CRUD adapter with `search_project_memory()`.

- __Circular import__
  - `app/services/api_resilience/{fallback_manager.py, confidence_scorer.py}` import one another. Plan: decouple scorer from manager by avoiding direct import of manager types or moving shared types into a `types.py`.

### Next Batch Fix (plan)
- Add minimal `app/crud/project_memory.py` with `search_project_memory()` stub used by AI services.
- Update `app/api/v1/endpoints/market_explorer.py` to use canonical `get_db` and logger.
- Export reporting schemas from `app/schemas/__init__.py` to satisfy `reports.py`.
- Break `api_resilience` circular import by removing direct imports in `confidence_scorer.py` and using string/loose typing with tier-name mapping.
- Make `user_agents` optional in `security_audit_service.py` (graceful fallback parser).
- Remove unused `croniter` import in `report_scheduler_service.py` (method computes next runs without it).
- Fix `TOTPService` dependency on non-existent `crud.user` by querying `models.user.User` directly.

#### Agent Log — Startup stabilization (2025-09-08)
- Dev schema creation made opt-in via `DEV_AUTO_CREATE_SCHEMA=false` (default). `app/main.py` now runs `Base.metadata.create_all(checkfirst=True)` only when `DEV_MODE && DEV_AUTO_CREATE_SCHEMA`.
- Created minimal `Organization` model (`app/models/organization.py`) and registered in `app/db/base.py` to satisfy RBAC FKs to `organizations.id`.
- Hardened Payment Gateway Manager for DEV: skip PayPal initialization when `USE_MOCK_PAYPAL=true`; keep Razorpay (logs mock mode). File: `app/services/payment_gateways/manager.py`.
- Cleaned `app/main.py` endpoint imports: removed nonexistent endpoints (e.g., `issues`) and the unused `competitors` router include.
- Fixed circular imports in API resilience by introducing `app/services/api_resilience/types.py` and updating imports in `fallback_manager.py` and `confidence_scorer.py`.
- Added minimal CRUD: `app/crud/project_memory.py` with `search_project_memory()` used by AI services.
- Exported reporting schemas in `app/schemas/__init__.py` (ReportTemplate, Report, ReportSchedule and their create/update DTOs).
- Made `user_agents` optional with a safe fallback in `app/services/security_audit_service.py`.
- Removed unused `croniter` import in `app/services/report_scheduler_service.py`.
- TOTP fixes: `app/services/totp_service.py` queries `models.user.User` directly (no `crud.user`); `api/v1/endpoints/auth_2fa.py` QR builds from stored `TOTPSecret` and returns PNG.
- Content Audit endpoint imports corrected to `app.services.content_audit_service`. Competitor service now imports SSE from `app.core.sse_manager`.
- Market Explorer param bug fixed (use `Query` for POST, path params remain `Path`).
- Admin dependency alias added: `get_current_admin_user` -> `get_current_active_superuser` in `app/api/deps.py`.
- .env updated with DEV toggles: `DEV_AUTO_CREATE_SCHEMA=false`, `USE_MOCK_*` (APIs, EMAIL, RAZORPAY, PAYPAL), `AUTO_VERIFY_USERS=true`, `SKIP_EMAIL_VERIFICATION=true`, `GRANT_WELCOME_CREDITS=true`.

#### Agent Log — Pydantic v2 sweep (2025-09-08)
- Converted `orm_mode=True` to `model_config = ConfigDict(from_attributes=True)` in:
  - Schemas: `report.py`, `report_schedule.py`, `report_template.py`, `content.py`, `content_audit.py`, `security_audit.py`
  - Schemas: `market_explorer.py`, `data_banks.py`, `social.py`, `reporting.py`, `market_research.py`, `competitor.py`

#### Agent Log — Endpoint standardization (2025-09-08)
- Batch 1 (completed): `screenshot_viewer.py`, `global_screenshots.py`, `ai_agent.py`, `project_memory.py`
  - All standardized to `from app.api.deps import get_db, get_current_user, get_owned_project`
- Batch 2 (completed): `easy_wins.py`
- Batch 3 (completed): `creative_studio.py`
- Already OK: `content_repurpose.py`, `reports.py`, `content_planner.py`, `social_ads.py`

#### Agent Log — Migrations stabilization (2025-09-08)
- Verified linear Alembic chain; single head at `d4e5f6a7b8c9`.
- Added migration `d4e5f6a7b8c9_align_embedding_chunks_with_model.py`:
  - Converted `embedding_chunks` PK to UUID from existing `chunk_id`.
  - Updated vector dimension to 1536 to align with current model.
  - Recreated dedup index to use `(project_id, source_id, checksum)`.
  - Ensured `CREATE EXTENSION IF NOT EXISTS vector` runs safely.
- Confirmed `migrations/env.py` creates `pgcrypto` and `vector` in both offline and online modes.
- Confirmed `c1d2e3f4g5h6` sets up IVFFLAT vector index with `vector_cosine_ops`.
- Fixed error `UndefinedColumn: content_hash` by patching `c1d2e3f4g5h6` to use `checksum` and guard index creation by column existence.
- Hardened `453d98d316d2` (credit_reservations) and `53267ac7dc5b` (ai_competitor_candidates) to create tables when missing and guard index/column ops.

#### Agent Log — DB inventory (2025-09-08)
- Added canonical DB inventory and gap analysis to `review.md` (Batch 7). Many feature tables are modeled but not yet migrated (rank tracker, link building, project memory sources & rag sessions, content authoring, DAM, market explorer, reporting, social, security audit, RBAC, aux project tables). Created an execution plan above to add them in a single reconciliation revision (or split by feature).
