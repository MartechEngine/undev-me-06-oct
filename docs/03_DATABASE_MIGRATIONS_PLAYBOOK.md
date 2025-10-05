# 03. Database Migrations Playbook

> ARCHIVED: This content has been consolidated into `docs/playbooks/DB_MIGRATIONS_PLAYBOOK.md` (canonical).

Status: Draft
Owner: Platform/DB
Related: `docs/02_DATABASE_ARCHITECTURE.md`

## Scope
- Practical guidance to run and evolve migrations without renames or schema churn.
- How to enable extensions and create indices safely in dev/prod.
- Performance notes aligned with current tables (external_api_jobs, external_api_payloads, crawled_pages, page_assets, scan_results, embedding_chunks).

## Conventions
- One feature per migration; keep migration messages precise ("add uq_active_single_flight").
- Use server defaults over app-side defaults where possible.
- Reversible down scripts where safe.
- For large DDL, prefer off-hours in prod; dev/test always via Docker.

## Extensions
- Enable once per database (idempotent):
  - `pgcrypto` (UUID/gen_random_uuid)
  - `vector` (pgvector)
  - `pg_trgm` (optional, text search)
  - `btree_gin` (optional, composite index support)
- Alembic example (upgrade):
  - `op.execute("CREATE EXTENSION IF NOT EXISTS vector;")`

## Index patterns
- Single-flight guard:
  - `external_api_jobs(key)` unique WHERE status IN ('queued','running').
- Hot lookups:
  - Latest payload by `(provider, endpoint, params_hash)` using DESC `fetched_at` for `external_api_payloads`.
- Crawling and scans:
  - `crawled_pages(project_id, last_crawled_at DESC)`.
  - `scan_results(project_id, status, started_at DESC)`.
- Vector search:
  - Choose IVFFlat or HNSW depending on pgvector version.
  - After bulk load: `ANALYZE` and set `ivfflat.probes` (e.g., 10) for recall/latency trade-off.

## Safety
- For large tables, create non-unique indexes CONCURRENTLY in prod. In Alembic, use `op.execute` with raw SQL because Alembic's helper may not support CONCURRENTLY.
- Partial indexes for guards (e.g., single-flight) reduce write contention.
- Consider monthly partitioning by time for `external_api_payloads.fetched_at` when volume is high (>10M rows).

## Dev vs Prod
- Dev: run migrations automatically at container start or via `make migrate` in Docker. Safe to drop/recreate.
- Prod: manual approval, backups, and `SET statement_timeout` raised for heavy DDL.

## Acceptance
- Migrations run clean in dev and staging; down migrations reversible where safe.
- p95 SELECT/INSERT on hot paths ≤ 50ms (excluding network).
- Vector indices usable with chosen method (IVFFlat/HNSW).

## Cross-references
- Schema details: `docs/02_DATABASE_ARCHITECTURE.md`.
- Operational workflow: `docs/01_DOCKER_DEVELOPMENT_SETUP.md`.
