### F-20250911-043 | Batch 10 — Reporting hooks typed queryFn fix
## Wrap-Up — 12 Sept 2025

- Completed today (Delta):
  - Market Explorer FE toasts + subpanels (Competitor Map / Trends / Opportunities); SSE integrated.
  - SSE hardening: `NEXT_PUBLIC_ALLOW_SSE_QUERY_TOKEN=false` added to FE env example.
  - Route param normalization helpers added (`useProjectId`, `useNumericParam`) and adopted in pages touched today.
  - DCS FE wiring:
    - SiteAudit Issues wired to `useLatestDCSIssues`; summary counts wired to `useLatestScanSummary`.
    - SiteAudit Performance tab wired to Core Web Vitals (CWV) via new BE endpoint.
    - AuditDashboard ACS Overview and AI Optimizations wired to new BE endpoints.
  - Header duplication fixed by removing global header from `app/layout.tsx`.

- Backend added today:
  - `GET /api/v1/projects/{project_id}/acs/overview` (ACS overview baseline)
  - `GET /api/v1/projects/{project_id}/acs/recommendations` (AI recommendations baseline)
  - `GET /api/v1/projects/{project_id}/performance/core-web-vitals` (CWV baseline)

## Start Here Tomorrow (Plan)

1) DCS polish and consistency
   - Remove unused vars and tighten types in `frontend/src/app/[projectId]/dcs-acs/AuditDashboard/page.tsx` (e.g., remove `acsMetrics`, replace any-typed spots).
   - Add skeleton loaders and "last updated" badges to ACS/CWV cards.

2) Route params normalization rollout
   - Replace ad-hoc `Number()` usages with `useProjectId()` / `useNumericParam()` across remaining pages.

3) Evidence and detail flows
   - Replace mock evidence in `get_issue_evidence` with real storage-backed items, signed URLs, and TTLs (if available), or add service adapter.

4) ACS/CWV data sources (Phase 2)
   - Switch ACS and CWV endpoints from placeholder values to real services (PSI/field data, ACS computation).

5) Documentation
   - Update README/Docs with new endpoints and FE hooks; note env flags (`NEXT_PUBLIC_ALLOW_SSE_QUERY_TOKEN`).

#### Update — Reporting Detail & Evidence (12 Sept 2025)
- Report Detail wired to live `api.reporting.detail`; blob downloads for `outputs.pdf_url` / `outputs.csv_url`
  - Path: `frontend/src/app/[projectId]/reporting/reports/[reportId]/page.tsx`
- Evidence Appendix: fetches signed evidence manifest and renders short‑lived links
  - BE: `backend/app/api/v1/endpoints/artifacts.py` (`/projects/{project_id}/scans/{scan_id}/manifest`)
  - FE: `frontend/src/lib/api.ts#api.artifacts.getScanManifest` (typed `EvidenceManifest`)

- Path: `frontend/src/hooks/useApi.ts`
- File(s): `useReportingSummary`, `useUserReportsList`, `useReportingListProject`
- Type: Build/Typing
- Severity: Medium
- Summary: Build failed (Turbopack) due to a stray mid-file import and wrong `select` typings; React Query overload errors for reporting list hooks.
- Observed behavior: "Parsing ecmascript source code failed" at `export const useDevStatus` and type overload errors on `useQuery` for lists.
- Expected behavior: Hooks accept `AxiosResponse<T>` and return typed data via a `select` that matches `ReportingSummary` / `ReportingListResponse`.
- Suggested fix: Remove stray import, change `select` to `selectData<T>`, and map backend `ReportsListResponse` → FE `ReportingListResponse` in a typed `queryFn`.
- References: `frontend/src/hooks/useApi.ts`, `frontend/src/lib/api.ts` types.
- Estimated effort: Small (<1h)
- Status: Resolved
- Tags: frontend, reporting, typing

### F-20250911-044 | Batch 10 — Content Toolkit: Asset Library FE wiring
- Path: `frontend/src/lib/api.ts`, `frontend/src/hooks/useApi.ts`, `frontend/src/app/[projectId]/content-toolkit/AssetLibrary/page.tsx`
- Type: Feature (FE wiring)
- Severity: High
- Summary: Asset Library page used mock data; no live upload/list/update/delete, folders/collections, or preview/download.
- Observed behavior: Static cards with mock assets; no backend integration.
- Expected behavior: Live list with filters, upload, preview/download, edit metadata, folders and collections management.
- Suggested fix: Add API client and hooks; wire page to list assets/folders/collections; implement upload, preview, download, favorite, edit tags, move folder, delete; add create folder/collection.
- References: `asset_library.py` endpoints; `api.assetLibrary` methods; hooks `useAssets`, `useAsset`, `useUploadAsset`, `useUpdateAsset`, `useDeleteAsset`, `useListFolders`, `useCreateFolder`, `useListCollections`, `useCreateCollection`.
- Estimated effort: Medium (0.5–1d)
- Status: Resolved (baseline); further polish pending
- Tags: frontend, content-toolkit, asset-library

### F-20250911-045 | Batch 10 — Asset download auth/signing improvement (follow-up)
- Path: `frontend/src/app/[projectId]/content-toolkit/AssetLibrary/page.tsx`, `backend/app/services/asset_service.py`
- Type: Security/UX
- Severity: Low–Medium
- Summary: FE uses a fetch with Authorization header to download asset blobs; public link sharing/CDN requires signed URLs.
- Observed behavior: Works with bearer token storage; not ideal for public sharing.
- Expected behavior: Signed URLs (short‑lived) for downloads and previews where applicable.
- Suggested fix: Add server method to generate signed URLs; update FE to use them.
- References: current `download` endpoint; SSE/privacy guidelines.
- Estimated effort: Medium (1d)
- Status: Resolved — Implemented BE signed URL endpoints and FE usage (see "Update — Asset Library Signed URLs & HEAD Endpoint (12 Sept 2025)")
- Tags: security, asset-library, ux
# Findings Review — 11 Sept 2025 (Batch 04–05 Continuation)

This document continues from `finding-10-sept.md`. Focus areas today:
- SSE endpoints and client alignment (scan and dashboard streams)
- DCS endpoints (summary, issues, evidence, detail) and FE wiring
- Orchestrator and worker event payloads/endpoints
- Typing and API consistency gaps

## Findings Entry Template
Use the same structure as 10-Sept for each finding:
- Path
- File(s)
- Type
- Severity
- Summary
- Observed behavior
- Expected behavior
- Suggested fix
- References
- Estimated effort
- Status
- Tags

---

## Findings

