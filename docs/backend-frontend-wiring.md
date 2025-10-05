# Backend ↔ Frontend Wiring Map

This document inventories the currently exposed backend APIs and their frontend wiring, so we can complete page integrations quickly and spot gaps.

Sources reviewed:
- Backend routers: `backend/app/main.py` and key endpoints under `backend/app/api/v1/endpoints/`
- Frontend client and hooks: `frontend/src/lib/api.ts`, `frontend/src/hooks/useApi.ts`
- Frontend pages and routes: `frontend/src/app/`
- Product sitemap and capabilities: `docs/sitemap.md`, `docs/master-architecture-map.md`

---

## Canonical API Namespaces in use
- DCS/ACS canonical aliases live under `/api/v1/dcs-acs/*` while legacy project paths remain under `/api/v1/projects/*`. Both are mounted in `backend/app/main.py`.
- SEO Toolkit canonical aliases live under `/api/v1/seo-toolkit/*` in addition to legacy mounts.

---

## Module: Authentication & Users
- Backend
  - Router mounts: `app.include_router(auth.router, prefix="/api/v1/auth")`, `users.router` under `/api/v1/users`.
- Frontend
  - `api.auth.login`, `api.auth.register`
  - `api.users.me`, `api.users.updateMe`
  - Hooks: `useLogin`, `useRegister`, `useUser`, `useUpdateUser`
- Status: Wired.

## Module: Projects & Domain Management
- Backend (`backend/app/api/v1/endpoints/projects.py`)
  - `POST /api/v1/projects/`
  - `GET /api/v1/projects/`
  - `GET /api/v1/projects/{project_id}`
  - `PATCH /api/v1/projects/{project_id}`
  - `POST /api/v1/projects/{project_id}/archive`
  - `POST /api/v1/projects/{project_id}/validate-domain`
  - `GET /api/v1/projects/{project_id}/domain-validation/latest`
  - `GET /api/v1/projects/{project_id}/settings`
  - `PATCH /api/v1/projects/{project_id}/settings`
- Frontend
  - `api.projects.*` (list, create, get, update, archive) — implemented
  - `api.projects.getSettings`, `api.projects.updateSettings`, `api.projects.validateDomain`, `api.projects.getDomainValidationLatest` — implemented
  - Hooks: `useProjects`, `useProject`, `useCreateProject`, `useUpdateProject`, `useArchiveProject`, `useProjectSettings`, `useUpdateProjectSettings`, `useValidateDomain`, `useDomainValidationLatest`
- Status: Core CRUD and domain validation/settings UI wired. Status box rendered in Project Settings.

## Module: Scans & Orchestration (DCS/ACS)
- Backend (`backend/app/api/v1/endpoints/scans.py`)
  - `POST /api/v1/scans/projects/{project_id}/scan` (202 Accepted)
  - `GET  /api/v1/scans/projects/{project_id}/scans/recent`
  - `GET  /api/v1/scans/projects/{project_id}/scans/{scan_id}/status`
  - `POST /api/v1/scans/projects/{project_id}/scans/{scan_id}/cancel`
  - Canonical aliases under `/api/v1/dcs-acs/*` for the same actions
- Backend (DCS Results, `dcs_results.py`)
  - `GET /api/v1/dcs-acs/projects/{project_id}/scans/latest/summary`
  - `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/summary`
  - `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/issues`
  - `GET /api/v1/projects/{project_id}/issues/{issue_id}` (detail)
  - `GET /api/v1/projects/{project_id}/issues/{issue_id}/evidence`
  - Bulk actions: preview and execute (canonical paths present)
- Backend (Artifacts/Evidence, `artifacts.py`)
  - `GET /api/v1/projects/{project_id}/scans/{scan_id}/manifest`
  - `GET /api/v1/projects/{project_id}/assets/{asset_id}/signed-url`
- Frontend
  - `api.scans.create`, `api.scans.recent`, `api.scans.status` — aligned with backend
  - `api.dcs.latestSummary`, `api.dcs.scanSummary`, `api.dcs.scanIssues` — using canonical `/dcs-acs/*`
  - `api.dcs.issueDetail` and `api.dcs.issueEvidence` — using legacy `/api/v1/projects/...` which are mounted and valid
  - `api.artifacts.getScanManifest`, `api.artifacts.getAssetSignedUrl`
  - Hooks: `useCreateScan`, `useRecentScans`, `useLatestScanSummary`, `useScanSummary`, `useScanIssues`, `useIssueDetail`, `useIssueEvidence`
