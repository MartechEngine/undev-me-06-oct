# Codebase Review Findings

Use this document to capture issues discovered during the review. One entry per issue.

## Summary Dashboard
- Total issues: 5
- Open critical: 0
- Open high: 0
- Open medium: 0
- Open low: 0

## Findings Template

### [ISSUE-ID]
- Area: <Models | Migrations | API | Jobs | Security | SSE | DevEnv | Docs>
- Severity: <critical | high | medium | low>
- File(s): `path/to/file.py`
- Symbol(s): `MyModel.my_field`, `router.get_users`
- Description:
  - <clear explanation of the issue>
- Repro Steps:
  - <commands or requests; include curl or docker-compose exec steps>
- Impact:
  - <user-facing or dev productivity impact>
- Proposed Fix:
  - <code-level fix strategy>
- References:
  - <links to lines / docs>
- Status: <open | in_progress | fixed | wontfix>
- Owner: <name>
- ETA: <date>

## Example Finding

### FIND-001
- Area: Models
- Severity: high
- File(s): `backend/app/models/project.py`
- Symbol(s): `Project.scan_results`
- Description:
  - Missing `back_populates` caused `InvalidRequestError` at mapper configuration.
- Repro Steps:
  - `docker-compose -f docker-compose.dev.yml exec backend python -m scripts.seed_admin ...`
- Impact:
  - Blocks any DB session usage that touches models; prevents API from starting cleanly.
- Proposed Fix:
  - Add `scan_results = relationship("ScanResult", back_populates="project")` and mirror in `ScanResult`.
- References:
  - `backend/app/models/scan_result.py`, `backend/app/models/project.py`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08

### FIND-002
- Area: DevEnv
- Severity: high
- File(s): `backend/requirements.txt`
- Symbol(s): `passlib[bcrypt]`, `bcrypt`
- Description:
  - Admin seeding failed with "error reading bcrypt version" due to incompatible bcrypt/Passlib versions.
- Repro Steps:
  - `docker-compose -f docker-compose.dev.yml exec backend python -m scripts.seed_admin --email ...`
- Impact:
  - Blocks seeding and any password hashing.
- Proposed Fix:
  - Pin `passlib[bcrypt]==1.7.4` and `bcrypt==3.2.2`, reinstall inside backend container or rebuild image.
- References:
  - `backend/requirements.txt`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08

### FIND-003
- Area: Models | Migrations
- Severity: high
- File(s): `backend/app/models/user.py`, `backend/scripts/seed_admin.py`, `backend/migrations/versions/1c2d3e4f5a61_align_users_table.py`
- Symbol(s): `User.updated_at`
- Description:
  - NOT NULL violation on users.updated_at during admin insert. DB schema lacked default handling at insert time.
- Repro Steps:
  - `docker-compose -f docker-compose.dev.yml exec backend python -m scripts.seed_admin ...`
- Impact:
  - Blocks admin creation and likely other inserts.
- Proposed Fix:
  - Add `default` and `server_default` on `User.updated_at` and set `updated_at=now()` in direct SQL insert in seed script. Add migration to align users table columns and unique index.
- References:
  - `backend/app/models/user.py`, `backend/scripts/seed_admin.py`, `backend/migrations/...1c2d3e4f5a61_align_users_table.py`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08

### FIND-004
- Area: API | Schemas
- Severity: low
- File(s): `backend/app/schemas/social.py`
- Symbol(s): `ContentGenerationJob`
- Description:
  - Pydantic V2 deprecation warning: `orm_mode` should be replaced by `from_attributes`.
- Repro Steps:
  - Generate routes or import FastAPI app; warning surfaces during model validation.
- Impact:
  - No runtime break; noisy logs.
- Proposed Fix:
  - Replace `class Config: orm_mode=True` with `model_config = ConfigDict(from_attributes=True)`.
- References:
  - `backend/app/schemas/social.py`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08

### FIND-005
- Area: Jobs | DevEnv
- Severity: medium
- File(s): `backend/app/core/job_processor.py`
- Symbol(s): `ExternalAPIJobProcessor.__init__`
- Description:
  - Importing `app.main` from offline scripts failed due to `asyncio.create_task` at import time without a running loop.
- Repro Steps:
  - `python -m scripts.list_routes --json`
- Impact:
  - Blocks route manifest generation and other offline scripts importing the app.
- Proposed Fix:
  - Guard `create_task` with `asyncio.get_running_loop()` and skip when no loop exists.
- References:
  - `backend/app/core/job_processor.py`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08

### FIND-006
- Area: Models | RBAC
- Severity: low
- File(s): `backend/app/models/rbac.py`
- Symbol(s): `Role.parent_role`, `Role.child_roles`
- Description:
  - SAWarning on overlapping self-referential relationships.
- Repro Steps:
  - Any mapper configuration (e.g., during seeding) triggers warning.
- Impact:
  - No runtime failure; noisy logs.
- Proposed Fix:
  - Add symmetric `back_populates` and `overlaps="parent_role"` to silence and clarify relationships.
- References:
  - `backend/app/models/rbac.py`
- Status: fixed
- Owner: backend team
- ETA: 2025-09-08