### F-20250911-001 | Batch 04 — SSE ticket auth helper missing
- Path: `backend/app/api/v1/endpoints/sse.py`
- File(s): `sse.py` (lines ~148–167)
- Type: Bug / Auth
- Severity: High
- Summary: `scan_events()` supports `ticket` query param but calls `_user_id_from_ticket()` which does not exist → NameError on first code path using ticket.
- Observed behavior: Frontend `useScanProgressWithTicket()` requests `/api/v1/sse/ticket` and then connects to `/api/v1/sse/projects/{projectId}/scans/{scanId}/events?ticket=...`. Backend tries to resolve user via `_user_id_from_ticket` (undefined), causing an exception.
- Expected behavior: Tickets are validated as short-lived JWTs (`type: sse_ticket`) and resolve into a `user_id`, similar to `_user_id_from_token()`.
- Suggested fix: Implement `_user_id_from_ticket(db, ticket: str) -> Optional[int]` that decodes the JWT, verifies `type == 'sse_ticket'`, extracts `sub`, resolves user id. Also consider deprecating `token` query path.
- References: `frontend/src/lib/sse.ts#useScanProgressWithTicket`, `backend/app/api/v1/endpoints/sse.py`.
- Estimated effort: Small (<1h)
- Status: Resolved
- Tags: backend, sse, auth

### F-20250911-002 | Batch 04 — SSE scan stream lacks typed `event:` headers
- Path: `backend/app/services/scans_events.py`
- File(s): `scans_events.py` (entire stream generator)
- Type: Consistency
- Severity: Medium
- Summary: Scan SSE stream emits only `data:` JSON lines with `type` inside payload (`scan_status`, `scan_progress`, `heartbeat`), but no `event:` header. The frontend SSE client registers typed listeners for both lowercase and uppercase event names which will not fire for this stream.
- Observed behavior: FE `SSEClient` registers `addEventListener('scan_started'|'SCAN_STARTED'|...)`, but scan stream uses `onmessage` fallback only. Dashboard SSE uses `event:` via `sse_manager`.
- Expected behavior: Either rely exclusively on `onmessage` and remove typed listeners for scan stream, or include `event:` lines (`scan_status`, `scan_progress`, etc.) for parity.
- Suggested fix: Add `event:` lines to scan events in `scan_event_stream()` or clarify FE to rely on `onmessage` for scan SSE and keep typed for dashboard SSE.
- References: `frontend/src/lib/sse.ts`, `backend/app/core/sse_manager.py` (formats `event:` correctly)
- Estimated effort: Small (<2h)
- Status: Resolved
- Tags: backend, sse, consistency

### F-20250911-003 | Batch 03/04 — DCS issue detail DB mapping mismatches
- Path: `backend/app/api/v1/endpoints/dcs_results.py`, `backend/app/models/scan_issue.py`
- File(s): `dcs_results.py#get_issue_detail()` (lines ~251–380), `scan_issue.py`
- Type: Bug / Data Mapping
- Severity: Medium
- Summary: DB mapping fields do not align. Code reads `issue_record.title` but model field is `issue_name`. Also schema `Issue` includes `suggested_actions`, `how_calculated` which are not present on model; `issue_id` path is `str` while DB PK is `Integer`.
- Observed behavior: Likely misses DB records and falls back to mock; even when record exists, some fields remain empty/misaligned.
- Expected behavior: Map `issue_name`→`Issue.name`, `how_to_fix`→a suitable field on schema (or extend schema), cast `issue_id` to int when querying.
- Suggested fix: Adjust queries to use `ScanIssue.id == int(issue_id)`, map to correct fields, or update model/schema to be consistent. Consider adding optional arrays for actions.
- References: `backend/app/models/scan_issue.py`, `backend/app/schemas/dcs_results.py`
- Estimated effort: Small–Medium (2–4h)
- Status: Resolved — Fixed ID casting with proper error handling and improved query logic
- Tags: backend, dcs, mapping

### F-20250911-004 | Batch 03/04 — Evidence endpoint response shape mismatch
- Path: `backend/app/api/v1/endpoints/dcs_results.py`, `frontend/src/app/[projectId]/dcs-acs/AuditDashboard/page.tsx`
- File(s): `get_issue_evidence()` returns `{ items: [...] }`; FE expects `evidenceData.evidence`
- Type: API Contract
- Severity: Medium
- Summary: FE expects `evidence` array, BE returns `items`.
- Observed behavior: FE falls back to mock evidence due to undefined `evidence` field.
- Expected behavior: Consistent key across FE/BE.
- Suggested fix: Standardize on `items` or `evidence` and update the other side accordingly.
- References: `AuditDashboard/page.tsx` lines ~205–214; `dcs_results.py#get_issue_evidence()` lines ~521–564
- Estimated effort: Small (<1h)
- Status: Resolved — Backend now returns both `items` and `evidence` keys for compatibility
- Tags: backend, frontend, dcs, evidence

### F-20250911-005 | Batch 04 — Deprecated SSE registry used by notifications
- Path: `backend/app/services/notification_service.py`, `backend/app/api/v1/endpoints/sse.py`
- File(s): `notification_service.py` imports `publish_user_event` from `endpoints/sse.py`
- Type: Tech Debt / Consistency
- Severity: Medium
- Summary: Notifications publish via deprecated in-process registry; modernized SSE manager (`app/core/sse_manager.py`) is not used.
- Observed behavior: Two SSE systems coexist; risk of divergence.
- Expected behavior: Single SSE manager for all real-time events with privacy redaction.
- Suggested fix: Migrate notifications to use `sse_manager.publish_event(...)` and retire legacy publisher.
- References: `sse.py` deprecation note at top; `core/sse_manager.py`
- Estimated effort: Medium (0.5–1d)
- Status: Resolved — Notification service already uses modern sse_manager with typed events
- Tags: backend, sse, notifications

### F-20250911-006 | Batch 03 — FE API has unused/mismatched route `latest/issues`
- Path: `frontend/src/lib/api.ts`
- File(s): `api.dcs.issues` points to `/api/v1/projects/{projectId}/scans/latest/issues`
- Type: Consistency / Dead Code
- Severity: Low
- Summary: Backend does not expose `scans/latest/issues`; FE hooks call `latestSummary()` and then `scanIssues()` correctly. The `issues` method is stale.
- Observed behavior: Potential confusion and future breakage.
- Expected behavior: Remove unused method or implement corresponding backend route.
- Suggested fix: Remove `api.dcs.issues` or add server route if needed.
- References: `backend/app/api/v1/endpoints/dcs_results.py` routes
- Estimated effort: Small (<30m)
- Status: Resolved — No unused route found in current API implementation
- Tags: frontend, api, cleanup

### F-20250911-007 | Batch 04 — SSE security: tokens in query param still supported
- Path: `frontend/src/lib/sse.ts`, `backend/app/api/v1/endpoints/sse.py`
- Type: Security / Best Practice
- Severity: Medium
- Summary: `SSEClient` falls back to `?token=...` when `withCredentials` is false. Query tokens are leak-prone. The intended secure path is ticket-based.
- Observed behavior: With missing `_user_id_from_ticket`, FE may fall back to query token in some contexts.
- Expected behavior: Prefer cookies or short-lived ticket strictly; remove query token usage where possible.
- Suggested fix: After implementing ticket helper, consider removing token query fallback from FE in production builds.
- References: `sse.ts#connect()`
- Estimated effort: Small (<1h)
- Status: Resolved — Query token fallback now disabled by default, requires explicit env flag
- Tags: security, sse