- Status: Wired.

## Module: Rank Tracker (SEO Toolkit)
- Backend (`rank_tracker.py` mounted at `/api/v1/rank-tracker` and aliases under `/api/v1/seo-toolkit/rank-tracker`)
  - Keywords CRUD-ish + checks, history, competitors, stats
- Frontend
  - `api.rankTracker.*` methods for start/update/delete/list/history/check/bulkCheck/competitors/stats
  - Hooks: `useStartTrackingKeyword`, `useTrackedKeywords`, `useUpdateTrackedKeyword`, `useDeleteTrackedKeyword`, `useRankingHistory`, `useKeywordCompetitors`, `useRankTrackerStats`, `useManualRankCheck`, `useBulkRankCheck`
- Status: Wired.

## Module: Reporting
- Backend (`reporting.py` under `/api/v1/reporting`)
  - `GET /` returns summary
  - `GET /projects/{project_id}/reports` returns empty list (placeholder)
  - `GET /reports` returns empty list (placeholder)
  - `GET /reports/{report_id}` returns mock detail
- Frontend
  - `api.reporting.summary()`, `api.reporting.list(...)`, `api.reporting.detail(reportId)`
  - Hooks: `useReportingSummary`, `useUserReportsList`, `useReportingListProject`, `useReportDetail`
- Status: Wired to placeholders (OK for UI scaffolding).

## Module: Credits & Payments
- Backend (mounted): `/api/v1/credits`, `/api/v1/credit-packs`, `/api/v1/payments`
- Frontend
  - `api.credits.*` (balance, ledger, reserve/commit/refund/consume)
  - `api.creditPacks.list`
  - `api.payments.*` (order, verify, gateways)
  - Hooks present for all
- Status: Wired.

## Module: GSC, Dev Status, Market Explorer, Asset Library, Content Planner, Content Repurpose
- Backend: routers are mounted in `main.py` for `gsc`, `dev_status`, `market_explorer`, `asset_library`, `content_planner`, `content_repurpose`, etc.
- Frontend: `api.gsc.topKeywords`, `api.devStatus.status`, `api.marketExplorer.*`, `api.assetLibrary.*`, `api.contentPlanner.*`, `api.contentRepurpose.*`
- Hooks: Present for all listed modules in `useApi.ts`.
- Status: Wired (some endpoints may return placeholders depending on backend implementation stage).

---

## Frontend Pages Inventory (Next.js App Router)
Under `frontend/src/app/[projectId]/`:
- DCS/ACS: `dcs-acs/` (Issue Explorer, Dashboard, etc.)
- Scans: `scans/`
- Reporting: `reporting/` (includes `MyReports` page)
- SEO Toolkit: `seo-toolkit/` (rank-tracker and others)
- Market Research: `market-research/`
- Social & Ads: `social-ads/`
- Content Toolkit: `content-toolkit/`
- Settings: `settings/`
- AI Assistant: `ai-assistant/`

These sections generally pull data via hooks from `useApi.ts`, which in turn call `api.ts`. The critical DCS/ACS, Scans, Rank Tracker, Reporting and Credits/Payments are already using live endpoints.

---

## Discovered Gaps and Proposed Actions
- Domain validation & Project Settings
  - Backend endpoints exist: `POST /projects/{id}/validate-domain`, `GET/PATCH /projects/{id}/settings`.
  - Frontend has no `api.projects` helpers for these. Add thin wrappers and hooks when the UI pages are surfaced.
- DCS Bulk Actions
  - Canonical endpoints exist for preview and execute. Frontend currently doesn’t expose these in `api.dcs`. Add when the Issue Explorer bulk action UI lands.
- DCS Virtualized Issues and Chips
  - Canonical endpoints exist. FE can migrate to them when we need server-side virtualization and chips.
- Evidence Drawer
  - FE is using issue evidence and scan manifest endpoints. Ensure evidence viewer components request signed URLs via `api.artifacts.getScanManifest` for downloads.
- Reporting lists are placeholders
  - UI already tolerates empty lists. No action until backend persistence is ready.

---

## Conclusion
- The high-priority flows (Projects, Scans/DCS-ACS, Rank Tracker, Reporting summary, Credits/Payments) are already wired and aligned with backend.
- The remaining items are additive and can be implemented incrementally alongside UI work: domain validation/settings, DCS bulk actions and chips, virtualized issues.

---

## UX Review: Sitemap & Architecture Alignment (Gaps and Fixes)

