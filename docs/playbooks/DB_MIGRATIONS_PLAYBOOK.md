---
owner: "Platform/DB"
status: "active"
last_review: "2025-09-23"
---

# DB Migrations Playbook (Alembic, Extensions, Indices)

This is the canonical migrations playbook. It consolidates and supersedes:
- `docs/01.1_DB_MIGRATIONS_PLAYBOOK.md`
- `docs/03_DATABASE_MIGRATIONS_PLAYBOOK.md`

Related:
- `docs/02_DATABASE_ARCHITECTURE.md`
- `docs/01_DOCKER_DEVELOPMENT_SETUP.md`

## Scope
- Practical guidance to run and evolve migrations without renames or schema churn.
- How to enable extensions and create indices safely in dev/prod.
- Performance notes aligned with current tables (external_api_jobs, external_api_payloads, crawled_pages, page_assets, scan_results, embedding_chunks).

## Conventions
- One feature per migration; keep messages precise (e.g., "add uq_active_single_flight").
- Prefer server defaults over app-side defaults where possible.
- Provide reversible downs where safe; otherwise document irreversible steps clearly.
- Large DDL: schedule during off-hours in prod; always via Docker in dev/test.

## Extensions
Enable once per database (idempotent):
- `pgcrypto` (UUID / gen_random_uuid)
- `vector` (pgvector)
- `pg_trgm` (text search, optional)
- `btree_gin` (composite index support, optional)

Alembic example (upgrade):
```python
op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
```

## Index patterns
- Single-flight guard:
  - Unique partial index on `external_api_jobs(key)` WHERE `status IN ('queued','running')`.
- Hot lookups:
  - Latest payload by `(provider, endpoint, params_hash)` using DESC `fetched_at` for `external_api_payloads`.
- Crawling and scans:
  - `crawled_pages(project_id, last_crawled_at DESC)`.
  - `scan_results(project_id, status, started_at DESC)`.
- Vector search:
  - Choose IVFFlat or HNSW depending on pgvector version/scale.
  - After bulk load: `ANALYZE`; tune `ivfflat.probes` (e.g., 10) for recall/latency trade-off.

## Safety
- For large tables, create non-unique indexes CONCURRENTLY in prod.
  - In Alembic, use `op.execute` raw SQL if helpers lack CONCURRENTLY support.
- Use partial indexes (e.g., single-flight guard) to reduce contention.
- Consider time partitioning for `external_api_payloads.fetched_at` when volume is high (>10M rows).

## Dev vs Prod
- Dev: run migrations automatically at container start or via `make migrate`/compose. Dropping/recreating is acceptable.
- Prod: manual approvals, backups, and raised `statement_timeout` for heavy DDL.

## Acceptance
- Migrations run clean in dev/staging; down migrations reversible where safe.
- p95 SELECT/INSERT on hot paths ≤ 50ms (excluding network).
- Vector indices usable with chosen method (IVFFlat/HNSW).

## Multi-domain backfill procedure (2025-09-24)

This supplements the standard workflow for the multi-domain project rollout. It captures staging validation and production execution for populating `projects.primary_domain_id` from `project_domains`.

### Prerequisites

- Alembic revision `9b2c1d4e5f6d_multi_domain_project_evolution` is authored but not yet applied in production.
- `project_domains` contains legacy rows with `is_primary = true` for historical primaries.
- Maintenance window approved and recorded in `docs/project-improvement.md`.

### Stage SQL playbook

1. Snapshot staging database (e.g., `pg_dump` from latest replica).
2. Apply migration in staging and confirm new columns/enums exist:
   ```sql
   SELECT column_name
   FROM information_schema.columns
   WHERE table_name = 'project_domains'
   ORDER BY column_name;
   ```
3. Prepare backfill SQL (`db/scripts/2025-09-24_primary_domain_backfill.sql`):
   ```sql
   UPDATE projects p
   SET primary_domain_id = sub.id,
       primary_domain = sub.domain
   FROM (
       SELECT pd.project_id, pd.id, pd.domain
       FROM project_domains pd
       WHERE pd.is_primary = TRUE
   ) AS sub
   WHERE p.id = sub.project_id
     AND (p.primary_domain_id IS NULL OR p.primary_domain_id <> sub.id);
   ```
4. Validate counts:
   ```sql
   SELECT COUNT(*) FROM projects WHERE primary_domain_id IS NULL;
   SELECT COUNT(*) FROM project_domains WHERE is_primary = TRUE;
   ```
5. Execute smoke tests (domain CRUD, validation queue) in staging; confirm SSE/events fire as expected.

### Dry-run checklist

- [ ] Backfill script committed with checksum logged in deployment notes.
- [ ] Staging query shows zero active projects with `primary_domain_id IS NULL`.
- [ ] Observed SSE notifications (`DOMAIN_PRIMARY_SET`, `PROJECT_CONTEXT_REFRESH`) in staging logs.
- [ ] Rollback path defined (e.g., `UPDATE projects SET primary_domain_id = NULL, primary_domain = NULL WHERE migrated_at >= NOW() - INTERVAL '1 hour'`).

### Production execution

1. Announce maintenance window; place system in read-only mode if necessary.
2. Apply Alembic migration.
3. Run backfill script within explicit transaction and raised `statement_timeout`:
   ```sql
   BEGIN;
   SET LOCAL statement_timeout = '5min';
   -- backfill sql
   COMMIT;
   ```
4. Verification queries:
   ```sql
   SELECT COUNT(*) FROM projects WHERE primary_domain_id IS NULL AND status = 'active';
   SELECT COUNT(*) FROM project_events WHERE event_type = 'DOMAIN_PRIMARY_SET' AND created_at > now() - interval '10 minutes';
   ```
5. Re-enable writes; monitor observability dashboards and SSE subscriptions.

### Post-deployment

- [ ] Record timings/outcomes in `docs/test-agent-log.md`.
- [ ] Update `docs/project-improvement.md` checklist (Phase 1A backfill subtasks).
- [ ] Notify frontend/API consumers that `primary_domain_id` is populated and ready for use.

## Operational snippets
- Apply head:
```bash
docker compose -f docker-compose.dev.yml exec -T backend alembic upgrade head
```
- Create a revision (example):
```bash
docker compose -f docker-compose.dev.yml exec -T backend alembic revision -m "add uq_active_single_flight" --autogenerate
```
- Rebuild dev images (if dependencies changed):
```bash
docker compose -f docker-compose.dev.yml build backend worker
```
