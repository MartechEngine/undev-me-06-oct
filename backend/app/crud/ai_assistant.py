"""
CRUD operations for AI Assistant functionality.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime
import uuid

from app.models.ai_assistant import AIConversation, AIMessage, AIAssistantAction


def create_conversation(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    context_type: str = "general"
) -> AIConversation:
    """Create a new AI conversation."""
    conversation = AIConversation(
        user_id=user_id,
        project_id=project_id,
        context_type=context_type,
        is_active=True
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation(
    db: Session,
    conversation_id: uuid.UUID,
    user_id: int
) -> Optional[AIConversation]:
    """Get a conversation by ID, ensuring user ownership."""
    return db.query(AIConversation).filter(
        AIConversation.id == conversation_id,
        AIConversation.user_id == user_id
    ).first()


def get_user_conversations(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    active_only: bool = True,
    limit: int = 20
) -> List[AIConversation]:
    """Get conversations for a user."""
    query = db.query(AIConversation).filter(AIConversation.user_id == user_id)
    
    if project_id:
        query = query.filter(AIConversation.project_id == project_id)
    
    if active_only:
        query = query.filter(AIConversation.is_active == True)
    
    return query.order_by(desc(AIConversation.last_message_at)).limit(limit).all()


def create_message(
    db: Session,
    conversation_id: uuid.UUID,
    role: str,
    content: str,
    model_used: Optional[str] = None,
    tokens_used: int = 0,
    processing_time_ms: Optional[int] = None,
    project_memory_used: Optional[Dict[str, Any]] = None,
    citations: Optional[List[Dict[str, Any]]] = None,
    confidence_score: Optional[str] = None
) -> AIMessage:
    """Create a new message in a conversation."""
    message = AIMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        model_used=model_used,
        tokens_used=tokens_used,
        processing_time_ms=processing_time_ms,
        project_memory_used=project_memory_used,
        citations=citations,
        confidence_score=confidence_score
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def update_conversation_activity(db: Session, conversation_id: uuid.UUID):
    """Update the last message timestamp for a conversation."""
    conversation = db.query(AIConversation).filter(
        AIConversation.id == conversation_id
    ).first()
    
    if conversation:
        conversation.last_message_at = datetime.utcnow()
        db.commit()


def end_conversation(db: Session, conversation_id: uuid.UUID):
    """End a conversation by marking it inactive."""
    conversation = db.query(AIConversation).filter(
        AIConversation.id == conversation_id
    ).first()
    
    if conversation:
        conversation.is_active = False
        conversation.ended_at = datetime.utcnow()
        db.commit()


def update_conversation_title(db: Session, conversation_id: uuid.UUID, title: str):
    """Update the title of a conversation."""
    conversation = db.query(AIConversation).filter(
        AIConversation.id == conversation_id
    ).first()
    
    if conversation:
        conversation.title = title
        db.commit()


def create_assistant_action(
    db: Session,
    conversation_id: uuid.UUID,
    message_id: uuid.UUID,
    action_type: str,
    action_params: Dict[str, Any]
) -> AIAssistantAction:
    """Create a new assistant action."""
    action = AIAssistantAction(
        conversation_id=conversation_id,
        message_id=message_id,
        action_type=action_type,
        action_params=action_params,
        status="pending"
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return action




