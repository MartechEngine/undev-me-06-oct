# DCS & ACS Improvement Brainstorm

## Purpose & Scope
- **Objective**: Identify concrete, high‑impact opportunities to reduce scan time, improve reliability, and streamline the DCS/ACS pipeline without breaking existing UX or contracts.
- **Scope**: Backend orchestration, workers, crawler, scoring, SSE, caching/TTL, and credit/budget flows. This is a research/brainstorm document; no migrations or risky edits are performed here.

## Current Architecture Snapshot (code pointers)
- **Canonical Orchestrator (DB‑backed)**
  - `backend/app/core/canonical_orchestrator.py` → unified interface
  - `backend/app/services/scan_orchestration_service.py` → state machine workflow (7 stages), subtask planning, SSE, credit reservation
  - `backend/app/models/scan_orchestration.py` → `ScanOrchestration`, `ScanSubtask`, `ScanStageLog`, `ScanArtifact`
  - `backend/app/crud/scan_orchestration.py` → CRUD over orchestrations/subtasks/logs/artifacts
  - Notes: `_start_eligible_subtasks()`, `_aggregate_results()`, `_enrich_with_ai()`, `_calculate_scores()` are placeholders; stage transitions and SSE are wired.

- **Legacy Celery Orchestrator & Workers**
  - `backend/app/worker/orchestrator.py` → starts crawl → PSI (desktop/mobile) → GSC → SERP → schedules `aggregation.aggregate_scan_results`
  - `backend/app/worker/crawl.py` → calls gateway provider `crawl`, persists `CrawledPage` rows, HTML facts, discovers/enqueues sitemap URLs
  - `backend/app/worker/pagespeed.py` → calls gateway provider `psi`, enriches artifacts (screenshots/filmstrip), persists facts
  - `backend/app/worker/aggregation.py` → merges crawled pages + PSI + GSC + SERP, computes analyzer_results → `compute_dcs` and pillar scores
  - `backend/app/worker/celery.py` → worker wiring, Redis broker normalization

- **SSE and Events**
  - `backend/app/core/sse_manager.py` → canonical SSE bus, privacy redaction, heartbeats, cleanup
  - Workers currently use `app.services.scans_events.publish_scan_update` (legacy channel) for progress; canonical service emits via `sse_manager`.

- **Gateway & Adapters**
  - `backend/app/services/gateway_service.py` → provider calls with TTL, allowlist, budgets, single‑flight (see metrics)
  - `backend/app/services/adapters/crawl_adapter.py` → requests + BeautifulSoup crawler, robots, sitemap‑aware (sync)
  - `backend/app/services/adapters/psi_adapter.py` → PSI stub for tests; prod path via gateway/provider

- **Robots & Sitemaps**
  - `backend/app/services/robots.py` → robots.txt + sitemap discovery, Redis‑cached (1h), sitemap URL parsing and host‑binding

- **Scoring & Results API**
  - `backend/app/services/score_aggregation.py` → DCS compute (used by aggregation worker)
  - `backend/app/services/dcs_scoring_service.py` + `backend/app/config/dcs_rules.yaml` → catalog‑driven scoring service (alternative)
  - `backend/app/api/v1/endpoints/dcs_results.py` → summary, issues list/detail, chips, evidence, bulk actions (aliases under `/dcs-acs/*`)

## Crawler: What we use today
- **Implementation**: `CrawlAdapter` in `services/adapters/crawl_adapter.py`
  - **HTTP**: `requests.get` (sync), UA spoofed, gzip accepted, timeout 30s
  - **Politeness**: `DELAY_BETWEEN_REQUESTS = 1.0` seconds between requests
  - **Scope**: BFS with `MAX_DEPTH = 3`, `MAX_PAGES = 100`, limits 10 links per page expansion
  - **Parsing**: BeautifulSoup (`lxml`) for internal/external links, title, meta description, basic flags (`has_structured_data`, canonical, indexable)
  - **Robots**: stdlib `RobotFileParser`; adapter treats `robots_respected` but falls back to allow on errors
- **Worker flow**: `worker/crawl.fetch_crawl`
  - Calls gateway provider `crawl` → returns `pages`
  - For each page: upsert `CrawledPage`, persist HTML facts (if allowed + size), emit progress SSE, enqueue sitemap URLs and a bounded set of host URLs
  - Commits are frequent (per‑row), with retry on `IntegrityError`

