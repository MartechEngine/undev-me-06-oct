---
title: "Deprecate In-Process RAG; Adopt rag-api (LangChain + LangGraph)"
owner: "Platform Team"
status: "active"
last_review: "2025-09-23"
version: "1.0"
tags: ["rag", "langchain", "langgraph", "architecture"]
---

# ADR-0002: Deprecate In-Process RAG; Adopt rag-api

## Context
Legacy RAG lived inside `backend/app/services/project_memory_service.py`, mixing chunking, embeddings, storage, and retrieval against tables expecting legacy dimensions. We experienced: schema thrash, tight coupling, and limited observability.

## Decision
Introduce a separate `rag-api/` microservice using FastAPI + LangChain + PGVector with:
- New `rag_documents` table under rag-api migrations.
- Provider-agnostic embeddings (DEV: 768-dim via Ollama/TEI; PROD configurable).
- Feature-flagged cutover from backend via `USE_RAG_API`.

## Consequences
- Backend surface area unchanged; RAG operations routed to rag-api.
- Legacy `embedding_chunks` remains intact until fully deprecated.
- Better observability: `/healthz`, `/readyz`, `/metrics`, request ID middleware.

## Status
- Implemented in DEV; smoke tests pass via backend and rag-api.

## References
- `docs/PHASE_7_RAG_IMPLEMENTATION.md`
- `docs/LangChain-LangGraph.md`
- `rag-api/app/` source and migrations
