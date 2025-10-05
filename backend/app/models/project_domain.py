from enum import Enum as PyEnum

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Enum,
    JSON,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class ProjectDomainType(str, PyEnum):
    PRIMARY = "primary"
    COMPETITOR = "competitor"


class DomainValidationState(str, PyEnum):
    PENDING = "pending"
    VALIDATING = "validating"
    VALID = "valid"
    INVALID = "invalid"
    FAILED = "failed"


class ProjectDomain(Base):
    __tablename__ = "project_domains"
    __table_args__ = (
        UniqueConstraint("project_id", "domain", name="uq_project_domains_project_domain"),
    )

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    domain = Column(String(255), nullable=False)
    type = Column(
        Enum(
            ProjectDomainType,
            name="project_domain_type",
            # Ensure SQLAlchemy binds/stores the Enum's VALUE (e.g., "competitor")
            # instead of the NAME (e.g., "COMPETITOR"), matching the DB enum labels.
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    position = Column(Integer, nullable=False, default=0)
    is_primary = Column(Boolean, nullable=False, default=False)
    validation_state = Column(String(20), nullable=False, default=DomainValidationState.PENDING.value)
    integrations = Column(JSON, nullable=False, default=dict, server_default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship(
        "Project",
        back_populates="domains",
        foreign_keys=[project_id],
    )
    validation_results = relationship(
        "DomainValidationResult",
        back_populates="domain",
        cascade="all, delete-orphan",
    )