## Where time is going (bottlenecks)
- **Sequential crawling**
  - `CrawlAdapter` is synchronous and sleeps 1s between requests → caps throughput to O(pages) seconds even before network latency.
- **PSI fan‑out per page**
  - `worker/aggregation.aggregate_scan_results` calls `gateway_service` PSI for each crawled page opportunistically. PSI (and Lighthouse under it) is expensive; doing it per page scales poorly.
- **DB write amplification**
  - `worker/crawl.py` performs per‑row upsert+commit for `CrawledPage` and evidence; this adds latency and increases lock contention.
- **Dual orchestrators**
  - Canonical DB‑backed service exists, but actual parallelism and dependency scheduling still happen in the legacy Celery flow. Missing `_start_eligible_subtasks()` prevents planned parallel runs.
- **SSE duplication**
  - Mixed use of `scans_events` and `sse_manager` → split telemetry paths and extra overhead.
- **Redundant upstream pulls**
  - Aggregation re‑calls providers without checking TTL/freshness in some loops (PSI/GSC/SERP per page/domain). Caching exists but call sites can be smarter.

## Quick Wins (low risk, high impact)
- **Sampling PSI pages**
  - Limit PSI calls to homepage + top N internal pages (e.g., 5–10), or stratified per section. Use `CrawledPage` link graph or sitemap priority to choose candidates.
  - Wire a scan config knob: `scan_config{"psi_sample_size": 10}` and surface in FE credit estimate.
- **Make conditional requests default where safe**
  - In `worker/crawl.py`, `_use_conditional` is toggled only when `force_refresh` and prior payload exists. Use TTL/freshness check by default to set conditional headers (Etag/If‑None‑Match) and short‑circuit costs.
- **Batch DB operations**
  - Accumulate `CrawledPage` upserts and evidence writes in batches (e.g., 50) and `commit()` once per batch. Prefer Postgres `ON CONFLICT ... DO UPDATE` via SQLAlchemy Core for speed.
- **Unify SSE path**
  - Replace `publish_scan_update` in workers with `core/sse_manager.sse_manager.publish_event()` for `SCAN_STARTED`, `STAGE_CHANGED`, `BUDGET_UPDATED`, `SCAN_COMPLETED`. Keeps one pipeline + consistent redaction.
- **Credit‑aware PSI throttling**
  - Use `estimated_credits` to cap PSI concurrency and sample size. If credits are low, skip mobile PSI or reduce `psi_sample_size` dynamically.
- **Reduce crawler politeness delay under control**
  - Replace `DELAY_BETWEEN_REQUESTS` sleeps with host‑level tokens and backoff only on 429/5xx. For public sites we control scans for, politeness can be enforced by max parallel connections instead of sleeps.

## Medium Effort Improvements
- **Async crawler (aiohttp/httpx) provider**
  - Implement `crawl_async` adapter using `aiohttp` or `httpx.AsyncClient` with connection pooling, per‑host concurrency, and timeouts. Keep robots & sitemap logic; keep BFS limits.
  - Expected: 3–5× crawl throughput improvement with the same page budget.
- **Implement `_start_eligible_subtasks()`**
  - Canonical service should dispatch Celery tasks for planned subtasks (CRAWL, TECHNICAL_SEO, PERFORMANCE_CHECK, etc.), honoring `depends_on`/`parallel` flags in `ScanSubtask`. Use subtask keys for dependency resolution.
- **Smarter aggregation**
  - Use `FreshnessTracker` (`services/freshness_tracker.py`) to skip provider calls when within TTL.
  - Prefer domain‑level PSI (homepage desktop/mobile) + a small sample of internal pages; don’t PSI every crawled page.
  - For SERP, prefer project’s tracked keywords (Rank Tracker) rather than `site:domain` broad queries; reuse existing SERP snapshots.
- **Global visited‑set across crawl tasks**
  - Persist a per‑scan Bloom filter or Redis set for visited URLs to avoid duplication across enqueued sitemap/page fetches.
- **Artifact payload size caps and compression**
  - Compress stored HTML facts and large JSON artifacts; skip storing raw HTML >5MB (already capped), ensure gzip for facts.

