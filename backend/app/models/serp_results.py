from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.sql_types import JSONBType

from app.db.base import Base


class SERPResult(Base):
    __tablename__ = "serp_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    keyword = Column(Text, nullable=False)
    search_engine = Column(Text, default="google")
    location = Column(Text)
    device = Column(Text, default="desktop")

    organic_results = Column(JSONBType())  # list of results
    serp_features = Column(JSONBType())

    checked_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
