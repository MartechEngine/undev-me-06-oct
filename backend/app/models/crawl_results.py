from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.sql_types import StringArray

from app.db.base import Base


class CrawlResult(Base):
    """
    Crawled page content and metadata stored per project.

    This model is designed to satisfy existing endpoints that expect fields like
    title, meta_description, page_content, h1/h2 tags, internal/external links,
    images, content_type, status_code, and crawl timestamps.
    """

    __tablename__ = "crawl_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    # Page identity
    url = Column(Text, nullable=False)

    # HTTP metadata
    status_code = Column(Integer)
    content_type = Column(Text)

    # Content & SEO metadata
    title = Column(Text)
    meta_description = Column(Text)
    page_content = Column(Text)  # Raw extracted text content for simple analysis

    # Structured elements (arrays of text)
    h1_tags = Column(StringArray(), default=list)
    h2_tags = Column(StringArray(), default=list)
    internal_links = Column(StringArray(), default=list)
    external_links = Column(StringArray(), default=list)
    images = Column(StringArray(), default=list)

    # Timestamps
    crawled_at = Column(DateTime(timezone=True), server_default=func.now())
    last_modified = Column(DateTime(timezone=True))
