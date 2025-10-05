"""
Minimal CRUD adapter for Project Memory used by AI services.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.project_memory import EmbeddingChunk


def search_project_memory(
    db: Session,
    project_id: int,
    query: Optional[str],
    limit: int = 5,
) -> List[EmbeddingChunk]:
    """
    Simple semantic-ish search stub over project memory.
    Currently performs a case-insensitive substring match over content
    and orders by recency. Replace with vector similarity when available.
    """
    q = db.query(EmbeddingChunk).filter(EmbeddingChunk.project_id == project_id)

    if query:
        like = f"%{query}%"
        q = q.filter(EmbeddingChunk.content.ilike(like))

    return (
        q.order_by(desc(EmbeddingChunk.created_at))
        .limit(limit)
        .all()
    )
