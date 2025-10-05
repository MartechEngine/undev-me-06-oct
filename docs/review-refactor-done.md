# Review & Refactor — Completed Summary

This document consolidates important information from the following files after review/refactor work was completed:
- `docs/FRONTEND_WIRING_CHECKLIST.md`
- `docs/LangChain-LangGraph.md`
- `docs/local-llm.md`
- `docs/test-agent-log.md`
- `finding-11-sept.md`

All actionable items from these docs have been implemented. The originals are archived under `docs/archive/` for historical reference.

## Frontend wiring (summary)
- Environment: `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SSE_BASE_URL` set; CORS enabled on backend.
- HTTP client: Axios with auth header; interceptors handle `{ error: { code, message, extra } }` and 401.
- Auth pages wired to `POST /api/v1/auth/*` and `GET /api/v1/users/me`.
- Projects: list/create/detail/edit/archive endpoints wired.
- Scans & DCS: create scan, summary and issues wired; typed SSE wired for scan detail.
- Credits/Payments (DEV): balance, ledger, credit-packs, order/verify flows wired.
- UI: reusable inputs, tables, toasts, and skeleton loaders in place.

## RAG migration and architecture (summary)
- Decision: Deprecate in‑process RAG, adopt `rag-api` (FastAPI + LangChain + PGVector).
- Feature flag cutover: backend uses `USE_RAG_API=true` to route to `rag-api`; legacy path intact.
- DEV embeddings: 768-dim (e.g., `nomic-embed-text`) via Ollama; PROD configurable.
- Vector table: `rag_documents` owned by rag-api; legacy `embedding_chunks` left unchanged.
- Observability: `/healthz`, `/readyz`, `/metrics`, request IDs; CI smoke added.
- References: `docs/adr/ADR-0002_rag_migration.md`, `docs/adr/ADR-0003_local_llm_cutover.md`.

## Local LLM in development (summary)
- Flags in `backend/app/core/config.py`: `USE_LOCAL_LLM`, `LOCAL_LLM_*`.
- Ollama on host via `http://host.docker.internal:11434`.
- Models: `llama3.1:8b-instruct-q4_K_M` (text), `nomic-embed-text` (embeddings 768-dim).
- Backend prefers Local LLM in DEV; verified end-to-end including RAG via `rag-api`.
- Quick start: bring up services and run `backend/tmp/rag_smoke.py` → non-zero search results.

## Test agent log (stability outcomes)
- Backend tests stabilized; cross-dialect SQLAlchemy types added (INET/ARRAY/JSONB) for SQLite tests.
- SSE ticket auth and typed events aligned; dashboard SSE verified.
- DCS endpoints hardened; scans E2E green; gateway security tests added.
- Dev image now bakes test deps; full suite (coverage) green in Docker.

## Findings log (11 Sept) — key resolutions
- FE route param normalization helpers adopted (`useProjectId`, `useNumericParam`).
- Reporting evidence manifests with signed URLs; download flows improved.
- DCS issues detail mapping and evidence response alignment; chips/freshness integrated.
- Dashboard wired to live data; SSE integrated with budget/credit events.
- Rank tracker FE pages and hooks implemented; credits integration messaging added.

## Where to find details now
- Architecture overview: `docs/ARCHITECTURE_IMPROVEMENTS_SUMMARY.md`
- RAG migration & ADRs: `docs/adr/ADR-0002_rag_migration.md`, `docs/adr/ADR-0003_local_llm_cutover.md`
- Local LLM guide: `docs/local-llm.md` (archived copy available; see below)
- rag-api service: `rag-api/app/` (endpoints, metrics, health)

## Archived originals (for reference)
- `docs/archive/FRONTEND_WIRING_CHECKLIST.md`
- `docs/archive/LangChain-LangGraph.md`
- `docs/archive/local-llm.md`
- `docs/archive/test-agent-log.md`
- `docs/archive/finding-11-sept.md`

## Notes
- For ongoing documentation, use the taxonomy and index in `docs/README.md`.
- New design decisions should be captured as ADRs under `docs/adr/` with short, versioned records.
