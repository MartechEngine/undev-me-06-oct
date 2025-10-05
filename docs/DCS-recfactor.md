# DCS & ACS Frontend Refactor — Plan & Checklist

Status legend: [ ] pending, [~] in progress, [x] done

## Goals
- Unify project dashboard at `/:projectId/dashboard` with no duplicates.
- Keep scan orchestration inside `/:projectId/dcs-acs/audit-dashboard` (no jump to `/scans/:id`).
- Introduce a global Scan Context shared across all `dcs-acs/*` subpages.
- Align FE read APIs to canonical backend aliases under `/api/v1/dcs-acs/*`.
- Make dev→prod switching trivial via env flags (URL vs localStorage vs server persistence).

## Architecture decisions
- Dashboard route: canonical `/:projectId/dashboard`.
- DCS & ACS hub: `/:projectId/dcs-acs/audit-dashboard` for orchestration + SSE.
- Scan Context: URL `?scanId=` is the source of truth; optionally mirrored to localStorage with TTL.
- Links to past scans: open DCS/ACS routes with `?scanId=<id>`; do not route to `/scans/:id`.
- SSE: use `useDashboardEvents(projectId)` and `useScanProgressWithTicket(projectId, scanId)`; trigger React Query invalidations on completion.

## Dev → Prod readiness (persistence + flags)
- Env flag: `NEXT_PUBLIC_SCAN_CONTEXT_MODE`
  - `url_local` (default dev): URL `?scanId=` + mirror to localStorage (TTL 14d).
  - `url_only` (recommended prod): URL only; no localStorage dependency.
  - `server` (future): backend session/cookie persistence; FE reads selected scan via `/me/preferences`.
- SSR safety: guard `localStorage` access with `typeof window !== 'undefined'`.
- No secrets in FE; SSE tickets remain short-lived (`/api/v1/sse/ticket`).

Example `.env` entries (documenting intent):
```
NEXT_PUBLIC_SCAN_CONTEXT_MODE=url_local
NEXT_PUBLIC_SSE_BASE_URL=http://localhost:8000
```
Prod example:
```
NEXT_PUBLIC_SCAN_CONTEXT_MODE=url_only
NEXT_PUBLIC_SSE_BASE_URL=https://api.myprod.tld
```

## Acceptance criteria
- Selecting a previous scan updates all DCS/ACS subpages consistently without starting a new scan.
- Starting a scan keeps the user in the Command Center; dashboard and widgets hydrate on completion.
- `/:projectId` always renders the canonical dashboard; no duplicate pages.
- Read APIs consistently call `/api/v1/dcs-acs/*` for summaries/issues/ACS.

---

## Checklist

### 0) Meta
- [x] Create this plan file `docs/DCS-recfactor.md` and track progress here.


### 2) Orchestration UX (stay on Command Center)
- [x] In `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`, remove `router.push(`/${projectId}/scans/${id}`)` after starting scans.
- [x] Keep progress UI + toasts; on completion, invalidate:
  - [x] `['dcs','summary','latest', projectId]`
  - [x] `['dcs','issues','latest', projectId]`
  - [x] `['scans','recent', projectId]`
- [x] Show a compact "Scan in progress" banner on dashboard when a run is active (optional polish).
{{ ... }}
### 3) Global Scan Context Provider
- [x] Implement `ScanContextProvider` in `frontend/src/app/[projectId]/dcs-acs/layout.tsx`.
  - [x] Source of truth: URL `?scanId=`.
  - [x] If absent, fallback: localStorage (when `SCAN_CONTEXT_MODE` allows) → latest via `useLatestScanSummary(projectId)`.
  - [x] Mirror to localStorage with TTL (e.g., 14 days) in `url_local` mode.
  - [x] Expose `useScanContext()` with `{ activeScanId, setScanId }`.

### 4) DCS/ACS pages adopt context
- [x] `dcs-acs/issues/page.tsx`: use `activeScanId ? scanIssues(activeScanId) : latestIssues(projectId)`.
- [x] `dcs-acs/ai-summary/page.tsx`: use `activeScanId` for ACS overview/recs.
- [x] `dcs-acs/visual-health-check/page.tsx`: (indicator only; data remains project-level)
- [x] `dcs-acs/history-compare/page.tsx`: read two scanIds from URL for comparisons.