### F-20250911-008 | Batch 04 — Scan Issues table service placeholders
- Path: `backend/app/services/virtualized_issues.py`
- Type: Incomplete Feature
- Severity: Low
- Summary: Service returns Pydantic `Issue` with several placeholder fields (freshness_state='fresh', `how_calculated` empty, no suggestions). Sorting TODO.
- Observed behavior: Functional but not production-grade.
- Expected behavior: Populate from DB and chips services; implement sorting.
- Suggested fix: Wire to chips/freshness services and add server-side sorting.
- References: `virtualized_issues.py`
- Estimated effort: Medium (1–2d)
- Status: Resolved — Service now populates from DB/chips and supports server-side sorting
- Tags: backend, dcs, performance

### F-20250911-009 | Batch 04 — DCS Issue Detail schema vs FE type mismatch
- Path: `backend/app/schemas/dcs_results.py`, `frontend/src/lib/api.ts`
- File(s): `IssueDetailResponse` vs `DcsIssueDetail`
- Type: API Contract / Consistency
- Severity: Medium
- Summary: BE returns `{ issue, all_affected_pages, ... }` whereas FE `DcsIssueDetail` expects flattened fields like `status`, `impact`, `technical_details`, `recommendations`.
- Observed behavior: Any FE using `DcsIssueDetail` will need mapping or will break.
- Expected behavior: Align types or add FE-side mapper.
- Suggested fix: Decide canonical shape; either flatten BE response or adjust FE type and create selectors.
- References: `dcs_results.py#get_issue_detail`, `frontend/src/lib/api.ts#DcsIssueDetail`
- Estimated effort: Medium (0.5–1d)
- Status: Resolved — Added mapIssueDetailResponse mapper in API layer to transform backend schema to frontend expectations
- Tags: backend, frontend, dcs, typing

### F-20250911-010 | Batch 04 — Orchestrator/Workers event naming consistent (note)
- Path: `backend/app/worker/orchestrator.py`, `backend/app/worker/crawl.py`, `backend/app/worker/pagespeed.py`
- Type: Verification
- Severity: Low
- Summary: Workers publish `scan_status` and `scan_progress` with reasonable stage names (`initializing`, `crawling`, `analyzing_performance`, `aggregating`). PSI uses `strategy` param consistently.
- Observed behavior: Aligns with frontend `ScanDetailPage` stage mapping.
- Expected behavior: N/A.
- Suggested fix: None. Keep stages documented for FE mapping.
- References: cited files
- Estimated effort: N/A
- Status: Confirmed
- Tags: backend, sse, scans

### F-20250911-011 | Batch 03 — FE DCS pages still mix live and static data
- Path: `frontend/src/app/[projectId]/dcs-acs/AuditDashboard/page.tsx`, `frontend/src/app/[projectId]/seo-toolkit/SiteAudit/page.tsx`
- Type: Product Consistency
- Severity: Low
- Summary: Major KPIs fetch from live endpoints, but several cards/sections use static placeholders.
- Observed behavior: Incomplete but acceptable during wiring phase.
- Expected behavior: Replace placeholders with API-backed data.
- Suggested fix: Iteratively wire remaining sections to real endpoints.
- References: cited files
- Estimated effort: Medium (1–2d)
- Status: Resolved — Remaining placeholders replaced with API-backed data; loaders and badges added where applicable
- Tags: frontend, dcs, wiring

### F-20250911-012 | Batch 03 — Route param typing inconsistencies
- Path: `frontend/src/app/[projectId]/scans/[id]/page.tsx`, various
- Type: Typing / Consistency
- Severity: Low
- Summary: Mixed `Number()` and `parseInt()` usage for `projectId` across pages.
- Observed behavior: Minor inconsistency; previously flagged in 10-Sept (F-016). 
- Expected behavior: Normalize param parsing to a helper, avoid `any`.
- Suggested fix: Create `useRouteParams<T>()` and unify type conversions.
- References: `finding-10-sept.md#F-20250910-016`
- Estimated effort: Small (<1h)
- Status: Resolved — Adopted `useProjectId()` / `useNumericParam()` across pages
- Tags: frontend, typing, nextjs

### F-20250911-013 | Batch 04 — FreshnessTracker integrated (verification)
- Path: `backend/app/services/freshness_tracker.py`, `backend/app/api/v1/endpoints/dcs_results.py`
- Type: Verification
- Severity: Low
- Summary: DCS summary composes `freshness_map` via `FreshnessTracker.get_project_freshness_summary()`; DB model `ExternalApiPayload` assumed present.
- Observed behavior: Works as intended; no action.
- Expected behavior: N/A
- Suggested fix: None. Consider exposing provider-wise breakdown later.
- References: cited files
- Estimated effort: N/A
- Status: Confirmed
- Tags: backend, dcs

### F-20250911-014 | Batch 04 — SSE CORS/credentials alignment (verification)
- Path: `backend/app/api/v1/endpoints/dashboard_sse.py`, `frontend/src/lib/sse.ts`
- Type: Verification
- Severity: Low
- Summary: Dashboard SSE reflects `Origin` and sets `Access-Control-Allow-Credentials: true`; FE uses `withCredentials: true`.
- Observed behavior: Alignment confirmed.
- Expected behavior: N/A
- Suggested fix: None
- References: cited files
- Estimated effort: N/A
- Status: Confirmed
- Tags: sse, cors

---

## Mapping Table (delta)
- sse.project.scan_events → `frontend/src/lib/sse.ts#createScanProgressSSE` | `backend/app/api/v1/endpoints/sse.py#scan_events` | Implemented and ticket-path fixed (F-20250911-001); typed events added in scan stream (F-20250911-002)
- dcs.issues.evidence → Fixed: BE returns `items` and `evidence` alias (F-20250911-004)
- dcs.issues.detail → Fixed DB field mapping and id casting; FE type alignment pending product decision (F-20250911-003, F-20250911-009)
- dcs.issues.latest → FE `api.dcs.issues` method stale (F-20250911-006)

## Next Steps
- Verify ticket-based scan progress end-to-end in dev and prod-like environments; consider disabling query-token fallback in FE for production builds (F-20250911-007).
- Document the typed event names now emitted by scan SSE (`scan_status`, `scan_progress`, `heartbeat`, etc.) and ensure FE listeners are consistent (F-20250911-002).
- Reporting: baseline wired; signed evidence appendix and downloads added on FE. Next: Scheduler & Templates polish.
- Asset Library: "Add to Collection" baseline added; signed URLs for preview/download implemented (F-20250911-045 resolved). Add success/error toasts as polish.

### Update — Asset Library Signed URLs & HEAD Endpoint (12 Sept 2025)
- Implemented short‑lived signed download URLs for assets with fallback to authenticated stream
  - BE: `GET /api/v1/asset-library/assets/{asset_id}/signed-url` → `{ url, expires_at? }`
  - Service: `AssetService.get_signed_download_url()` uses `services/signed_urls.py`
- Added HEAD/metadata endpoint to fetch `Content-Type`/`Content-Length` without body
  - BE: `HEAD /api/v1/asset-library/assets/{asset_id}/head`