## Larger Refactors (sequenced)
- **Full cutover to Canonical Orchestrator**
  - Move orchestration from `worker/orchestrator.py` into the DB‑backed planner. Use Celery for execution only. Ensure `RESERVING_CREDITS → RUNNING_SUBTASKS → AGGREGATING → AI_ENRICHMENT → SCORING → COMPLETED` transitions drive SSE.
- **Parallel subtask execution with Celery chords/groups**
  - Create groups for parallel subtasks (e.g., TECHNICAL_SEO, CONTENT_ANALYSIS, PERFORMANCE_CHECK) and a chord callback to `AGGREGATING` once all complete.
- **Two‑tier rendering strategy**
  - Default to fast HTML crawl. For pages needing JS rendering (heuristic: empty title + links count == 0 + script‑heavy), fall back to a small Playwright pool with hard caps.
- **RAG‑API in AI_ENRICHMENT**
  - Integrate the already running local `rag-api` for summarization/explanations and evidence linking; gate behind `USE_RAG_API`.

## Concrete Code Targets & Notes
- **Crawler**
  - `services/adapters/crawl_adapter.py`: replace 1s sleeps with async concurrency; validate robots using `services/robots.py` (Redis cached); extract only HTML content and skip non‑HTML by header.
  - `worker/crawl.py`: batch DB upserts; reduce per‑row commits; guard `store_page_facts_html` with size/TTL and compress; dedupe sitemap enqueue via Redis.
- **Aggregation**
  - `worker/aggregation.py`: remove per‑page PSI pulls; add sampling + TTL checks; accumulate analyzer_results from crawl + sampled PSI + GSC. Compute `compute_dcs` once.
- **Orchestration**
  - `services/scan_orchestration_service.py`: implement `_start_eligible_subtasks` to actually enqueue Celery tasks based on `ScanSubtask` rows; update progress and dependencies on completion; emit canonical SSE.
  - `core/sse_manager.py`: keep as the only bus; update workers to call `sse_manager.publish_event()`.

## Scan Time Reduction – Estimated Impact
- **Async crawl**: 3–5× speedup vs. sync+sleep (network bound).
- **PSI sampling**: 70–90% fewer PSI calls; minutes saved on medium sites.
- **Batch DB writes**: 2–3× throughput improvement on crawl persistence paths.
- **Conditional fetch default**: 30–80% cache reuse depending on TTL windows.

## Observability & Guardrails
- **Prometheus metrics** (`services/metrics.py`):
  - Add timers around each stage transition in `scan_orchestration_service.py`.
  - Track crawl request latency, errors, and response sizes; per‑host gauges for concurrency.
  - Emit `BUDGET_UPDATED` via SSE on reserve/commit/refund; already partially implemented.
- **Structured logs**: include `scan_id`, `orchestration_id`, `subtask_id`, `provider` in all logs.
- **Backpressure & rate limits**: per‑host buckets for crawler; PSI concurrency caps; exponential backoff paths already present (`jittered_backoff`).

## Open Questions
- **Depth & page caps**: Defaults for `max_depth`, `max_pages`, and `psi_sample_size` per scan type (`quick` vs `comprehensive`).
- **GSC/SERP scope**: Align aggregation with Rank Tracker semantics to avoid redundant SERP pulls.
- **Data retention**: HTML facts storage quotas and retention policies.
- **Canonical vs legacy SSE**: Timeline to remove `scans_events` and consolidate on `sse_manager`.

## Next Steps (proposed sequence)
- **[1] Sampling PSI**: Implement config knobs and aggregation changes; surface in FE credit estimate.
- **[2] Batch DB writes**: Refactor `worker/crawl.py` persistence loop; add bulk upserts.
- **[3] Default conditional fetch**: Broaden conditional usage where TTL/freshness exists.
- **[4] SSE unification**: Switch workers to `sse_manager`, keep event types consistent with `SSEEventType`.
- **[5] Async crawler adapter**: Ship `crawl_async` provider; toggle via feature flag for safe rollout.
- **[6] Orchestrator cutover**: Implement `_start_eligible_subtasks()` and wire Celery dispatch based on `ScanSubtask`.