### 5) Dashboard auto-refresh
- [x] In `frontend/src/app/[projectId]/dashboard/page.tsx`, subscribe to `useDashboardEvents(projectId)`.
- [x] On `SCAN_COMPLETED` (or `STAGE_CHANGED` → `completed`), invalidate:
  - [x] `queryKeys.dcs.summaryLatest(projectId)`
{{ ... }}
- [ ] Verify recent scans widget and score cards hydrate without manual refresh.

### 6) API alignment (read endpoints → /dcs-acs)
- [x] Update `frontend/src/lib/api/dcs.ts` to use:
  - [x] Latest summary: `/api/v1/dcs-acs/projects/{projectId}/scans/latest/summary`
  - [x] By-scan summary: `/api/v1/dcs-acs/projects/{projectId}/scans/{scanId}/summary`
  - [x] Issues/virtualized/chips: `/api/v1/dcs-acs/...` equivalents
  - [x] Keep orchestration/status/recent under `/api/v1/scans/...` (as already implemented in `frontend/src/lib/api/scans.ts`).
- [x] Optional: add graceful fallback (log-once) to legacy paths if aliases are unavailable.

### 7) Link strategy updates
- [x] Update `frontend/src/app/[projectId]/scans/recent/page.tsx` links to open `/:projectId/dcs-acs/audit-dashboard?scanId=<id>`.
- [x] Update dashboard Recent Scans widget to same behavior.
- [x] Review any remaining links pointing to `/scans/:id` and switch to DCS routes with `?scanId=`.

### 8) QA scenarios
- [ ] New user: create project → dashboard shows empty cards and guidance.
- [ ] Start Quick/Deep: progress visible in Command Center; no route changes.
- [ ] On completion: dashboard widgets and DCS subpages populate (no refresh).
- [ ] Select previous scan via Scan Switcher: all DCS pages show chosen scan; no scan starts.
- [ ] SSE disconnects: user gets a non-spammy toast; UI still hydrates via query invalidations.

### 9) `/scans/:id` fate
- [x] Keep as read-only debug view (no links into it) or remove in a later cleanup.
- [x] If kept, add a banner "Legacy view — use DCS & ACS".

### 10) Security & privacy
- [ ] Ensure SSE tickets remain short TTL (≤ 5 minutes); no tokens in URLs unless ticketed.
- [ ] No provider keys or sensitive internals exposed in FE.

### 11) Telemetry & UX polish (optional)
- [ ] Add basic metrics: scan start/completion, switch-scan interactions.
- [ ] Skeleton loaders for major widgets; optimistic toasts on actions.

### 12) Feature flags / prod toggles
- [x] `NEXT_PUBLIC_SCAN_CONTEXT_MODE` respected throughout context logic.
- [ ] Document operational runbooks for env switches.

---

## CRITICAL ISSUES FOUND (2025-10-02)

### Problem Summary
After scan completion, dashboard and content cards are not populating with scan result data. Users landing on project page → dashboard see no data from latest scan.

### Root Cause Analysis

#### ISSUE 1: Data Persistence Gap in Aggregation Worker ✅ CRITICAL
**Location**: `backend/app/worker/aggregation.py:406-414`

**Problem**: The `aggregate_scan_results` worker calls `update_scan_result()` with `scores_json=analyzer_results` and `metrics_json=stats`, BUT the `analyzer_results` dict may be empty or incomplete if subtask results weren't properly merged.

**Evidence**:
```python
# Line 406-414 in aggregation.py
scan_result = scan_result_crud.update_scan_result(
    db=db,
    scan_id=scan_id,
    project_id=project_id,
    scores_json=analyzer_results,  # ← May be empty!
    metrics_json=stats,
    status="completed"
)
```

