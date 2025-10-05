# Project & Domain Improvements – Backend Checklist

## 1. Schema Migrations (Document + TODO Tracking)
- **Create `project_domain_type` enum** (`primary`, `competitor`).
- **Add table `project_domains`** with columns:
  - `id` (PK, bigint)
  - `project_id` (FK → `projects.id`, on delete cascade)
  - `domain` (varchar 255, unique per project/type)
  - `type` (`project_domain_type`)
  - `position` (smallint, default 0)
  - `validation_state` (varchar 20, default `pending`)
  - `integrations` (jsonb, default `{}`)
  - Timestamps `created_at`, `updated_at`.
- **Add column `primary_domain_id`** (nullable FK → `project_domains.id`) to `projects`.
- **Add column `primary_domain`** (varchar 255) to `projects` for transitional reads.
- **Backfill migration**:
  - Insert existing `projects.domain` values into `project_domains` as `primary`.
  - Update each project’s `primary_domain_id` / `primary_domain`.
- **Drop obsolete columns** (post-backfill + verification):
  - `projects.domain`
  - `projects.domain_validation_state`
  - `projects.domain_validated_at`
- **Update `domain_validation_results`**:
  - Rename FK column to `domain_id`.
  - Migrate historical rows to reference new domain IDs.
- **Create `project_events`** table (PK, `project_id`, `event_type`, `payload` jsonb, `created_at`).

> List each migration in `docs/NEW-TODO.md` with owner + status before execution, per testing/migration policy.

## 2. Service Layer Updates
- **`ProjectService`**
  - Enforce `MAX_PROJECTS_PER_USER = 10`.
  - Delegate domain persistence to `ProjectDomainService`.
  - Ensure list/detail endpoints join on `primary_domain`.
  - Implement `ensure_access()` helper.
- **`ProjectDomainService` (new)**
  - CRUD for domains with validation of limits (1 primary, ≤4 competitors).
  - Promote/demote domains; update project `primary_domain_id`.
  - Handle ordering (`position`) and integration metadata writes.
- **`DomainValidationService`**
  - Queue Celery task by `domain_id` with domain type context.
  - Apply results to `project_domains` and emit events.
  - Differentiate validation layers (ownership only for primary).
- **`ProjectContextService` (new)**
  - Cache project domain bundle in Redis.
  - Publish invalidation messages on domain changes.
  - Provide read helpers for orchestrators, rank tracker, AI services.
- **`ProjectEventService` (new)**
  - Append events for validation changes, primary-domain switches, integration updates.

## 3. API Surface
- Update FastAPI router `backend/app/api/v1/routers/projects.py`:
  - `GET /projects/{id}/domains`
  - `POST /projects/{id}/domains`
  - `PATCH /projects/{id}/domains/{domain_id}`
  - `DELETE /projects/{id}/domains/{domain_id}`
  - `POST /projects/{id}/domains/{domain_id}/validate`
  - `GET /projects/{id}/competitors/suggestions`
- Align Pydantic schemas (`app/db/schemas/project.py`) for new domain models.
- Update OpenAPI generator and docs (`docs/20_API_ENDPOINTS_SPECIFICATION.md`).

## 4. Background Tasks & Integrations
- Adjust Celery task `domain_validation_task` signature to accept `domain_id`, `domain`, `type`.
- Add worker handler to call `DomainValidationService.apply_results()`.
- Extend integration sync jobs to read domain-scoped credentials.
- Schedule post-migration backfill for competitor suggestions cache (optional, feature-flagged).

## 5. SSE & Notifications
- Extend `backend/app/core/sse_manager.py` with:
  - `DOMAIN_VALIDATION_UPDATED`
  - `COMPETITOR_ADDED`
- Wire event emissions within `ProjectDomainService` and `DomainValidationService`.
- Update notification pipeline to store event summaries (links to `project_events`).

## 6. Testing Strategy (Pre-coding Prep)
- **Unit Tests**
  - `ProjectDomainService` CRUD and validations.
  - `DomainValidationService.queue_validation()` branching per domain type.
  - `ProjectContextService` cache invalidation logic.
- **Integration Tests**
  - Project creation flow creates domain, queues validation, populates context.
  - Primary domain switch cascades to orchestrator payloads.
  - Competitor suggestions endpoint returns curated AI results (mock upstream).
- **Regression Tests**
  - Existing project listing/detail endpoints continue to function using new schema.
  - DCS/ACS scan initiation auto-pulls primary domain (no client override required).

> Note: Execution of tests waits until TODO backlog cleared (per testing deferment policy). Still, define test cases now to avoid gaps later.

## 7. Documentation & Follow-Up
- Update `docs/master-architecture-map.md` and `docs/05_PROJECT_MANAGEMENT_SYSTEM.md` (completed).
- Reference ADR-0004 in relevant README / architecture summaries.
- Draft runbook entry for domain validation troubleshooting (after implementation).
- Track rollout in `docs/test-agent-log.md` once tests run post-implementation.
