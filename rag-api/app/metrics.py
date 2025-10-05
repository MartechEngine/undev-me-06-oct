from prometheus_client import Counter, Histogram, CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST

# Dedicated registry in case we want to mount multiple apps
registry = CollectorRegistry()

rag_ingest_requests = Counter(
    "rag_ingest_requests_total",
    "Total number of /ingest requests",
    registry=registry,
)
rag_ingest_failures = Counter(
    "rag_ingest_failures_total",
    "Total number of failed /ingest requests",
    registry=registry,
)
rag_ingest_latency = Histogram(
    "rag_ingest_latency_seconds",
    "Latency of /ingest requests in seconds",
    registry=registry,
    buckets=(0.05, 0.1, 0.2, 0.5, 1, 2, 5)
)

rag_query_requests = Counter(
    "rag_query_requests_total",
    "Total number of /query requests",
    registry=registry,
)
rag_query_failures = Counter(
    "rag_query_failures_total",
    "Total number of failed /query requests",
    registry=registry,
)
rag_query_latency = Histogram(
    "rag_query_latency_seconds",
    "Latency of /query requests in seconds",
    registry=registry,
    buckets=(0.01, 0.05, 0.1, 0.2, 0.5, 1, 2)
)

__all__ = [
    "registry",
    "generate_latest",
    "CONTENT_TYPE_LATEST",
    "rag_ingest_requests",
    "rag_ingest_failures",
    "rag_ingest_latency",
    "rag_query_requests",
    "rag_query_failures",
    "rag_query_latency",
]