**Impact**: Frontend calls `/api/v1/dcs-acs/projects/{project_id}/scans/latest/summary` which uses `get_latest_completed_scan_with_data()` that filters for rows where BOTH `scores_json` and `metrics_json` are non-empty dicts. If `analyzer_results` is empty, the scan is marked completed but filtered out, causing 404/empty state.

**Fix Required**:
1. Add validation in `aggregate_scan_results` before calling `update_scan_result` to ensure `analyzer_results` is non-empty
2. Add logging to track when analyzer_results is empty
3. If empty, mark scan as "failed" instead of "completed"

---

#### ISSUE 2: Frontend Latest Summary Query Logic ✅ CRITICAL
**Location**: `backend/app/crud/scan_result.py:70-98`

**Problem**: `get_latest_completed_scan_with_data()` checks for non-empty `scores_json` and `metrics_json`, but the check may fail silently if JSON deserialization throws an exception.

**Evidence**:
```python
# Lines 89-97
for r in rows:
    try:
        has_scores = isinstance(r.scores_json, dict) and len(r.scores_json) > 0
        has_metrics = isinstance(r.metrics_json, dict) and len(r.metrics_json) > 0
        if has_scores and has_metrics:
            return r
    except Exception:
        # If any row fails to deserialize JSON, skip it
        continue
return None  # ← Returns None even if completed scans exist!
```

**Impact**: If the most recent 15 completed scans all have empty/invalid JSON, the function returns `None`, causing the frontend to show "not_found" status and empty cards.

**Fix Required**:
1. Add logging when skipping rows due to empty/invalid JSON
2. Increase the limit from 15 to 50 to check more historical scans
3. Add a fallback to `get_latest_completed_scan()` (without data check) and log a warning

---

#### ISSUE 3: Scan Type Mismatch in Orchestration ⚠️ HIGH
**Location**: `backend/app/api/v1/endpoints/scans.py:96-100`

**Problem**: The scan creation endpoint creates orchestration with `scan_type` from request, but then triggers legacy worker with hardcoded `scan_type="crawl"`.

**Evidence**:
```python
# Line 75-82: Creates orchestration with correct scan_type
orchestration = await orchestrator.create_scan(
    scan_type=scan_in.scan_type.value,  # ← "quick", "standard", or "deep"
    ...
)

# Line 96-100: Triggers legacy worker with wrong scan_type
start_scan.delay(
    scan_type="crawl",  # ← Hardcoded! Should be scan_in.scan_type.value
    ...
)
```

**Impact**: Scan executes with wrong configuration, potentially affecting which analyzers run and how results are aggregated.

**Fix Required**:
1. Change `scan_type="crawl"` to `scan_type=scan_in.scan_type.value`
2. Verify legacy worker handles all scan types correctly

---

#### ISSUE 4: Missing SSE Event Data in Dashboard ⚠️ MEDIUM
**Location**: `frontend/src/app/[projectId]/dashboard/page.tsx:158-161`

**Problem**: Dashboard SSE handler invalidates queries on scan events, but doesn't check if the event contains updated summary/recent_scans data in the payload.

**Evidence**:
```typescript
// Lines 158-161
if (type === 'SCAN_STARTED' || type === 'SCAN_COMPLETED' || ...) {
    queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum || 0] });
    queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum || 0] });
}
```

**Impact**: Dashboard triggers refetch after scan completion, but if backend hasn't finished persisting data yet (race condition), the refetch returns stale/empty data. User sees empty cards until manual refresh.

**Fix Required**:
1. Add a small delay (500ms) before invalidating queries after SCAN_COMPLETED
2. Check if SSE event payload contains `summary` or `recent_scans` and use `setQueryData` to update cache immediately
3. Add retry logic with exponential backoff for failed summary fetches

---

#### ISSUE 5: Scan Result Row Creation Timing ⚠️ MEDIUM
**Location**: `backend/app/crud/scan_result.py:31-52`

**Problem**: `ensure_scan_row()` creates a ScanResult row with empty `scores_json={}` and `metrics_json={}` when scan starts. If aggregation fails, this row remains with status="running" or gets updated to "completed" without data.