This section evaluates the current frontend UX against `docs/sitemap.md` and `docs/master-architecture-map.md`, identifies gaps, and proposes concrete fixes with file/API references.

### 1) Global App Header & Floating Assistant
- **Project Selector (searchable, recent, create new)**
  - Current: `frontend/src/components/layout/AppHeader.tsx` uses a simple `Select` (no search, no recents). “+ Create New Project” is present.
  - Fix:
    - Replace `Select` with a searchable Combobox (command-style) showing recents and a “+ Create New Project” option.
    - Source projects via `useProjects()`; maintain a “recentProjects” list in local storage for quick access.

- **Global Search / Command Palette (pages, projects, keywords, actions)**
  - Current: Read-only input opens `CommandPalette` but real search/actions are not implemented.
  - Fix:
    - Implement `CommandPalette` to index:
      - Routes from `Sidebar` structure (pages).
      - Actions: New Scan, Track Keyword, Analyze Competitor, Create Content, Top Up Credits.
      - Data: optionally keyword names from rank tracker (lazy-load by project).
    - Keyboard: keep ⌘K hint and ensure focus trap + up/down navigation.

- **Credits & Top Up (mini-ledger + SSE budget updates)**
  - Current: Popover shows a static “Recent Activity” list, balance via `useCreditBalance()`.
  - Fix:
    - Populate mini-ledger with `api.credits.ledger(skip,limit)` and show the last 5 entries.
    - Wire “Top Up Credits” to a real purchase flow (payments order + redirect if any) and refresh credit queries on success.
    - Subscribe to budget SSE (events emitted by backend budgets pipeline) to update balance in near-real-time (via central SSE manager already used on Scan Detail page).

- **Notifications (feed, unread badge, mark read)**
  - Current: Static dropdown.
  - Fix:
    - Wire to backend `notifications` endpoints (router mounted in `backend/app/main.py`: `notifications.router`).
    - Show unread badge count, support “Mark all as read”, optionally receive via SSE (or poll every 60s).

- **Floating Global AI Assistant**
  - Current: `GlobalAIAssistant` present; ensure it’s accessible from anywhere.
  - Fix:
    - Align with architecture (`WEBSOCKET /api/v1/ai-workspace/chat/{project_id}` if available) or use the REST fallbacks currently in `useApi.ts` (`aiWriter`, `marketExplorer`, etc.).
    - Ground suggestions in “Project Memory” when available.

### 2) Sidebar Navigation
- **Route consistency and readiness**
  - Current: `frontend/src/components/layout/Sidebar.tsx` defines many items (e.g., `KeywordExplorer`, `ContentBenchmarking`). Some may be placeholders without pages yet.
  - Fix:
    - Centralize navigation in `components/layout/navigation.ts` and have sidebars/palette consume it (done).
    - Audit that each nav item has a corresponding page under `frontend/src/app/[projectId]/...`. Hide or disable items not ready.
    - Standardize slugs to kebab-case (e.g., `keyword-explorer`) for consistency and better URLs; update links and page directories incrementally. Added redirects for `dcs-acs/AuditDashboard` → `dcs-acs/audit-dashboard` and `seo-toolkit/RankTracking` → `seo-toolkit/rank-tracker`.
    - Add Quick Actions matching sitemap “Primary CTAs”: Run New Audit, Track New Keywords, Analyze Competitor, Create Content.

### 3) DCS & ACS (Issue Explorer, Audit Dashboard)
- **Issue Explorer (server-driven virtualization, chips, bulk actions)**
  - Current: `dcs-acs/Issues/page.tsx` shows a client-side filter list. Minimal stubs added for bulk preview/execute, chips, virtualized fetch, and evidence attach.
  - Fix:
    - Switch to server-driven pagination/filters/sorts using:
      - `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/issues`
      - `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/virtualized`
    - Render “chips” (Data Reuse, cache TTL, cost indicators) via `GET /issues/{issue_id}/chips` output.
    - Bulk preview (`GET /issues/bulk-action-preview`) should render an itemized diff, estimated credits, and safety checks; execute (`POST /issues/bulk-action`) should confirm and show toasts + refresh.
    - Add an Issue Detail drawer that hits `GET /api/v1/projects/{project_id}/issues/{issue_id}` + `.../evidence` and lists signed artifacts via `artifacts.getScanManifest` when needed.

