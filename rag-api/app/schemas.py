from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    project_id: int
    source_id: str
    source_type: str = Field(default="library", max_length=50)
    title: Optional[str] = None
    content: str
    metadata: Optional[Dict[str, Any]] = None


class IngestResponse(BaseModel):
    status: str
    source_id: str
    chunk_count: int
    total_tokens: int
    processing_duration_ms: int


class QueryRequest(BaseModel):
    project_id: int
    query: str
    top_k: int = 10
    threshold: float = 0.0
    rerank: bool = False


class QueryChunk(BaseModel):
    id: str
    content: str
    title: Optional[str]
    source_id: str
    source_type: str
    similarity_score: float
    token_count: Optional[int]
    chunk_index: Optional[int]
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None


class QueryResponse(BaseModel):
    results: List[QueryChunk]


class StatusResponse(BaseModel):
    status: str
    model: str
    vector_dim: int
    total_documents: int
