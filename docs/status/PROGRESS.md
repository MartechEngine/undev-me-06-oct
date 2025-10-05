# Martech Engine: Development Progress (Status)

[Moved from `/PROGRESS.md`. This is the canonical location.]

## Overview

This document tracks the development progress of the Martech Engine application. Update the status of each module as work is completed. Add any relevant notes, comments, or links to commits/PRs in the designated sections.

---

## Phase 1: Foundation & Core Systems

### 01. Environment Setup (`docs/01_DOCKER_DEVELOPMENT_SETUP.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Docker-first dev with hot reload confirmed; MailHog/Redis/Postgres running in compose
  - SSE manager lifecycle hooked into FastAPI lifespan
  - Local LLM dev path enabled (Ollama) via `LocalLLMService`; toggle with `USE_LOCAL_LLM=true`. See `docs/local-llm.md` and `backend/app/services/local_llm_service.py`.
  - New `rag-api` microservice available; backend prefers it when `USE_RAG_API=true` (see `docker-compose.dev.yml` service `rag-api` and `RAG_API_BASE_URL`).

### 02. Database Architecture (`docs/02_DATABASE_ARCHITECTURE.md`)
- **Status**: Baseline Complete
- **Developer Notes**:
  - Models present across `backend/app/models/` (projects, scans, reporting, asset library, rank tracker, etc.)
  - Alembic migrations in `backend/migrations/` align schemas; pgvector enabled

### 03. Database Migrations (`docs/03_DATABASE_MIGRATIONS_PLAYBOOK.md`)
- **Status**: Completed
- **Developer Notes**:
  - Linear head achieved; multiple feature suites migrated (see `backend/migrations/`)
  - Playbook consolidated at `docs/playbooks/DB_MIGRATIONS_PLAYBOOK.md`
  - Legacy stub archived; see pointer in `docs/03_DATABASE_MIGRATIONS_PLAYBOOK.md` to the canonical playbook.

### 04. Authentication & User Management (`docs/04_AUTHENTICATION_AND_USER_MANAGEMENT.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Endpoints: `backend/app/api/v1/endpoints/auth.py`, `auth_2fa.py`, `users.py`
  - Models: `backend/app/models/user.py`, `refresh_token.py`, `password_reset_token.py`
  - FE login/register pages present: `frontend/src/app/(auth)/login/page.tsx`, `frontend/src/app/(auth)/register/page.tsx`

### 05. Credit & Billing System (`docs/05_CREDIT_SYSTEM_ARCHITECTURE.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Append-only credit ledger and reservation flows (reserve/commit/refund/consume) implemented and FE hooks added
  - Payments endpoints wired; idempotency key handled in API layer; SSE uses unified `sse_manager`
  - FE billing/settings pages present: `frontend/src/app/[projectId]/billing/page.tsx`, admin settings pages under `frontend/src/app/admin/`

---

## Phase 2: Core Application Features

### 06. Project Management (`docs/06_PROJECT_MANAGEMENT_SYSTEM.md`)
- **Status**: Baseline Verified (local dev/test)
- **Developer Notes**:
  - Endpoints: `backend/app/api/v1/endpoints/projects.py` (create/list/get/update/archive, domain validation, settings get/patch)
  - Models: `backend/app/models/project.py`, `project_domain.py`, `project_settings.py`
  - CRUD: `backend/app/crud/project.py`, `project_settings.py` (domain normalization and uniqueness checks)
  - SSE: Domain validation emits progress via `app/core/sse_manager.py` (internal privacy)
  - FE: Projects page wired to send `primary_domain` on create; domain validation and settings actions present
    - Files: `frontend/src/app/projects/page.tsx`, `frontend/src/hooks/useApi.ts`, `frontend/src/lib/api/projects.ts`
  - Tests: `backend/tests/test_projects_domain_validation.py` covers domain validation + settings merge

### 07. Scan Orchestration (`docs/07_ORCHESTRATOR_STATE_MACHINE.md`)
- **Status**: Baseline Complete
- **Developer Notes**:
  - 7-stage orchestration verified; dashboard and scan SSE streams aligned with typed events
  - FE: scan routes exist `frontend/src/app/[projectId]/scans/new/page.tsx`, `.../scans/[id]/page.tsx`, `.../scans/recent/page.tsx`

### 08. Data Caching (`docs/08_DATA_BANK_AND_CACHING.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Services: `backend/app/services/data_banks.py`, `data_banks_service.py`, `ttl_policy.py`, `ttl_enforcer.py`
  - Models: `backend/app/models/data_banks.py`
  - TTL policy helper present: `backend/app/services/ttl_policy.py` (referenced by caching services)

### 09. DCS Scoring Engine (`docs/09_DCS_SCORING_ENGINE.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Latest scan summary/issues/evidence endpoints wired; FE pages partially integrated; evidence response now consistent
  - FE pages: `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`, `.../dcs-acs/Issues/page.tsx`, `.../dcs-acs/crawled-pages/page.tsx`
  - SSE client: `frontend/src/lib/sse.ts`
  - Backend tests added: `backend/tests/test_dcs_results_endpoints.py` (summary, issues, evidence, chips, bulk actions)
  - CRUD fallback: `backend/app/crud/scan_result.py` populates `dcs_score` from `analyzer_results` to keep dashboards fast while responses remain deterministic

### 10. Error Handling (`docs/10_UNIFIED_ERROR_HANDLING.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Core: `backend/app/core/errors.py`, exception envelope standardization in progress

---

## Phase 3: Feature Modules (Toolkits)

