from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.sql_types import JSONBType

from app.db.base import Base


class GSCResult(Base):
    __tablename__ = "gsc_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    site_url = Column(Text, nullable=False)
    dimensions = Column(JSONBType())  # e.g., ["query", "page"]
    filters = Column(JSONBType())
    results = Column(JSONBType())  # raw aggregated rows

    start_date = Column(DateTime(timezone=True))
    end_date = Column(DateTime(timezone=True))
    fetched_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
