# CTO Roadmap – DCS & ACS Follow-Up (2025-09-26)

## 1. Domain-Centric Integrations
- **Goal:** Support per-domain Google Search Console / Google Analytics credentials for primary and competitor domains.
- **Backend Plan:**
  - Extend `project_domains` records with credential references (`gsc_credential_id`, `ga_property_id`).
  - Add CRUD in `backend/app/services/project_domain_service.py` to upsert and revoke credentials.
  - Expose REST endpoints under `/api/v1/projects/{project_id}/domains/{domain_id}/integrations`.
  - Persist OAuth tokens via existing secrets manager abstraction (`app/services/credential_vault.py`).
- **Frontend Plan:**
  - Fetch integration state through `useProjectDomains()` and render badges in `frontend/src/components/settings/ProjectDomainsCard.tsx`.
  - Create credential connect/disconnect flows using Google OAuth popup helper (shared with Reporting module).

## 2. Domain-Aware Orchestration
- **Goal:** Ensure scan orchestration, credit budgeting, and SSE status messaging respect the selected domain context.
- **Backend Plan:**
  - Update `ScanExecution` model to include `domain_id` and propagate through `_plan_subtasks()`.
  - Inject domain metadata into worker payloads (`worker/crawl.py`, `worker/pagespeed.py`).
  - Emit SSE events keyed by `{project_id}:{domain_id}` for UI filtering.
- **Frontend Plan:**
  - Extend `useRecentScans()` / `useLatestScanSummary()` responses with `domain` metadata.
  - Display domain chips in Audit Dashboard scan history and guard against cross-domain reruns.

## 3. Archived Domain Propagation
- **Goal:** When a domain is archived, downstream pipelines stop consuming its data while preserving history.
- **Backend Plan:**
  - Add archived checks to `freshness_tracker`, `rank_tracker_service`, and `reporting_service`.
  - Queue clean-up tasks (e.g., halt scheduled scans, disable rank checks) when `ProjectDomain.status` transitions to `archived`.
- **Frontend Plan:**
  - Surface archive state in domain management table and disable domain selection for scans.
  - Provide CTA to restore or permanently purge domain artifacts (deferred until backend endpoints exist).

## 4. Phase 4 Polish & QA
- **Observability:** Publish Prometheus dashboards for scan throughput, ACS enrichment latency, and crawler error rates.
- **Docs/Runbooks:** Update `docs/runbooks/dcs-acs.md` with feature flags, integration steps, and troubleshooting.
- **Regression:** Execute full backend + frontend test suites post-backlog; capture results in `docs/test-agent-log.md`.

## Next Steps
1. Implement backend credential scaffolding and REST endpoints.
2. Extend orchestration payloads and SSE events for domain awareness.
3. Introduce archived-domain guardrails across services and UI.
4. Schedule observability/dashboard work once functional backlog closes.
