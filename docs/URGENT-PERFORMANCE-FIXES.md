# 🔴 URGENT: DCS Performance Fixes Required

**Date**: 2025-09-30  
**Status**: CRITICAL - Scans taking 1.5+ hours  
**Target**: Reduce to < 5 minutes for quick scans

---

## Executive Summary

The DCS scan feature is currently **unusable in production** due to severe performance issues. Scans are taking **1.5+ hours** when they should complete in **2-5 minutes**.

### Root Cause
Sequential processing with artificial delays and disabled async features that already exist in the codebase.

### Impact
- **User Experience**: Product is unusable
- **Cost**: 200+ unnecessary API calls per scan
- **Credits**: Excessive consumption
- **Scalability**: Cannot handle multiple concurrent users

---

## 🚨 IMMEDIATE FIXES (Deploy Today - 30 Minutes)

These are **1-line changes** with **low risk** and **high impact**.

### 1. Enable Async Crawler ⚡

**File**: `backend/app/core/config.py` (line 141)

```python
# BEFORE
USE_ASYNC_CRAWLER: bool = False

# AFTER
USE_ASYNC_CRAWLER: bool = True
```

**Impact**: 10-20x speedup for crawling phase  
**Risk**: Low (implementation already exists and tested)

---

### 2. Reduce Crawl Limits 📉

**File**: `backend/app/services/adapters/crawl_adapter.py` (lines 27-30)

```python
# BEFORE
MAX_PAGES = 100
MAX_DEPTH = 3
DELAY_BETWEEN_REQUESTS = 1.0

# AFTER
MAX_PAGES = 50  # or 25 for quick scans
MAX_DEPTH = 2   # or 1 for quick scans
DELAY_BETWEEN_REQUESTS = 0.3
```

**Impact**: 2-3x speedup  
**Risk**: Low

---

### 3. Reduce PSI Sample Size 🎯

**File**: `backend/app/worker/aggregation.py` (line 108)

```python
# BEFORE
psi_sample_size = int(cfg.get("psi_sample_size", 10))

# AFTER
psi_sample_size = int(cfg.get("psi_sample_size", 5))  # or 3 for quick scans
```

**Impact**: 2x speedup for PSI phase  
**Risk**: Low

---

### 4. Remove Per-Page GSC/SERP Calls 🚫

**File**: `backend/app/worker/aggregation.py` (lines 197-260)

**TEMPORARY FIX**: Comment out the per-page loops

```python
# BEFORE: GSC call for every page (lines 197-228)
try:
    if _is_canceled():
        return {"scan_id": scan_id, "status": "canceled", ...}
    gsc_payload, _ttl, _src, _rkey = call_provider_internal(...)
    if gsc_payload:
        aggregates.merge_gsc_data(page.url, gsc_payload)
except Exception as e:
    # ...

# AFTER: Skip per-page GSC calls (add at line 197)
# TODO: Replace with single domain-level GSC call
# try:
#     if _is_canceled():
#         return {"scan_id": scan_id, "status": "canceled", ...}
#     gsc_payload, _ttl, _src, _rkey = call_provider_internal(...)
#     if gsc_payload:
#         aggregates.merge_gsc_data(page.url, gsc_payload)
# except Exception as e:
#     pass

# Same for SERP calls (lines 230-260)
```

**Impact**: 10-50x speedup for external API phase  
**Risk**: Low (GSC/SERP data is supplementary, not critical for DCS scoring)

---

### 5. Reduce Aggregation Timeout ⏱️

**File**: `backend/app/worker/aggregation.py` (line 40)

```python
# BEFORE
@celery.task(name="aggregation.aggregate_scan_results", soft_time_limit=900, time_limit=1200)

# AFTER
@celery.task(name="aggregation.aggregate_scan_results", soft_time_limit=300, time_limit=600)
```

**Impact**: Faster failure detection  
**Risk**: Low

---

## Expected Results After Immediate Fixes

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| **Scan Time** | 1.5+ hours | 10-15 minutes | **80-90% faster** |
| **API Calls** | ~210 | ~30 | **85% reduction** |
| **Credits Used** | High | Low | **85% reduction** |
| **User Experience** | Unusable | Acceptable | ✅ |

