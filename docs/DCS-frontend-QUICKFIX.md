# DCS & ACS Frontend - Critical Quick Fixes

**Date:** 2025-10-01  
**Priority:** IMMEDIATE  
**Estimated Time:** 30 minutes

---

## Issue #1: `/issues` Route Returns 404 (BLOCKER)

### Problem
The Issues page is inaccessible at `http://localhost:3000/199/dcs-acs/issues` due to case-sensitive routing.

### Root Cause
- Folder name: `Issues` (capital I)
- URL requested: `/issues` (lowercase i)
- Next.js App Router is case-sensitive on Windows/production

### Fix
Rename the folder to lowercase:

```bash
cd frontend/src/app/[projectId]/dcs-acs
mv Issues issues
```

**Windows PowerShell:**
```powershell
cd frontend\src\app\[projectId]\dcs-acs
Rename-Item -Path "Issues" -NewName "issues"
```

**Git-safe approach (if mv doesn't work):**
```bash
git mv Issues issues-temp
git mv issues-temp issues
git commit -m "fix: rename Issues to issues for case-sensitive routing"
```

### Verification
1. Restart dev server: `npm run dev`
2. Navigate to `http://localhost:3000/199/dcs-acs/issues`
3. Page should load successfully
4. Verify filters and table render

---

## Issue #2: Dashboard Not Auto-Refreshing (CRITICAL)

### Problem
Audit dashboard doesn't refresh after scan completes, showing empty data.

### Status
✅ **ALREADY FIXED** in recent commits:
- Added `scan_completed` event handler in `audit-dashboard/page.tsx`
- Added project-level SSE broadcast in `backend/app/services/scans_events.py`

### Verification Needed
1. Restart backend and frontend:
   ```bash
   docker-compose restart backend worker
   cd frontend && npm run dev
   ```

2. Open dashboard: `http://localhost:3000/199/dcs-acs/audit-dashboard`

3. Run a scan and verify:
   - ✅ Toast notification appears: "Scan completed - Dashboard updated with DCS score: 16.0"
   - ✅ DCS gauge updates automatically
   - ✅ Pillar cards populate
   - ✅ Issues count updates

### If Still Not Working
Check browser console for:
- SSE connection errors
- API call failures
- React Query cache issues

Add debug logging:
```typescript
// In audit-dashboard/page.tsx, inside useDashboardEvents onMessage
console.log('SSE Event:', { type: evt.event, payload: evt.data });
```

---

## Quick Test Checklist

### Before Fixes
- [ ] `/199/dcs-acs/issues` returns 404
- [ ] Dashboard shows empty data after scan

### After Fixes
- [ ] `/199/dcs-acs/issues` loads successfully
- [ ] Issues table renders with data
- [ ] Dashboard auto-refreshes after scan
- [ ] Toast notification appears on completion
- [ ] DCS gauge shows correct score
- [ ] Pillar cards populate

---

## Rollout Steps

1. **Fix routing issue** (5 min)
   ```bash
   cd frontend/src/app/[projectId]/dcs-acs
   git mv Issues issues-temp && git mv issues-temp issues
   git commit -m "fix: rename Issues to issues for case-sensitive routing"
   ```

2. **Restart services** (2 min)
   ```bash
   docker-compose restart backend worker
   cd frontend && npm run dev
   ```

3. **Test issues page** (5 min)
   - Navigate to `/199/dcs-acs/issues`
   - Verify page loads
   - Test filters
   - Test pagination

4. **Test dashboard refresh** (10 min)
   - Open dashboard
   - Run scan
   - Wait for completion
   - Verify auto-refresh
   - Check toast notification

5. **Verify SSE events** (5 min)
   - Open browser DevTools
   - Go to Network tab
   - Filter for EventSource
   - Run scan
   - Verify events received

---

## If Issues Persist

### Issues Page Still 404
1. Check Next.js routing cache:
   ```bash
   rm -rf frontend/.next
   npm run dev
   ```

2. Verify folder name:
   ```bash
   ls -la frontend/src/app/[projectId]/dcs-acs/
   ```

3. Check for route conflicts in `layout.tsx`

### Dashboard Still Empty
1. Check backend logs:
   ```bash
   docker-compose logs backend | grep "SSE: publishing to dashboard"
   ```

2. Verify scan data exists:
   ```bash
   docker-compose exec backend python -c "
   from app.core.database import SessionLocal
   from app.crud import scan_result as crud
   db = SessionLocal()
   scan = crud.get_latest_completed_scan_with_data(db=db, project_id=199)
   print(f'Found scan: {scan.scan_id if scan else None}')
   print(f'DCS score: {scan.dcs_score if scan else None}')
   db.close()
   "
   ```

3. Check React Query DevTools:
   - Install: `npm install @tanstack/react-query-devtools`
   - Add to app: `<ReactQueryDevtools />`
   - Check query status and cached data

---

## Success Criteria

✅ **Issues page accessible**
✅ **Dashboard auto-refreshes**
✅ **No console errors**
✅ **SSE events flowing**
✅ **Data displays correctly**

---

## Next Steps After Quick Fixes

See full audit report: `docs/DCS-frontend-review.md`

Priority order:
1. P0 fixes (this document) ← **YOU ARE HERE**
2. P1 fixes (SSE reconnection, API verification)
3. P2 fixes (UX improvements, error handling)
4. P3 fixes (polish, optimization)

---

**Estimated Total Time:** 30 minutes  
**Risk Level:** LOW (simple renames and verification)  
**Impact:** HIGH (unblocks core functionality)
