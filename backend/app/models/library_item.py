from sqlalchemy import (
    Column,
    Integer,
    Text,
    JSON,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.sql import func

from app.db.base import Base


class LibraryItem(Base):
    __tablename__ = "library_items"

    id = Column(Integer, primary_key=True, autoincrement=True)

    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    type = Column(Text, nullable=False)  # e.g., 'blog_post', 'social_copy', 'landing_page'
    title = Column(Text, nullable=False)
    tags = Column(JSON, nullable=True)  # Array of tag strings
    description = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_library_items_project_type", "project_id", "type"),
        Index("idx_library_items_project_created", "project_id", "created_at"),
    )