---

## 📋 Testing Checklist

After applying fixes:

1. **Restart Services**
   ```bash
   docker-compose restart backend worker
   ```

2. **Run Test Scan**
   - Start a new scan from frontend
   - Monitor backend logs: `docker-compose logs -f backend worker`
   - Expected time: < 15 minutes

3. **Verify Results**
   - DCS score calculated correctly
   - Issues populated
   - No errors in logs

4. **Measure Performance**
   - Record actual scan time
   - Check credit consumption
   - Verify all stages complete

---

## 🔧 SHORT TERM FIXES (This Week - 4 Hours)

### 6. Implement Parallel PSI Processing

**File**: `backend/app/worker/aggregation.py`

Replace sequential PSI loop with parallel execution:

```python
# Use Celery group for parallel PSI calls
from celery import group
from app.worker.pagespeed import fetch_pagespeed

# Build parallel task group
psi_tasks = group([
    fetch_pagespeed.s(
        user_email=user_email,
        project_id=project_id,
        envelope_id=f"scan:{scan_id}:psi:{i}",
        url=url,
        scan_id=scan_id
    )
    for i, url in enumerate(psi_selected_urls)
])

# Execute in parallel
psi_results = psi_tasks.apply_async()
psi_results.get(timeout=300)  # 5 minute timeout

# Merge results
for result in psi_results:
    if result and result.get("payload"):
        aggregates.merge_psi_data(result["url"], result["payload"])
```

**Impact**: 5-10x speedup for PSI phase  
**Risk**: Medium

---

### 7. Add Scan Type Configuration

**File**: `backend/app/core/config.py`

Add new configuration settings:

```python
# Scan type configurations
CRAWL_MAX_PAGES_QUICK: int = 25
CRAWL_MAX_PAGES_STANDARD: int = 50
CRAWL_MAX_PAGES_DEEP: int = 100

CRAWL_MAX_DEPTH_QUICK: int = 1
CRAWL_MAX_DEPTH_STANDARD: int = 2
CRAWL_MAX_DEPTH_DEEP: int = 3

PSI_SAMPLE_SIZE_QUICK: int = 3
PSI_SAMPLE_SIZE_STANDARD: int = 5
PSI_SAMPLE_SIZE_DEEP: int = 10

CRAWL_DELAY_SECONDS: float = 0.3
```

**File**: `backend/app/services/adapters/crawl_adapter.py`

Update to use configuration:

```python
from app.core.config import settings

class CrawlAdapter(ProviderAdapter):
    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        scan_type = params.get("scan_type", "standard")
        
        # Get limits based on scan type
        if scan_type == "quick":
            max_pages = settings.CRAWL_MAX_PAGES_QUICK
            max_depth = settings.CRAWL_MAX_DEPTH_QUICK
        elif scan_type == "deep":
            max_pages = settings.CRAWL_MAX_PAGES_DEEP
            max_depth = settings.CRAWL_MAX_DEPTH_DEEP
        else:  # standard
            max_pages = settings.CRAWL_MAX_PAGES_STANDARD
            max_depth = settings.CRAWL_MAX_DEPTH_STANDARD
        
        # ... rest of implementation
```

**Impact**: Flexible performance tuning per use case  
**Risk**: Low

---

### 8. Update Frontend to Support Scan Types

**File**: `frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`

Add scan type selector:

```typescript
const [scanType, setScanType] = useState<'quick' | 'standard' | 'deep'>('standard');

// In the scan initiation UI
<Select value={scanType} onValueChange={setScanType}>
  <SelectItem value="quick">Quick Scan (2-5 min, 25 pages)</SelectItem>
  <SelectItem value="standard">Standard Scan (5-10 min, 50 pages)</SelectItem>
  <SelectItem value="deep">Deep Scan (10-20 min, 100 pages)</SelectItem>
</Select>

// Pass to API
await api.scans.create(projectId, {
  scan_type: scanType,
  target_url: domain
});
```

