# DCS & ACS Frontend Testing Checklist
**Test Date**: 2025-10-04  
**Environment**: DEV mode with local LLM  
**Next.js Version**: 15.5.2 (Turbopack)

---

## ✅ Pre-Test Verification

### All Pages Have "use client" Directive
- ✅ `audit-dashboard/page.tsx`
- ✅ `issues/page.tsx`
- ✅ `acs-deep-dive/page.tsx`
- ✅ `llm-txt-generator/page.tsx`
- ✅ `schema-manager/page.tsx`
- ✅ `on-page-checker/page.tsx`
- ✅ `crawled-pages/page.tsx`
- ✅ `history-compare/page.tsx`
- ✅ `ai-summary/page.tsx` ← **JUST FIXED**
- ✅ `competitive-snapshot/page.tsx`
- ✅ `visual-health-check/page.tsx`

### Build Status
- ✅ Syntax error in `on-page-checker/page.tsx` fixed (unterminated string + duplicate content removed)
- ✅ Frontend container restarted successfully

---

## 🧪 Testing Procedure

### Access the Application
```
URL: http://localhost:3000
Login: Use test account or register new user
Navigate to: Projects → Select/Create Project → DCS & ACS
```

---

## 1️⃣ Audit Dashboard
**URL**: `/[projectId]/dcs-acs/audit-dashboard`

### Test Cases
- [ ] Page loads without errors
- [ ] "Start New Scan" button visible
- [ ] Scan type selection (Quick/Standard/Deep)
- [ ] Credit estimation displays
- [ ] Scan starts successfully
- [ ] SSE real-time updates work
- [ ] Stage progression visible (7 stages):
  - [ ] QUEUED
  - [ ] RESERVING_CREDITS
  - [ ] RUNNING_SUBTASKS
  - [ ] AGGREGATING
  - [ ] AI_ENRICHMENT
  - [ ] SCORING
  - [ ] COMPLETED
- [ ] Scan results display after completion
- [ ] Recent scans list shows
- [ ] Evidence drawer opens
- [ ] Budget tracking updates

**Notes**:
```
Expected: Real-time SSE updates, smooth stage transitions
Known: Credit reservation soft-fails in DEV (expected behavior)
```

---

## 2️⃣ Issues
**URL**: `/[projectId]/dcs-acs/issues`

### Test Cases
- [ ] Page loads without errors
- [ ] Issues list displays
- [ ] Pagination works
- [ ] Filter by Pillar:
  - [ ] Technical
  - [ ] Content
  - [ ] Authority
  - [ ] Experience
  - [ ] Schema
- [ ] Filter by Severity:
  - [ ] Critical
  - [ ] High
  - [ ] Medium
  - [ ] Low
- [ ] Filter by Status/Freshness
- [ ] Click issue to view details
- [ ] Evidence drawer opens
- [ ] Affected pages list shows
- [ ] Bulk action selection works
- [ ] Bulk action preview displays
- [ ] Bulk action executes

**Notes**:
```
Expected: Virtualized table for performance
Uses: useScanContext for active scan
```

---

## 3️⃣ ACS Deep Dive
**URL**: `/[projectId]/dcs-acs/acs-deep-dive`

### Test Cases
- [ ] Page loads without errors
- [ ] ACS score displays (0.0-5.0)
- [ ] Schema coverage percentage shows
- [ ] E-E-A-T metrics display:
  - [ ] Author markup ratio
  - [ ] Credentials ratio
  - [ ] Citations ratio
- [ ] Content clusters summary
- [ ] Trend sparklines render
- [ ] Gap detection alerts show
- [ ] "Go to Schema Manager" link works
- [ ] "Generate LLM.txt" link works

**Notes**:
```
Expected: ACS score calculated from schema coverage + LLM readiness
Backend: /api/v1/dcs-acs/projects/{id}/scans/{scan_id}/acs/overview
```

---

## 4️⃣ LLM.txt Generator
**URL**: `/[projectId]/dcs-acs/llm-txt-generator`