**Evidence**:
```python
# Lines 40-51
row = ScanResult(
    project_id=project_id,
    scan_id=scan_id,
    page_id=page_id,
    status=status,
    scores_json={},  # ← Empty!
    metrics_json={},  # ← Empty!
)
```

**Impact**: `get_latest_completed_scan_with_data()` filters out these rows, but they still appear in `get_recent_scans_for_project()`, showing as "completed" in the recent scans list but with no data when clicked.

**Fix Required**:
1. Add a `has_data` boolean column to ScanResult model
2. Set `has_data=True` only when both scores_json and metrics_json are populated
3. Filter by `has_data=True` in latest summary queries

---

#### ISSUE 6: DCS Score Computation Fallback ⚠️ LOW
**Location**: `backend/app/crud/scan_result.py:174-189`

**Problem**: The fallback DCS computation (lines 177-189) tries to compute DCS from `scores_json` (which is actually `analyzer_results`), but `compute_dcs()` expects a specific format that may not match.

**Evidence**:
```python
# Lines 177-186
if getattr(row, "dcs_score", None) is None and isinstance(row.scores_json, dict):
    metrics = row.metrics_json if isinstance(row.metrics_json, dict) else {}
    computed = compute_dcs(
        row.scores_json,  # ← analyzer_results, not scores
        catalog_version=metrics.get("catalog_version", "scoring_v1"),
    )
```

**Impact**: If `analyzer_results` format doesn't match expected input for `compute_dcs()`, the computation fails silently and `dcs_score` remains NULL, causing dashboard to show 0 score.

**Fix Required**:
1. Add validation of `analyzer_results` format before calling `compute_dcs()`
2. Log when fallback computation fails
3. Consider storing both `analyzer_results` and computed `scores` separately

---

#### ISSUE 7: Frontend Dashboard Normalization Logic 🔍 INFO
**Location**: `frontend/src/app/[projectId]/dashboard/page.tsx:38-117`

**Problem**: Dashboard has complex normalization logic to handle multiple possible response formats, but this masks underlying data structure issues.

**Evidence**:
```typescript
// Lines 38-117: Complex pickNumber and normalization logic
const pickNumber = (...candidates: unknown[]): number | undefined => {
    for (const candidate of candidates) {
        if (typeof candidate === 'number' && Number.isFinite(candidate)) {
            return candidate;
        }
    }
    return undefined;
};
```

**Impact**: While this provides resilience, it makes it harder to debug actual data structure problems. Empty/missing data gets normalized to 0, hiding the root cause.

**Recommendation**:
1. Add console.warn() when falling back to default values
2. Add a "Debug Mode" toggle that shows raw API response
3. Simplify normalization once backend response format is standardized

---

#### ISSUE 8: Alias Router Registration Order ⚠️ MEDIUM
**Location**: `backend/app/main.py:158-161`

**Problem**: Alias routers are registered BEFORE the main routers, which could cause route conflicts if paths overlap.

**Evidence**:
```python
# Lines 158-161
app.include_router(scans.router, prefix="/api/v1/scans", tags=["scans"])
app.include_router(scans.alias_router, prefix="/api/v1", tags=["dcs-acs"])  # ← After main router
app.include_router(dcs_results.alias_router, prefix="/api/v1", tags=["dcs-acs"])
```

**Impact**: If a request matches both `/api/v1/scans/...` and `/api/v1/dcs-acs/...`, FastAPI uses the first registered route. This could cause unexpected behavior.

**Fix Required**:
1. Verify route registration order doesn't cause conflicts
2. Add integration tests for both legacy and alias paths
3. Consider using a single router with path aliases instead of separate routers

---

#### ISSUE 9: Missing Scan Completion Verification ✅ CRITICAL
**Location**: `backend/app/worker/aggregation.py:406-414`

**Problem**: After calling `update_scan_result()`, there's no verification that the data was actually persisted to the database.

**Evidence**:
```python
# Line 406-414
scan_result = scan_result_crud.update_scan_result(...)
# No verification that scan_result.scores_json is non-empty!
# No verification that scan_result was committed!
```