- **Audit Dashboard (orchestration, cancel, latest vs in-progress)**
  - Current: Scan Detail (`scans/[id]/page.tsx`) consumes SSE and now includes Cancel. Audit Dashboard page needs UX parity.
  - Fix:
    - Show both Latest Completed and In-progress with progress bars, stages (7-stage state machine), and ETAs.
    - “Cancel Scan” on in-progress rows; “Retry” on failed; deep link to detail.
    - “Quick Audit / Deep Audit” buttons showing estimated credits (pre-check), and TTL reuse indicators.

### 4) Scans (New, Recent, Detail)
- **New Scan**
  - Ensure the “Start Scan” form sends to `POST /api/v1/scans/projects/{project_id}/scan` (already fixed) and shows the returned `scan_id` with a link to Detail.
  - Surface credit estimate (as used by orchestrator pre-check) and explain DEV mode allowance if no credits.
  - Status: [DONE PARTIAL]
    - Implemented in `frontend/src/app/[projectId]/scans/new/page.tsx`:
      - Uses `useCreditBalance()` to show Available Credits
      - Uses `useDevStatus()` to show DEV mode note when insufficient credits
      - On success, shows a toast with the `scan_id` and redirects to detail
      - UI shows an “Estimate pending” note until backend pre-check endpoint is available
    - PENDING: Integrate real “credit estimate” from orchestrator pre-check endpoint if/when available

- **Recent Scans**
  - Use `GET /api/v1/scans/projects/{project_id}/scans/recent` and unify timestamps/status icons; deep link to Detail.

- **Detail**
  - Already streams SSE. Add graceful transitions (skeletons), error toasts on stream failures, and disable Cancel on terminal states.
  - Status: [DONE PARTIAL]
    - `frontend/src/app/[projectId]/scans/[id]/page.tsx` shows a toast on SSE error (once) while keeping automatic reconnect attempts
    - Cancel button remains disabled on terminal states (Completed/Failed). Skeletons and loading states present for summary

### 5) Reporting (My Reports, Templates, Scheduler)
- **My Reports**
  - Current: `reporting/MyReports/page.tsx` shows both live list (empty placeholder) and legacy mock cards.
  - Fix:
    - Hide mock cards when `useUserReportsList()` returns items. [DONE]
    - “Attach Evidence” now loads evidence from the latest scan manifest via `api.artifacts.getScanManifest(projectId, scanId, { ttl_seconds })`, mapping `signed_url` and showing TTL badges. Falls back to mock items when no recent scan exists. [DONE]
    - Export actions use signed URLs (short TTL) and provide a modal with Download/Copy links; bulk Copy All is also available. [DONE]
    - Navigation hygiene: Header “Evidence” button and Reporting index now link to kebab-case `my-reports`; Report Detail back-link updated accordingly. [DONE]

- **Templates/Scheduler**
  - Implement basic placeholder pages that hit `reporting` endpoints and explain feature availability; link from My Reports.
  - Status: [DONE PARTIAL]
    - Templates & Scheduler headers show live counts via `useReportingSummary`
    - Further backend wiring of templates/scheduler flows remains PENDING/MVP stub

### 6) Projects (List, Create, Settings, Domain Validation)
- **Projects list**
  - Now: `frontend/src/app/[projectId]/projects/page.tsx` uses live data via `useProjects()`, and integrates `useCreateProject()` and `useArchiveProject()` with loading/error toasts. Fields mapped to backend `Project` (url/domain/primary_domain, dcsScore, criticalIssues, lastAudit). [DONE]
  - Next: Optionally fetch per-project latest DCS summary on demand (popover/hover) to avoid N+1 during initial grid render. [PENDING]

- **Project Settings & Domain Validation**
  - We added thin wiring in `components/settings/ProjectSettings.tsx` to:
    - Load/Save project settings: `GET/PATCH /api/v1/projects/{id}/settings`
    - Validate domain: `POST /api/v1/projects/{id}/validate-domain`
  - Fix:
    - Display latest validation status: `GET /api/v1/projects/{id}/domain-validation/latest` (alert banners, step-by-step statuses).
    - UX alignment with sitemap: Project-level settings belong under Projects rather than global Settings. Provide a deep-link from Settings > Projects to the per-project settings page, and/or relocate the component to a projects route like `/[projectId]/projects/[id]/settings` when feasible.

### 7) SEO Toolkit (Rank Tracker focus)
- **Rank Tracker**
  - Ensure pages use `useTrackedKeywords`, `useRankTrackerStats`, and provide actions for start/pause/stop, manual/bulk checks, and competitors view.
  - Provide TTL/data reuse chips (where SERP snapshots are reused) and show cost deltas when forcing refresh.

