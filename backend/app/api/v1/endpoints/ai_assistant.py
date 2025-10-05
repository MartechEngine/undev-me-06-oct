"""
Global AI Assistant API Endpoints

RESTful API endpoints for the floating AI chat interface that provides
conversational AI assistance grounded in Project Memory.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
import uuid

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.ai_assistant import AIConversation, AIMessage, AIAssistantAction
from app.crud import ai_assistant as ai_assistant_crud
from app.services.ai_assistant_service import AIAssistantService
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


# Request/Response Models
class MessageCreate(BaseModel):
    content: str = Field(..., description="Message content from user")
    context_type: Optional[str] = Field("general", description="Context type for the conversation")
    project_id: Optional[int] = Field(None, description="Optional project context")


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: str
    model_used: Optional[str] = None
    tokens_used: int = 0
    processing_time_ms: Optional[int] = None
    citations: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[str] = None


class ConversationResponse(BaseModel):
    id: str
    title: Optional[str]
    context_type: str
    is_active: bool
    started_at: str
    last_message_at: str
    project_id: Optional[int] = None
    message_count: int = 0


class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse]


@router.post("/ai-assistant/conversations", response_model=ConversationResponse)
async def create_conversation(
    project_id: Optional[int] = None,
    context_type: str = "general",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new AI Assistant conversation session.
    """
    try:
        conversation = ai_assistant_crud.create_conversation(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            context_type=context_type
        )
        
        return ConversationResponse(
            id=str(conversation.id),
            title=conversation.title,
            context_type=conversation.context_type,
            is_active=conversation.is_active,
            started_at=conversation.started_at.isoformat(),
            last_message_at=conversation.last_message_at.isoformat(),
            project_id=conversation.project_id,
            message_count=0
        )
        
    except Exception as e:
        logger.error(f"Failed to create AI conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create conversation")


@router.get("/ai-assistant/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    active_only: bool = Query(True, description="Only return active conversations"),
    limit: int = Query(20, ge=1, le=100, description="Number of conversations to return"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List AI Assistant conversations for the current user.
    """
    try:
        conversations = ai_assistant_crud.get_user_conversations(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            active_only=active_only,
            limit=limit
        )
        
        return [
            ConversationResponse(
                id=str(conv.id),
                title=conv.title,
                context_type=conv.context_type,
                is_active=conv.is_active,
                started_at=conv.started_at.isoformat(),
                last_message_at=conv.last_message_at.isoformat(),
                project_id=conv.project_id,
                message_count=len(conv.messages)
            )
            for conv in conversations
        ]
        
    except Exception as e:
        logger.error(f"Failed to list conversations: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list conversations")


@router.get("/ai-assistant/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific AI Assistant conversation with all messages.
    """
    try:
        conversation = ai_assistant_crud.get_conversation(
            db=db,
            conversation_id=uuid.UUID(conversation_id),
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        messages = [
            MessageResponse(
                id=str(msg.id),
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at.isoformat(),
                model_used=msg.model_used,
                tokens_used=msg.tokens_used,
                processing_time_ms=msg.processing_time_ms,
                citations=msg.citations,
                confidence_score=msg.confidence_score
            )
            for msg in conversation.messages
        ]
        
        return ConversationDetailResponse(
            id=str(conversation.id),
            title=conversation.title,
            context_type=conversation.context_type,
            is_active=conversation.is_active,
            started_at=conversation.started_at.isoformat(),
            last_message_at=conversation.last_message_at.isoformat(),
            project_id=conversation.project_id,
            message_count=len(messages),
            messages=messages
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    except Exception as e:
        logger.error(f"Failed to get conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get conversation")


@router.post("/ai-assistant/conversations/{conversation_id}/messages", response_model=MessageResponse)
async def send_message(
    conversation_id: str,
    message: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to the AI Assistant and get a response.
    """
    try:
        # Verify conversation ownership
        conversation = ai_assistant_crud.get_conversation(
            db=db,
            conversation_id=uuid.UUID(conversation_id),
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Create user message
        user_message = ai_assistant_crud.create_message(
            db=db,
            conversation_id=conversation.id,
            role="user",
            content=message.content
        )
        
        # Get AI response using the service
        ai_service = AIAssistantService(db)
        ai_response = await ai_service.generate_response(
            conversation_id=conversation.id,
            user_message=message.content,
            project_id=message.project_id or conversation.project_id,
            context_type=message.context_type
        )
        
        # Create AI message
        ai_message = ai_assistant_crud.create_message(
            db=db,
            conversation_id=conversation.id,
            role="assistant",
            content=ai_response.content,
            model_used=ai_response.model_used,
            tokens_used=ai_response.tokens_used,
            processing_time_ms=ai_response.processing_time_ms,
            project_memory_used=ai_response.project_memory_used,
            citations=ai_response.citations,
            confidence_score=ai_response.confidence_score
        )
        
        # Update conversation last message time
        ai_assistant_crud.update_conversation_activity(db=db, conversation_id=conversation.id)
        
        return MessageResponse(
            id=str(ai_message.id),
            role=ai_message.role,
            content=ai_message.content,
            created_at=ai_message.created_at.isoformat(),
            model_used=ai_message.model_used,
            tokens_used=ai_message.tokens_used,
            processing_time_ms=ai_message.processing_time_ms,
            citations=ai_message.citations,
            confidence_score=ai_message.confidence_score
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    except Exception as e:
        logger.error(f"Failed to send message: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to send message")


@router.put("/ai-assistant/conversations/{conversation_id}/end")
async def end_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    End an AI Assistant conversation.
    """
    try:
        conversation = ai_assistant_crud.get_conversation(
            db=db,
            conversation_id=uuid.UUID(conversation_id),
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        ai_assistant_crud.end_conversation(db=db, conversation_id=conversation.id)
        
        return {"message": "Conversation ended successfully"}
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    except Exception as e:
        logger.error(f"Failed to end conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to end conversation")


@router.put("/ai-assistant/conversations/{conversation_id}/title")
async def update_conversation_title(
    conversation_id: str,
    title: str = Query(..., description="New conversation title"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update the title of an AI Assistant conversation.
    """
    try:
        conversation = ai_assistant_crud.get_conversation(
            db=db,
            conversation_id=uuid.UUID(conversation_id),
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        ai_assistant_crud.update_conversation_title(
            db=db,
            conversation_id=conversation.id,
            title=title
        )
        
        return {"message": "Conversation title updated successfully"}
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    except Exception as e:
        logger.error(f"Failed to update conversation title: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update conversation title")




