# rag-api (LangChain + PGVector)

A FastAPI microservice that encapsulates Retrieval-Augmented Generation ingestion and retrieval using LangChain and pgvector. Designed for feature-flagged integration with the existing Martech Engine backend.

## Features
- /status: Health, model, vector dim, total doc count
- /ingest: Chunk (RecursiveCharacterTextSplitter) → Embed (Ollama) → Upsert to Postgres (pgvector)
- /query: Embed query → Cosine similarity search → Return citations with scores
- Alembic migrations: Creates rag_documents with IVFFLAT index

## Configuration
Environment variables (see `.env.example`):
- RAG_DB_URL (default dev Postgres in docker-compose)
- EMBEDDINGS_PROVIDER=ollama (dev default)
- EMBEDDINGS_MODEL=nomic-embed-text (768-dim)
- VECTOR_DIM=768
- OLLAMA_BASE_URL=http://host.docker.internal:11434

## Local Development
Prereqs:
- Docker Desktop
- Optional: Ollama on host with `nomic-embed-text` pulled

Start services:
```
docker compose -f docker-compose.dev.yml build rag-api backend
docker compose -f docker-compose.dev.yml up -d postgres redis rag-api
```
Run migrations:
```
docker compose -f docker-compose.dev.yml exec rag-api alembic upgrade head
```
Smoke test:
```
curl http://localhost:8100/status
curl -X POST http://localhost:8100/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "source_id": "demo-doc",
    "source_type": "library",
    "title": "Demo",
    "content": "LangChain + PGVector demo content. This is a test paragraph used for RAG ingestion.",
    "metadata": {"category": "demo"}
  }'

curl -X POST http://localhost:8100/query \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "query": "What is this about?",
    "top_k": 5,
    "threshold": 0.0
  }'
```

If embeddings fail (e.g., Ollama not running), ensure:
- Ollama server is running on host
- `ollama pull nomic-embed-text`
- `OLLAMA_BASE_URL` is set to `http://host.docker.internal:11434`

## Backend Integration (Feature-Flagged)
- Flags in `backend/app/core/config.py`:
  - `USE_RAG_API` (default false)
  - `RAG_API_BASE_URL` (default http://rag-api:8100 in docker-compose)
- Client: `backend/app/clients/rag_api_client.py`
- Gate: `ProjectMemoryService.ingest_content()` and `semantic_search()` forward to rag-api when the flag is on.

Enable flag in dev to test end-to-end:
```
# in docker-compose.dev.yml backend service env
USE_RAG_API=true
```

## Data Model
`rag_documents`:
- id (text, UUID)
- project_id (int)
- source_id (text)
- source_type (varchar 50)
- title (text)
- content (text)
- metadata (jsonb) → mapped to attribute `meta_json`
- chunk_index (int)
- token_count (int)
- embedding (vector(VECTOR_DIM), dev 768)
- timestamps

Indexes:
- (project_id, source_type) btree
- IVFFLAT on embedding with vector_cosine_ops

## Roadmap
- Add TEI/OpenAI/Vertex embeddings adapters
- Optional reranker (BGE / LLM-driven)
- Prometheus metrics
- LangGraph Phase 2 agents
