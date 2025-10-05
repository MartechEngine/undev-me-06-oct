# Local LLM for Development (Ollama on Windows)

> Status: IMPLEMENTED in DEV (Ollama path). Backend prefers Local LLM when `DEV_MODE=true` and `USE_LOCAL_LLM=true`. Verified end-to-end with embeddings (768-dim) and RAG search via both legacy in-process and rag-api paths.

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

Verification summary (2025-09-22/23):
- Local LLM embeddings: OK (768-dim via `nomic-embed-text`).
- Backend legacy RAG: OK after lowering thresholds and filtering NaN distances.
- Backend via rag-api (feature flag `USE_RAG_API=true`): OK; search returns expected matches.

## Code wiring (high level)
- Create `backend/app/services/local_llm_service.py` with:
  - `generate_text(prompt, temperature, max_tokens, ...)` via POST `/api/generate` on Ollama.
  - `generate_embeddings(texts: List[str])` via POST `/api/embeddings` (iterate over inputs).
- Update `backend/app/services/vertex_ai_service.py` to:
  - On init, if `settings.DEV_MODE and settings.USE_LOCAL_LLM`, instantiate `LocalLLMService`.
  - In `generate_text` and `generate_embeddings`, call the local service when present; otherwise use existing mocks (DEV) or prod path.
- Fix `backend/app/services/project_memory_service.py` to use plural `generate_embeddings([text])` and index the first vector (was calling a non-existent singular method).

No prod code path is changed. Prod deployments set `USE_LOCAL_LLM=false`.

## Step-by-step: Bring-up and verify
1. Start core app services (Dev):
   - `docker-compose -f docker-compose.dev.yml up -d postgres redis backend --no-build`
2. Ensure Ollama is running locally and the models are present:
   - `ollama list`
3. Update `backend/.env` with the config above and restart backend container:
   - `docker-compose restart backend`
4. Quick smoke from host (backend should log "Using LocalLLMService" on startup when configured):
   - Textgen round-trip (via Ollama directly):
     ```bash
     curl http://localhost:11434/api/generate -d '{
       "model":"llama3.1:8b-instruct-q4_K_M",
       "prompt":"Write a one-line product tagline about a fast SEO audit tool.",
       "stream":false
     }'
     ```
   - Embedding round-trip:
     ```bash
     curl http://localhost:11434/api/embeddings -d '{
       "model":"nomic-embed-text",
       "input":"Search engine optimization audit for ecommerce"
     }'
     ```
5. App-level smoke (from inside backend): open a shell in the backend container and hit a minimal Python snippet:
   - `docker-compose exec backend bash`
   - `python - << 'PY'
from app.services.local_llm_service import LocalLLMService
from app.core.config import settings
import asyncio

async def main():
    svc = LocalLLMService()
    txt = await svc.generate_text("Say hi from local LLM")
    emb = await svc.generate_embeddings(["hello world"])
    print("GEN:", txt[:80])
    print("EMB len:", len(emb[0]))

asyncio.run(main())
PY`

Expect a string response and an embedding vector length ~768.

## Where the local LLM is used in this app
- `backend/app/services/ai_writer_service.py` → uses `AIAssistantService` → generation paths use `VertexAIService` underneath.
- `backend/app/services/rag_pipeline.py` → uses `VertexAIService.generate_text(...)` for query enhancement, generation, and fact-check; embeddings retrieved by `ProjectMemoryService`.
- `backend/app/services/project_memory_service.py` → generates query and chunk embeddings → now routed to local embeddings when enabled.
- `backend/app/services/ai_agent_service.py` → high-level analysis using `VertexAIService.generate_text(...)` and RAG.
- Vision (AI Insight Overlay) & Imagen: remain mocked in dev; local image/vision is out of scope for now.

## Model tuning and performance tips
- Start with `q4_K_M` quant for 7–8B models. If VRAM pressure occurs, test `q4_0` or smaller 3B models.
- For longer outputs, raise `max_tokens` (`num_predict`) to 1536–2048.
- For factuality in RAG, reduce `temperature` to 0.2–0.4.
- Embeddings are CPU-friendly; they will be fast even without GPU.

## Rollback / disable local LLM quickly
Set `USE_LOCAL_LLM=false` in `.env` and restart backend. The app will go back to dev mocks.

## Future enhancements (optional)
- Add an OpenAI-compatible client branch to `LocalLLMService` (LM Studio, llama.cpp server) toggled by `LOCAL_LLM_PROVIDER`.
- Add a local reranker model (e.g., `bge-reranker` via vLLM/TEI) and update `_rerank_chunks()` to call it.
- Add streaming support to generation for UI live updates.

---

## Appendices
### A. Ollama API shapes used
- Generate:
  - POST `/api/generate` with `{ model, prompt, options: { temperature, top_p, num_predict }, stream: false }`
  - Response: `{ response: string, ... }`
- Embeddings:
  - POST `/api/embeddings` with `{ model, input }`
  - Response: `{ embedding: number[] }`

### B. Quick checklist
- Models pulled: `llama3.1:8b-instruct-q4_K_M`, `nomic-embed-text`
- Backend `.env` updated with local LLM flags
- Backend restarted; logs indicate local LLM enabled
- Text/embedding smoke calls succeed
- RAG features function using local embeddings
