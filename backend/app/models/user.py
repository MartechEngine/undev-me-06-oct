from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_2fa_enabled = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    owned_projects = relationship("Project", back_populates="owner")
    projects = relationship("Project", secondary="project_members", back_populates="members")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    totp_secrets = relationship("TOTPSecret", back_populates="user", cascade="all, delete-orphan")
    backup_codes = relationship("BackupCode", back_populates="user", cascade="all, delete-orphan")
    # Project Memory back-populates
    rag_sessions = relationship("RAGSession", back_populates="user", cascade="all, delete-orphan")
    created_library_items = relationship("ContentLibraryItem", back_populates="created_by_user", cascade="all, delete-orphan")





