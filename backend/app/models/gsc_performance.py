from sqlalchemy import (
    Column,
    Integer,
    Text,
    Date,
    Numeric,
    ForeignKey,
    Index,
)
from sqlalchemy.sql import func

from app.db.base import Base


class GSCPerformance(Base):
    __tablename__ = "gsc_performance"

    id = Column(Integer, primary_key=True, autoincrement=True)

    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    page = Column(Text, nullable=False)
    query = Column(Text, nullable=False)
    device = Column(Text, nullable=False)
    country = Column(Text, nullable=False)

    clicks = Column(Numeric(10, 2), nullable=False, default=0)
    impressions = Column(Numeric(10, 2), nullable=False, default=0)
    ctr = Column(Numeric(5, 4), nullable=False, default=0)
    position = Column(Numeric(5, 2), nullable=False, default=0)

    created_at = Column(Date, server_default=func.now())

    __table_args__ = (
        Index("idx_gsc_performance_project_date", "project_id", "date"),
        Index("idx_gsc_performance_page", "project_id", "page"),
    )





