from sqlalchemy import Column, Integer, Text, Boolean, DateTime, ForeignKey, Index, UniqueConstraint, CHAR
from sqlalchemy.sql import func

from app.db.base import Base


class CrawledPage(Base):
    __tablename__ = "crawled_pages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    url = Column(Text, nullable=False)
    url_checksum = Column(CHAR(40), nullable=False)  # sha1 hex (40 chars)

    http_status = Column(Integer)
    robots_allowed = Column(Boolean, server_default="true")
    last_crawled_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("project_id", "url_checksum", name="uq_crawled_pages_project_url"),
        Index("idx_crawled_pages_recent", "project_id", "last_crawled_at"),
    )





