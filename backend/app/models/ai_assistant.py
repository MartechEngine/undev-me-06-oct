"""
Global AI Assistant Models

Database models for the floating AI chat interface that provides
conversational AI assistance grounded in Project Memory.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.base import Base


class AIConversation(Base):
    """
    Represents a conversation session with the Global AI Assistant.
    """
    __tablename__ = "ai_conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Conversation metadata
    title = Column(String(500), nullable=True)  # Auto-generated or user-set title
    context_type = Column(String(50), default="general")  # general, scan_analysis, content_creation, etc.
    is_active = Column(Boolean, default=True)
    
    # Session tracking
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    last_message_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    messages = relationship("AIMessage", back_populates="conversation", cascade="all, delete-orphan")


class AIMessage(Base):
    """
    Individual messages within an AI conversation.
    """
    __tablename__ = "ai_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("ai_conversations.id"), nullable=False, index=True)
    
    # Message content
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # AI-specific metadata
    model_used = Column(String(100), nullable=True)
    tokens_used = Column(Integer, default=0)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Context and grounding
    project_memory_used = Column(JSON, nullable=True)  # References to project memory chunks
    citations = Column(JSON, nullable=True)  # Array of citation objects
    confidence_score = Column(String(20), nullable=True)  # high, medium, low
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    conversation = relationship("AIConversation", back_populates="messages")


class AIAssistantAction(Base):
    """
    Actions triggered by the AI Assistant (e.g., creating content briefs, scheduling tasks).
    """
    __tablename__ = "ai_assistant_actions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("ai_conversations.id"), nullable=False)
    message_id = Column(UUID(as_uuid=True), ForeignKey("ai_messages.id"), nullable=False)
    
    # Action details
    action_type = Column(String(50), nullable=False)  # create_brief, schedule_scan, generate_report, etc.
    action_params = Column(JSON, nullable=False)
    status = Column(String(20), default="pending")  # pending, completed, failed
    
    # Results
    result_data = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    conversation = relationship("AIConversation")
    message = relationship("AIMessage")