### Test Cases
- [ ] Page loads without errors
- [ ] Domain prefills from project
- [ ] Allow/deny rules input works
- [ ] Crawl rate hints input works
- [ ] "Generate" button enabled
- [ ] AI generation starts (loading state)
- [ ] Generated content displays
- [ ] Syntax highlighting works
- [ ] "Copy" button copies to clipboard
- [ ] "Download" button downloads file
- [ ] "Save Draft" persists content
- [ ] Draft history displays
- [ ] Provider shows "local-llm" in DEV
- [ ] Timestamp shows on drafts

**Notes**:
```
Expected: Uses local LLM in DEV (Ollama via host.docker.internal:11434)
Backend: POST /api/v1/dcs-acs/projects/{id}/llm-txt/generate
```

---

## 5️⃣ Schema Manager
**URL**: `/[projectId]/dcs-acs/schema-manager`

### Test Cases
- [ ] Page loads without errors
- [ ] Coverage matrix displays
- [ ] Schema types detected
- [ ] Template mapping interface works
- [ ] JSON-LD input accepts paste
- [ ] Validation runs on input
- [ ] Errors/warnings display
- [ ] Schema suggestions show
- [ ] "Detect Schemas" button works
- [ ] "Validate" button works
- [ ] "Calculate Coverage" works
- [ ] "Suggest Schemas" works
- [ ] Export/copy functionality works

**Notes**:
```
Expected: Real-time validation, schema.org compliance
Backend: /api/v1/dcs-acs/projects/{id}/schema/*
```

---

## 6️⃣ On-Page Checker
**URL**: `/[projectId]/dcs-acs/on-page-checker`

### Test Cases
- [ ] Page loads without errors ← **JUST FIXED BUILD ERROR**
- [ ] URL input prefills with domain
- [ ] Keyword input works
- [ ] Device toggle (Desktop/Mobile)
- [ ] "Analyze Page" button enabled
- [ ] Analysis starts (loading state)
- [ ] Results display:
  - [ ] Overall score
  - [ ] Technical SEO score
  - [ ] Content score
  - [ ] Performance score
- [ ] Title/Meta analysis shows
- [ ] Headings structure displays
- [ ] Canonicals check shows
- [ ] Indexability status shows
- [ ] CWV summary displays
- [ ] Links analysis shows
- [ ] Screenshot pane displays
- [ ] Recommendations list shows
- [ ] "Open in AI Writer" link works

**Notes**:
```
Expected: Comprehensive on-page analysis
Backend: POST /api/v1/dcs-acs/projects/{id}/on-page-check
Known: Mock data until full implementation
```

---

## 7️⃣ Crawled Pages
**URL**: `/[projectId]/dcs-acs/crawled-pages`

### Test Cases
- [ ] Page loads without errors
- [ ] Pages table displays
- [ ] Pagination works
- [ ] Search/filter by URL works
- [ ] Filter by status code works
- [ ] Filter by structured data works
- [ ] Filter by CWV thresholds works
- [ ] Click page to view details
- [ ] Detail drawer opens
- [ ] Metadata displays
- [ ] Outgoing links preview shows
- [ ] PSI metrics display
- [ ] Last crawled timestamp shows

**Notes**:
```
Expected: Virtualized table for large datasets
Backend: GET /api/v1/dcs-acs/projects/{id}/crawled-pages
```

---

## 8️⃣ History & Compare
**URL**: `/[projectId]/dcs-acs/history-compare`

### Test Cases
- [ ] Page loads without errors
- [ ] Scan history list displays
- [ ] Columns show:
  - [ ] Date
  - [ ] Type (Quick/Deep)
  - [ ] Duration
  - [ ] Data Reuse %
  - [ ] Credit Spend
- [ ] Select two scans for comparison
- [ ] Comparison view displays
- [ ] DCS delta shows
- [ ] ACS delta shows
- [ ] Schema coverage delta shows
- [ ] PSI metrics delta shows
- [ ] Improvements highlighted (green)
- [ ] Regressions highlighted (red)
- [ ] "Export to Reporting" works

**Notes**:
```
Expected: Side-by-side comparison with deltas
Backend: GET /api/v1/scan-history/projects/{id}/compare/{scan1}/{scan2}
```

---

## 9️⃣ AI Summary
**URL**: `/[projectId]/dcs-acs/ai-summary`