## Appendix – Relevant Files (non‑exhaustive)
- `backend/app/services/scan_orchestration_service.py`
- `backend/app/models/scan_orchestration.py`
- `backend/app/crud/scan_orchestration.py`
- `backend/app/core/sse_manager.py`
- `backend/app/worker/{orchestrator.py,crawl.py,pagespeed.py,aggregation.py,celery.py}`
- `backend/app/services/adapters/{crawl_adapter.py,psi_adapter.py}`
- `backend/app/services/robots.py`
- `backend/app/api/v1/endpoints/dcs_results.py`
- `backend/app/services/{score_aggregation.py,dcs_scoring_service.py}`

## Robust Failure Handling for Third-Party Providers (PSI, DataForSEO)

- **Goals**
  - Ensure scans complete with partial results when upstream providers fail.
  - Preserve credits by preferring cache reuse and conditional fetches.
  - Make degradation visible via SSE and the UI without breaking contracts.

- **What we have today (anchors)**
  - `backend/app/worker/pagespeed.py` classifies errors (RateLimited, TransientError, PermanentError) with autoretry/backoff and emits SSE errors.
  - `backend/app/worker/crawl.py` uses exponential backoff, classifies errors, and issues mid-progress SSE heartbeats.
  - `backend/app/services/metrics.py` exposes counters/histograms for external calls, retries, DLQ, etc.

- **Failure-handling matrix (behavioral contracts)**
  - **PSI fails, DataForSEO OK**
    - Use cached PSI if within TTL; otherwise compute DCS without performance/experience contributions and re-normalize pillar weights.
    - Emit SSE `SUBTASK_FAILED` (provider=psi, reason) and `PARTIAL_RESULTS_AVAILABLE`.
    - Refund unused credits for PSI reservation on failure; keep scan status running.
  - **DataForSEO (SERP/Backlinks) fails, PSI OK**
    - Use cached SERP/backlinks if within TTL; otherwise compute DCS without authority contributions and re-normalize.
    - Emit SSE `SUBTASK_FAILED` (provider=serp|backlinks) and `PARTIAL_RESULTS_AVAILABLE`.
    - Refund unused credits for failed tasks.
  - **Both PSI and DataForSEO fail**
    - Deliver crawl + GSC based results; mark Authority/Performance pillars as degraded in freshness map.
    - Emit SSE `STAGE_CHANGED` to `aggregating` with `partial=true`, then `completed` with `coverage` summary.
  - **GSC fails** (if enabled)
    - Proceed without GSC; re-normalize; mark GSC freshness `unavailable`.

- **Implementation details**
  - Circuit breaker per provider in `backend/app/services/gateway_service.py` (sliding window failure rate) to short-circuit to cache and avoid burning credits.
  - Stale-OK cache reads: add `stale_ok=true` param to `call_provider_internal(...)` to return stale cache when fresh fetch fails; increment `CACHE_SRC{source=cache-stale}`.
  - Partial score normalization: in `backend/app/worker/aggregation.py`, when a data source is missing, pass a mask to `compute_dcs(...)` or adjust inputs so remaining rules re-weight to 1.0. Document in `backend/app/config/dcs_rules.yaml` that rules can be skipped when source missing.
  - Unified SSE: use `backend/app/core/sse_manager.py` for `STAGE_CHANGED`, `SUBTASK_*`, `SCAN_*`, and add `PARTIAL_RESULTS_AVAILABLE` event if not present.
  - Budget hygiene: ensure `reservation_crud.refund_reservation(...)` is invoked on provider errors and on 304 reuse; publish `BUDGET_UPDATED` SSE.
  - DLQ & retries: standardize `max_retries` and send to DLQ on repeated transient failures; surface DLQ counts via `DLQ_ITEMS` metric and in summary UI.

- **UI/UX**
  - Show a "Partial coverage" chip with which pillars are affected and why.
  - Provide "Retry now" action when credits and rate limits allow.

## ACS (AI Citation Score) — Roadmap & Design

- **Objective**
  - Measure how frequently and prominently a projects content is cited by AI answers (search/chat) and guide users to improve their AI-readiness.