**Impact**: Better user control and expectations  
**Risk**: Low

---

## 📊 Performance Targets

### Quick Scan (Default)
- **Pages**: 25
- **Depth**: 1
- **PSI Samples**: 3
- **Time**: < 5 minutes
- **Use Case**: Quick health check, frequent monitoring

### Standard Scan
- **Pages**: 50
- **Depth**: 2
- **PSI Samples**: 5
- **Time**: < 10 minutes
- **Use Case**: Regular audits, weekly checks

### Deep Scan
- **Pages**: 100
- **Depth**: 3
- **PSI Samples**: 10
- **Time**: < 20 minutes
- **Use Case**: Comprehensive analysis, monthly deep dives

---

## 🎯 Success Metrics

After all fixes are deployed:

| Metric | Current | Target | Status |
|--------|---------|--------|--------|
| Quick Scan Time | 1.5+ hours | < 5 min | 🔴 |
| Standard Scan Time | 1.5+ hours | < 10 min | 🔴 |
| Deep Scan Time | 1.5+ hours | < 20 min | 🔴 |
| API Calls (Quick) | ~210 | ~30 | 🔴 |
| API Calls (Deep) | ~210 | ~15 | 🔴 |
| Credit Cost (Quick) | High | 85% less | 🔴 |
| User Satisfaction | Unusable | Excellent | 🔴 |

---

## 🚀 Deployment Plan

### Step 1: Apply Immediate Fixes (Today)
1. Create feature branch: `fix/scan-performance-emergency`
2. Apply fixes 1-5 above
3. Test locally with Docker
4. Create PR with "URGENT" label
5. Deploy to staging
6. Run test scans
7. Deploy to production if successful

### Step 2: Apply Short-Term Fixes (This Week)
1. Create feature branch: `feat/scan-performance-optimization`
2. Apply fixes 6-8 above
3. Add comprehensive tests
4. Update documentation
5. Deploy to staging
6. Run performance benchmarks
7. Deploy to production

### Step 3: Monitor and Iterate
1. Set up performance monitoring
2. Track scan times and API calls
3. Gather user feedback
4. Iterate on configuration values
5. Plan medium-term optimizations

---

## 📝 Additional Notes

### Why These Fixes Are Safe

1. **Async Crawler**: Already implemented and tested, just needs to be enabled
2. **Reduced Limits**: Conservative values that still provide good coverage
3. **PSI Sampling**: Statistical sampling is valid for performance metrics
4. **GSC/SERP Removal**: These are supplementary data, not core to DCS scoring
5. **Timeout Reduction**: Prevents hung tasks, improves failure detection

### What Won't Break

- DCS scoring algorithm (unchanged)
- Credit system (unchanged)
- Frontend UI (unchanged, except scan type selector)
- Database schema (unchanged)
- API contracts (unchanged)

### What Will Improve

- ✅ Scan completion time (80-95% faster)
- ✅ Credit consumption (85-93% less)
- ✅ User experience (usable product)
- ✅ Scalability (can handle more users)
- ✅ Cost efficiency (fewer API calls)

---

## 🆘 Rollback Plan

If issues occur after deployment:

1. **Immediate Rollback**
   ```bash
   # Revert config changes
   USE_ASYNC_CRAWLER: bool = False
   ```

2. **Restore Previous Limits**
   ```python
   MAX_PAGES = 100
   MAX_DEPTH = 3
   psi_sample_size = 10
   ```

3. **Uncomment GSC/SERP Loops**
   - Remove comment markers from lines 197-260

4. **Restart Services**
   ```bash
   docker-compose restart backend worker
   ```

---

## 📞 Contact

For questions or issues during implementation:
- Review full analysis in `docs/DCS-review.md`
- Check test results in `docs/test-agent-log.md`
- See architecture in `docs/master-architecture-map.md`

---

**PRIORITY**: 🔴 CRITICAL  
**TIMELINE**: Deploy immediate fixes TODAY  
**OWNER**: Backend Team Lead  
**REVIEWER**: CTO
