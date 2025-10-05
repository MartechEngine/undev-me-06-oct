from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Index
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector
from .db import Base
from .config import settings


class RagDocument(Base):
    __tablename__ = "rag_documents"

    id = Column(String, primary_key=True)
    project_id = Column(Integer, nullable=False, index=True)
    source_id = Column(String, nullable=False)
    source_type = Column(String(50), nullable=False, default="library")
    title = Column(Text, nullable=True)
    content = Column(Text, nullable=False)
    # use attribute name meta_json to avoid clashing with SQLAlchemy's Base.metadata
    meta_json = Column("metadata", JSONB, nullable=True)
    chunk_index = Column(Integer, nullable=False, default=0)
    token_count = Column(Integer, nullable=True)
    embedding = Column(Vector(settings.VECTOR_DIM), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("ix_rag_documents_project_source_type", "project_id", "source_type"),
    )
