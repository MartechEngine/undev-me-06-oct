# LangChain + LangGraph Migration Plan

> ARCHIVED: This plan has been consolidated into `docs/review-refactor-done.md`. See `docs/archive/LangChain-LangGraph.md` for the archived copy.

This document formalizes our decision to replace the legacy in‑process RAG implementation with a dedicated RAG engine based on LangChain (retrieval, vector stores, tools) and LangGraph (agentic orchestration). It summarizes the current state, key issues, and provides a step‑by‑step plan to integrate the new stack without disrupting existing backend and product flows.

---

## Executive Summary

- We are deprecating the homegrown RAG path inside `backend/app/services/project_memory_service.py` and adopting a dedicated `rag-api` microservice built with FastAPI, LangChain, and PGVector.
- The integration will be done behind a feature flag (e.g., `USE_RAG_API=true`) so the existing backend can continue to operate while we cut over incrementally.
- Development embeddings will standardize on 768‑dimensional vectors (e.g., `nomic-embed-text` via Ollama or TEI). Production can configure other providers/dimensions independently.
- A new vector table `rag_documents` will be introduced and owned by `rag-api`, avoiding conflicts with legacy `embedding_chunks`.
- Phase 2 adds multi‑agent orchestration (LangGraph) for Retrieval → Writing → Fact‑Check with SSE integration for live progress.

---

## Findings from Current Documentation and Codebase

References reviewed:
- `docs/sitemap.md`: System UI flows and cross‑module expectations for RAG‑grounded features (AI Writer Studio, Live Research, etc.).
- `docs/master-architecture-map.md`: End‑to‑end architecture; section added documenting the migration to LangChain + LangGraph.
- `docs/local-llm.md`: Dev plan using Ollama on Windows; local embeddings model `nomic-embed-text` (768 dims) and text model `llama3.1:8b-instruct-q4_K_M`.
- `docs/12.1_PROJECT_MEMORY_SERVICE.md`: Intended role of Project Memory, internal API, vector store abstraction concepts.
- Backend models and services:
  - `backend/app/models/project_memory.py`
    - `EmbeddingChunk` uses `Vector(1536)` (legacy path), plus content/title/meta and source tracking.
    - `ProjectMemorySource`, `RAGSession` models for ingestion status and generation sessions.
  - `backend/app/services/vertex_ai_service.py`: DEV routing to local LLM; embeddings and text generation abstractions.
  - `backend/app/services/project_memory_service.py`: Ingestion, chunking, embeddings, retrieval (cosine), optional rerank (LLM prompt), monolithic.

Observed issues that motivated the migration:
- **Schema drift / dimension mismatch**: Legacy table expects `vector(1536)` while dev embeddings (`nomic-embed-text`) return 768 dims. Attempts to align caused repeated migrations and fragility.
- **In‑process coupling**: Chunking, embeddings, storage, and retrieval live in one service (`ProjectMemoryService`), making it hard to swap providers or diagnose failures.
- **Response shape variance**: Local embeddings endpoints can vary; client handling became brittle.
- **Observability gaps**: No dedicated metrics/health for RAG pipeline; troubleshooting required deep dives in app logs.

Conclusion: Move to a framework with a clean boundary (`rag-api`), a stable vector store integration (LangChain + PGVector), and an agentic orchestration layer (LangGraph) for multi‑step workflows.

---

## Target Architecture (High Level)

Components:
- **`rag-api` (new)**: FastAPI service encapsulating ingestion and retrieval, backed by LangChain and PGVector.
- **Vector Store**: PostgreSQL with pgvector; LangChain `PGVector` integration.
- **Embeddings Provider (DEV)**: Ollama (`nomic-embed-text`, 768 dims) or TEI Docker alternative.
- **Embeddings Provider (PROD)**: Configurable (VertexAI/OpenAI/TEI) with clear dimension contract.
- **LangGraph (Phase 2)**: Multi‑agent graph for Retrieval → Writer → Fact‑Check; emits SSE via the existing backend SSE pipeline.

