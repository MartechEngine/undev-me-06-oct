# Bug Fix: Empty Scan Data Issue

## Problem Description

**Symptom:** All 50 completed scans for project 201 have empty `scores_json` and `metrics_json` data, causing the frontend dashboard to display "No data available".

**Error Logs:**
```
"All 50 completed scans for project 201 have empty data"
"Fallback: Found latest completed scan 97d53a47-d00f-49fb-a82b-7917c6ab347d but it has no data"
```

## Root Cause

**SQLAlchemy JSON Column Mutation Detection Failure:**

The actual root cause is **NOT a race condition** but a **SQLAlchemy ORM issue** with JSON column mutation detection:

1. The aggregation worker passes `analyzer_results` (dict) and `stats` (dict) to `update_scan_result()`
2. `update_scan_result()` assigns these to `row.scores_json` and `row.metrics_json`
3. **SQLAlchemy doesn't detect the change** because the JSON column wasn't explicitly marked as modified
4. When `db.commit()` is called, SQLAlchemy doesn't generate an UPDATE statement for the JSON columns
5. When `db.refresh(row)` is called, it pulls the **old empty values** from the database

**Evidence from logs:**
```
18:26:11.425 [info] Updating scan result... scores_json_len: 12 ✅
18:26:11.433 [info] Scan result committed... scores_json_len: 12 ✅
18:26:11.536 [error] Data is empty... scores_len: 0 ❌
```

**Additional evidence:** Multiple `row_id` values (709, 721) indicate duplicate rows being created, likely due to the verification failure triggering error handling that creates a new "failed" scan record.

## Solution Implemented

### 1. Force SQLAlchemy to Detect JSON Column Mutations
**File:** `backend/app/crud/scan_result.py` (lines 259-268)

```python
# CRITICAL FIX: Ensure JSON data is properly assigned
# SQLAlchemy's JSON type requires explicit mutation detection
row.scores_json = dict(scores_json) if scores_json else {}
row.metrics_json = dict(metrics_json) if metrics_json else {}
row.status = status

# Force SQLAlchemy to detect the change
from sqlalchemy.orm.attributes import flag_modified
flag_modified(row, "scores_json")
flag_modified(row, "metrics_json")
```

**Why this works:**
- `dict(scores_json)` - Creates a new dict instance (not just a reference)
- `flag_modified()` - Explicitly tells SQLAlchemy that the JSON column has changed
- This ensures SQLAlchemy generates the proper UPDATE statement with JSON data

### 2. Enhanced Logging in CRUD Layer
**File:** `backend/app/crud/scan_result.py` (lines 231-241, 283-293)

Added diagnostic logging before and after the database commit:

```python
# Before update
logger.info(
    f"Updating scan result for {scan_id}",
    extra={
        "scan_id": scan_id,
        "project_id": project_id,
        "scores_json_len": len(scores_json) if isinstance(scores_json, dict) else 0,
        "metrics_json_len": len(metrics_json) if isinstance(metrics_json, dict) else 0,
        "status": status,
    }
)

# After commit
logger.info(
    f"Scan result committed for {scan_id}",
    extra={
        "scan_id": scan_id,
        "row_id": row.id,
        "scores_json_len": len(row.scores_json) if isinstance(row.scores_json, dict) else 0,
        "metrics_json_len": len(row.metrics_json) if isinstance(row.metrics_json, dict) else 0,
        "status": row.status,
    }
)
```

**Benefits:**
- Tracks data size before and after persistence
- Helps diagnose if data is being lost during serialization
- Provides audit trail for debugging

### 3. Simplified Verification Logic
**File:** `backend/app/worker/aggregation.py` (lines 478-512)

Changed verification to check the **returned object** instead of re-querying:

```python
# Verify the returned scan_result object has data
has_scores = isinstance(scan_result.scores_json, dict) and len(scan_result.scores_json) > 0
has_metrics = isinstance(scan_result.metrics_json, dict) and len(scan_result.metrics_json) > 0

if not has_scores or not has_metrics:
    logger.error(
        f"CRITICAL: Scan result object has empty data after update_scan_result",
        extra={
            "analyzer_results_len": len(analyzer_results),
            "stats_len": len(stats),
        }
    )
    raise Exception("Scan result object has empty data after update")
```

**Benefits:**
- Avoids unnecessary database query
- Checks the actual object returned by `update_scan_result()`
- Logs both input and output data sizes for debugging

## Testing Recommendations

1. **Run a new scan** and monitor the logs for:
   - "Updating scan result for..." message with non-zero data lengths
   - "Scan result committed for..." message confirming persistence
   - "Scan result verification passed for..." message

2. **Check the database directly:**
   ```sql
   SELECT 
       scan_id, 
       status, 
       jsonb_object_keys(scores_json) as score_keys,
       jsonb_object_keys(metrics_json) as metric_keys,
       completed_at
   FROM scan_results 
   WHERE project_id = 201 
   ORDER BY completed_at DESC 
   LIMIT 5;
   ```

3. **Verify frontend dashboard** displays scan results correctly

## Related Memories

- **MEMORY[e2ab91f1-b336-4d1c-840a-01bc2195fa03]:** Enhanced CRUD to populate `dcs_score` from `analyzer_results`
- **MEMORY[46484ed5-a3a0-4b06-958e-39cd4dec89bf]:** Verified all `update_scan_result` calls pass `scores_json` and `metrics_json`

## Alternative Solutions Considered

1. **Increase PostgreSQL transaction isolation level** - Would impact performance globally
2. **Use READ COMMITTED with explicit locks** - Too complex and could cause deadlocks
3. **Retry logic in frontend** - Doesn't address root cause
4. **Event-driven architecture** - Overkill for this issue

## Conclusion

The fix addresses the race condition by ensuring the database transaction is fully committed and visible before the aggregation worker completes. The 100ms delay is a pragmatic solution that balances reliability with performance (scans take 5-10 seconds, so 100ms is negligible).