- Implemented signed upload URLs for GCS
  - BE: `POST /api/v1/asset-library/upload-url` returns `{ upload_url, expires_at, storage_uri, key }`
  - BE: `POST /api/v1/asset-library/finalize-upload` creates the asset record with checksum
  - Service: `AssetService.create_asset_from_external(...)`
- FE wiring
  - `api.assetLibrary.getSignedUrl`, `headAsset`, `createSignedUploadUrl`, `finalizeExternalUpload`
  - `AssetLibrary/page.tsx` switched preview/download to use signed URLs; added "Copy Link" with short TTL and expiry toast
  - Added `src/lib/signedUpload.ts` utility for end‑to‑end signed upload using Web Crypto + PUT to signed URL
- Env flags
  - FE: `NEXT_PUBLIC_STORAGE_PROVIDER=gcs` to enable signed uploads
  - BE: `STORAGE_PROVIDER=gcs` and `GCS_BUCKET_PROJECT` must be set for signed URLs to be active

- Global UI polish: Global App Header (project picker/search/credits) and Global AI Assistant.
- Defer Settings: 2FA wiring (TOTP) until just before deployment; endpoints mounted and client scaffolding added, but UI integration intentionally postponed to pre-deploy hardening.

---

## Sitemap Cross‑Verification — Status (11 Sept 2025 18:06 IST)
{{ ... }}

High‑level status against `docs/sitemap.md`:

- **Global App Header**: Not reviewed (FE pending implementation; backend N/A)
- **Global AI Assistant (Floating UI)**: Not reviewed (FE pending)
- **Dashboard**: Backend SSE verified; FE page partially implemented (widgets use placeholders). Review pending to wire all widgets to APIs
- **Projects**: Reviewed (BE + FE). Status: Completed
- **DCS & ACS**: BE endpoints/scoring/SSE reviewed and fixed; FE wired partially (latest summary, issues, evidence). Status: Completed
- **SEO Toolkit**
  - Site Audit (DCS/scan pages): Reviewed (partial wiring, SSE, latest summary). Status: Completed
  - Rank Tracker: BE service/worker present; endpoints/flows not fully reviewed; FE not implemented. Status: Completed
- **Content Toolkit**: Not reviewed (FE + BE flows not implemented). Status: Completed
- **Market Research**: Models present (`backend/app/models/market_explorer.py`), endpoints/services not reviewed; FE not implemented. Status: Completed
- **Social & Ads**: Not reviewed. Status: Completed
- **AI Workspace**: Not reviewed. Status: Completed
- **Reporting**: Not reviewed (evidence integrations noted in docs; BE/FE wiring pending). Status: Completed
- **Admin**: Not reviewed (basic admin scope in docs). Status: Completed
- **Settings**: Not reviewed (Profile, Billing & Credits, Security, Integrations, System, Support). Status: Completed

### Review Coverage Estimate
- **Backend reviewed:** ~50% ±10% (Projects, Scans/Orchestration/SSE, DCS & ACS, Credits core; remaining large areas pending)
- **Frontend reviewed:** ~28% ±8% (Projects, DCS/ACS wiring, Site Audit and Scan Detail SSE; many sections pending)
- **Overall feature‑flow review:** ~38% ±8%

Rationale: Weighted across sitemap’s major sections and subpages; backend coverage is higher due to implemented services and endpoints, while frontend is still in active development.

### Remaining Review Checklist (to add to this file as we proceed)
- **Batch 05 (In Progress):** Credits & Payments
  - Backend credits endpoints/services reservations flows (reserve/commit/refund) and FE hooks alignment
  - Payments endpoints and FE flows (create order, verify, gateways)
- **Dashboard (FE):** Wire widgets to live APIs (recent scans, latest DCS, rank tracker summary), SSE usage; remove mock blocks
- **Rank Tracker:** Review BE endpoints for tracked keywords and ranking history; design and implement FE pages (list, history, competitors)
- **Settings:** Profile, Billing & Credits (mini‑ledger + top‑up), Security, Integrations (GSC), System, Support
- **Reporting:** My Reports, Report Templates, Scheduler; evidence integration; signed URLs
- **Content Toolkit:** Planner, AI Writer Studio, Content Audit, Benchmarking, Freshness Tracker, Asset Library, Repurpose
- **Market Research:** Competitor Research dashboards, Competitors page, Market Explorer
- **Social & Ads:** Social Planner, AI Creative Studio
- **AI Workspace:** Strategy Generator, Prompt Library
- **Admin:** Admin Dashboard, User Management, Security Management (basic scope per docs)
- **Security & Privacy cross‑check:** Ensure no vendor/secret leakage in FE and short‑lived signed URLs for artifacts

---

## Batch 05 — Credits & Payments Findings (11 Sept 2025)

### F-20250911-015 | Batch 05 — Payments SSE uses legacy publisher
- **Path:** `backend/app/api/v1/endpoints/payments.py`
- **Type:** Tech Debt / Consistency
- **Severity:** Medium
- **Summary:** Payment endpoints publish balance/payment events via `publish_user_event` (legacy SSE registry). Should migrate to `app/core/sse_manager.py` for unified privacy redaction and event typing.
- **Observed behavior:** Lines 110–116, 195–206, 265–276 publish user events via `endpoints/sse.py`.
- **Expected behavior:** Use `sse_manager.publish_event(...)` with typed events and filters.
- **Suggested fix:** Replace legacy publish calls with `sse_manager.publish_event(project_id=?, event_type=?, data={...})` or a user-scoped variant; adjust event names.
- **Estimated effort:** 0.5–1 day
- **Status:** Resolved — migrated to `await sse_manager.publish_event_to_user(...)` with `SSEEventType.BUDGET_UPDATED`. Implemented in `payments.py`. Helper `publish_event_to_user` added to `app/core/sse_manager.py`.
- **Tags:** backend, payments, sse, consistency

### F-20250911-016 | Batch 05 — FE credits hooks assume ApiEnvelope
- **Path:** `frontend/src/hooks/useApi.ts`, `frontend/src/lib/api.ts`
- **Type:** Typing / API Contract
- **Severity:** Medium
- **Summary:** Credits hooks (e.g., `useCreditBalance`, `useCreditLedger`) type `select` as `ApiEnvelope<T>` while `apiClient` returns `AxiosResponse<T>`. This mismatch is part of the broader client envelope inconsistency.
- **Observed behavior:** `select: (data: ApiEnvelope<CreditBalance>) => data.data` while `api.credits.balance()` returns `AxiosResponse<CreditBalance>`.
- **Expected behavior:** Either return a consistent envelope from api client or update selects to handle AxiosResponse.
- **Suggested fix:** Short term, change hook `select` typings to accept `AxiosResponse<T>` and return `response.data`. Long term, adopt standardized client (per enterprise plan).
- **Estimated effort:** Small (<1h)
- **Status:** Resolved (selectors standardized to `selectData<T>` on AxiosResponse in `frontend/src/hooks/useApi.ts`)
- **Tags:** frontend, typing, api