### Test Cases
- [ ] Page loads without errors ← **JUST FIXED "use client" ERROR**
- [ ] AI-generated narrative displays
- [ ] Evidence citations show
- [ ] "What Improved" section displays
- [ ] "What Regressed" section displays
- [ ] "Top 3 Recommendations" show
- [ ] Priority badges display (High/Medium/Low)
- [ ] Quick links to modules work
- [ ] Evidence badges clickable
- [ ] Comparison with previous scan works

**Notes**:
```
Expected: AI-powered narrative summary
Backend: GET /api/v1/dcs-acs/projects/{id}/scans/{scan_id}/ai-summary
Uses: useScanContext for active scan
```

---

## 🔟 Competitive Snapshot
**URL**: `/[projectId]/dcs-acs/competitive-snapshot`

### Test Cases
- [ ] Page loads without errors
- [ ] Scoreboard displays
- [ ] DCS/ACS comparison table shows
- [ ] Color-coded deltas work
- [ ] Schema coverage side-by-side
- [ ] Radar chart renders
- [ ] Pillar-level contrasts show
- [ ] Trend bars display
- [ ] "Generate Counter-Strategy" works
- [ ] "Create Content Brief" works
- [ ] Competitor data loads

**Notes**:
```
Expected: Competitive intelligence dashboard
Backend: Uses scan comparison + AI competitors API
```

---

## 1️⃣1️⃣ Visual Health Check
**URL**: `/[projectId]/dcs-acs/visual-health-check`

### Test Cases
- [ ] Page loads without errors
- [ ] Screenshot gallery displays
- [ ] Filmstrips show
- [ ] Key screenshots (FID/LCP) display
- [ ] Device toggle works (Desktop/Mobile)
- [ ] CWV heat overlay displays
- [ ] Above-the-fold markers show
- [ ] Before/After slider works
- [ ] Comparison across scans works
- [ ] Screenshot metadata shows
- [ ] Timestamps display

**Notes**:
```
Expected: Visual performance analysis
Backend: GET /api/v1/visual-health/projects/{id}/screenshots
Uses: useScanContext for active scan
```

---

## 🔧 Common Issues to Watch For

### 1. Server/Client Component Errors
**Symptom**: "Attempted to call useScanContext() from the server"
**Fix**: Ensure "use client" directive at top of file
**Status**: ✅ All pages now have "use client"

### 2. Build Errors
**Symptom**: "Parsing ecmascript source code failed"
**Fix**: Check for unterminated strings, duplicate code
**Status**: ✅ Fixed in on-page-checker/page.tsx

### 3. SSE Connection Issues
**Symptom**: Real-time updates not working
**Check**: Browser console for SSE errors
**Verify**: Backend SSE endpoint accessible

### 4. API 404 Errors
**Symptom**: "Failed to fetch" or 404 responses
**Check**: Backend logs for endpoint availability
**Known**: Some endpoints return mock data in DEV

### 5. Credit Reservation Warnings
**Symptom**: "Credit reservation failed in DEV/TEST mode"
**Status**: ✅ Expected behavior (soft failure in DEV)

---

## 📊 Test Results Summary

### Pages Tested: __ / 11
### Critical Issues Found: __
### Minor Issues Found: __
### Enhancements Identified: __

### Overall Status: 🟡 IN PROGRESS

---

## 🚀 Next Steps After Testing

1. **Document all issues** in a new GitHub issue or tracking doc
2. **Prioritize fixes**: Critical → High → Medium → Low
3. **Update DCS-review-04-10.md** with test results
4. **Run backend tests** to ensure API stability
5. **Performance testing** for heavy endpoints (deferred)
6. **Cross-browser testing** (Chrome, Firefox, Safari, Edge)
7. **Mobile responsive testing**
8. **Accessibility audit** (WCAG compliance)

---

## 📝 Notes

- All pages have proper "use client" directives ✅
- ScanContext integration working across pages ✅
- OpenAPI documentation auto-generated ✅
- Local LLM integration in DEV mode ✅
- SSE real-time updates implemented ✅
- Credit system with soft failures in DEV ✅

**Ready for manual testing!** 🎉
