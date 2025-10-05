# Martech Engine — NEW TODO (Prioritized Plan)

Date: 2025-09-23
Owner: CTO (Cascade)
Principle: Ship safely by finishing fundamentals first (security, correctness, contracts, observability), then complete feature surfaces in logical order.

---

## P0 — Immediate (Security, Correctness, Contract Hardening)
- [ ] Security hardening for mock APIs (frontend)
  - Scope: Ensure mock mode is dev-only and never bypasses auth in production.
  - References: `frontend/src/lib/api.ts` (interceptors, error handling), `docs/code-review.md` (CRITICAL issues).
  - Actions: Guard on `process.env.NEXT_PUBLIC_USE_MOCK_APIS === 'true'` only in dev; add runtime assertion; sanitize error exposure in production; add tests later.

- [ ] SSE auth and catalog unification
  - Scope: Use short‑lived ticket auth everywhere; deprecate any token-in-URL legacy variants; publish event catalog.
  - References: `backend/app/api/v1/endpoints/sse.py` (POST `/api/v1/sse/ticket`), `backend/app/api/v1/endpoints/dashboard_sse.py`, `frontend/src/lib/sse.ts` (`useDashboardEvents`, `useScanProgressWithTicket`).
  - Actions: Document canonical event names in `docs/28_UNIFIED_MONITORING_AND_OBSERVABILITY.md` or a new `docs/playbooks/SSE_EVENTS.md`; remove/flag legacy event aliases after FE is fully migrated.

- [ ] Reporting Templates page (baseline UI + wiring)
  - Scope: Implement templates gallery, basic CRUD list/detail, and stub generation actions.
  - References: `frontend/src/app/[projectId]/reporting/Templates/`, `frontend/src/lib/api/reporting.ts`, `backend/app/api/v1/endpoints/reporting.py` (expand beyond stubs).
  - Actions: Build gallery UI; hook to minimal list/detail; prepare schema and routes; SSE placeholder for generation progress.

- [ ] Login stability (ERR_EMPTY_RESPONSE) investigation
  - Scope: Ensure `POST /api/v1/auth/login` is stable in dev.
  - References: `docs/test-agent-log.md` (diagnostics), `backend/app/api/v1/endpoints/auth.py`.
  - Actions: Add defensive logging around login handler; smoke test via script; verify container logs on failure.

---

## P1 — Complete Core Feature Surfaces
- [x] Project Management (baseline)
  - Backend: CRUD + settings + domain validation endpoints; SSE progress via `sse_manager`
  - Frontend: Projects page create flow now sends `primary_domain`; hooks/API client aligned

- [ ] DCS & ACS (baseline)
  - Backend: DCS/ACS endpoints & services; scan progress SSE alignment
  - Frontend: `audit-dashboard`, `issues`, `crawled-pages` pages and hooks
  - Contracts: unify event names/envelopes; document in SSE catalog

- [ ] Reporting System (baseline to usable)
  - Backend: Expand `reporting.py` to return real data; introduce schemas for templates, schedules, exports; add signed download endpoints.
  - Frontend: Implement `Templates`, `My Reports`, `Scheduler` under `frontend/src/app/[projectId]/reporting/` with hooks from `@/lib/api`.
  - SSE: Progress events for report generation via `sse_manager`.

- [ ] SEO Toolkit (Rank Tracker first, then others)
  - Backend: Finalize `rank_tracker` endpoints, persistence, and indices.
  - Frontend: Complete `rank-tracker` pages under `frontend/src/app/[projectId]/seo-toolkit/rank-tracker/` with live refresh status.
  - Data reuse: Respect TTL (`backend/config/ttl.yaml`, `ttl_policy.py`).

- [ ] Content Toolkit completion passes
  - Asset Library (DAM): Search/filter/folders/collections polish. References: `frontend/src/hooks/useAssets.ts`, `frontend/src/lib/api/assetLibrary.ts`.
  - AI Writer Studio: Sessions, assist/score flows; improve error states.
  - Content Planner/Content Audit: Implement baseline endpoints/UI per `docs/status/TODO.md` plans.

- [ ] AI Workspace
  - Implement Strategy Generator and Prompt Library UIs; wire to `ai_assistant.py`, `ai_agent.py`, `rag_admin.py`. Prefer local LLM in dev, `rag-api` when enabled.

---

## P1 — Platform & Ops
- [ ] Secrets management migration
  - Migrate sensitive configuration to Google Secret Manager/KMS.
  - Update Terraform and CI to read from GSM; document local dev overrides.

- [ ] Observability wiring
  - Emit metrics (requests, errors, SSE stats) and align with `infrastructure/terraform/observability.tf` alerts.
  - Expose `/dev/status` and `/sse/stats` dashboards; integrate basic dashboards.

- [ ] CI improvements
  - Ensure OpenAPI artifacts are generated and published (already validated in `openapi-validation`); upload as CI artifact for FE.
  - Keep Trivy and Hadolint enforced; add FE build cache and size checks in `frontend-ci.yml`.

---

## P1 — Data & Migrations (document now, apply later)
- [ ] Author and track required migrations for feature tables (defer execution until ready):
  - Reporting: `report_templates`, `reports`, `report_schedules`, `report_sections`, `evidence_artifacts`, `report_artifact_associations`, `report_generation_jobs`.
  - Rank Tracker: `tracked_keywords`, `ranking_history`, `serp_features`, `local_rankings`.
  - Content Toolkit: `assets`, `asset_folders`, `asset_tags`, `asset_collections`, `asset_collection_items`, `content_drafts`, `draft_versions`, `planner_items`, `planner_tags`.
  - Market Research: `market_explorers`, `market_trends`, `market_opportunities`.
  - Note: Use `docs/playbooks/DB_MIGRATIONS_PLAYBOOK.md` conventions; avoid churn; index patterns per playbook.

---

## P1 — Tests Plan (execution deferred until TODOs complete)
- [ ] Extend backend tests (gateway, SSE, reporting, rank tracker, content toolkit) per `docs/test-agent-log.md` and `docs/code-review.md` plans.
- [ ] Add basic FE integration tests for critical flows (login, dashboard scan cards, rank tracker list).

---

## P2 — Refactors & Polish
- [ ] Split oversized frontend modules
  - Break `frontend/src/lib/api.ts` and legacy `useApi.ts` into module-specific clients/hooks; standardize error handling and query keys.

- [ ] Admin module (minimal RBAC + dashboards)
  - Implement Admin pages under `frontend/src/app/admin/` and corresponding endpoints.

- [ ] Settings & Preferences
  - Complete tabs and forms (Profile, Billing & Credits, Security/2FA, Integrations).

- [ ] SSE cleanup
  - Remove deprecated event aliases once FE is fully migrated; finalize event catalogs in docs.

---

## Notes
- Do not run production migrations until explicitly approved; keep documenting deltas and generate revisions in dev only.
- Prefer local LLM (Ollama) for dev; enable `rag-api` when `USE_RAG_API=true` (see `docker-compose.dev.yml`).
- Continue keeping `docs/status/PROGRESS.md` as the canonical progress tracker; update as each checklist item moves.
