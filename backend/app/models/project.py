from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, func, Table, Index
from sqlalchemy.orm import relationship, synonym
from app.db.base import Base

project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_id", Integer, ForeignKey("projects.id"), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    # Align with DB schema: use owner_id
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # Back-compat for older tests expecting `user_id`
    user_id = synonym("owner_id")
    # unified schema fields
    status = Column(String(20), nullable=False, default="active")  # active | archived | deleted
    primary_domain = Column(String, nullable=True)
    primary_domain_id = Column(Integer, ForeignKey("project_domains.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Set both server and client defaults so inserts never send NULL and DB can default
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        default=func.now(),
        nullable=False,
    )

    owner = relationship("User", back_populates="owned_projects")
    members = relationship("User", secondary=project_members, back_populates="projects")
    folders = relationship("Folder", back_populates="project", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="project", cascade="all, delete-orphan")
    # Back-populates from ScanResult.project
    scan_results = relationship("ScanResult", back_populates="project", cascade="all, delete-orphan")
    # Back-populates from BacklinkProfile.project
    backlink_profiles = relationship("BacklinkProfile", back_populates="project", cascade="all, delete-orphan")
    # Back-populates from TrackedKeyword.project
    tracked_keywords = relationship("TrackedKeyword", back_populates="project", cascade="all, delete-orphan")
    # Back-populates from MarketExplorer.project
    market_explorers = relationship("MarketExplorer", back_populates="project", cascade="all, delete-orphan")
    # Back-populates from Project Memory models
    embedding_chunks = relationship("EmbeddingChunk", back_populates="project", cascade="all, delete-orphan")
    memory_sources = relationship("ProjectMemorySource", back_populates="project", cascade="all, delete-orphan")
    rag_sessions = relationship("RAGSession", back_populates="project", cascade="all, delete-orphan")
    library_items = relationship("ContentLibraryItem", back_populates="project", cascade="all, delete-orphan")
    domains = relationship(
        "ProjectDomain",
        back_populates="project",
        foreign_keys="ProjectDomain.project_id",
        cascade="all, delete-orphan",
    )
    primary_domain_ref = relationship(
        "ProjectDomain",
        foreign_keys=[primary_domain_id],
        post_update=True,
    )
    events = relationship(
        "ProjectEvent",
        back_populates="project",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_project_owner_status", "owner_id", "status"),
        Index("ix_project_owner_domain", "owner_id", "primary_domain"),
        Index("ix_project_primary_domain_id", "primary_domain_id"),
    )





