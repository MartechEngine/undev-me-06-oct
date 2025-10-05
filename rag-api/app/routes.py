from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from typing import List
from uuid import uuid4
from time import perf_counter
from .config import settings
from .db import get_db
from .models import RagDocument
from .schemas import IngestRequest, IngestResponse, QueryRequest, QueryResponse, QueryChunk, StatusResponse
from .embeddings import EmbeddingsProvider
from .chunking import chunk_text
from .metrics import (
    registry,
    generate_latest,
    CONTENT_TYPE_LATEST,
    rag_ingest_requests,
    rag_ingest_failures,
    rag_ingest_latency,
    rag_query_requests,
    rag_query_failures,
    rag_query_latency,
)

router = APIRouter()


@router.get("/status", response_model=StatusResponse)
def status(db: Session = Depends(get_db)):
    total = db.query(RagDocument).count()
    return StatusResponse(
        status="ok",
        model=settings.EMBEDDINGS_MODEL,
        vector_dim=settings.VECTOR_DIM,
        total_documents=total,
    )


@router.get("/healthz")
def healthz():
    return {"status": "ok"}


@router.get("/readyz")
def readyz(db: Session = Depends(get_db)):
    # simple readiness check: ensure DB responds to a trivial query
    _ = db.query(RagDocument).count()
    return {"status": "ready"}


@router.post("/ingest", response_model=IngestResponse)
def ingest(req: IngestRequest, db: Session = Depends(get_db)):
    start = perf_counter()
    rag_ingest_requests.inc()
    # Chunk
    chunks = chunk_text(req.content, req.title)

    # Embed
    provider = EmbeddingsProvider()
    vectors = provider.embed_texts([c["content"] for c in chunks])

    # Persist
    docs: List[RagDocument] = []
    total_tokens = 0
    for i, ch in enumerate(chunks):
        vec = vectors[i]
        doc = RagDocument(
            id=str(uuid4()),
            project_id=req.project_id,
            source_id=req.source_id,
            source_type=req.source_type,
            title=ch.get("title"),
            content=ch["content"],
            meta_json={**(req.metadata or {}), **ch.get("metadata", {})},
            chunk_index=ch["chunk_index"],
            token_count=ch.get("token_count"),
            embedding=vec,
        )
        docs.append(doc)
        total_tokens += ch.get("token_count", 0)

    db.add_all(docs)
    db.commit()

    dur = (perf_counter() - start)
    rag_ingest_latency.observe(dur)
    return IngestResponse(
        status="completed",
        source_id=req.source_id,
        chunk_count=len(docs),
        total_tokens=total_tokens,
        processing_duration_ms=int(dur * 1000),
    )


@router.post("/query", response_model=QueryResponse)
def query(req: QueryRequest, db: Session = Depends(get_db)):
    # Embed query
    start = perf_counter()
    rag_query_requests.inc()
    provider = EmbeddingsProvider()
    qvec = provider.embed_texts([req.query])[0]

    # Similarity search (cosine distance): lower distance = more similar
    q = (
        db.query(
            RagDocument,
            RagDocument.embedding.cosine_distance(qvec).label("distance"),
        )
        .filter(RagDocument.project_id == req.project_id)
        .order_by("distance")
        .limit(req.top_k * 2 if req.rerank else req.top_k)
    )

    rows = q.all()

    results: List[QueryChunk] = []
    for doc, distance in rows:
        score = 1 - float(distance)
        if score < req.threshold:
            continue
        results.append(
            QueryChunk(
                id=doc.id,
                content=doc.content,
                title=doc.title,
                source_id=doc.source_id,
                source_type=doc.source_type,
                similarity_score=score,
                token_count=doc.token_count,
                chunk_index=doc.chunk_index,
                metadata=doc.meta_json or {},
                created_at=doc.created_at.isoformat() if getattr(doc, "created_at", None) else None,
            )
        )

    # TODO: implement optional rerank
    if req.rerank and len(results) > req.top_k:
        results = results[: req.top_k]

    rag_query_latency.observe(perf_counter() - start)
    return QueryResponse(results=results)


@router.get("/metrics")
def metrics() -> Response:
    data = generate_latest(registry)
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