- **Key signals (data sources)**
  - AI bot traffic (server-side logs or user-uploaded logs)
    - Detect known AI crawlers by User-Agent: `GPTBot`, `ClaudeBot`, `PerplexityBot`, `CCBot`, `Amazonbot`, `Applebot`, `Bytespider`, `google-extended`, `bingbot` (Copilot), etc.
    - Optional: allow users to upload access logs via a signed URL (reuse artifacts flow) for offline parsing.
  - Public AI answer pages (observed citations)
    - Crawl a curated set of public AI answer pages (e.g., Perplexity share pages) using tracked project keywords and brand terms; parse the Sources list to count citations of the users domain. Respect robots and product ToS.
  - AI readiness signals (on-site)
    - Presence of `llm.txt`/AI directives and robots allowances for AI UAs.
    - Structured data coverage: `FAQPage`, `HowTo`, `Article`, `Organization`, `Person/Author`.
    - Content factors: concise answers/FAQs, canonicalization, internal linking, sitemaps, freshness.
  - Authority & freshness augmenters
    - Reuse existing SERP, backlinks, and `services/freshness_tracker.py` as proxies for authority and recency.

- **Score model (0.0 – 5.0) aligned with `backend/app/schemas/acs.py`**
  - `acs_score = ObservedCitations(0–2) + BotDiscoverability(0–1) + ContentReadiness(0–1) + AuthorityFreshness(0–1)`
  - ObservedCitations (0–2): normalized count of unique citations across curated AI answer sources in the last 30–90 days.
  - BotDiscoverability (0–1): detection of AI bot crawls, robots allowances for AI UAs, sitemap coverage.
  - ContentReadiness (0–1): schema coverage %, author markup, `llm.txt` presence, answer-style content patterns.
  - AuthorityFreshness (0–1): derived from SERP/backlinks metrics and freshness summary.
  - Map to letter grade in `ACSReadiness.citation_score` (A+..F) and show breakdown in ACS overview.

- **Architecture & orchestration**
  - New subtasks in `backend/app/models/scan_orchestration.py`: `AI_CITATION_DISCOVERY`, `AI_READINESS_AUDIT`.
  - Planning in `backend/app/services/scan_orchestration_service.py::_plan_subtasks(...)` for `comprehensive` and `quick` scans with small budgets.
  - Adapters
    - `services/adapters/ai_citations_adapter.py`: endpoint `discover` accepts query seeds (brand + tracked keywords), fetches public AI answer pages, returns sources list and counts.
    - `services/adapters/ai_botlogs_adapter.py`: optional log ingestion (user-uploaded)  parse UAs and produce daily counts.
  - Storage
    - Store raw payloads in `ExternalApiPayload` with provider `ai_citations` (and `ai_botlogs` if used).
    - Persist facts JSON for per-page citations and top sources; attach evidence artifacts (screenshots/snippets) when allowed.
  - Aggregation & API
    - Extend `backend/app/worker/aggregation.py` to merge AI citation facts and compute `ACSOverviewResponse`/`ACSRecommendationsResponse`.
    - Add endpoints under `/dcs-acs/*` to return ACS overview and recommendations (schemas exist in `backend/app/schemas/acs.py`).

- **Recommendations to increase AI citation likelihood**
  - Content design: concise answer sections, FAQs/how-tos that directly answer common queries; include authoritative sources.
  - Structured data: implement `FAQPage`, `HowTo`, `Article`, `Organization`, `Person` (author) schema; validate regularly.
  - Authorship & E-E-A-T: visible credentials/bylines and org details; link to author profiles.
  - Technical hygiene: PSI performance, canonical tags, sitemap coverage, internal linking, mobile readiness.
  - AI bot access: allow reputable AI UAs on strategic pages via robots; optional `llm.txt` advisory file.
  - Freshness: keep key pages updated; ensure discoverability via sitemaps and pings.
  - Evidence & datasets: publish original data, charts, or assets attractive for citation.

- **Privacy, ToS, and ethics**
  - Avoid scraping logged-in or gated AI experiences; comply with robots and product terms.
  - Provide opt-out controls for training bots while enabling citation discovery where desired.

- **Phased rollout**
  - Phase 1: Readiness audit + bot UA analytics (optional log ingestion); compute `acs_score` without observed citations.
  - Phase 2: Observed citations from public AI answer pages (Perplexity share pages) on a curated keyword set; show counts and top cited pages.
  - Phase 3: Deeper provider integrations (if/when official APIs exist), trend charts, cohort benchmarking.
