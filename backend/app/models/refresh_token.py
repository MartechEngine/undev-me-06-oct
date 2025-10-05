from __future__ import annotations

from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    rotated_from_id = Column(Integer, ForeignKey("refresh_tokens.id"), nullable=True)
    created_ip = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)

    user = relationship("User")
    rotated_from = relationship("RefreshToken", remote_side=[id])

    __table_args__ = (
        Index("ix_refresh_tokens_user_valid", "user_id", "revoked", "expires_at"),
    )