### 7A) Market Research
- **Pages & data**
  - Current: Navigation links exist in `Sidebar.tsx`; verify actual pages exist under `frontend/src/app/[projectId]/market-research/` per sitemap (Competitor Research, Market Explorer, Performance Hub). Some may be placeholders.
  - Fix:
    - Created kebab-case route `frontend/src/app/[projectId]/market-research/competitor-research/page.tsx` (re-exports existing TitleCase page) to align with slug hygiene; redirects for TitleCase retained. [DONE]
    - Create minimal pages that hit `api.marketExplorer.*` and competitors endpoints to show proof-of-life. [PARTIAL — Competitor Research page shows analyses selector and calls `useAddCompetitorAnalysis` + `useCompetitorMap`]
    - Add cross-links to DCS & ACS Competitive Snapshot and SEO Toolkit Rank Tracker Competitors, aligning with sitemap. [DONE]
    - Normalize Market Research index links to kebab-case (competitor-research, market-explorer, brand-mentions, performance-hub). [DONE]
    - Fix Market Explorer recent card links to detail dynamic route and back-link to list. [DONE]

### 7B) Social & Ads
- **Creative Studio & Social Planner**
  - Current: Sidebar entries exist; verify `frontend/src/app/[projectId]/social-ads/` subpages. Likely stubs.
  - Fix:
    - Implement thin UI to call `api.socialAds.generateCreative` and `api.socialAds.listPlanner` (or placeholders) with clear guardrails: all external exports must flow via Reporting with signed URLs.
    - Add credit estimator chips for generations, align with “Data Reuse Chips” where applicable (brand palette, last campaign brief).

### 8) Global Evidence & Security
- **Evidence Drawer**
  - Ensure all evidence displays use signed URLs only (via `artifacts.getScanManifest`, `getAssetSignedUrl`), never raw URIs; show TTL badges.

- **Privacy & Secrets**
  - Verify no vendor endpoints or secrets are surfaced in UI; keep proxying via backend.

### 9) Accessibility & Performance
- **A11y**
  - Many components already include `aria-label`s. Extend keyboard navigation in Command Palette and menus. Ensure high contrast mode and focus rings are visible.

- **Performance**
  - Use server-side pagination/virtualization for large lists (Issues, Assets). Add skeletons and error boundaries.

### 10) Navigation/Slug Hygiene
- **Standardize slugs**
  - Convert mixed-case subpaths (e.g., `KeywordExplorer`) to kebab-case (e.g., `keyword-explorer`) across `Sidebar.tsx` and page folders. Provide redirects to maintain backward compatibility.
  - Settings nav misalignment: sitemap specifies no global "Project Settings" in Settings. In `Sidebar.tsx` "Project Settings" exists under Settings. Fix by removing that child or converting it to a deep-link into the Projects area (and adding a banner on the target page explaining the relocation).
  - Added `market-research/competitor-research/` folder; `next.config.ts` contains redirect from `/market-research/CompetitorResearch` to `/market-research/competitor-research`. [DONE]
  - Reporting: created kebab-case `import-history` wrapper and restored navigation to kebab-case for all Reporting subpages. [DONE]
  - Sidebar visual polish aligned with old app: teal active state with left border, smooth hover/open backgrounds, blur backdrop, and brand-consistent logo glow. [DONE]
  - Sidebar state persistence: collapse and open section state stored in localStorage across reloads. [DONE]
  - Reporting index links normalized to kebab-case: `my-reports`, `templates`, `scheduler`, `exports`, `import-history`. [DONE]
  - AppHeader Evidence link updated to kebab-case `reporting/my-reports`. [DONE]
  - Report Detail back-link updated to kebab-case. [DONE]
  - TitleCase Reporting pages are now thin client-side redirect wrappers to kebab-case. Kebab-case is canonical for BOTH routes and code; TitleCase exists only for backward compatibility. [DONE]

### 11) Admin
- **Admin section presence and scope**
  - Current: Sidebar does not expose an Admin section, while the sitemap includes it for development-phase ops.
  - Fix:
    - Either (A) add a minimal Admin section with dev-only pages (Dashboard, User Management, Credit Ops) backed by the existing admin endpoints; or (B) keep Admin hidden in the app but documented in sitemap as “hidden for MVP”, ensuring parity later.
  - Security: Ensure Admin pages check RBAC on the backend and show a friendly “No access” state on the frontend.

---

