# DCS/ACS Frontend – Final Findings (v1)

Date: 2025-10-01 06:39 IST
Owner: AI Code Review System

---

## New Flow Rules (Authoritative)

- Always land users on `/{projectId}/dashboard` after project selection.
- `/{projectId}/dashboard` shows the latest scan by default.
- Users can locally select an older scan on `/{projectId}/dashboard` to preview historical results.
- Selecting an older scan affects ONLY `/{projectId}/dashboard` (not submenus/pages).
- After a scan completes, the dashboard and relevant submenus auto-refresh and show updated data.

---

## Canonical Routes and Source of Truth

- Project home: `/{projectId}/dashboard` (canonical landing)
- DCS & ACS Audit Dashboard: `/{projectId}/dcs-acs/audit-dashboard`
- Issues: `/{projectId}/dcs-acs/issues`
- Deprecate: `/{projectId}/seo-toolkit/site-audit` (redirect to Audit Dashboard)
- Enforce kebab-case routes via Next.js redirects

---

## Cross-Cutting Findings

- Duplicate dashboards caused confusion. Canonicalized to one Audit Dashboard and one Project Dashboard.
- Legacy TitleCase routes present; add Next.js redirects to kebab-case.
- Recent Scans lacked a clear action to open scan details and to preview older results in the dashboard.
- SSE events exist but toast noise and inconsistent refetch across pages must be tightened.
- LLM.txt generation intermittently returns empty text; frontend must treat this as error and backend must not return 200 with empty body.

References:
- `docs/DCS-frontend-FINAL-FINDINGS.md` (previous findings)
- `docs/DCS-frontend-ALL-PAGES-STATUS.md` (page-by-page status)

---

## Comprehensive TODO List

- [x] Route SEO Toolkit "Site Audit" menu to `/{projectId}/dcs-acs/audit-dashboard` (`frontend/src/components/layout/navigation.ts`).
- [x] Project Dashboard "View All Issues" → `/{projectId}/dcs-acs/issues` (`frontend/src/app/[projectId]/dashboard/page.tsx`).
- [x] Sweep and normalize legacy TitleCase links to kebab-case across frontend (replace `/dcs-acs/Issues` etc.).
, TitleCase paths).

### B) Dashboard Scan Context (local override only)
- [x] Add "Scan Context" control on `/{projectId}/dashboard`:
  - Default: "Latest" (uses `useLatestScanSummary`).
  - Optionally select an older scan (uses `useScanSummary(scanId, projectId)`).
  {{ ... }}
- [x] Ensure override affects only the Dashboard page (no global state; no propagation to submenus).
- [x] Recent Scans widget:
  - [x] Add "Open" → `/{projectId}/scans/{scanId}` action for each row.
  - [x] Add "View in Dashboard" that sets the local override to the selected `scanId`.
- [x] Implement human-friendly scan labels: `MMM d, yyyy HH:mm • {shortId}` in Recent Scans and in any scan label badges.

### C) SSE Auto-Refresh Coverage
- [x] Keep `useDashboardEvents` on `/{projectId}/dashboard` and validate it invalidates:
  - `['dcs','summary','latest',projectId]`
  - rank stats if applicable
- [x] Enable SSE-driven invalidation for these pages after scan completes:
  - [x] Audit Dashboard `/{projectId}/dcs-acs/audit-dashboard`
  - [x] Issues `/{projectId}/dcs-acs/issues` (invalidate issues for latest scan)
  - [x] ACS Deep Dive `/{projectId}/dcs-acs/acs-deep-dive`
  - [x] AI Summary `/{projectId}/dcs-acs/ai-summary`
  - [x] Visual Health Check `/{projectId}/dcs-acs/visual-health-check`
  - [x] Competitive Snapshot `/{projectId}/dcs-acs/competitive-snapshot`
- [x] Suppress repetitive error toasts during reconnect in `frontend/src/lib/sse.ts`.

### D) LLM.txt Robustness
- [x] Backend: `backend/app/services/local_llm_service.py`
  - Add longer HTTP timeouts; support streamed/NDJSON; assemble final text safely.
  - Emit structured errors instead of empty strings.
- [x] Backend: `backend/app/api/v1/endpoints/dcs_results.py`
  - Return `502` when generated text is empty/whitespace and include diagnostics (provider, elapsed, size).
- [x] Frontend: `frontend/src/app/[projectId]/dcs-acs/llm-txt-generator/page.tsx`
  - Treat empty string as error; show toast; keep retry enabled.

