"""
Project Memory Models for RAG and Embeddings

This module defines the database models for storing and managing project memory,
embeddings, and RAG-related data structures.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Index, ForeignKey, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
try:
    from pgvector.sqlalchemy import Vector  # type: ignore
except Exception:
    # Fallback stub for environments without pgvector installed (e.g., docs/OpenAPI export).
    # This will let metadata import succeed; proper pgvector should be installed in prod.
    from sqlalchemy.types import Float as _Float

    class Vector(_Float):  # type: ignore
        def __init__(self, *_args, **_kwargs):
            super().__init__()
import uuid
from datetime import datetime

from app.db.base import Base


class EmbeddingChunk(Base):
    """
    Stores chunked content with embeddings for RAG retrieval.
    
    Each chunk represents a semantically meaningful piece of content
    from various project sources (crawls, PSI, GSC, library assets).
    """
    __tablename__ = "embedding_chunks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    source_id = Column(String(255), nullable=False)  # Source identifier (page_id, asset_id, etc.)
    source_type = Column(String(50), nullable=False)  # crawl, psi, gsc, library, keywords, backlinks
    checksum = Column(String(64), nullable=False)  # Content hash for deduplication
    
    # Content and metadata
    content = Column(Text, nullable=False)  # The actual text content
    title = Column(String(500))  # Optional title/heading
    meta_json = Column(JSON)  # Source-specific metadata
    
    # Embedding vector (1536 dimensions for text-embedding-004)
    embedding = Column(Vector(1536), nullable=False)
    
    # Chunking metadata
    chunk_index = Column(Integer, default=0)  # Position within source document
    token_count = Column(Integer)  # Approximate token count
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="embedding_chunks")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_embedding_chunks_project_source', 'project_id', 'source_type'),
        Index('idx_embedding_chunks_checksum', 'project_id', 'source_id', 'checksum'),
        Index('idx_embedding_chunks_created', 'created_at'),
        # Vector index will be created separately via migration
    )


class ProjectMemorySource(Base):
    """
    Tracks ingestion status and metadata for project memory sources.
    """
    __tablename__ = "project_memory_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    source_id = Column(String(255), nullable=False)
    source_type = Column(String(50), nullable=False)
    
    # Ingestion status
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    chunk_count = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    
    # Content metadata
    title = Column(String(500))
    url = Column(String(2000))
    content_hash = Column(String(64))
    
    # Processing metadata
    last_ingested_at = Column(DateTime)
    error_message = Column(Text)
    processing_duration_ms = Column(Integer)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="memory_sources")
    
    __table_args__ = (
        Index('idx_memory_sources_project_type', 'project_id', 'source_type'),
        Index('idx_memory_sources_status', 'status'),
    )


class RAGSession(Base):
    """
    Tracks RAG generation sessions for cost accounting and debugging.
    """
    __tablename__ = "rag_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Session metadata
    session_type = Column(String(50), nullable=False)  # research, blog, copy, legal, infographic
    prompt_template = Column(String(100))
    
    # Generation parameters
    model_name = Column(String(100))
    temperature = Column(Float)
    max_tokens = Column(Integer)
    
    # Retrieval metadata
    query_text = Column(Text)
    retrieved_chunks = Column(JSON)  # Array of chunk IDs and scores
    rerank_enabled = Column(Boolean, default=False)
    
    # Cost and usage
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    embedding_calls = Column(Integer, default=0)
    total_cost_credits = Column(Integer, default=0)
    
    # Results
    generated_content = Column(Text)
    citations = Column(JSON)  # Array of citation objects
    fact_check_status = Column(String(20))  # passed, failed, skipped
    
    # Status tracking
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    project = relationship("Project", back_populates="rag_sessions")
    user = relationship("User", back_populates="rag_sessions")
    library_items = relationship("ContentLibraryItem", back_populates="source_session")
    
    __table_args__ = (
        Index('idx_rag_sessions_project_user', 'project_id', 'user_id'),
        Index('idx_rag_sessions_created', 'created_at'),
        Index('idx_rag_sessions_type', 'session_type'),
    )


class ContentLibraryItem(Base):
    """
    Versioned content library for storing generated and approved content.
    """
    __tablename__ = "content_library_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Content metadata
    title = Column(String(500), nullable=False)
    content_type = Column(String(50), nullable=False)  # research, blog, copy, legal, infographic
    tags = Column(JSON)  # Array of tags for categorization
    
    # Current version
    current_version = Column(Integer, default=1)
    status = Column(String(20), default="draft")  # draft, approved, published, archived
    
    # Content schema validation
    schema_version = Column(String(20))
    content_json = Column(JSON)  # Structured content following schema
    
    # Source tracking
    source_rag_session_id = Column(UUID(as_uuid=True), ForeignKey("rag_sessions.id"))
    source_prompt = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = Column(DateTime)
    
    # Relationships
    project = relationship("Project", back_populates="library_items")
    created_by_user = relationship("User", back_populates="created_library_items")
    source_session = relationship("RAGSession", back_populates="library_items")
    versions = relationship("ContentLibraryVersion", back_populates="library_item")
    
    __table_args__ = (
        Index('idx_content_library_items_project_type', 'project_id', 'content_type'),
        Index('idx_library_items_status', 'status'),
        Index('idx_library_items_created', 'created_at'),
    )


class ContentLibraryVersion(Base):
    """
    Version history for content library items.
    """
    __tablename__ = "content_library_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    library_item_id = Column(UUID(as_uuid=True), ForeignKey("content_library_items.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Version content
    content_json = Column(JSON, nullable=False)
    schema_version = Column(String(20))
    change_summary = Column(Text)
    
    # Metadata
    word_count = Column(Integer)
    character_count = Column(Integer)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    library_item = relationship("ContentLibraryItem", back_populates="versions")
    created_by_user = relationship("User")
    
    __table_args__ = (
        Index('idx_content_library_versions_item_version', 'library_item_id', 'version_number'),
        Index('idx_content_library_versions_created', 'created_at'),
    )





