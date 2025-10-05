# ADR-0004: Multi-Domain Project Architecture

- **Status**: Proposed
- **Date**: 2025-09-24
- **Owners**: Platform Architecture Team

## 1. Context
Projects currently allow only a single primary domain persisted on the `projects` table. Competitor domains are stored as ad-hoc JSON settings (`project_settings.settings.competitor_domains`) without first-class support. Downstream services (DCS/ACS scans, SEO Toolkit, Market Research, Reporting) assume a canonical domain and duplicate validation logic. Upcoming UX goals require:

- Enforcing limits (10 projects/user, 1 primary domain + 4 competitors/project).
- Auto-propagating primary domain updates to scans, rank tracking, and integrations.
- Per-domain validation (ownership for primary, reachability for competitors) and observability.
- Domain-scoped integrations (GSC/GA) with status surfaced in the UI (`frontend/src/components/settings/ProjectSettings.tsx`).

Maintaining the current ad-hoc storage will complicate the already-built modules (~70% complete) and block the UX roadmap defined in `docs/project-improvement.md` and `docs/sitemap.md`.

## 2. Decision
1. Introduce a dedicated `project_domains` table modeling both primary and competitor domains with validation state, integration metadata, ordering, and timestamps.
2. Migrate `projects.domain` to a nullable `projects.primary_domain_id` foreign key, keeping a denormalized `primary_domain` string for compatibility during the transition.
3. Create a `ProjectContextService` responsible for caching and broadcasting domain context to scans, rank tracker, AI tooling, and reporting services.
4. Extend `DomainValidationService` to operate on domain IDs, emit SSE events (`DOMAIN_VALIDATION_UPDATED`), and tailor validation layers based on domain type.
5. Expose REST endpoints for managing domains (`GET/POST/PATCH/DELETE /api/v1/projects/{project_id}/domains`) plus competitor suggestions (`GET /api/v1/projects/{project_id}/competitors/suggestions`).
6. Log domain lifecycle events in a new `project_events` table for auditability and user notifications.

## 3. Rationale
- **Separation of concerns**: A dedicated table avoids overloading `projects.settings` JSON and centralizes domain logic.
- **Consistency**: `ProjectContextService` provides a single source of truth, preventing drift between services already built (e.g., orchestration, SSE pipeline).
- **Extensibility**: Domain-scoped integrations and validations become composable, supporting AI suggestions and future feature flags.
- **Observability**: Event logging and SSE updates enable UI feedback loops and monitoring.

## 4. Consequences
- **Positive**
  - First-class domain modeling supports UX improvements (wizard, management console).
  - Downstream modules can rely on cached context instead of manual domain inputs.
  - Audit trail simplifies debugging domain issues and user support.
- **Negative/Costs**
  - Requires coordinated schema migration and data backfill for existing projects.
  - Service refactors (`ProjectService`, `DomainValidationService`, orchestrators) must be staged carefully to avoid runtime regressions.
  - Additional caching/pub-sub infrastructure (Redis channels or similar) needed for `ProjectContextService`.

## 5. Alternatives Considered
- **Keep domains in project settings JSON**: Rejected due to lack of relational constraints, query inefficiency, and duplication of validation state.
- **Multiple projects per domain**: Rejected; user flow expects one canonical domain with optional competitors.
- **Immediate hard cutover** without denormalized `primary_domain`: Rejected; staging a compatibility column reduces breakage for existing queries and reporting pipelines.

## 6. Implementation Notes
- Migration plan: add `project_domains`, backfill primer records from `projects.domain`, set `primary_domain_id`, then drop the old column after verification.
- Update Pydantic schemas and FastAPI routers to expose new domain structures (`backend/app/api/v1/routers/projects.py`).
- Enhance frontend hooks to consume the new domain endpoints before enabling UI edits.
- SSE topics: extend existing manager (`backend/app/core/sse_manager.py`) with `DOMAIN_VALIDATION_UPDATED` and `COMPETITOR_ADDED` events.
- Documentation updates required in `docs/master-architecture-map.md`, `docs/05_PROJECT_MANAGEMENT_SYSTEM.md`, and OpenAPI specs.

## 7. Follow-Up Tasks
- Author migration scripts with rollback strategy.
- Implement `ProjectContextService` and integrate with scan orchestration and rank tracker services.
- Update frontend components (`ProjectSettings.tsx`, project creation flow) to leverage the new API.
- Add observability dashboards/alerts for validation success rate and integration drift.
- Coordinate testing per the plan in `docs/project-improvement.md` and existing testing strategies.