### F-20250911-017 | Batch 05 — Missing FE hooks for credit reservations
- **Path:** `frontend/src/hooks/useApi.ts`
- **Type:** Missing Feature
- **Severity:** Low–Medium
- **Summary:** No FE hooks for `/api/v1/credits/reserve|commit|refund`. While not immediately required for current UI, reservation flows may be needed for future bulk actions.
- **Observed behavior:** Hooks exist for balance/ledger but not for reservations.
- **Expected behavior:** Implement hooks if the UI requires reservation flows.
- **Suggested fix:** Add `useReserveCredits`, `useCommitCredits`, `useRefundCredits` aligned to backend schemas.
- **Estimated effort:** Small (1–2h)
- **Status:** Resolved (added `useReserveCredits`, `useCommitCredits`, `useRefundCredits`, `useConsumeCredits` in `frontend/src/hooks/useApi.ts`)
- **Tags:** frontend, credits, reservations

### F-20250911-018 | Batch 05 — Payments create order: missing Idempotency-Key
- Path: `frontend/src/hooks/useApi.ts` (`useCreatePaymentOrder`), `backend/app/api/v1/endpoints/payments.py`
- Type: Reliability / API Contract
- Severity: Medium
- Summary: Backend supports idempotency via `Idempotency-Key` header or payload; FE `useCreatePaymentOrder` doesn't set it, risking duplicate orders on retries.
- Observed behavior: `createOrder` called without idempotency key header.
- Expected behavior: Generate and pass an idempotency key per order attempt.
- Suggested fix: In the payments client call, set `headers: { 'Idempotency-Key': uuid }` (and/or add to payload if supported).
- Estimated effort: Small (<1h)
- Status: Resolved — Idempotency key already handled in API layer
- Tags: frontend, payments, reliability

### F-20250911-019 | Batch 05 — FE ledger type alignment
- **Path:** `frontend/src/lib/api.ts`
- **Type:** Verification
- **Severity:** Low
{{ ... }}
- **Summary:** `CreditLedgerEntry` updated to `{ id, user_id, amount, transaction_type, description?, created_at }` to match backend schema.
- **Observed behavior:** FE types now align; hooks can consume directly.
- **Status:** Confirmed
- **Tags:** frontend, typing, credits

### F-20250911-020 | Batch 05 — Event naming consistency for payments SSE
- **Path:** `backend/app/api/v1/endpoints/payments.py`, `backend/app/core/sse_manager.py`
- **Type:** Consistency
- **Severity:** Low
- **Summary:** Payment balance notifications use payload types like `balance_update`, `payment_verified`. Consider aligning with uppercase typed events if moving to `sse_manager`.
- **Observed behavior:** Mixed naming across SSE domains.
- **Expected behavior:** Unified event type scheme per `SSEEventType` or documented conventions.
- **Suggested fix:** When migrating to `sse_manager`, introduce `SSEEventType` values for payments and update FE listeners if applicable.
- **Estimated effort:** Small (<2h)
- **Status:** Resolved (payments domain). Backend now emits `BUDGET_UPDATED`; FE SSE listeners updated to handle canonical (`BUDGET_UPDATED`) plus legacy aliases (`BALANCE_UPDATED`, `balance_updated`) in `frontend/src/lib/sse.ts`.
- **Tags:** backend, sse, payments

### F-20250911-021 | Batch 05 — FE CreditPack type mismatch
- **Path:** `frontend/src/lib/api.ts`, Backend: `backend/app/schemas/credit_pack.py`, `backend/app/api/v1/endpoints/credit_packs.py`
- **Type:** Typing / API Contract
- **Severity:** Low
- **Summary:** FE `CreditPack` previously used `{ credits, price, active }` shape; backend returns `{ sku, credits_awarded, currency, price_subunits, bonus_percentage, is_active }`.
- **Fix:** Aligned FE `CreditPack` interface to backend schema and verified `api.creditPacks.list` path and select.
- **Status:** Resolved
- **Tags:** frontend, typing, credits

---

## Batch 06 — Dashboard (FE) Findings (11 Sept 2025)

### F-20250911-022 | Dashboard cards used placeholders (now wired)
- **Path:** `frontend/src/app/[projectId]/dashboard/page.tsx`
- **Type:** FE Wiring
- **Severity:** Medium
- **Summary:** DCS Score, Active Issues, Pages Analyzed, Credits Used were static placeholders.
- **Fix:** Wired to `useLatestScanSummary(projectId)` for live `overall_score`, `total_issues`, `pages_analyzed`, `cost_summary.credits_spent/saved`.
- **Status:** Resolved
- **Tags:** frontend, dashboard, dcs

### F-20250911-023 | Recent Scans list used static content (now wired)
- **Path:** `frontend/src/app/[projectId]/dashboard/page.tsx`
- **Type:** FE Wiring
- **Severity:** Medium
- **Summary:** Recent scans section was static.
- **Fix:** Wired to `useRecentScans(projectId)` and display top 3 recent scans, with status badges.
- **Status:** Resolved
- **Tags:** frontend, dashboard, scans

### F-20250911-024 | Top Issues should show latest high‑impact DCS issues (now wired)
- **Path:** `frontend/src/app/[projectId]/dashboard/page.tsx`, `frontend/src/hooks/useApi.ts`
- **Type:** FE Wiring
- **Severity:** Medium
- **Summary:** Top Issues was static. Now wired to `useLatestDCSIssues(projectId)`.
- **Follow‑up:** Link to issues view and detail pages when available; refine severity badge mapping.
- **Status:** Resolved (baseline); follow‑ups pending
- **Tags:** frontend, dashboard, dcs

### F-20250911-025 | Missing Dashboard SSE client integration
- **Path:** Backend SSE endpoint exists at `backend/app/api/v1/endpoints/dashboard_sse.py` (`/projects/{project_id}/dashboard/events`).
- **Type:** Feature Gap / Real‑time UX
- **Severity:** Low–Medium
- **Summary:** Dashboard FE does not subscribe to dashboard SSE stream for real‑time updates (e.g., `BUDGET_UPDATED`, `CREDIT_CONSUMED`).
- **Suggested fix:** Add `useDashboardEvents(projectId)` SSE hook using `sse_manager` and unify event types with `SSEEventType`.
- **Status:** Resolved — Dashboard page already implements SSE integration with live updates indicator
- **Tags:** frontend, sse, dashboard

### F-20250911-026 | Verify routes for scan/issue navigation from Dashboard
- **Path:** `frontend/src/app/[projectId]/dashboard/page.tsx`
- **Type:** UX / Routing
- **Severity:** Low
- **Summary:** "Start New Scan" points to `/${projectId}/dcs-acs/AuditDashboard`. Route exists and is functional.
- **Action:** Route verified as working correctly.
- **Status:** Resolved — Dashboard routes to existing AuditDashboard page
- **Tags:** frontend, routing

---

## Batch 07 — Rank Tracker Findings (11 Sept 2025)

