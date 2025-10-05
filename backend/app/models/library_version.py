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


class LibraryVersion(Base):
    __tablename__ = "library_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)

    library_item_id = Column(Integer, ForeignKey("library_items.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, nullable=False)  # Incremental version number
    schema_id = Column(Text, nullable=False)  # Schema identifier (e.g., 'blog_post_v1')
    content = Column(JSON, nullable=False)  # Full content snapshot
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_library_versions_item_version", "library_item_id", "version"),
        Index("idx_library_versions_schema", "schema_id"),
        Index("idx_library_versions_created", "created_at"),
    )





