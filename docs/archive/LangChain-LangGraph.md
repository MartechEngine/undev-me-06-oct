# LangChain + LangGraph Migration Plan (Archived)

This is an archived copy. The consolidated summary now lives in `docs/review-refactor-done.md`.

---

# LangChain + LangGraph Migration Plan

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

[Content truncated for brevity; see original in repository history.]
