---
title: "Local LLM in DEV and Feature-Flagged RAG Cutover"
owner: "Platform Team"
status: "active"
last_review: "2025-09-23"
version: "1.0"
tags: ["local-llm", "ollama", "dev", "rag"]
---

# ADR-0003: Local LLM in DEV and Feature-Flagged RAG Cutover

## Context
Development speed and privacy benefit from running an LLM locally. The backend previously coupled RAG logic in-process, making provider changes difficult.

## Decision
- In development, prefer a local LLM (Ollama) when `DEV_MODE=true` and `USE_LOCAL_LLM=true`.
- Route RAG ingestion/query to a separate `rag-api` when `USE_RAG_API=true`, keeping a legacy fallback path.
- Use 768‑dim embeddings in DEV (e.g., `nomic-embed-text` via Ollama/TEI). PROD remains configurable.

## Consequences
- Faster, private development without cloud costs.
- Clear boundary and safer cutover for RAG via feature flag.
- Different embedding dimensions between DEV and PROD are isolated in separate tables/services.

## Status
- Implemented and verified in DEV: backend smoke and rag-api round-trips succeed.

## References
- `docs/local-llm.md`
- `docs/PHASE_7_RAG_IMPLEMENTATION.md`
- `backend/app/core/config.py` (flags)
- `rag-api/app/` (endpoints, metrics, health)
