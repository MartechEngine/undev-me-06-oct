from sqlalchemy import Column, BigInteger, Text, DateTime, CheckConstraint
from sqlalchemy.sql import func

from app.db.base import Base


class ExternalApiJob(Base):
    __tablename__ = "external_api_jobs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    key = Column(Text, nullable=False)
    provider = Column(Text, nullable=False)
    endpoint = Column(Text, nullable=False)
    params_hash = Column(Text, nullable=False)
    status = Column(Text, nullable=False, default="queued")
    last_error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','succeeded','failed','canceled')",
            name='ck_external_api_jobs_status'
        ),
    )





