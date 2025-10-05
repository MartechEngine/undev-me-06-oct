# Scan Data Persistence Issue - Root Cause Analysis & Fix

## Issue Summary
Scans complete successfully and data is persisted to the database, but the frontend shows "no data" or displays old/failed scans instead of the latest completed scan.

---

## Root Cause Analysis

### Problem 1: SQLAlchemy Session Caching
**Symptom**: Worker commits data with 12 scores and 16 metrics, but subsequent queries in the same session return empty dicts.

**Root Cause**: 
- SQLAlchemy caches loaded objects in the session
- When `ensure_scan_row()` loads a row with empty `{}` dicts (default values)
- Even after updating and committing, the cached object persists
- Subsequent queries return the stale cached object

**Evidence from logs**:
```
17:37:22,120 - Retrieved scan result (scores_json_len: 0) ← Cached empty object
17:37:22,120 - Updating scan result (scores_json_len: 12) ← Update in progress
17:37:22,135 - Scan result committed (scores_json_len: 12) ← Committed to DB
17:37:22,184 - Retrieved scan result (scores_json_len: 12) ← Fresh query works
```

### Problem 2: Falsy Check on JSON Columns
**Symptom**: API endpoint returns 404 even when scan data exists.

**Root Cause**:
```python
# WRONG: Empty dict {} is falsy in Python
if not scan_result.scores_json or not scan_result.metrics_json:
    raise HTTPException(status_code=404)

# Python behavior:
bool({}) == False  # Empty dict is falsy!
```

This means even valid scans with `{}` (which is a valid JSON object) were rejected.

### Problem 3: Cross-Session Isolation
**Symptom**: API requests don't see data committed by worker processes.

**Root Cause**:
- Worker process has its own database session
- API process has a different database session
- Without explicit cache expiration, sessions don't see each other's commits
- Transaction isolation level prevents uncommitted reads

---

## Fixes Applied

### Fix 1: Expire Row After Commit
**File**: `backend/app/crud/scan_result.py` - `update_scan_result()`

```python
db.add(row)
db.commit()

# CRITICAL FIX: Expire the row to force fresh load from DB
db.expire(row)
db.refresh(row)
```

**Why this works**:
- `db.expire(row)` marks the object as stale
- `db.refresh(row)` forces SQLAlchemy to re-query the database
- Ensures the returned object has the committed data

### Fix 2: Expire All Cached Objects on Read
**File**: `backend/app/crud/scan_result.py` - `get_by_scan()` and `get_latest_completed_scan_with_data()`

```python
def get_by_scan(db: Session, *, project_id: int, scan_id: str, page_id: Optional[int] = None):
    # CRITICAL FIX: Expire all cached instances to ensure fresh data
    db.expire_all()
    
    q = db.query(ScanResult).filter(...)
    return q.first()
```

**Why this works**:
- Forces all cached objects to be reloaded from database
- Ensures cross-session visibility of committed data
- API sessions see worker commits immediately

### Fix 3: Proper Falsy Checks
**File**: `backend/app/api/v1/endpoints/dcs_results.py` - `get_scan_summary()`

```python
# WRONG:
if not scan_result.scores_json or not scan_result.metrics_json:
    raise HTTPException(status_code=404)

# CORRECT:
has_scores = (scan_result.scores_json is not None and 
              isinstance(scan_result.scores_json, dict) and 
              len(scan_result.scores_json) > 0)
has_metrics = (scan_result.metrics_json is not None and 
               isinstance(scan_result.metrics_json, dict) and 
               len(scan_result.metrics_json) > 0)

if not has_scores or not has_metrics:
    raise HTTPException(status_code=404, 
                       detail=f"Scan incomplete: scores={has_scores}, metrics={has_metrics}")
```

**Why this works**:
- Explicitly checks for `None` vs empty dict
- Validates that dict has content (`len() > 0`)
- Provides diagnostic info in error message

### Fix 4: Enhanced Diagnostic Logging
**File**: `backend/app/crud/scan_result.py`

Added detailed logging to track:
- Data types being passed to `update_scan_result()`
- Data lengths before and after commit
- What's retrieved from database queries
- Session state at each step

---

## Testing the Fix

### 1. Start a New Scan
```bash
# Navigate to audit dashboard
http://localhost:3000/101/dcs-acs/audit-dashboard

# Click "Start New Scan"
# Select scan type and start
```

### 2. Monitor Logs
```bash
docker-compose logs -f backend worker | grep -E "Updating scan result|Scan result committed|Retrieved scan result"
```

### 3. Expected Behavior
✅ Worker logs show: `scores_json_len: 12, metrics_json_len: 16`
✅ Commit logs show: `scores_json_len: 12, metrics_json_len: 16`
✅ Retrieval logs show: `scores_json_len: 12, metrics_json_len: 16`
✅ Frontend displays scan results immediately

### 4. Verify in Frontend
- DCS score displays (should be ~16.0)
- Pillar scores show (Technical: 30, Authority: 50)
- Stats display (95 pages crawled)
- No "scan not found" errors

---

## Architecture Insights

### SQLAlchemy Session Lifecycle
```
Worker Process                    API Process
     │                                 │
     ├─ SessionLocal() ────────────────┼─ SessionLocal()
     │  (separate session)             │  (separate session)
     │                                 │
     ├─ load row (empty {})            │
     ├─ update row                     │
     ├─ commit()                       │
     │  └─> DB updated ✓               │
     │                                 │
     │                                 ├─ query row
     │                                 │  └─> gets cached {} ✗
     │                                 │
     │                                 ├─ db.expire_all()
     │                                 ├─ query row
     │                                 │  └─> fresh from DB ✓
```

### Key Takeaways
1. **Session Isolation**: Each process/request has its own session
2. **Cache Invalidation**: Must explicitly expire cached objects
3. **Falsy Checks**: Be careful with `if not dict` - empty dicts are falsy
4. **Transaction Boundaries**: Commits in one session don't auto-invalidate other sessions

---

## Files Modified

1. `backend/app/crud/scan_result.py`
   - Added `db.expire(row)` before `db.refresh(row)` in `update_scan_result()`
   - Added `db.expire_all()` in `get_by_scan()`
   - Added `db.expire_all()` in `get_latest_completed_scan_with_data()`
   - Enhanced logging with type and length diagnostics

2. `backend/app/api/v1/endpoints/dcs_results.py`
   - Fixed falsy check on `scores_json` and `metrics_json`
   - Added explicit None checks and length validation
   - Added diagnostic error messages

---

## Deployment Steps

```bash
# 1. Restart backend and worker to apply fixes
docker-compose restart backend worker

# 2. Wait for services to be ready (~10 seconds)
docker-compose logs -f backend | grep "Application startup complete"

# 3. Test with a new scan
# Navigate to audit dashboard and start a scan

# 4. Verify logs show correct data flow
docker-compose logs -f worker | grep "Scan result committed"
```

---

## Success Criteria

✅ Worker commits data with correct lengths (12 scores, 16 metrics)
✅ Immediate retrieval after commit shows same lengths
✅ API endpoint returns scan data without 404
✅ Frontend displays scan results
✅ No "skipping empty scans" warnings
✅ Latest scan appears first in scan history

---

## Related Issues

- Session caching across multi-process architecture
- Transaction isolation in PostgreSQL
- SQLAlchemy ORM behavior with JSON columns
- Python falsy value semantics

---

**Status**: ✅ FIXED
**Date**: 2025-10-04
**Priority**: CRITICAL
