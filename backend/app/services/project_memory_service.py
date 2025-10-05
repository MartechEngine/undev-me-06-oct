"""
Project Memory Service for RAG and Embeddings

This service handles ingestion, chunking, embedding, and retrieval of project content
for the RAG pipeline. It provides best-in-class semantic search and content management.
"""

import asyncio
import hashlib
import json
from app.core.logging import get_logger
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import re

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from pgvector.sqlalchemy import Vector
import numpy as np

from app.models.project_memory import (
    EmbeddingChunk, ProjectMemorySource, RAGSession, 
    ContentLibraryItem, ContentLibraryVersion
)
from app.services.vertex_ai_service import VertexAIService
from app.core.dependencies import get_db
from app.core.config import settings

logger = get_logger(__name__)


class ContentChunker:
    """
    Advanced content chunking with hybrid semantic and structural awareness.
    """
    
    def __init__(self, target_tokens: int = 1000, overlap_tokens: int = 200):
        self.target_tokens = target_tokens
        self.overlap_tokens = overlap_tokens
        
    def chunk_content(self, content: str, title: str = None, source_type: str = "text") -> List[Dict[str, Any]]:
        """
        Chunk content using hybrid semantic + structural approach.
        
        Returns list of chunks with metadata.
        """
        if source_type == "html":
            return self._chunk_html(content, title)
        elif source_type == "json":
            return self._chunk_json(content, title)
        else:
            return self._chunk_text(content, title)
    
    def _chunk_html(self, html_content: str, title: str = None) -> List[Dict[str, Any]]:
        """Chunk HTML content preserving semantic structure."""
        chunks = []
        
        # Extract structured elements
        sections = self._extract_html_sections(html_content)
        
        for i, section in enumerate(sections):
            chunk_content = section["content"]
            estimated_tokens = len(chunk_content.split()) * 1.3  # Rough token estimate
            
            if estimated_tokens > self.target_tokens * 1.5:
                # Split large sections
                sub_chunks = self._split_large_text(chunk_content)
                for j, sub_chunk in enumerate(sub_chunks):
                    chunks.append({
                        "content": sub_chunk,
                        "title": section.get("heading", title),
                        "chunk_index": len(chunks),
                        "token_count": int(len(sub_chunk.split()) * 1.3),
                        "metadata": {
                            "section_type": section.get("type", "content"),
                            "parent_section": i,
                            "sub_chunk": j,
                            "has_links": bool(re.search(r'<a\s+href=', sub_chunk)),
                            "has_images": bool(re.search(r'<img\s+', sub_chunk))
                        }
                    })
            else:
                chunks.append({
                    "content": chunk_content,
                    "title": section.get("heading", title),
                    "chunk_index": len(chunks),
                    "token_count": int(estimated_tokens),
                    "metadata": {
                        "section_type": section.get("type", "content"),
                        "section_index": i,
                        "has_links": bool(re.search(r'<a\s+href=', chunk_content)),
                        "has_images": bool(re.search(r'<img\s+', chunk_content))
                    }
                })
        
        return chunks
    
    def _chunk_json(self, json_content: str, title: str = None) -> List[Dict[str, Any]]:
        """Chunk JSON content by logical structure."""
        try:
            data = json.loads(json_content)
            chunks = []
            
            if isinstance(data, dict):
                for key, value in data.items():
                    chunk_content = f"{key}: {json.dumps(value, indent=2)}"
                    chunks.append({
                        "content": chunk_content,
                        "title": f"{title} - {key}" if title else key,
                        "chunk_index": len(chunks),
                        "token_count": int(len(chunk_content.split()) * 1.3),
                        "metadata": {
                            "json_key": key,
                            "data_type": type(value).__name__,
                            "is_nested": isinstance(value, (dict, list))
                        }
                    })
            
            return chunks
            
        except json.JSONDecodeError:
            # Fallback to text chunking
            return self._chunk_text(json_content, title)
    
    def _chunk_text(self, text_content: str, title: str = None) -> List[Dict[str, Any]]:
        """Chunk plain text with paragraph and sentence awareness."""
        chunks = []
        paragraphs = text_content.split('\n\n')
        
        current_chunk = ""
        current_tokens = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            para_tokens = len(para.split()) * 1.3
            
            if current_tokens + para_tokens > self.target_tokens and current_chunk:
                # Save current chunk
                chunks.append({
                    "content": current_chunk.strip(),
                    "title": title,
                    "chunk_index": len(chunks),
                    "token_count": int(current_tokens),
                    "metadata": {
                        "paragraph_count": current_chunk.count('\n\n') + 1,
                        "has_headings": bool(re.search(r'^#{1,6}\s+', current_chunk, re.MULTILINE))
                    }
                })
                
                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk)
                current_chunk = overlap_text + "\n\n" + para if overlap_text else para
                current_tokens = len(current_chunk.split()) * 1.3
            else:
                current_chunk += "\n\n" + para if current_chunk else para
                current_tokens += para_tokens
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                "content": current_chunk.strip(),
                "title": title,
                "chunk_index": len(chunks),
                "token_count": int(current_tokens),
                "metadata": {
                    "paragraph_count": current_chunk.count('\n\n') + 1,
                    "has_headings": bool(re.search(r'^#{1,6}\s+', current_chunk, re.MULTILINE))
                }
            })
        
        return chunks
    
    def _extract_html_sections(self, html: str) -> List[Dict[str, Any]]:
        """Extract semantic sections from HTML."""
        # Simplified HTML section extraction
        sections = []
        
        # Find headings and their content
        heading_pattern = r'<h([1-6])[^>]*>(.*?)</h\1>'
        content_pattern = r'<p[^>]*>(.*?)</p>'
        
        headings = re.finditer(heading_pattern, html, re.IGNORECASE | re.DOTALL)
        
        for heading in headings:
            level = int(heading.group(1))
            heading_text = re.sub(r'<[^>]+>', '', heading.group(2)).strip()
            
            # Find content after this heading
            start_pos = heading.end()
            next_heading = re.search(r'<h[1-6][^>]*>', html[start_pos:], re.IGNORECASE)
            end_pos = start_pos + next_heading.start() if next_heading else len(html)
            
            section_html = html[start_pos:end_pos]
            section_text = re.sub(r'<[^>]+>', ' ', section_html)
            section_text = re.sub(r'\s+', ' ', section_text).strip()
            
            if section_text:
                sections.append({
                    "type": f"heading_level_{level}",
                    "heading": heading_text,
                    "content": section_text
                })
        
        return sections
    
    def _split_large_text(self, text: str) -> List[str]:
        """Split large text into smaller chunks."""
        sentences = re.split(r'[.!?]+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            if len((current_chunk + sentence).split()) * 1.3 > self.target_tokens:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk += ". " + sentence if current_chunk else sentence
        
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from the end of current chunk."""
        words = text.split()
        overlap_words = words[-self.overlap_tokens:] if len(words) > self.overlap_tokens else []
        return " ".join(overlap_words)


class ProjectMemoryService:
    """
    Best-in-class project memory service with advanced RAG capabilities.
    """
    
    def __init__(self):
        self.vertex_ai = VertexAIService()
        self.chunker = ContentChunker()
    
    def _normalize_vector(self, vec: List[float]) -> List[float]:
        """Pad or truncate embedding vectors to settings.EMBEDDING_VECTOR_DIM."""
        target = getattr(settings, "EMBEDDING_VECTOR_DIM", 1536)
        if not vec:
            return [0.0] * target
        if len(vec) == target:
            return vec
        if len(vec) > target:
            return vec[:target]
        # pad
        return vec + [0.0] * (target - len(vec))
        
    async def ingest_content(
        self, 
        project_id: int, 
        source_id: str, 
        source_type: str, 
        content: str, 
        title: str = None,
        metadata: Dict[str, Any] = None,
        db: Session = None
    ) -> Dict[str, Any]:
        """
        Ingest content into project memory with chunking and embedding.
        
        Returns ingestion summary with chunk count and status.
        """
        # Feature-flagged path to rag-api
        if getattr(settings, "USE_RAG_API", False):
            # Lazy import to avoid circulars at import time
            from app.clients.rag_api_client import client as rag_client
            resp = await rag_client.ingest(
                project_id=project_id,
                source_id=source_id,
                source_type=source_type,
                title=title,
                content=content,
                metadata=metadata or {},
            )
            # Response already matches expected shape
            return resp
        if db is None:
            db = next(get_db())
        
        try:
            # Create content hash for deduplication
            content_hash = hashlib.sha256(content.encode()).hexdigest()
            
            # Check if already processed
            existing_source = db.query(ProjectMemorySource).filter(
                and_(
                    ProjectMemorySource.project_id == project_id,
                    ProjectMemorySource.source_id == source_id,
                    ProjectMemorySource.content_hash == content_hash
                )
            ).first()
            
            if existing_source and existing_source.status == "completed":
                return {
                    "status": "already_processed",
                    "source_id": source_id,
                    "chunk_count": existing_source.chunk_count,
                    "message": "Content already processed with same hash"
                }
            
            # Create or update source record
            source_record = existing_source or ProjectMemorySource(
                project_id=project_id,
                source_id=source_id,
                source_type=source_type
            )
            
            source_record.status = "processing"
            source_record.title = title
            source_record.content_hash = content_hash
            source_record.updated_at = datetime.utcnow()
            
            if not existing_source:
                db.add(source_record)
            db.commit()
            
            # Chunk content
            start_time = datetime.utcnow()
            chunks = self.chunker.chunk_content(content, title, source_type)
            
            # Generate embeddings and store chunks
            chunk_records = []
            total_tokens = 0
            
            for chunk_data in chunks:
                # Generate embedding
                _emb_list = await self.vertex_ai.generate_embeddings([chunk_data["content"]])
                embedding = self._normalize_vector(_emb_list[0] if _emb_list else [])
                
                # Create chunk record
                chunk_record = EmbeddingChunk(
                    project_id=project_id,
                    source_id=source_id,
                    source_type=source_type,
                    checksum=hashlib.sha256(
                        f"{source_id}:{chunk_data['chunk_index']}:{chunk_data['content'][:100]}"
                        .encode()
                    ).hexdigest(),
                    content=chunk_data["content"],
                    title=chunk_data.get("title"),
                    meta_json={
                        **(metadata or {}),
                        **chunk_data.get("metadata", {})
                    },
                    embedding=embedding,
                    chunk_index=chunk_data["chunk_index"],
                    token_count=chunk_data["token_count"]
                )
                
                chunk_records.append(chunk_record)
                total_tokens += chunk_data["token_count"]
            
            # Batch insert chunks
            db.add_all(chunk_records)
            
            # Update source record
            processing_duration = (datetime.utcnow() - start_time).total_seconds() * 1000
            source_record.status = "completed"
            source_record.chunk_count = len(chunks)
            source_record.total_tokens = total_tokens
            source_record.last_ingested_at = datetime.utcnow()
            source_record.processing_duration_ms = int(processing_duration)
            
            db.commit()
            
            logger.info("Content ingested", chunk_count=len(chunks), project_id=project_id, source_id=source_id)
            
            return {
                "status": "completed",
                "source_id": source_id,
                "chunk_count": len(chunks),
                "total_tokens": total_tokens,
                "processing_duration_ms": int(processing_duration)
            }
            
        except Exception as e:
            logger.error("Error ingesting content", exc_info=e)
            
            # Update source record with error
            if 'source_record' in locals():
                source_record.status = "failed"
                source_record.error_message = str(e)
                db.commit()
            
            raise
    
    async def semantic_search(
        self,
        project_id: int,
        query: str,
        source_types: Optional[List[str]] = None,
        limit: int = 20,
        similarity_threshold: float = 0.7,
        rerank: bool = False,
        db: Session = None
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search across project memory.
        
        Returns ranked list of relevant chunks with similarity scores.
        """
        # Feature-flagged path to rag-api
        if getattr(settings, "USE_RAG_API", False):
            from app.clients.rag_api_client import client as rag_client
            rag_resp = await rag_client.query(
                project_id=project_id,
                query=query,
                top_k=limit,
                threshold=max(0.0, similarity_threshold),
                rerank=rerank,
            )
            results: List[Dict[str, Any]] = []
            for ch in rag_resp.get("results", []):
                results.append({
                    "chunk_id": ch.get("id"),
                    "content": ch.get("content"),
                    "title": ch.get("title"),
                    "source_id": ch.get("source_id"),
                    "source_type": ch.get("source_type"),
                    "similarity_score": float(ch.get("similarity_score", 0.0)),
                    "token_count": ch.get("token_count"),
                    "chunk_index": ch.get("chunk_index"),
                    "metadata": ch.get("metadata", {}),
                    "created_at": ch.get("created_at"),
                })
            return results[:limit]
        if db is None:
            db = next(get_db())
        
        # Generate query embedding
        _emb_list = await self.vertex_ai.generate_embeddings([query])
        query_embedding = self._normalize_vector(_emb_list[0] if _emb_list else [])
        
        # Build base query
        base_query = db.query(
            EmbeddingChunk,
            EmbeddingChunk.embedding.cosine_distance(query_embedding).label("distance")
        ).filter(
            EmbeddingChunk.project_id == project_id
        )
        
        # Apply source type filters
        if source_types:
            base_query = base_query.filter(EmbeddingChunk.source_type.in_(source_types))
        
        # Apply similarity threshold and ordering
        # Only apply a threshold when > 0 to avoid filtering everything out when distances are ~1.0
        # Use a small epsilon to include borderline matches.
        epsilon = 1e-6
        distance_expr = EmbeddingChunk.embedding.cosine_distance(query_embedding)
        if similarity_threshold and similarity_threshold > 0:
            base_query = base_query.filter(distance_expr <= (1 - similarity_threshold) + epsilon)
        # Exclude NaN distances (in Postgres, NaN != NaN)
        base_query = base_query.filter(distance_expr == distance_expr)
        results = base_query.order_by("distance").limit(limit * 2 if rerank else limit).all()
        
        # Convert to response format
        chunks = []
        for chunk, distance in results:
            try:
                similarity_score = 1 - float(distance)
                if similarity_score != similarity_score:  # NaN check
                    continue
            except Exception:
                continue
            
            chunks.append({
                "chunk_id": str(chunk.id),
                "content": chunk.content,
                "title": chunk.title,
                "source_id": chunk.source_id,
                "source_type": chunk.source_type,
                "similarity_score": float(similarity_score),
                "token_count": chunk.token_count,
                "chunk_index": chunk.chunk_index,
                "metadata": chunk.meta_json or {},
                "created_at": chunk.created_at.isoformat()
            })
        
        # Optional re-ranking with Gemini
        if rerank and len(chunks) > limit:
            chunks = await self._rerank_chunks(query, chunks, limit)
        
        return chunks[:limit]
    
    async def _rerank_chunks(self, query: str, chunks: List[Dict], target_count: int) -> List[Dict]:
        """Re-rank chunks using Gemini for better relevance."""
        try:
            # Prepare chunks for re-ranking
            chunk_texts = [f"Title: {chunk.get('title', 'N/A')}\nContent: {chunk['content'][:500]}..." 
                          for chunk in chunks]
            
            # Use Gemini to score relevance
            rerank_prompt = f"""
            Query: {query}
            
            Rate the relevance of each chunk to the query on a scale of 0-10.
            Return only a JSON array of scores, one for each chunk.
            
            Chunks:
            {json.dumps(chunk_texts, indent=2)}
            """
            
            response = await self.vertex_ai.generate_text(
                prompt=rerank_prompt,
                temperature=0.1,
                max_tokens=200
            )
            
            # Parse scores
            scores = json.loads(response.strip())
            
            # Apply re-ranking scores
            for i, chunk in enumerate(chunks):
                if i < len(scores):
                    chunk["rerank_score"] = scores[i]
                    # Combine similarity and rerank scores
                    chunk["combined_score"] = (chunk["similarity_score"] * 0.6) + (scores[i] / 10 * 0.4)
                else:
                    chunk["rerank_score"] = 0
                    chunk["combined_score"] = chunk["similarity_score"] * 0.6
            
            # Sort by combined score
            chunks.sort(key=lambda x: x["combined_score"], reverse=True)
            
        except Exception as e:
            logger.warning("Re-ranking failed, using similarity scores only", exc_info=e)
        
        return chunks
    
    async def get_source_status(self, project_id: int, source_id: str = None, db: Session = None) -> Dict[str, Any]:
        """Get ingestion status for project sources."""
        if db is None:
            db = next(get_db())
        
        query = db.query(ProjectMemorySource).filter(ProjectMemorySource.project_id == project_id)
        
        if source_id:
            query = query.filter(ProjectMemorySource.source_id == source_id)
        
        sources = query.all()
        
        if source_id and sources:
            source = sources[0]
            return {
                "source_id": source.source_id,
                "source_type": source.source_type,
                "status": source.status,
                "chunk_count": source.chunk_count,
                "total_tokens": source.total_tokens,
                "last_ingested_at": source.last_ingested_at.isoformat() if source.last_ingested_at else None,
                "error_message": source.error_message
            }
        
        # Return summary for all sources
        status_summary = {
            "total_sources": len(sources),
            "by_status": {},
            "by_type": {},
            "total_chunks": 0,
            "total_tokens": 0
        }
        
        for source in sources:
            # Count by status
            status_summary["by_status"][source.status] = status_summary["by_status"].get(source.status, 0) + 1
            
            # Count by type
            status_summary["by_type"][source.source_type] = status_summary["by_type"].get(source.source_type, 0) + 1
            
            # Aggregate totals
            status_summary["total_chunks"] += source.chunk_count or 0
            status_summary["total_tokens"] += source.total_tokens or 0
        
        return status_summary
    
    async def reindex_project(self, project_id: int, source_types: Optional[List[str]] = None, db: Session = None) -> Dict[str, Any]:
        """Re-index all or specific source types for a project."""
        if db is None:
            db = next(get_db())
        
        # Get sources to reindex
        query = db.query(ProjectMemorySource).filter(ProjectMemorySource.project_id == project_id)
        
        if source_types:
            query = query.filter(ProjectMemorySource.source_type.in_(source_types))
        
        sources = query.all()
        
        results = {
            "project_id": project_id,
            "total_sources": len(sources),
            "reindexed": 0,
            "failed": 0,
            "errors": []
        }
        
        for source in sources:
            try:
                # Mark for reprocessing
                source.status = "pending"
                source.error_message = None
                db.commit()
                
                # Note: Actual content re-ingestion would need the original content
                # This is a placeholder for the reindexing logic
                results["reindexed"] += 1
                
            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"Source {source.source_id}: {str(e)}")
        
        return results




