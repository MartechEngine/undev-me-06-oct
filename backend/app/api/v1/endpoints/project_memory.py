"""
Project Memory API Endpoints

RESTful API endpoints for project memory management, content ingestion,
semantic search, and RAG pipeline operations.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.api.deps import get_db, get_current_user, get_owned_project
from typing import Dict, Any
from app.models.project import Project
from app.models.user import User
from app.services.project_memory_service import ProjectMemoryService
from app.services.rag_pipeline import RAGPipeline, GenerationRequest, ContentType

router = APIRouter()


# Request/Response Models
class ContentIngestionRequest(BaseModel):
    source_id: str = Field(..., description="Unique identifier for the content source")
    source_type: str = Field(..., description="Type of content: crawl, psi, gsc, library, keywords, backlinks")
    content: str = Field(..., description="Raw content to be ingested")
    title: Optional[str] = Field(None, description="Optional title for the content")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., description="Search query text")
    source_types: Optional[List[str]] = Field(None, description="Filter by source types")
    limit: int = Field(20, ge=1, le=100, description="Maximum number of results")
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Minimum similarity score")
    rerank: bool = Field(False, description="Enable AI re-ranking for better relevance")


class RAGGenerationRequest(BaseModel):
    content_type: ContentType = Field(..., description="Type of content to generate")
    prompt: str = Field(..., description="Generation prompt")
    template_id: Optional[str] = Field(None, description="Template identifier")
    brand_voice: Optional[str] = Field("professional", description="Brand voice tone")
    target_audience: Optional[str] = Field(None, description="Target audience description")
    max_length: Optional[int] = Field(None, ge=100, le=5000, description="Maximum content length")
    include_citations: bool = Field(True, description="Include source citations")
    fact_check: bool = Field(True, description="Enable fact-checking")
    temperature: float = Field(0.4, ge=0.0, le=1.0, description="Generation creativity level")


class IngestionResponse(BaseModel):
    status: str
    source_id: str
    chunk_count: int
    total_tokens: int
    processing_duration_ms: int
    message: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]]
    total_results: int
    processing_time_ms: int


class GenerationResponse(BaseModel):
    session_id: str
    content: str
    citations: List[Dict[str, Any]]
    fact_check_status: str
    metadata: Dict[str, Any]
    cost_credits: int
    generation_time_ms: int


# Initialize services
memory_service = ProjectMemoryService()
rag_pipeline = RAGPipeline()


@router.post("/projects/{project_id}/memory/ingest", response_model=IngestionResponse)
async def ingest_content(
    request: ContentIngestionRequest,
    project_id: int = Path(..., description="Project ID"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Ingest content into project memory with chunking and embedding generation.
    
    This endpoint processes content through the following pipeline:
    1. Content validation and deduplication
    2. Intelligent chunking (semantic + structural)
    3. Embedding generation using Vertex AI
    4. Vector storage with metadata
    """
    try:
        result = await memory_service.ingest_content(
            project_id=project_id,
            source_id=request.source_id,
            source_type=request.source_type,
            content=request.content,
            title=request.title,
            metadata=request.metadata,
            db=db
        )
        
        return IngestionResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content ingestion failed: {str(e)}")


