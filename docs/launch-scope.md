# Launch v1 Scope (2025-09-12)

This launch plan keeps all already-built features, defers only 2FA, and focuses on hardening DCS/ACS and AI experiences (Vertex AI + Global AI Assistant). No built feature is dropped; undocumented/extra endpoints are re-scoped under the canonical namespaces.

## Decisions
- Keep all built modules: DCS/ACS, AI Writer Studio, Asset Library, Content Audit (enhanced), Content Repurpose (classic), Global AI Assistant, Market Research, Reporting (where implemented).
- Defer only: 2FA and unbuilt advanced Admin features.
- Route governance: introduce env-flagged aliases for canonical namespaces without breaking clients:
  - /api/v1/dcs-acs/* for scans/results/issue actions
  - /api/v1/content-toolkit/* for AI Writer, Asset Library, Repurpose, Content Audit
- SSE: unify all publishers on `core/sse_manager`, keep existing endpoints working while clients migrate.
- Evidence: signed URLs only with TTL ≤ 300s; redact provider details.
- Credits: use `CreditService` async API (reserve → commit/refund) everywhere.

## "Undocumented / Extra Code" – Keep & Re-namespace
- ai-writer: keep current `/ai-writer/sessions*`; add `/api/v1/content-toolkit/...` aliases.
- asset-library: keep current `/asset-library/*`; add `/api/v1/content-toolkit/...` aliases.
- repurpose: keep `/projects/{project_id}/repurpose*` by aligning to `ContentRepurposeService`, add `/api/v1/content-toolkit/repurpose/*` aliases. Implement minimal `EnhancedRepurposeService` wrapper to avoid import errors.
- issues: keep `/projects/{project_id}/issues/*` where used by DCS UIs; re-document under `/api/v1/dcs-acs/issues/*` or merge into scan results routes.
- analyses/freshness/quick-audit: keep if implemented; re-scope under `/api/v1/dcs-acs/*` or `/api/v1/content-toolkit/*` with clear semantics (Quick Audit → Scan mode=quick, Freshness → Content Toolkit freshness APIs). Hide from OpenAPI if not yet implemented.
- legacy SSE: keep streaming capability but migrate publishers to `sse_manager` and expose `/projects/{id}/dashboard/events`; mark legacy `/api/v1/sse/*` as deprecated (compat maintained until FE toggles).

## Vertex AI (Gemini) – Launch posture
- Models: `gemini-1.5-pro` for deep ACS and critical reasoning; `gemini-1.5-flash` for summaries.
- Prompts: deterministic rubrics aligned to DCS/ACS; constrained context (Project Memory + SERP/GSC/PSI snapshots with TTL).
- Safety: conservative settings; backoff + concurrency caps per user/project.
- Tests: golden tests for ACS/Writer flows to catch regressions.

## Global AI Assistant – Launch posture
- Keep chat endpoints on (project-scoped). Grounded in Project Memory and latest scans. Add quotas/rate limits.
- Clear error handling and structured telemetry.

## Acceptance Criteria
- DCS/ACS: end-to-end scan → results with correct SSE events; signed evidence; credits reserved/committed/refunded.
- AI Writer: real-time ACS scoring, evidence drawer working, versioning increments.
- Repurpose: job reserve→commit/refund, SSE progress, ownership checks.
- Global AI: chat grounded in project memory, rate-limited and reliable.
- Asset Library: signed upload/download TTL ≤ 300s; no raw paths.

## Out-of-scope (deferred)
- Two-Factor Authentication (2FA)
- Unbuilt advanced Admin panels