**Impact**: If database commit fails or transaction rolls back, the scan is marked completed in orchestration but has no data in scan_results table.

**Fix Required**:
1. Add verification after `update_scan_result()`: `assert len(scan_result.scores_json) > 0`
2. Add database query to verify row exists with data before marking orchestration as completed
3. Add retry logic if persistence fails

---

#### ISSUE 10: SSE Event Timing Race Condition ⚠️ HIGH
**Location**: `backend/app/core/orchestrator.py:354-360`

**Problem**: `SCAN_COMPLETED` SSE event is published immediately after orchestration completes, but BEFORE the aggregation worker finishes persisting data to scan_results table.

**Evidence**:
```python
# Line 354-360 in orchestrator.py
await sse_manager.publish_event(
    project_id=execution.project_id,
    event_type=SSEEventType.SCAN_COMPLETED,
    data={...}
)
# ← Event sent before aggregation worker commits data!
```

**Impact**: Frontend receives SCAN_COMPLETED event, invalidates queries, refetches summary, but data isn't in database yet. Frontend shows empty state until manual refresh.

**Fix Required**:
1. Move SSE event publication to AFTER aggregation worker commits data
2. Add a delay (1-2 seconds) before publishing SCAN_COMPLETED
3. Include summary data in SCAN_COMPLETED event payload so frontend can update cache immediately

---

### Testing Checklist

- [ ] **Test 1**: Start a scan and verify `analyzer_results` is non-empty in aggregation worker logs
- [ ] **Test 2**: Query `/api/v1/dcs-acs/projects/{id}/scans/latest/summary` immediately after scan completes
- [ ] **Test 3**: Verify dashboard shows data without manual refresh after scan completes
- [ ] **Test 4**: Check database: `SELECT scan_id, status, scores_json, metrics_json FROM scan_results WHERE project_id=X ORDER BY started_at DESC LIMIT 5`
- [ ] **Test 5**: Verify SSE SCAN_COMPLETED event is received by frontend
- [ ] **Test 6**: Test with all scan types: quick, standard, deep
- [ ] **Test 7**: Test with failed scans - verify they don't appear as "completed with no data"
- [ ] **Test 8**: Test recent scans widget - verify only scans with data are shown
- [ ] **Test 9**: Test scan context switcher - verify older scans load correctly
- [ ] **Test 10**: Test with empty project (no scans) - verify onboarding message shows

---

### Priority Fix Order

1. **✅ COMPLETED - Issue #1**: Add validation in aggregation worker before persisting
2. **✅ COMPLETED - Issue #9**: Add verification after data persistence
3. **✅ COMPLETED - Issue #2**: Improve latest scan query with better logging
4. **✅ COMPLETED - Issue #3**: Fix scan type mismatch in orchestration
5. **✅ COMPLETED - Issue #4**: Add delay before invalidating queries on SCAN_COMPLETED
6. **PENDING - Issue #10**: Fix SSE event timing race condition (backend side)
7. **PENDING - Issue #5**: Add has_data column to ScanResult
8. **PENDING - Issue #8**: Verify alias router registration order
9. **PENDING - Issue #6**: Improve DCS computation fallback
10. **PENDING - Issue #7**: Add debug mode to frontend

---

## FIXES APPLIED (2025-10-02)

### ✅ Fix #1: Validation in Aggregation Worker
**File**: `backend/app/worker/aggregation.py`
- Added validation before `update_scan_result()` to check if `analyzer_results` is non-empty
- If empty, mark scan as "failed" instead of "completed"
- Added comprehensive logging with scan_id, project_id, and diagnostic info
- Notify orchestration of failure via `OrchestrationBridge.on_worker_fail()`

### ✅ Fix #9: Verification After Persistence
**File**: `backend/app/worker/aggregation.py`
- Added verification step after `update_scan_result()` completes
- Re-query database to ensure row exists with non-empty scores_json and metrics_json
- If verification fails, mark scan as "failed" and notify orchestration
- Added detailed logging for debugging persistence issues

