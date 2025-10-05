from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum

class ReportStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"

class MarketReport(Base):
    __tablename__ = "market_reports"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    market_topic = Column(String, nullable=False)
    region = Column(String, nullable=True)
    status = Column(SQLAlchemyEnum(ReportStatus), default=ReportStatus.pending, nullable=False, index=True)
    
    report_content = Column(JSON)
    infographics = Column(JSON)
    error_message = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default='now()')
    updated_at = Column(DateTime(timezone=True), server_default='now()', onupdate='now()')

    project = relationship("Project")
    created_by = relationship("User")