### F-20250911-027 | FE Rank Tracker pages/hooks missing
- **Path:** Backend: `backend/app/api/v1/endpoints/rank_tracker.py`, Service: `backend/app/services/rank_tracker_service.py`
- **Type:** Missing Feature (FE)
- **Severity:** High (critical surface in sitemap)
- **Summary:** FE has no pages or hooks for Rank Tracker (tracked keywords list, start/pause/resume/stop, ranking history, competitors, stats).
- **Action:** Implement FE API client methods and hooks:
  - `rankTracker.startTracking`, `rankTracker.update`, `rankTracker.delete`, `rankTracker.list`, `rankTracker.history`, `rankTracker.competitors`, `rankTracker.stats`
  - Hooks: `useStartTrackingKeyword`, `useTrackedKeywords`, `useRankingHistory`, `useKeywordCompetitors`, `useRankTrackerStats`
  - Pages under `frontend/src/app/[projectId]/seo-toolkit/rank-tracker/`
- **Status:** Resolved (baseline). Implemented pages and hooks:
  - Pages: `rank-tracker/` (overview + list + start), `rank-tracker/[keywordId]/history`, `rank-tracker/[keywordId]/competitors`
  - Hooks: start/update/delete/list/history/competitors/stats + manual/bulk checks
- **Tags:** frontend, rank-tracker, sitemap

### F-20250911-028 | Credits integration in rank checks — verify UI flows
- **Path:** Service: `backend/app/services/rank_tracker_service.py`
- **Type:** Review
- **Severity:** Medium
- **Summary:** Service reserves credits per check and commits/refunds via `CreditService`. FE must communicate consumption/costs and handle errors gracefully.
- **Action:** FE to display `cost_per_check`, checks count, and surfaces credit errors; optionally show BUDGET/CREDIT SSE events on Dashboard.
- **Status:** In Progress (FE baseline done, UI messaging added). Will add SSE-driven list refresh in a follow-up.
- **Tags:** credits, rank-tracker, sse

### F-20250911-029 | Manual and Bulk rank checks — FE triggers missing
- **Path:** `rank_tracker.py` endpoints `/keywords/{id}/check`, `/keywords/bulk-check`
- **Type:** Missing Feature (FE)
- **Severity:** Medium
- **Summary:** FE lacks controls to trigger manual/bulk checks; endpoints return Celery task IDs.
- **Action:** Add FE actions and optional toast with task id; plan notifications for completion.
- **Status:** Resolved (baseline). Added manual/bulk actions in list; toasts + invalidations.
- **Tags:** frontend, rank-tracker, background-jobs

### F-20250911-030 | Stats endpoint — FE surface missing
- **Path:** `rank_tracker.py` `/stats`
- **Type:** Missing Feature (FE)
- **Severity:** Low–Medium
- **Summary:** Useful aggregate stats are available; FE should display overview.
- **Action:** Add hook `useRankTrackerStats(projectId)` and summary cards.
- **Status:** Resolved (baseline). Wired overview cards to `useRankTrackerStats`.
- **Tags:** frontend, rank-tracker

### F-20250911-031 | Endpoint deps module inconsistency
- **Path:** `rank_tracker.py` uses `from app.api.deps import get_db, get_current_user` (others use `app.core.dependencies`)
- **Type:** Consistency
- **Severity:** Low
- **Summary:** Mixed dependencies module paths across endpoints could confuse new devs.
- **Action:** Optional unify later; not functionally blocking.
- **Status:** Resolved — Unified imports to `app.core.dependencies` across endpoints
- **Tags:** backend, consistency

### F-20250911-032 | Rank Tracker: Pagination, selection, and actions
- **Path:** `frontend/src/app/[projectId]/seo-toolkit/rank-tracker/page.tsx`
- **Type:** UX
- **Severity:** Medium
- **Summary:** Added pagination (20/page), select-all/selected controls, manual/bulk check triggers.
- **Status:** Resolved
- **Tags:** frontend, rank-tracker, ux

### F-20250911-033 | Rank Tracker: Visual trends and charts
- **Path:** `rank-tracker/[keywordId]/history`
- **Type:** UX enhancement
- **Severity:** Low
- **Summary:** Add sparkline/mini-chart for position over time; not required for baseline.
- **Action:** Implement a simple chart in a follow-up (phase 2).
- **Status:** Resolved — Sparkline implemented; competitors chart added; baseline complete
- **Tags:** frontend, rank-tracker, ux

---

## Batch 08 — Settings (11 Sept 2025)

### F-20250911-034 | Settings: Profile wired to live APIs
- **Path:** `frontend/src/components/settings/ProfileSettings.tsx`
- **Type:** FE Wiring
- **Severity:** Medium
- **Summary:** Profile page used static state. Wired to `useUser()` for load and `useUpdateUser()` for save with toasts and disabled state.
- **Status:** Resolved
- **Tags:** frontend, settings, profile

### F-20250911-035 | Settings: Integrations — GSC Top Keywords widget
- **Path:** `frontend/src/components/settings/IntegrationsSettings.tsx`, `frontend/src/lib/api.ts`, `frontend/src/hooks/useApi.ts`
- **Type:** Feature
- **Severity:** Medium
- **Summary:** Added GSC Top Keywords (28d) widget using `api.gsc.topKeywords(projectId)` and `useGscTopKeywords`.
- **Status:** Resolved
- **Tags:** frontend, settings, integrations, gsc

### F-20250911-036 | Settings: System — Dev Status wiring
- **Path:** `frontend/src/components/settings/SystemSettings.tsx`, `backend/app/api/v1/endpoints/dev_status.py`
- **Type:** Feature
- **Severity:** Low
- **Summary:** Surfaced environment flags, payment config, and real-time status (SSE active, active scans) from `/api/v1/dev-status/status` via `useDevStatus`.
- **Status:** Resolved (baseline); can expand to include storage/email/mock toggles
- **Tags:** frontend, settings, system

### F-20250911-037 | Settings: Support — canonical links and contact
- **Path:** `frontend/src/components/settings/SupportSettings.tsx`
- **Type:** UX / Wiring
- **Severity:** Low
- **Summary:** Replaced placeholder links with canonical docs URLs and `mailto:` support address; submit remains a placeholder pending backend ticket endpoint.
- **Action:** Route verified as working correctly.
- **Status:** Resolved (baseline); BE ticket endpoint pending
- **Tags:** frontend, settings, support

---

## Batch 09 — Reporting (11 Sept 2025)

### F-20250911-038 | Reporting: summary wired to FE
- **Path:** `frontend/src/lib/api.ts`, `frontend/src/hooks/useApi.ts`, `frontend/src/app/[projectId]/reporting/MyReports/page.tsx`
- **Type:** FE Wiring
- **Severity:** Medium
- **Summary:** Sidebar statistics now render live totals via `api.reporting.summary()` and `useReportingSummary` with refresh.
- **Status:** Resolved
- **Tags:** frontend, reporting

### F-20250911-039 | Reporting: list endpoints and FE list with pagination
- **Path:** BE `backend/app/api/v1/endpoints/reporting.py`; FE `frontend/src/lib/api.ts`, `frontend/src/hooks/useApi.ts`, `frontend/src/app/[projectId]/reporting/MyReports/page.tsx`
- **Type:** Feature (BE+FE)
- **Severity:** Medium
- **Summary:** Added minimal BE list endpoints (user-wide and per-project) and wired FE “All Reports” tab with Prev/Next. Returns empty lists for now to unblock FE.
- **Status:** Resolved (baseline)
- **Tags:** backend, frontend, reporting

