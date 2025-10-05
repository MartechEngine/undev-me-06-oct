from sqlalchemy import Column, Text, String, DateTime, Boolean, Integer, BigInteger, ForeignKey, CHAR, JSON, Index
from sqlalchemy.sql import func

from app.db.base import Base


class ExternalApiPayload(Base):
    __tablename__ = "external_api_payloads"

    id = Column(Integer, primary_key=True, autoincrement=True)

    provider = Column(Text, nullable=False)
    endpoint = Column(Text, nullable=False)
    params_hash = Column(String(64), nullable=False)

    fetched_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ttl_expires_at = Column(DateTime(timezone=True), nullable=False)
    license_enforced = Column(Boolean, nullable=False, server_default="true")

    gcs_uri = Column(Text, nullable=False)
    checksum_sha256 = Column(CHAR(64), nullable=False)

    owner_project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)

    cost_units = Column(Integer, server_default="0")
    cost_cents = Column(Integer, server_default="0")

    derived_metrics = Column(JSON, server_default="{}")

    __table_args__ = (
        # Optimize hot lookups used by data_banks cached_payload_decision/latest_payload_by_hash
        Index("ix_eap_provider_endpoint_params", "provider", "endpoint", "params_hash"),
        Index("ix_eap_owner_provider", "owner_project_id", "provider"),
    )





