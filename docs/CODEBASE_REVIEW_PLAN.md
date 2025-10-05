# Codebase Review Plan

This plan outlines a systematic process to audit, stabilize, and harden the application across API, data, jobs/orchestration, and security layers. Use this alongside the Findings log.

## Objectives
- Identify wiring gaps across models, migrations, and APIs.
- Surface ORM mapper errors early and continuously.
- Validate DB schema and enum/FK safety.
- Ensure architectural patterns are correctly implemented: Append-Only Credit Ledger, Single-Flight Job Processing, 7-Stage Scan Orchestration, Docker-first dev.

## Scope
- Backend Python FastAPI app in `backend/app/` and migrations in `backend/migrations/`.
- PostgreSQL schema and enum/index integrity.
- Background jobs, SSE, and integrations in dev/mock mode.

## Review Phases
1. Repository & Environment
   - Verify Docker compose services up, env flags in `config/`, and `settings` toggles.
   - Ensure `alembic upgrade head` is clean and heads are linear.
   - Check `.env`/secrets are correct for dev.

2. Database & Migrations
   - Enumerate DB objects and compare against models.
   - Validate enums: created first, VARCHAR cast with default-drop, then default re-applied.
   - FK/index hygiene: no FKs to non-unique columns; use indexes if needed.
   - Run: `python -m scripts.dump_db_schema` and attach JSON to findings.

3. ORM & Models
   - Import all models; force mapper configuration; list mappers.
   - Detect missing `back_populates`, invalid relationships, cycles, bad joins.
   - Run: `python -m scripts.check_models`.

4. API Surface
   - List all routes with tags, paths, methods.
   - Verify routers are included in `app/main.py` and handlers exist.
   - Run: `python -m scripts.list_routes --json > local_storage/project/manifests/routes.json`.

5. Architecture Patterns
   - Credit Ledger & Reservations: tables, constraints, append-only, uniqueness (welcome bonus).
   - Single-Flight Jobs: external job table, ownership, TTL cache.
   - Scan Orchestration 7-stage state machine and subtasks tracking.
   - SSE events with redaction and heartbeat.

6. Security & Compliance
   - AuthN/AuthZ: RBAC tables, admin role seeding, 2FA/TOTP, backup codes.
   - Security audit logs and compliance logs present; indices for hot queries.

7. Background Jobs & Orchestrator
   - Job handlers registered, error handling, idempotency, retries.
   - DEV mocks wired (SERP/AI/Email/Payments).

8. Telemetry & Logging
   - Structured logs, correlation IDs, error mapping.
   - `/metrics` endpoint working.

9. Tests & CI
   - Add smoke tests for critical endpoints.
   - CI checks: alembic heads check, autogenerate diff empty, scripts/check_models.

## Deliverables
- Updated `CODEBASE_REVIEW_FINDINGS.md` with issues and fixes.
- JSON dumps: `routes.json`, `schema.json`, `models_report.json` in `local_storage/project/manifests/`.
- Follow-up tasks added to TODO with priorities.

## Success Criteria
- No errors from `check_models`.
- No unexpected diffs from Alembic autogenerate.
- Seed admin succeeds, basic RBAC works.
- Core flows (project create, scan orchestration start, reporting create) smoke-test successfully.
