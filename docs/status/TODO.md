# Martech Engine — Implementation TODO (Consistency First)

[Moved from `/TODO.md`. This is the canonical location.]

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