Data model (new, owned by `rag-api`):
- `rag_documents`
  - `id UUID PK`
  - `project_id INT`
  - `source_id TEXT`
  - `source_type VARCHAR(50)`
  - `title TEXT`
  - `content TEXT`
  - `metadata JSONB`
  - `chunk_index INT`
  - `token_count INT`
  - `embedding VECTOR(768)` (DEV default; PROD can be configured per deployment)
  - `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ`
- Indexes: `(project_id, source_type)` btree, IVFFLAT on `embedding` with `vector_cosine_ops`.

API (rag-api):
- `POST /ingest`
  - Body: `{ project_id, source_id, source_type, title, content, metadata }`
  - Action: Chunk → Embed → Upsert `rag_documents`
- `POST /query`
  - Body: `{ project_id, query, top_k?, threshold?, rerank? }`
  - Action: Embed query → Similarity search → Optional rerank → Return citations
- `GET /status`
  - Returns health, model/dimension, vector store checks, counts

Feature flags and compatibility:
- Backend flag `USE_RAG_API` routes existing `ProjectMemoryService` operations to `rag-api` client; legacy path remains available until deprecation.
- Canonical app APIs (e.g., Content Toolkit, AI Workspace) remain unchanged.

---

## Step‑by‑Step Integration Plan

1) Scaffolding
- Create `rag-api` (FastAPI) within the repo (e.g., `rag-api/` directory) or as a sibling service. Add a `Dockerfile` and `docker-compose` integration.
- Dependencies: `langchain`, `langchain-community`, `langgraph`, `pgvector`, `sqlalchemy`, `psycopg2-binary`, `pydantic`, `uvicorn`, `fastapi`, `python-dotenv`.
- Config: `RAG_DB_URL`, `EMBEDDINGS_PROVIDER`, `EMBEDDINGS_MODEL`, `VECTOR_DIM`, `RERANK_PROVIDER` (optional), `LOG_LEVEL`.

2) Database & Migrations
- Introduce Alembic migrations for `rag-api` to create `rag_documents` and indexes, independent from legacy migrations.
- Keep legacy `embedding_chunks` untouched to avoid further head conflicts.

3) Ingestion Pipeline (`POST /ingest`)
- Chunking: Start with LangChain `RecursiveCharacterTextSplitter`; consider `TokenTextSplitter` or `SemanticChunker` later.
- Metadata mapping: Persist `title`, `source_id`, `source_type`, `metadata`, `chunk_index`, `token_count`.
- Embeddings: Use `OllamaEmbeddings` or TEI client in DEV (768 dims). In PROD, use configured provider. Enforce dimension consistency via config.
- Upsert: Use LangChain `PGVector` store or direct SQLAlchemy insert for full control.

4) Query Pipeline (`POST /query`)
- Embed query and perform cosine similarity search via PGVector; return top_k with scores and citations (title, source_id, source_type, content, metadata).
- Rerank (optional): Integrate a local reranker (e.g., BGE) or LLM‑based scoring; make it configurable and disabled by default in DEV.
- Threshold tuning: Default to a forgiving threshold in DEV; allow overrides per request.

5) Status & Observability (`GET /status`)
- Report embeddings model, dimension, db connectivity, index existence, total doc count.
- Structured logging with correlation IDs; consider `prometheus_client` for metrics.

6) Backend Integration (Feature‑Flagged)
- Add `RAG_API_BASE_URL`, `USE_RAG_API` to `backend/app/core/config.py`.
- Create a thin client in backend (e.g., `backend/app/clients/rag_api_client.py`) with `ingest()` and `query()` methods.
- Modify `backend/app/services/project_memory_service.py` to call the client when `USE_RAG_API=true`. Keep the legacy path intact for fallback.
- Preserve existing response shapes expected by downstream features (citations, titles, similarity scores).

7) Multi‑Agent Orchestration (Phase 2)
- Build a LangGraph orchestration with nodes:
  - `retriever` → calls `rag-api` `/query`
  - `writer` → generates draft content with model of choice (VertexAI in prod; local LLM in dev)
  - `fact_check` → re‑queries `rag-api` with claims to validate, tags citations
- Emit SSE progress through the existing `sse_manager` in backend. Keep budget/credits lifecycle unchanged.

