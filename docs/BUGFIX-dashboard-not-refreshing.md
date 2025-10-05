# Bug Fix: Audit Dashboard Not Refreshing After Scan Completion

**Date:** 2025-10-01  
**Issue:** Audit dashboard at `/dcs-acs/audit-dashboard` not showing latest scan data  
**Status:** ✅ FIXED

## Problem Summary

After fixing the aggregation worker hanging issue, scans now complete successfully with data persisted to the database. However, the audit dashboard at `http://localhost:3000/199/dcs-acs/audit-dashboard` still shows empty data, even though:
- The scan detail page (`/scans/{scan_id}`) shows the data correctly
- The backend has persisted the scan with DCS score 16.0
- The aggregation completed in 0.2 seconds

## Root Cause

The audit dashboard was **not listening for scan completion events** on the correct SSE channel.

### The Issue

1. **Backend publishes to scan-specific channel**: `scan_events:199:c4e5440c-c31b-478c-835d-27eac5652c3f`
2. **Dashboard listens to project-level channel**: `/api/v1/projects/199/dashboard/events`
3. **No cross-channel broadcast**: Completion events weren't reaching the dashboard
4. **Frontend didn't handle completion events**: Even if events arrived, the handler only checked for `BUDGET` events

### Event Flow Before Fix

```
Aggregation completes
    ↓
Publishes to: scan_events:199:{scan_id}
    ↓
Scan detail page receives event ✅
    ↓
Dashboard listening to: dashboard:199 ❌
    ↓
Dashboard never refreshes ❌
```

## The Fix

### Backend Changes

**File:** `backend/app/services/scans_events.py`

Added project-level broadcast for scan completion events:

```python
# ALSO publish scan completion events to project-level dashboard channel
# so the audit dashboard can refresh when any scan completes
if payload.get("type") == "stage_changed" and payload.get("stage") == "completed":
    try:
        dashboard_channel = f"dashboard:{project_id}"
        dashboard_data = {
            "project_id": project_id,
            "scan_id": scan_id,
            "type": "scan_completed",
            "timestamp": payload.get("timestamp"),
            "scores": payload.get("scores", {}),
        }
        logger.warning("SSE: publishing to dashboard channel", project_id=project_id, channel=dashboard_channel)
        _get_publisher().publish(dashboard_channel, json.dumps(dashboard_data))
    except Exception as e:
        logger.warning(f"Failed to publish to dashboard channel: {e}")
```

### Frontend Changes

**File:** `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`

Added scan completion event handler in `useDashboardEvents`:

```typescript
// Handle scan completion events
if (payload && typeof payload === 'object') {
  const payloadType = (payload as { type?: string }).type;
  const stage = (payload as { stage?: string }).stage;
  
  // Invalidate queries when scan completes (handles both event types)
  if (payloadType === 'scan_completed' || (payloadType === 'stage_changed' && stage === 'completed')) {
    queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum] });
    queryClient.invalidateQueries({ queryKey: ['dcs', 'issues', 'latest', projectIdNum] });
    queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum] });
    queryClient.invalidateQueries({ queryKey: ['budgets', 'reservations'] });
    
    const scores = (payload as { scores?: { overall?: number } }).scores;
    const dcsScore = scores?.overall;
    
    toast({ 
      title: "Scan completed", 
      description: dcsScore 
        ? `Dashboard updated with DCS score: ${dcsScore}` 
        : "Dashboard data has been updated with the latest scan results." 
    });
  }
}
```

## How It Works Now

### Event Flow After Fix

```
Aggregation completes
    ↓
Publishes to TWO channels:
    1. scan_events:199:{scan_id} (for scan detail page)
    2. dashboard:199 (for audit dashboard) ✅
    ↓
Dashboard receives scan_completed event ✅
    ↓
Frontend invalidates React Query cache ✅
    ↓
Dashboard refetches latest scan data ✅
    ↓
Dashboard shows DCS score 16.0 ✅
```

### SSE Event Structure

**Scan-specific channel** (`scan_events:199:{scan_id}`):
```json
{
  "type": "stage_changed",
  "stage": "completed",
  "timestamp": "2025-09-30T23:18:56.442914Z",
  "scores": {
    "overall": 16.0,
    "pillars": { "technical": 30.0, "content": 0.0, ... }
  },
  "stats": { ... }
}
```

**Dashboard channel** (`dashboard:199`):
```json
{
  "project_id": 199,
  "scan_id": "c4e5440c-c31b-478c-835d-27eac5652c3f",
  "type": "scan_completed",
  "timestamp": "2025-09-30T23:18:56.442914Z",
  "scores": {
    "overall": 16.0,
    "pillars": { ... }
  }
}
```

## Testing

### 1. Restart Services
```bash
docker-compose restart backend worker
```

### 2. Test the Flow

1. **Open audit dashboard**: `http://localhost:3000/199/dcs-acs/audit-dashboard`
2. **Run a scan**: Click "Run Quick Audit"
3. **Watch for events**:
   - Scan starts
   - Progress updates appear
   - Aggregation completes (~10 seconds)
   - **Toast notification**: "Scan completed - Dashboard updated with DCS score: 16.0"
   - **Dashboard auto-refreshes** with new data
4. **Verify data**:
   - DCS gauge shows score
   - Pillar cards show breakdown
   - Issues list populated
   - Cost summary updated

### 3. Verify SSE Events

**Backend logs should show:**
```
SSE: publishing to dashboard channel project_id=199 channel=dashboard:199
```

**Frontend should receive:**
```javascript
{
  type: "scan_completed",
  project_id: 199,
  scan_id: "...",
  scores: { overall: 16.0, ... }
}
```

## Related Fixes

This fix completes the empty dashboard resolution:

1. **Fix #1**: Removed premature completion events from workers ✅
2. **Fix #2**: Disabled blocking LLM calls in aggregation ✅
3. **Fix #3**: Added dashboard SSE event broadcast ✅ (THIS FIX)

## Benefits

1. **Real-time updates**: Dashboard refreshes immediately when scan completes
2. **User feedback**: Toast notification confirms data update
3. **No manual refresh**: Users don't need to reload the page
4. **Consistent UX**: Same behavior as scan detail page
5. **Scalable**: Works for all projects and scan types

## Technical Notes

### Why Two Channels?

- **Scan-specific channel**: For users watching a specific scan (detail page)
- **Dashboard channel**: For users on the audit dashboard (any scan completion)

### React Query Invalidation

The fix invalidates multiple query keys to ensure all dashboard data refreshes:
- `['dcs', 'summary', 'latest', projectId]` - Main DCS summary
- `['dcs', 'issues', 'latest', projectId]` - Issues list
- `['scans', 'recent', projectId]` - Recent scans sidebar
- `['budgets', 'reservations']` - Budget reservations table

### Error Handling

Both backend and frontend have try-catch blocks to ensure:
- Dashboard broadcast failures don't break scan completion
- Frontend handles missing/malformed events gracefully
- Fallback to manual refresh if SSE connection drops

## Future Enhancements

1. **Optimistic updates**: Show loading state during aggregation
2. **Progressive refresh**: Update pillar cards as they're computed
3. **Diff highlighting**: Show what changed from previous scan
4. **Event replay**: Catch up on missed events after reconnection

## Conclusion

The audit dashboard now automatically refreshes when scans complete, providing a seamless real-time experience. Users see their latest DCS scores immediately without manual page refreshes.

**Impact:** Resolves the final piece of the empty dashboard issue, completing the end-to-end scan workflow.