## Implementation Plan (Frontend tasks)
- **Header**: Combobox selector with search/recents; implement Command Palette search/actions; wire credits ledger + SSE; connect notifications feed.
- **DCS Issues**: Replace client filters with server pagination; chips component; issue detail drawer; bulk preview UI (show estimated credits + safety checks); execute with toasts + refresh.
- **Audit Dashboard**: List latest/in-progress scans; Quick/Deep actions with credit estimate and TTL chips; Cancel/Retry.
- **Projects**: Real list/create/archive; expose domain validation status; relocate project-level settings UX.
- **Reporting**: Hide mocks when live lists exist; wire evidence attachments via manifests; prepare exports with signed URLs.
- **SEO Toolkit**: Ensure rank tracker screens are backed by live endpoints and expose manual/bulk checks; TTL chips.
- **Nav Hygiene**: Audit and normalize slugs; hide unfinished sections.

Where relevant, backend endpoints are already present (see route mappings above). New UI will rely on:
- DCS-ACS routes under `/api/v1/dcs-acs/*`
- Projects settings/validation under `/api/v1/projects/*`
- Credits and budgets SSE under `/api/v1/credits/*` and unified SSE manager
- Notifications under `/api/v1/notifications/*`

---

## Progress Report — 2025-09-19

### Completed
- Notifications wired end-to-end
  - API types/endpoints in `frontend/src/lib/api.ts` (notifications block)
  - Hooks in `frontend/src/hooks/useApi.ts`: list, unread-count, mark-all, mark-some; invalidate unread-count on mark
  - Header dropdown in `frontend/src/components/layout/AppHeader.tsx` uses live data, mark all/single, deep-links
- Credits chip live updates via SSE
  - `AppHeader.tsx` subscribes via `useDashboardEvents` (from `frontend/src/lib/sse.ts`) and invalidates `['credits','balance']`
  - Mini-ledger shows last entries via `useCreditLedger`
- Command Palette indexing
  - Central `navigationItems` in `frontend/src/components/layout/navigation.ts`
  - `CommandPalette.tsx` indexes routes + primary actions
  - `layout/Sidebar.tsx` now imports `navigationItems` (removed local duplicate); fixed icon typing safely
  - `components/global/Sidebar.tsx` also unified to import `navigationItems` for parity
- Reporting My Reports
  - Hide mock cards when live list has items (`reporting/MyReports/page.tsx`)
- Scan Detail lint
  - Removed `as any` in `scans/[id]/page.tsx`
- Type hardening
  - Replaced lingering `any` with `unknown` in AI Writer and Template types (`api.ts`)
- Header Project combobox
  - `ProjectSwitcher` provides searchable combobox with recents and create/manage entry; integrated in `AppHeader.tsx`
 - Sidebar cleanup
   - Removed redundant 'Open' sub-link for items without children in `components/layout/Sidebar.tsx` to match sitemap and avoid redundancy

### Next Up
- Audit Dashboard: Latest vs In-Progress, cancel/retry, credit estimate/TTL chips
- DCS Issues: server pagination, chips, bulk preview/execute with credit estimates
- Reporting: wire Templates/Scheduler placeholders to minimal backend calls or document as MVP stubs
- Nav hygiene: normalize slugs to kebab-case and add redirects
- A11y: keyboard navigation and focus management in Command Palette and menus; high-contrast/focus rings

---

## Progress Report — 2025-09-20

### Completed
- Projects page wired to live APIs
  - `frontend/src/app/[projectId]/projects/page.tsx` now uses `useProjects`, `useCreateProject`, `useArchiveProject`; added skeletons and error toasts; mapped backend fields.
- My Reports evidence & export via manifests
  - Header and per-card “Attach Evidence” buttons fetch latest scan manifest via `api.artifacts.getScanManifest`, display items with signed URLs and TTL; fallback to mock items when needed.
  - Added Export Evidence modal to generate signed URLs (using `assetLibrary.getSignedUrl` and `artifacts.getAssetSignedUrl` fallbacks) with Download and Copy links.
- Market Research slug hygiene
  - Added kebab-case `competitor-research` page that re-exports the TitleCase page; TitleCase → kebab-case redirect already present.

### Next Up
- My Reports: add export actions that use signed URLs; continue wiring Templates/Scheduler placeholder pages.
- Projects: optional on-demand DCS summary per project (lazy fetch) to enhance cards without N+1.
- Market Research: ensure remaining pages minimally call `api.marketExplorer.*` endpoints where applicable.