8) Backfill & Migration Strategy
- Run dual‑write (optional) during transition: new ingests go to `rag_documents` and optionally to legacy `embedding_chunks` if needed by any legacy consumers.
- Provide a one‑off backfill script to migrate selected legacy content into `rag_documents` (respecting dimension differences). Alternatively, keep legacy read‑only for historical items.

9) Testing & Rollout
- Unit tests for chunking, embeddings, retrieval, reranking.
- Integration tests: `POST /ingest` + `POST /query` paths with a known corpus.
- E2E smoke from backend: ingest sample → query → expect results; run in CI with Docker services.
- Rollout: Enable `USE_RAG_API` in dev; later in staging; measure; then production cutover.

---

## Configuration Matrix

- Backend (`backend/app/core/config.py`)
  - `USE_RAG_API` (bool)
  - `RAG_API_BASE_URL` (string)
  - Existing: `DEV_MODE`, `USE_LOCAL_LLM`, `LOCAL_LLM_*`

- rag-api
  - `RAG_DB_URL` (Postgres URL)
  - `EMBEDDINGS_PROVIDER` (`ollama|tei|openai|vertex|other`)
  - `EMBEDDINGS_MODEL` (e.g., `nomic-embed-text`)
  - `VECTOR_DIM` (defaults 768 in DEV)
  - `RERANK_PROVIDER` (optional)

---

## Risks and Mitigations

- **Dimension mismatches**
  - Mitigation: `VECTOR_DIM` is explicit in `rag-api`; legacy table is not reused. If PROD uses a different model, provision a separate table/index or a second vector column.

- **Provider variability (response shapes)**
  - Mitigation: Use official LangChain embedding classes (OllamaEmbeddings, OpenAIEmbeddings, etc.), normalize vectors before storage.

- **Operational complexity (new service)**
  - Mitigation: Dockerize `rag-api`; health checks; metrics; logs; small API surface.

- **Backwards compatibility**
  - Mitigation: Feature flag routing; keep legacy code until confidence is high; provide backfill utilities.

---

## Timeline & Milestones

- Day 0.5: Pick framework (LangChain + LangGraph) and produce a small demo.
- Day 1: Scaffold `rag-api` with `/status`, `/ingest`, PGVector wiring, and DEV embeddings.
- Day 1.5: Implement `/query` with similarity search and optional rerank; add health/metrics.
- Day 2: Backend integration behind `USE_RAG_API`; end‑to‑end smoke from backend.
- Phase 2 (1–2 days): LangGraph multi‑agent orchestration and SSE progress.

---

## Acceptance Criteria

- `/ingest` stores chunks with embeddings in `rag_documents` with correct dimensions and indexes.
- `/query` returns relevant chunks with scores and citations for test corpus.
- Backend feature flag flips RAG to `rag-api` without changing external APIs.
- Health endpoint reports vector store connectivity and counts; logs are structured.

---

## Scaffolding Checklist (Actionable Tasks)

- [ ] Create `rag-api/` service with FastAPI + Docker + Poetry/requirements.
- [ ] Add Alembic migrations for `rag_documents` (768‑dim vector, indexes).
- [ ] Implement `/status`, `/ingest`, `/query` using LangChain + PGVector.
- [ ] Add provider adapters for embeddings (Ollama/TEI/OpenAI) and config.
- [ ] Add unit/integration tests and a CI smoke job.
- [ ] Add backend client `rag_api_client.py` and feature flag plumbing in `ProjectMemoryService`.
- [ ] Document ops runbook and health checks.
- [ ] Phase 2: Implement LangGraph agents and SSE hooks.

---

## Notes

- We intentionally avoid further edits to the legacy `embedding_chunks` to prevent migration head conflicts and schema thrash experienced earlier.
- DEV defaults to 768 dims. If PROD uses 1536‑dim, we will provision a separate table (e.g., `rag_documents_1536`) or parameterize `VECTOR_DIM` per deployment.
- The existing `docs/master-architecture-map.md` now contains a dedicated section “RAG Engine Migration: LangChain + LangGraph,” serving as the anchor for this transition.
