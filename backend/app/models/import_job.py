from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.db.base import Base


class ImportJob(Base):
    __tablename__ = "import_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True, nullable=False)

    project_id = Column(Integer, ForeignKey("projects.id"), index=True, nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)

    # 'backlinks' | 'keywords'
    type = Column(String, nullable=False)

    # queued|parsing|validating|batch_upserting|completed|failed
    state = Column(String, default="queued", nullable=False)

    processed_rows = Column(Integer, default=0, nullable=False)
    total_rows = Column(Integer, nullable=True)
    invalid_rows = Column(Integer, default=0, nullable=False)

    error_report_url = Column(String, nullable=True)

    queued_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())