### 11. SEO Toolkit (`docs/11_SEO_TOOLKIT_FEATURES.md`)
- **Status**: In Progress
- **Developer Notes**:
  - DCS/ACS endpoints and FE wiring partially complete; scan detail SSE integrated
  - FE sections present under `frontend/src/app/[projectId]/seo-toolkit/*` (rank tracker page)

### 12. Content Toolkit (`docs/12_CONTENT_TOOLKIT.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Content Repurpose backend rebuilt with 7-stage flow, credits, SSE; FE API and hooks added
  - AI Writer Studio FE API + hooks added (sessions CRUD/assist/score/templates/versions)
  - Asset Library backend endpoints present; FE API and hooks scaffolded
  - FE pages: `frontend/src/app/[projectId]/content-toolkit/*` (asset-library, content-audit, ai-writer, repurpose)
  - FE APIs/hooks: `frontend/src/lib/api.ts`, `frontend/src/lib/types/api.ts`, `frontend/src/hooks/useAssets.ts`, `frontend/src/hooks/useArtifacts.ts`

### 13. AI Workspace (`docs/13_AI_WORKSPACE_AND_ASSISTANT.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Endpoints: `backend/app/api/v1/endpoints/ai_assistant.py`, `ai_agent.py`, `rag_admin.py`
  - FE pages: `frontend/src/app/[projectId]/ai-assistant/*` (main, `prompt-library`, `strategy-generator`)
  - Local LLM & RAG: see `docs/local-llm.md`; dev path prefers local models via `LocalLLMService`; `rag-api` microservice is available (768-dim embeddings) and used when `USE_RAG_API=true`.

---

## Phase 4: Analytics & System Management

### 16. Reporting System (`docs/16_REPORTING_SYSTEM.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Reporting summary/list/detail endpoints and FE hooks wired (baseline); list maps BE response to FE shape
  - FE pages: `frontend/src/app/[projectId]/reporting/*` (Templates, Scheduler, ImportHistory, reports/[reportId])
  - FE API/core: `frontend/src/lib/api/core.ts`

### 17. Global AI Assistant (`docs/17_GLOBAL_AI_ASSISTANT.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Backend endpoints and services present (see AI Workspace section)

### 18. Settings & Preferences (`docs/18_SETTINGS_AND_PREFERENCES.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Profile settings and System (Dev Status) pages wired; GSC integration widget added
  - FE pages: `frontend/src/app/projects/settings/page.tsx`, `frontend/src/app/[projectId]/settings/page.tsx`

### 19. System Integrations (`docs/19_SYSTEM_INTEGRATIONS.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Endpoints: `backend/app/api/v1/endpoints/gsc.py`, `payments.py`, `notifications.py`, `invitations.py`

### 20. Dashboard & Analytics (`docs/20_DASHBOARD_AND_ANALYTICS.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Dashboard wired to latest scan summary, recent scans, top issues; SSE live indicator added
  - FE pages: `frontend/src/app/[projectId]/dashboard/page.tsx`, `frontend/src/app/[projectId]/page.tsx`
  - Projects listing: `frontend/src/app/projects/page.tsx`, layout shells in `frontend/src/app/projects/layout.tsx`
  - Dashboard SSE uses short-lived ticket-based auth; see `frontend/src/lib/sse.ts` (`useDashboardEvents`) and `/api/v1/sse/ticket` backend endpoint

---

## Phase 5: Finalization & Deployment

### 21. API Specification (`docs/21_API_ENDPOINTS_SPECIFICATION.md`)
- **Status**: In Progress
- **Developer Notes**:
  - OpenAPI export tests present (`backend/tests/test_openapi_export.py`); legacy spec doc deprecated
  - CI job `openapi-validation` generates and validates OpenAPI (`.github/workflows/ci.yml`)
  - Exporter fallback writes to a writable path inside containers (`backend/app/tools/export_openapi.py`): prefers `/app/docs`, falls back to `/tmp/docs`

### 22. Frontend Component Library (`docs/22_FRONTEND_COMPONENTS_LIBRARY.md`)
- **Status**: Not Started
- **Developer Notes**:
  - 

### 23. Integration Patterns (`docs/23_CROSS_COMPONENT_INTEGRATION_PATTERNS.md`)
- **Status**: Not Started
- **Developer Notes**:
  - 

### 24. Deployment (`docs/24_DEPLOYMENT_AND_CONFIGURATION.md`)
- **Status**: Not Started
- **Developer Notes**:
  - 

### 25. Data Reuse Chips (`docs/25_DATA_REUSE_CHIPS.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Service: `backend/app/services/cost_freshness_chips.py`; integrated with SSE and caching
  - FE usage via SSE helpers: `frontend/src/lib/sse.ts`

### 26. Quick Actions (`docs/26_QUICK_ACTIONS_STANDARDIZATION.md`)
- **Status**: Not Started
- **Developer Notes**:
  - 

### 27. Evidence Drawer (`docs/27_EVIDENCE_DRAWER_COMPONENT.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Service: `backend/app/services/evidence_drawer_service.py`; endpoints in DCS/Reporting integrate evidence
  - FE uses drawer patterns across reporting and DCS pages

### 28. Monitoring & Observability (`docs/28_UNIFIED_MONITORING_AND_OBSERVABILITY.md`)
- **Status**: In Progress
- **Developer Notes**:
  - Core logging/metrics scaffolding present; Prometheus/health endpoints referenced; CI wiring pending
  - Health and dev status pages wired in FE; SSE client: `frontend/src/lib/sse.ts`
  - Terraform config: `infrastructure/terraform/observability.tf` defines custom metrics, uptime checks, and alert policies
  - CI/DevOps: Container scanning (Trivy), Dockerfile linting (Hadolint) and preview environments for PRs are configured in `.github/workflows/`
