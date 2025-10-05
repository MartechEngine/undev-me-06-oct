import uuid
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, func, Boolean
from sqlalchemy.orm import relationship
from app.db.base import Base

class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, nullable=False, index=True)
    token = Column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))
    status = Column(String, nullable=False, default="pending")  # pending, accepted, expired
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

    # The user who sent the invitation
    inviter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    inviter = relationship("User")

    # Optional: The project the user is being invited to
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    project = relationship("Project")