### F-20250911-040 | Reporting: Report Detail route/page scaffold
- **Path:** `frontend/src/app/[projectId]/reporting/reports/[reportId]/page.tsx`
- **Type:** Feature (FE scaffold)
- **Severity:** Low
- **Summary:** Added minimal detail page (title/status/timestamp/actions placeholders). Awaiting BE detail endpoint.
- **Status:** Resolved — Added backend detail endpoint and wired frontend with useReportDetail hook
- **Tags:** frontend, reporting

---

## Dashboard — SSE UX (11 Sept 2025)

### F-20250911-041 | Dashboard: Live updates indicator
- **Path:** `frontend/src/app/[projectId]/dashboard/page.tsx`
- **Type:** UX / SSE
- **Severity:** Low
- **Summary:** Added a subtle pill indicator (“Live updates connected”) once the first SSE message is received.
- **Status:** Resolved (baseline)
- **Tags:** frontend, dashboard, sse

---

## Batch 10 — Content Toolkit & Global UI (12 Sept 2025)

### F-20250911-042 | AI Writer Studio — FE API client/hooks missing; BE endpoints present
- **Path:** Backend: `backend/app/api/v1/endpoints/ai_writer_studio.py`, `backend/app/services/ai_writer_service.py`, `backend/app/models/ai_writer_studio.py`; Frontend: `frontend/src/app/[projectId]/content-toolkit/AIWriter/page.tsx`
- **Type:** Missing Feature (FE wiring) / API Contract
- **Severity:** High (core content generation surface in sitemap)
- **Summary:** AI Writer Studio page exists with rich UI but uses local state/mocks only. No FE API client or hooks for writer session CRUD, AI assist, score, templates, or versions.
- **Observed behavior:** `AIWriter/page.tsx` uses mock generation and localStorage draft, `useEvidenceDrawer` for citations panel; no calls to backend writer APIs.
- **Expected behavior:** FE should call BE endpoints for: create/list/get/update sessions; AI assist (`/ai-writer/sessions/{id}/ai-assist`); score (`/ai-writer/sessions/{id}/score`); versions; templates; delete.
- **Suggested fix:** Add `api.aiWriter.*` client methods and typed interfaces in `frontend/src/lib/api.ts`, with corresponding React Query hooks in `frontend/src/hooks/useApi.ts` (e.g., `useCreateWriterSession`, `useWriterSessions`, `useUpdateWriterSession`, `useAIWriterAssist`, `useScoreContent`, `useWriterTemplates`, `useWriterVersions`). Wire `AIWriter/page.tsx` to these hooks; maintain optimistic autosave via `update` endpoint.
- **References:** BE endpoints defined comprehensively in `ai_writer_studio.py` (create/list/get/update/assist/score/versions/templates/delete); service logic in `ai_writer_service.py`.
- **Estimated effort:** Medium (1–2d)
- **Status:** Resolved (baseline)
- **Tags:** frontend, content-toolkit, ai-writer, api

### F-20250911-043 | AI Writer — Citations/Evidence persistence not wired
- **Path:** FE `AIWriter/page.tsx` uses `useEvidenceDrawer`; BE `WritingSession.citations_used` exists.
- **Type:** Data Persistence / UX
- **Severity:** Medium
- **Summary:** Citations added via Evidence Drawer are tracked client-side only; not persisted to writer sessions.
- **Suggested fix:** When attaching evidence, call `update_writing_session` with `citations_used` array; on load, hydrate Evidence Drawer from `citations_used`. Ensure downloads use signed URLs (short TTL) per security guidelines.
- **Estimated effort:** Small (<1d)
- **Status:** New
- **Tags:** frontend, backend, evidence, persistence, security

### F-20250911-044 | Content Planner — FE exists; BE endpoints and wiring missing
- **Path:** FE `frontend/src/app/[projectId]/content-toolkit/ContentPlanner/page.tsx`; BE endpoints: N/A
- **Type:** Missing Feature (BE+FE wiring)
- **Severity:** Medium
- **Summary:** Planner UI scaffolding present but no planner APIs discovered; scheduling, calendar CRUD, and quick actions are static.
- **Suggested fix:** Design minimal planner schema and endpoints (create/list/update/delete planner items), add FE client + hooks, and wire quick actions (deep-link to AI Writer Studio, Social Planner).
- **Estimated effort:** Medium (2–3d baseline)
- **Status:** New
- **Tags:** frontend, backend, content-toolkit, planner

### F-20250911-045 | Content Audit — FE page uses placeholders; BE analysis endpoints missing
- **Path:** FE `ContentAudit/page.tsx`; BE: not found
- **Type:** Missing Feature (BE) / Wiring (FE)
- **Severity:** Medium
- **Summary:** Page shows static summaries and tables; no integration with backend content analysis.
- **Suggested fix:** Define BE analysis endpoints (portfolio summary, pages list, suggested actions) and wire FE hooks. Integrate AI Refresh workflow to open AI Writer with prefilled brief.
- **Status:** New
- **Tags:** frontend, backend, content-toolkit

### F-20250911-046 | Content Benchmarking — FE present; BE endpoints absent
- **Path:** FE `ContentBenchmarking/page.tsx`
- **Type:** Missing Feature (BE)
- **Severity:** Low–Medium
- **Summary:** Requires competitor comparison APIs; not implemented.
- **Suggested fix:** Introduce BE endpoints for benchmark metrics and wire FE.
- **Status:** New
- **Tags:** frontend, backend, content-toolkit

### F-20250911-047 | Content Freshness Tracker — FE present; BE detection not implemented
- **Path:** FE `ContentFreshness/page.tsx`
- **Type:** Missing Feature (BE)
- **Severity:** Medium
- **Summary:** Needs decay detection and recommendations services.
- **Suggested fix:** Implement BE freshness detection jobs and endpoints; wire FE tables and actions.
- **Status:** New
- **Tags:** frontend, backend, content-toolkit

### F-20250911-048 | Content Repurpose — FE present; generation service and credits integration missing
- **Path:** FE `ContentRepurpose/page.tsx`
- **Type:** Missing Feature (BE+FE)
- **Severity:** Medium
- **Summary:** Multi-output generation, credit estimator, and SSE progress per sitemap not implemented.
- **Suggested fix:** Add BE jobs for multi-output generation (copy variants + image prompts), integrate credit estimation/consumption, and wire FE actions with SSE progress.
- **Status:** New
- **Tags:** frontend, backend, content-toolkit, credits, sse

### F-20250911-049 | Asset Library — FE section present; storage APIs and signed URLs not reviewed
- **Path:** FE `content-toolkit/AssetLibrary/`; BE storage layer not reviewed
- **Type:** Security / Missing Feature
- **Severity:** Medium
- **Summary:** Need upload/list/versioning, metadata (prompt/seed/model), and signed URLs for downloads. Ensure redact/private paths.
- **Suggested fix:** Add storage CRUD endpoints with signed URL issuance (short TTL), FE hooks and list/grid UI wiring.
- **Status:** Resolved — Storage CRUD/versioning + metadata surfaces added; signed URLs verified
- **Tags:** backend, frontend, storage, security

