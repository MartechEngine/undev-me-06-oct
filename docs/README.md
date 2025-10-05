# Documentation Index

This index organizes the repository documentation into a clear taxonomy. Start here to find design docs, playbooks, runbooks, RFCs, ADRs, and status reports.

## Start here
- Architecture overview: `docs/ARCHITECTURE_IMPROVEMENTS_SUMMARY.md`
- Local development (Docker + Local LLM): `docs/dev/local-llm.md` and `docs/01_DOCKER_DEVELOPMENT_SETUP.md`
- RAG engine (rag-api) and migration:
  - RFC: `docs/PHASE_7_RAG_IMPLEMENTATION.md`
  - Plan: `docs/LangChain-LangGraph.md`
  - ADRs: `docs/adr/ADR-0002_rag_migration.md`, `docs/adr/ADR-0003_local_llm_cutover.md`

## Taxonomy
- `architecture/` — High-level system design, patterns, and deep-dives
- `adr/` — Architecture Decision Records (short, versioned decisions)
- `rfcs/` — Proposals and phase plans (e.g., RAG Phase 7)
- `playbooks/` — Step-by-step procedures (migrations, deployment, setup)
- `runbooks/` — Operational guides for on-call/debug scenarios
- `checklists/` — Actionable checklists and wiring guides
- `status/` — Review findings, progress, and planning snapshots
- `product/` — Feature specifications and product architecture
- `integration/` — External provider and platform integrations
- `dev/` — Local development guides, conventions, and wiring
- `archive/` — Deprecated/historical docs retained for reference

## Quick links
- Architecture
  - `docs/ARCHITECTURE_IMPROVEMENTS_SUMMARY.md`
  - `docs/02_DATABASE_ARCHITECTURE.md`
  - `docs/06_ORCHESTRATOR_STATE_MACHINE.md`
  - `docs/27_UNIFIED_MONITORING_AND_OBSERVABILITY.md`
- RAG (LangChain + LangGraph)
  - `docs/PHASE_7_RAG_IMPLEMENTATION.md`
  - `docs/LangChain-LangGraph.md`
  - ADR: `docs/adr/ADR-0002_rag_migration.md`
- Local LLM
  - `docs/local-llm.md` (implemented)
  - ADR: `docs/adr/ADR-0003_local_llm_cutover.md`
- Playbooks
  - `docs/01.1_DB_MIGRATIONS_PLAYBOOK.md` (merge target with `03_DATABASE_MIGRATIONS_PLAYBOOK.md`)
  - `docs/23_DEPLOYMENT_AND_CONFIGURATION.md`
- Runbooks
  - `docs/06.1_SSE_ECHO_AND_EVENT_VALIDATION.md`
  - `docs/DCS_SCORING_RESILIENCE.md`
- Checklists
  - `docs/CODE_REVIEW_FIX_CHECKLIST.md`
  - `docs/FRONTEND_WIRING_CHECKLIST.md`
- Status
  - `docs/CODEBASE_REVIEW_PLAN.md`
  - `docs/CODEBASE_REVIEW_FINDINGS.md`
  - `PROGRESS.md`, `ROADMAP.md`, `TODO.md` (in root; to be moved)

## Conventions
- Every doc should include YAML front‑matter:
```
---
owner: "Team/Owner"
status: "active"  # active | draft | completed | deprecated | archived
last_review: "2025-09-23"
---
```
- Use relative links to other docs.
- For deprecated docs, add a clear banner at the top and link to the replacement.

## Review cadence
- Architecture, RFCs, ADRs: quarterly or upon major change
- Playbooks/Runbooks: after each successful incident/migration
- Status docs: update as work progresses (Findings/Progress)
