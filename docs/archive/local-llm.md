# Local LLM for Development (Archived)

This is an archived copy. The consolidated summary now lives in `docs/review-refactor-done.md`.

---

# Local LLM for Development (Ollama on Windows)

> Status: IMPLEMENTED in DEV (Ollama path). Backend prefers Local LLM when `DEV_MODE=true` and `USE_LOCAL_LLM=true`. Verified end-to-end with embeddings (768-dim) and RAG search via both legacy in-process and rag-api paths.

[Original content preserved below]

## Why this plan
We use Google Vertex AI in production, but during development we want a fast, private, zero-cost local setup for:
- Text generation (AI Writer Studio, AI Assistant, RAG generation)
- Embeddings for semantic search (Project Memory Service)
- Lightweight reranking (implemented via LLM scoring prompts in code)

This plan keeps prod unchanged while enabling a local LLM in DEV via config flags. The backend runs in Docker; the LLM runs on your Windows host and is accessed over `http://host.docker.internal`.

## Summary of changes (completed)
- Added `LocalLLMService` (`backend/app/services/local_llm_service.py`) for text and embeddings against a local server (Ollama default).
- Extended `Settings` in `backend/app/core/config.py` with local LLM toggles and model names.
- Updated `VertexAIService` to prefer Local LLM when `DEV_MODE=true` and `USE_LOCAL_LLM=true`.
- Fixed `ProjectMemoryService` to consistently call the plural embeddings API.
- No changes to prod paths; Vertex AI remains the only prod backend in production.

## Your machine and recommended models
Your PC: Ryzen 5 5500 (6C/12T), 32 GB DDR4, RTX 3050 6 GB.
- Recommended text model: `llama3.1:8b-instruct-q4_K_M` (good quality/perf, fits 6 GB VRAM via quant with partial GPU offload)
  - Alternatives: `mistral:7b-instruct-q4_K_M`, `qwen2.5:7b-instruct-q4_K_M`, `phi3:medium-4k-instruct-q4` (lower VRAM)
- Recommended embeddings model: `nomic-embed-text` (768 dims, matches our default expectations)
  - Alternatives: `mxbai-embed-large` (1024 dims, higher quality; ok for dev if pgvector rows accept larger dims)

With these, expect 10–30 tok/s generation for typical prompts and fast embeddings.

## Install Ollama (Windows)
1. Install NVIDIA GPU drivers (recent) and ensure CUDA runtimes available (Ollama bundles what it needs; latest drivers recommended).
2. Install Ollama for Windows: https://ollama.com/download
3. Open PowerShell and pull models:
   - `ollama pull llama3.1:8b-instruct-q4_K_M`
   - `ollama pull nomic-embed-text`
4. Start Ollama daemon (usually auto-starts). Verify:
   - `curl http://localhost:11434/api/tags`

If you prefer a different local server (LM Studio, text-generation-webui), we can wire it later via the same config by using an OpenAI-compatible shim.

## Networking from Docker to host
Our backend runs in Docker containers. To reach your host Ollama server from inside the container, use:
- Base URL: `http://host.docker.internal:11434`
This is a Docker-for-Desktop special DNS name that resolves to the host.

## Backend configuration (.env)
Add these to `backend/.env` (or equivalent dev env vars). These are already set in `docker-compose.dev.yml` for DEV:

```
# Toggle local LLM usage in DEV only
DEV_MODE=true
USE_LOCAL_LLM=true
LOCAL_LLM_PROVIDER=ollama
LOCAL_LLM_BASE_URL=http://host.docker.internal:11434
LOCAL_LLM_TEXT_MODEL=llama3.1:8b-instruct-q4_K_M
LOCAL_LLM_EMBEDDINGS_MODEL=nomic-embed-text
```

Keep `USE_MOCK_APIS=false` if you want the real local LLM, or `true` if you prefer mocks. The code will prefer local LLM when both `DEV_MODE` and `USE_LOCAL_LLM` are true.

## Quick start (implemented)
1) Ensure Ollama is running on your Windows host and models are pulled:
   - `ollama pull llama3.1:8b-instruct-q4_K_M`
   - `ollama pull nomic-embed-text`
2) Start services:
   - `docker-compose -f docker-compose.dev.yml up -d postgres redis backend rag-api`
   - `docker-compose -f docker-compose.dev.yml exec rag-api alembic upgrade head`
3) Verify Local LLM from backend:
   - `docker-compose -f docker-compose.dev.yml exec backend python -c "import sys, asyncio; sys.path.insert(0, '/app'); import tmp.rag_smoke as s; asyncio.run(s.main())"`
   - Expect: `Smoke EMB dims: 768` and non-zero search results (when `USE_RAG_API=true`)
4) Verify rag-api directly:
   - `Invoke-RestMethod http://localhost:8100/status`
   - `POST /ingest` and `POST /query` as shown below in this doc work end-to-end.

[...truncated for brevity...]