@router.post("/projects/{project_id}/memory/search", response_model=SearchResponse)
async def semantic_search(
    request: SemanticSearchRequest,
    project_id: int = Path(..., description="Project ID"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Perform semantic search across project memory using vector similarity.
    
    Features:
    - Cosine similarity search with configurable threshold
    - Source type filtering
    - Optional AI re-ranking for improved relevance
    - Rich metadata and citation information
    """
    import time
    start_time = time.time()
    
    try:
        results = await memory_service.semantic_search(
            project_id=project_id,
            query=request.query,
            source_types=request.source_types,
            limit=request.limit,
            similarity_threshold=request.similarity_threshold,
            rerank=request.rerank,
            db=db
        )
        
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        return SearchResponse(
            query=request.query,
            results=results,
            total_results=len(results),
            processing_time_ms=processing_time_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Semantic search failed: {str(e)}")


@router.post("/projects/{project_id}/memory/generate", response_model=GenerationResponse)
async def generate_content(
    request: RAGGenerationRequest,
    project_id: int = Path(..., description="Project ID"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate content using the RAG pipeline with project memory context.
    
    Pipeline stages:
    1. Query enhancement for better retrieval
    2. Multi-stage semantic retrieval with filtering
    3. Content generation with citations
    4. Optional fact-checking against sources
    """
    try:
        generation_request = GenerationRequest(
            project_id=project_id,
            user_id=current_user.id,
            **request.dict()
        )
        
        result = await rag_pipeline.generate_content(generation_request, db)
        
        return GenerationResponse(
            session_id=result.session_id,
            content=result.content,
            citations=[citation.dict() for citation in result.citations],
            fact_check_status=result.fact_check_status,
            metadata=result.metadata,
            cost_credits=result.cost_credits,
            generation_time_ms=result.generation_time_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")


@router.get("/projects/{project_id}/memory/status", response_model=Dict[str, Any])
async def get_memory_status(
    project_id: int = Path(..., description="Project ID"),
    source_id: Optional[str] = Query(None, description="Specific source ID to check"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get ingestion status and statistics for project memory sources.
    """
    try:
        status = await memory_service.get_source_status(
            project_id=project_id,
            source_id=source_id,
            db=db
        )
        
        return status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get memory status: {str(e)}")


@router.post("/projects/{project_id}/memory/reindex", response_model=Dict[str, Any])
async def reindex_project_memory(
    project_id: int = Path(..., description="Project ID"),
    source_types: Optional[List[str]] = Query(None, description="Source types to reindex"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Re-index project memory sources for updated embeddings or schema changes.
    """
    try:
        result = await memory_service.reindex_project(
            project_id=project_id,
            source_types=source_types,
            db=db
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reindexing failed: {str(e)}")


@router.get("/projects/{project_id}/rag/sessions", response_model=Dict[str, Any])
async def get_rag_sessions(
    project_id: int = Path(..., description="Project ID"),
    content_type: Optional[ContentType] = Query(None, description="Filter by content type"),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of sessions"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get RAG generation session history for the project.
    """
    try:
        sessions = await rag_pipeline.get_session_history(
            project_id=project_id,
            user_id=current_user.id,
            content_type=content_type,
            limit=limit,
            db=db
        )
        
        return {
            "sessions": sessions,
            "total_count": len(sessions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get RAG sessions: {str(e)}")


@router.get("/projects/{project_id}/memory/analytics", response_model=Dict[str, Any])
async def get_memory_analytics(
    project_id: int = Path(..., description="Project ID"),
    days: int = Query(30, ge=1, le=365, description="Analytics time window in days"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get analytics and insights for project memory usage and performance.
    """
    try:
        from datetime import datetime, timedelta
        from sqlalchemy import func, and_
        from app.models.project_memory import EmbeddingChunk, RAGSession
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Memory statistics
        total_chunks = db.query(func.count(EmbeddingChunk.id)).filter(
            EmbeddingChunk.project_id == project_id
        ).scalar()
        
        recent_chunks = db.query(func.count(EmbeddingChunk.id)).filter(
            and_(
                EmbeddingChunk.project_id == project_id,
                EmbeddingChunk.created_at >= cutoff_date
            )
        ).scalar()
        
        # Source type distribution
        source_distribution = db.query(
            EmbeddingChunk.source_type,
            func.count(EmbeddingChunk.id).label('count')
        ).filter(
            EmbeddingChunk.project_id == project_id
        ).group_by(EmbeddingChunk.source_type).all()
        
        # RAG usage statistics
        total_sessions = db.query(func.count(RAGSession.id)).filter(
            RAGSession.project_id == project_id
        ).scalar()
        
        recent_sessions = db.query(func.count(RAGSession.id)).filter(
            and_(
                RAGSession.project_id == project_id,
                RAGSession.created_at >= cutoff_date
            )
        ).scalar()
        
        # Content type usage
        content_type_usage = db.query(
            RAGSession.session_type,
            func.count(RAGSession.id).label('count')
        ).filter(
            RAGSession.project_id == project_id
        ).group_by(RAGSession.session_type).all()
        
        return {
            "memory_stats": {
                "total_chunks": total_chunks,
                "recent_chunks": recent_chunks,
                "source_distribution": {row.source_type: row.count for row in source_distribution}
            },
            "rag_stats": {
                "total_sessions": total_sessions,
                "recent_sessions": recent_sessions,
                "content_type_usage": {row.session_type: row.count for row in content_type_usage}
            },
            "time_window_days": days
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")


@router.delete("/projects/{project_id}/memory/sources/{source_id}", response_model=Dict[str, Any])
async def delete_memory_source(
    project_id: int = Path(..., description="Project ID"),
    source_id: str = Path(..., description="Source ID"),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete all memory chunks for a specific source.
    """
    try:
        from app.models.project_memory import EmbeddingChunk, ProjectMemorySource
        
        # Delete chunks
        deleted_chunks = db.query(EmbeddingChunk).filter(
            and_(
                EmbeddingChunk.project_id == project_id,
                EmbeddingChunk.source_id == source_id
            )
        ).delete()
        
        # Delete source record
        deleted_sources = db.query(ProjectMemorySource).filter(
            and_(
                ProjectMemorySource.project_id == project_id,
                ProjectMemorySource.source_id == source_id
            )
        ).delete()
        
        db.commit()
        
        return {
            "deleted_chunks": deleted_chunks,
            "deleted_sources": deleted_sources,
            "source_id": source_id
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete memory source: {str(e)}")




