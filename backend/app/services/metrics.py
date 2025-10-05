from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge

# Cache and external calls
CACHE_SRC = Counter(
    'mtx_cache_source_total',
    'Responses by cache source',
    ['provider', 'endpoint', 'source']  # source in provider|cache|cache-stale
)
EXT_CALLS = Counter(
    'mtx_external_calls_total',
    'External calls outcome',
    ['provider', 'endpoint', 'outcome']  # outcome in ok|error|timeout|rate_limited
)
EXT_LAT = Histogram(
    'mtx_external_latency_seconds',
    'Upstream latency',
    ['provider', 'endpoint'],
    buckets=[0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10],
)

# Single-flight
SF_LOCKS = Counter(
    'mtx_singleflight_locks_total',
    'Single-flight locks',
    ['result']  # acquired|contended
)
SF_WAIT = Histogram(
    'mtx_singleflight_wait_seconds',
    'Wait before lock',
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1, 2],
)

# Cost
COST_UNITS = Counter(
    'mtx_cost_units_total',
    'External cost units',
    ['provider', 'endpoint']
)
COST_CENTS = Counter(
    'mtx_cost_cents_total',
    'External cost cents',
    ['provider', 'endpoint']
)

# Signed URLs & Manifests
SIGNED_URL_ISSUED = Counter(
    'mtx_signed_url_issued_total',
    'Signed URLs issued',
    ['asset_type']
)
SIGNED_URL_ERRORS = Counter(
    'mtx_signed_url_errors_total',
    'Signed URL errors',
    ['reason']
)
MANIFEST_GEN = Histogram(
    'mtx_manifest_generate_seconds',
    'Manifest assembly time',
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5, 1, 2, 5],
)

# Artifact reuse
ARTIFACT_REUSE = Counter(
    'mtx_artifact_reuse_total',
    'Artifact reuse serves',
    ['scope']  # cross|self
)

# Facts & robots
FACTS_WRITES = Counter(
    'mtx_facts_writes_total',
    'Facts persisted to storage',
    ['type']  # html|json
)
EXTERNAL_PAYLOAD_WRITES = Counter(
    'mtx_external_payload_writes_total',
    'External API payloads persisted',
    ['provider', 'endpoint']
)

# Storage monitoring - cache age gauges
CACHE_AGE_SECONDS = Gauge(
    'mtx_cache_age_seconds',
    'Age of cached payloads in seconds',
    ['provider', 'endpoint']
)
STORAGE_OPERATIONS = Counter(
    'mtx_storage_operations_total',
    'Storage operations by type and outcome',
    ['operation', 'outcome']  # operation: read|write|delete, outcome: success|error
)
ROBOTS_DECISIONS = Counter(
    'mtx_robots_decisions_total',
    'Robots.txt allow/deny decisions',
    ['result']  # allowed|disallowed
)

# Crawl/Sitemap & Progress
SCAN_PROGRESS_EVENTS = Counter(
    'mtx_scan_progress_events_total',
    'Scan progress events published',
    ['provider']
)
SITEMAP_URLS_PARSED = Counter(
    'mtx_sitemap_urls_parsed_total',
    'Sitemap URLs parsed',
    ['provider']
)
SITEMAP_PAGES_ENQUEUED = Counter(
    'mtx_sitemap_pages_enqueued_total',
    'Sitemap page crawls enqueued',
    ['provider']
)

# Budget events (commit/refund)
BUDGET_EVENTS = Counter(
    'mtx_budget_events_total',
    'Budget events published',
    ['status']  # committed|refunded|other
)

# Scan status events
SCAN_STATUS_EVENTS = Counter(
    'mtx_scan_status_events_total',
    'Scan status events published',
    ['status']  # running|completed|failed|other
)

# Worker errors and retries (Phase 2.5)
WORKER_ERRORS = Counter(
    'mtx_worker_errors_total',
    'Worker errors by provider and code',
    ['provider', 'code']  # code in rate_limited|transient|permanent
)
WORKER_RETRIES = Counter(
    'mtx_worker_retries_total',
    'Worker retries by provider',
    ['provider']
)
DLQ_ITEMS = Counter(
    'mtx_dlq_items_total',
    'DLQ items by subtask',
    ['subtask']
)

# AI Competitors (Phase 3.7)
AI_SUGGEST_REQ = Counter(
    'ai_competitors_suggest_requests_total',
    'runs',
    ['version']
)
AI_CANDS = Counter(
    'ai_competitors_candidates_total',
    'candidates',
    ['version']
)
AI_CACHE_HIT = Counter(
    'ai_competitors_cache_hit_total',
    'cache hits'
)
AI_DURATION = Histogram(
    'ai_competitors_suggest_duration_seconds',
    'latency'
)

# Feature Extractors (Phase 4.2)
EXTRACTOR_RUNS = Counter(
    'mtx_extractor_runs_total',
    'Feature extractor runs',
    ['extractor']
)
EXTRACTOR_ERRORS = Counter(
    'mtx_extractor_errors_total',
    'Feature extractor errors',
    ['extractor']
)
EXTRACTOR_DURATION = Histogram(
    'mtx_extractor_duration_seconds',
    'Feature extractor latency',
    ['extractor'],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.2, 0.5, 1]
)

# Score Aggregation (Phase 4.3)
SCORING_RUNS = Counter(
    'mtx_scoring_runs_total',
    'Scoring runs',
    ['version']
)
SCORING_DURATION = Histogram(
    'mtx_scoring_duration_seconds',
    'Scoring latency',
    ['version'],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.2, 0.5, 1]
)
SCORING_MISSING_RULES = Counter(
    'mtx_scoring_missing_rules_total',
    'Missing rules in scoring',
    ['version']
)
SCORING_WEIGHT_SUM = Gauge(
    'mtx_scoring_weight_sum',
    'Sum of rule weights',
    ['version']
)