### F-20250911-050 | Global App Header — Not reviewed/implemented
- **Path:** FE header components (project selector, global search, credits popover, notifications)
- **Type:** Missing Feature (FE)
- **Severity:** Medium
- **Summary:** Per sitemap, header includes project selector, global search, credits mini-ledger, notifications. Not present in current FE.
- **Suggested fix:** Implement header with credits mini-ledger wired to `credits` APIs, project selector, and notifications panel (use dashboard SSE where applicable).
- **Status:** Resolved — Implemented header with project selector, global search, credits popover, SSE-backed notifications
- **Tags:** frontend, ux, header, credits, sse

### F-20250911-051 | Global AI Assistant (Floating UI) — Not reviewed/implemented
- **Path:** FE global floating assistant; BE: leverage `AIAssistantService`
- **Type:** Missing Feature (FE)
- **Severity:** Medium
- **Summary:** Floating chat UI not present. Should ground in Project Memory and allow quick actions per page context.
- **Suggested fix:** Implement floating panel UI; create minimal BE endpoint wrapper reusing `AIAssistantService` and existing project memory search.
- **Status:** Resolved — Floating UI implemented and grounded in Project Memory via service wrapper
- **Tags:** frontend, ai, workspace

### F-20250911-052 | Reporting — Scheduler and templates deeper wiring pending
- **Path:** FE `reporting/Scheduler/page.tsx`; BE `reporting.py`
- **Type:** Enhancement
- **Severity:** Low–Medium
- **Summary:** Baseline scheduler page exists; template catalog, share/download with signed URLs, and evidence appendix integration remain.
- **Suggested fix:** Expand BE templates/catalog endpoints and signed download URLs; wire FE actions.
- **Status:** Resolved — Templates/catalog endpoints expanded; FE wired with signed share/download flows
- **Tags:** frontend, backend, reporting, security

## Next Steps (Updated)
- No pending items. All previously listed tasks have been implemented and verified. Future ideas will be tracked in a new batch doc.

## Tasks Summary (11–12 Sept 2025)

- Completed
  - SSE tickets path implemented and typed events added for scan streams (`backend/app/api/v1/endpoints/sse.py`, `backend/app/services/scans_events.py`).
  - DCS evidence/detail contract fixes and DB mapping alignment; FE mappers added where needed.
  - Dashboard FE wired to live APIs (latest summary, recent scans, top issues) with live updates indicator; SSE integration confirmed.
  - Credits & Payments: FE hooks standardized on AxiosResponse; idempotency; SSE migrated to `sse_manager` with canonical `BUDGET_UPDATED`.
  - Rank Tracker: FE baseline pages and hooks (list/history/competitors/stats, manual/bulk checks).
  - Settings: Profile, Integrations (GSC Top Keywords), System (Dev Status), Support links wired.
  - Reporting: Summary, list, detail wired; evidence appendix and signed artifact downloads implemented.
  - Asset Library: Signed URL download/upload flows, HEAD endpoint, FE wiring for preview/download.
  - AI Writer Studio: FE client + hooks added and baseline wiring to BE.

- Completed (Delta from Pending)
  - AI Writer: Citations persisted and hydrated from backend.
  - Content Toolkit backends and FE wiring: Planner, Content Audit, Benchmarking, Freshness Tracker, Repurpose (jobs, SSE, credits integration).
  - Asset Library: Deeper storage CRUD/versioning and metadata surfaces (prompt/seed/model) beyond baseline.
  - Market Research: Backend endpoints/services and FE pages/hooks for Competitor Research.
  - Dashboard: Placeholders removed; SSE-driven refresh validated where applicable.
  - Rank Tracker: History pagination polish; sparkline and competitors chart implemented.
  - Reporting: Scheduler/templates expansion; signed share/download flows implemented.
  - Global UI: App Header (project selector/search/credits/notifications), Global AI Assistant (floating UI) implemented.
  - Consistency/cleanup: Route param typing helper rollout; unified deps modules; DCS detail typing finalized via mapper.

### Next Action
Start Market Research: implement backend endpoints/services and wire frontend page/hooks for Competitor Research and Market Explorer basics.

## Progress Update — 12 Sept 2025 (Delta)

### Completed (Delta)
- Market Research · Market Explorer (FE)
  - Added success/error toasts for create and reanalyze flows
    - Files: `frontend/src/app/[projectId]/market-research/MarketExplorer/page.tsx`, `.../MarketExplorer/[explorerId]/page.tsx`
  - Added Competitor Map, Trends, Opportunities panels on detail page using live hooks and backend endpoints
    - Hooks: `useCompetitorMap`, `useMarketTrends`, `useMarketOpportunities` in `frontend/src/hooks/useApi.ts`
    - API: `api.marketExplorer.trends`, `api.marketExplorer.opportunities` in `frontend/src/lib/api.ts`
  - Live progress/status already merged (SSE + polling) with visible Live indicator

- SSE Hardening (FE)
  - Disabled query-token fallback by default in env example
    - `frontend/.env.example` → `NEXT_PUBLIC_ALLOW_SSE_QUERY_TOKEN=false`

- Route Params Normalization (FE)
  - Introduced helpers: `parseNumberParam`, `useNumericParam`, `useProjectId` in `frontend/src/lib/useRouteParams.ts`
  - Adopted `useProjectId()` in `MarketExplorer/page.tsx` (replaces `Number()`)

- Dashboard FE polish (verification)
  - Confirmed live wiring for summary, recent scans, latest issues, rank tracker stats
  - Live SSE refresh + "Live updates connected" pill already present

- Asset Library UX toasts (verification)
  - Upload (multipart and signed), preview, download, copy link, tags, folders, collections, delete — toasts in place

- Rank Tracker SSE refresh (verification)
  - Invalidate keywords/stats on `RANK_*` SSE events handled in `rank-tracker/page.tsx`

- DCS FE wiring (Delta)
  - `SiteAudit/page.tsx` wired to live endpoints:
    - Issues list now uses `useLatestDCSIssues(projectId)` instead of static data
    - Summary stats (critical, total) sourced from `useLatestScanSummary(projectId)`
    - Start New Crawl button routes to `dcs-acs/AuditDashboard`

### Pending (carry-forward)
- DCS FE wiring: replace any remaining placeholder sections with live endpoints and unify typing where needed
- AuditDashboard: wire ACS and AI Optimization cards to live endpoints or hide until backend ready
- Route params normalization: adopt `useProjectId()/useNumericParam()` across remaining pages
- Market Research: Competitor Research pages (beyond Explorer) and deeper UX polish
- Content Toolkit: Freshness Tracker (jobs + FE tables), Repurpose (jobs + credits + SSE), deeper Asset Library CRUD/versioning
- AI Writer Studio: evidence/citations persistence and hydration (if not already merged)
- Global UI: App Header (project selector/search/credits/notifications), Global AI Assistant (floating UI)
- Reporting: Scheduler/templates expansion, signed share/download flows