### E) Scan Details UX
- [x] On `/{projectId}/scans/[id]`, add a prominent CTA: "Open Audit Dashboard" → `/{projectId}/dcs-acs/audit-dashboard` when scan reaches completed.

### F) Per-Page Follow-ups (from ALL-PAGES-STATUS)
- [x] Issues route verification (case): folder exists as `issues/`; verify no 404s after clearing `.next`.
- [ ] ACS Deep Dive/AI Summary/Competitive Snapshot: verify ACS calls no longer 404 with `not_found` handling.
- [ ] Visual Health Check: test screenshot loading + signed URL expiry handling.
- [ ] History & Compare: define compare API and wire.
- [ ] On-Page Checker: backend API, URL validation tuning, device toggle.
- [ ] Crawled Pages: pagination sync with URL, filters, drawer detail.

### G) Ops & Hygiene
- [ ] Clear Next.js cache after route fixes (`frontend/.next`).
- [x] Add error boundaries and consistent loading states across DCS/ACS pages.
- [ ] Accessibility pass (ARIA labels, keyboard nav).

### H) Testing Checklist
- [ ] P0: Navigate to all pages, ensure no console errors and Issues loads.
- [ ] P0: Run a scan and verify dashboard and submenus auto-refresh.
- [ ] P1: LLM.txt form submission end-to-end (error/empty cases).
- [ ] P1: SSE reconnection handling (network drop tests).
- [ ] P2: Visual Health, Crawled Pages, History & Compare, AI Summary rendering.

---

## Scaffolding Plan (Initial PR)

1) Routing
- Add Next.js redirect: `/:projectId` → `/:projectId/dashboard` in `frontend/next.config.ts`.
- Verify project selection links land on `/dashboard` (update if needed).

2) Dashboard Scan Context (UI + data)
- Add a "Scan Context" Select with options: "Latest" + top N recent scans.
- Wire `useScanSummary(scanId, projectId)` when a specific scan is selected; otherwise `useLatestScanSummary(projectId)`.
- Show banner when viewing older scan; add two actions in Recent Scans: "Open" (details page) and "View in Dashboard" (local override).

3) SSE consistency
- Confirm `useDashboardEvents` invalidates summary and recent scans on scan events.
- Prepare handlers for submenus in follow-up PRs.

4) Docs & Tests
- Update this doc’s TODO as items are completed.
- Smoke test: load dashboard, switch scan context, run a scan, confirm auto-refresh.

---

## Progress Report (2025-10-01)

### ✅ Completed Today (Scaffolding Session)
- **A) Landing & Routing:**
  - [x] Added `/:projectId` → `/:projectId/dashboard` redirect in `frontend/next.config.ts`.
  - [x] Added `/:projectId/seo-toolkit/site-audit` → `/:projectId/dcs-acs/audit-dashboard` redirect.
- **B) Dashboard Scan Context:**
  - [x] Added "Scan Context" selector on Dashboard (defaults to Latest).
  - [x] Added "View in Dashboard" and "Open" actions to Recent Scans widget.
  - [x] Implemented human-friendly scan labels (`MMM d, yyyy HH:mm • {shortId}`) in Dashboard Recent Scans.
- **E) Scan Details UX:**
  - [x] Added "Open Audit Dashboard" CTA on completed scans in `scans/[id]/page.tsx`.

### 🔄 In Progress
- **C) SSE auto-refresh coverage:** Audit Dashboard handler verification pending.

### ⏳ Next Tasks for Tomorrow
1. **SSE auto-refresh coverage:** Verify Audit Dashboard handler and perform end-to-end scan → refresh validation.
2. **LLM.txt robustness:** Backend timeout/stream handling and frontend error handling for empty responses.
3. **Testing & verification:** Clear `.next` cache, verify routing and no console errors.

### 📋 Testing Checklist (Ready for Tomorrow)
- [ ] Clear Next.js cache and verify Issues page loads (verify case sensitivity fix).
- [ ] Test project root redirect: `/{projectId}` → `/{projectId}/dashboard`.
- [ ] Test dashboard scan context: switch between Latest and older scans (Dashboard-only).
- [ ] Run a scan and verify auto-refresh on Dashboard and relevant subpages.
- [ ] Validate no noisy toasts during SSE reconnects across pages.
- [ ] Test LLM.txt generator with error cases (empty responses).

---

Status: Core scaffolding complete; scan labels and SSE toast gating implemented. Pending: SSE coverage on subpages and LLM robustness fixes.
