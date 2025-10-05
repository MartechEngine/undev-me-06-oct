from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, CHAR
from sqlalchemy.sql import func

from app.db.base import Base


class PageAsset(Base):
    __tablename__ = "page_assets"

    id = Column(Integer, primary_key=True, autoincrement=True)

    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    page_id = Column(Integer, ForeignKey("crawled_pages.id", ondelete="CASCADE"), nullable=False, index=True)

    asset_type = Column(Text, nullable=False)
    gcs_uri = Column(Text, nullable=False)
    checksum_sha256 = Column(CHAR(64), nullable=False)

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())