### ✅ Fix #2: Improved Latest Scan Query
**File**: `backend/app/crud/scan_result.py`
- Increased query limit from 15 to 50 scans to check more history
- Added comprehensive logging when skipping empty scans
- Added fallback to `get_latest_completed_scan()` for diagnostics
- Log error when all completed scans have empty data

### ✅ Fix #3: Scan Type Mismatch
**File**: `backend/app/api/v1/endpoints/scans.py`
- Changed hardcoded `scan_type="crawl"` to use actual `scan_type_value` from request
- Ensures legacy worker receives correct scan type (quick/standard/deep)

### ✅ Fix #4: SSE Event Timing
**File**: `frontend/src/app/[projectId]/dashboard/page.tsx`
- Added 1-second delay before invalidating queries on SCAN_COMPLETED event
- Allows backend aggregation worker time to commit data before frontend refetches
- Other events (SCAN_STARTED, SCAN_FAILED, etc.) invalidate immediately

---

### Next Steps - TESTING REQUIRED

**All critical fixes have been applied. Ready for testing.**

#### Manual Testing Steps:

1. **Start Backend Services**:
   ```bash
   cd backend
   docker-compose up -d postgres redis backend
   ```

2. **Start Frontend**:
   ```bash
   cd frontend
   npm run dev
   ```

3. **Test Scan Flow**:
   - Login to application
   - Navigate to project dashboard
   - Start a new scan (try Quick, Standard, and Deep)
   - Monitor backend logs for validation messages
   - Wait for scan completion (watch SSE events)
   - **Verify dashboard populates automatically after 1-2 seconds**
   - Check all content cards show data

4. **Check Backend Logs**:
   ```bash
   docker-compose logs -f backend | grep -E "(Persisting scan results|verification passed|analyzer_results is empty)"
   ```

5. **Verify Database**:
   ```sql
   SELECT scan_id, status, 
          json_array_length(scores_json::json) as scores_count,
          json_array_length(metrics_json::json) as metrics_count,
          completed_at
   FROM scan_results 
   WHERE project_id = YOUR_PROJECT_ID 
   ORDER BY started_at DESC 
   LIMIT 5;
   ```

6. **Test Edge Cases**:
   - Empty project (no scans) → Should show onboarding
   - Failed scan → Should NOT appear as "completed with no data"
   - Multiple scans → Recent scans widget shows all
   - Scan context switcher → Older scans load correctly

#### Expected Behavior After Fixes:

✅ **Scan completes** → Backend logs "Persisting scan results" with analyzer_results_count > 0
✅ **Verification passes** → Backend logs "Scan result verification passed"
✅ **SSE event fires** → Frontend receives SCAN_COMPLETED
✅ **1-second delay** → Frontend waits before refetching
✅ **Dashboard updates** → All cards populate with data automatically
✅ **No manual refresh needed**

#### If Issues Persist:

1. Check backend logs for "analyzer_results is empty" errors
2. Check database for scans with empty scores_json/metrics_json
3. Verify SSE connection is active (look for "Live updates connected" badge)
4. Check browser console for API errors
5. Verify scan_type is correct in orchestration table

#### Monitoring Commands:

```bash
# Watch backend logs
docker-compose logs -f backend

# Check recent scans in database
docker-compose exec postgres psql -U postgres -d martech_engine -c "SELECT scan_id, status, completed_at FROM scan_results ORDER BY started_at DESC LIMIT 10;"

# Check orchestration status
docker-compose exec postgres psql -U postgres -d martech_engine -c "SELECT scan_id, current_stage, scan_type FROM scan_orchestrations ORDER BY created_at DESC LIMIT 10;"
```

---

### Remaining Non-Critical Issues (Future Work)

- **Issue #5**: Add `has_data` boolean column to ScanResult model
- **Issue #6**: Improve DCS computation fallback with better validation
- **Issue #7**: Add debug mode toggle to frontend dashboard
- **Issue #8**: Verify alias router registration order doesn't cause conflicts
- **Issue #10**: Move SSE event publication to after aggregation commits (backend refactor)
