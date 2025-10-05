"""
AI Writer Studio API Endpoints

Enhanced API endpoints for the AI Writer Studio with three-panel layout,
RAG integration, live scoring, and comprehensive content creation workflow.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
import uuid

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.ai_writer_studio import WritingSession, ContentVersion, ContentTemplate, ContentType, ContentStatus
from app.crud import ai_writer_studio as writer_crud
from app.services.ai_writer_service import AIWriterService
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


# Request/Response Models
class WritingSessionCreate(BaseModel):
    title: str = Field(..., max_length=500)
    content_type: ContentType
    project_id: Optional[int] = None
    template_id: Optional[str] = None
    brief_content: Optional[str] = None
    target_audience: Optional[str] = None


class WritingSessionUpdate(BaseModel):
    title: Optional[str] = None
    brief_content: Optional[str] = None
    main_content: Optional[str] = None
    notes_content: Optional[str] = None
    status: Optional[ContentStatus] = None


class WritingSessionResponse(BaseModel):
    id: str
    title: str
    content_type: str
    status: str
    brief_content: Optional[str] = None
    main_content: Optional[str] = None
    notes_content: Optional[str] = None
    current_score: Optional[float] = None
    score_breakdown: Optional[Dict[str, Any]] = None
    word_count: int = 0
    reading_time_minutes: Optional[float] = None
    research_sources: Optional[List[Dict[str, Any]]] = None
    citations_used: Optional[List[Dict[str, Any]]] = None
    fact_check_status: Optional[str] = None
    ai_suggestions_count: int = 0
    ai_rewrites_count: int = 0
    created_at: str
    updated_at: str
    last_saved_at: Optional[str] = None


class AIAssistanceRequest(BaseModel):
    interaction_type: str = Field(..., description="Type of AI assistance needed")
    panel_context: str = Field(..., description="Which panel: brief, main, or notes")
    user_prompt: str = Field(..., description="User's request or prompt")
    current_content: Optional[str] = Field(None, description="Current content for context")
    target_length: Optional[int] = Field(None, description="Target word count")
    tone: Optional[str] = Field(None, description="Desired tone")
    audience: Optional[str] = Field(None, description="Target audience")


class AIAssistanceResponse(BaseModel):
    interaction_id: str
    response_content: str
    suggestions: Optional[List[str]] = None
    research_sources: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[float] = None
    response_time_ms: int
    tokens_used: int


class ContentScoreRequest(BaseModel):
    content: str
    content_type: ContentType
    target_audience: Optional[str] = None
    seo_keywords: Optional[List[str]] = None


class ContentScoreResponse(BaseModel):
    overall_score: float
    score_breakdown: Dict[str, float]
    recommendations: List[str]
    word_count: int
    reading_time_minutes: float
    readability_grade: Optional[str] = None


class TemplateResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    content_type: str
    category: Optional[str] = None
    brief_template: Optional[str] = None
    main_template: Optional[str] = None
    notes_template: Optional[str] = None
    usage_count: int = 0
    is_public: bool = False
    created_at: str


@router.post("/ai-writer/sessions", response_model=WritingSessionResponse)
async def create_writing_session(
    session_data: WritingSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new AI Writer Studio session with three-panel layout.
    """
    try:
        writer_service = AIWriterService(db)
        
        session = await writer_service.create_session(
            user_id=current_user.id,
            title=session_data.title,
            content_type=session_data.content_type,
            project_id=session_data.project_id,
            template_id=uuid.UUID(session_data.template_id) if session_data.template_id else None,
            brief_content=session_data.brief_content,
            target_audience=session_data.target_audience
        )
        
        return WritingSessionResponse(
            id=str(session.id),
            title=session.title,
            content_type=session.content_type,
            status=session.status,
            brief_content=session.brief_content,
            main_content=session.main_content,
            notes_content=session.notes_content,
            current_score=session.current_score,
            score_breakdown=session.score_breakdown,
            word_count=session.word_count,
            reading_time_minutes=session.reading_time_minutes,
            research_sources=session.research_sources,
            citations_used=session.citations_used,
            fact_check_status=session.fact_check_status,
            ai_suggestions_count=session.ai_suggestions_count,
            ai_rewrites_count=session.ai_rewrites_count,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            last_saved_at=session.last_saved_at.isoformat() if session.last_saved_at else None
        )
        
    except Exception as e:
        logger.error(f"Failed to create writing session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create writing session")


@router.get("/ai-writer/sessions", response_model=List[WritingSessionResponse])
async def list_writing_sessions(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    content_type: Optional[ContentType] = Query(None, description="Filter by content type"),
    status: Optional[ContentStatus] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100, description="Number of sessions to return"),
    offset: int = Query(0, ge=0, description="Number of sessions to skip"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List writing sessions for the current user.
    """
    try:
        sessions = writer_crud.get_user_sessions(
            db=db,
            user_id=current_user.id,
            project_id=project_id,
            content_type=content_type,
            status=status,
            limit=limit,
            offset=offset
        )
        
        return [
            WritingSessionResponse(
                id=str(session.id),
                title=session.title,
                content_type=session.content_type,
                status=session.status,
                brief_content=session.brief_content,
                main_content=session.main_content,
                notes_content=session.notes_content,
                current_score=session.current_score,
                score_breakdown=session.score_breakdown,
                word_count=session.word_count,
                reading_time_minutes=session.reading_time_minutes,
                research_sources=session.research_sources,
                citations_used=session.citations_used,
                fact_check_status=session.fact_check_status,
                ai_suggestions_count=session.ai_suggestions_count,
                ai_rewrites_count=session.ai_rewrites_count,
                created_at=session.created_at.isoformat(),
                updated_at=session.updated_at.isoformat(),
                last_saved_at=session.last_saved_at.isoformat() if session.last_saved_at else None
            )
            for session in sessions
        ]
        
    except Exception as e:
        logger.error(f"Failed to list writing sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list writing sessions")


@router.get("/ai-writer/sessions/{session_id}", response_model=WritingSessionResponse)
async def get_writing_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific writing session with full three-panel content.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        return WritingSessionResponse(
            id=str(session.id),
            title=session.title,
            content_type=session.content_type,
            status=session.status,
            brief_content=session.brief_content,
            main_content=session.main_content,
            notes_content=session.notes_content,
            current_score=session.current_score,
            score_breakdown=session.score_breakdown,
            word_count=session.word_count,
            reading_time_minutes=session.reading_time_minutes,
            research_sources=session.research_sources,
            citations_used=session.citations_used,
            fact_check_status=session.fact_check_status,
            ai_suggestions_count=session.ai_suggestions_count,
            ai_rewrites_count=session.ai_rewrites_count,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            last_saved_at=session.last_saved_at.isoformat() if session.last_saved_at else None
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to get writing session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get writing session")


@router.put("/ai-writer/sessions/{session_id}", response_model=WritingSessionResponse)
async def update_writing_session(
    session_id: str,
    update_data: WritingSessionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update a writing session's content or metadata.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        writer_service = AIWriterService(db)
        updated_session = await writer_service.update_session(
            session_id=session.id,
            update_data=update_data.dict(exclude_unset=True)
        )
        
        return WritingSessionResponse(
            id=str(updated_session.id),
            title=updated_session.title,
            content_type=updated_session.content_type,
            status=updated_session.status,
            brief_content=updated_session.brief_content,
            main_content=updated_session.main_content,
            notes_content=updated_session.notes_content,
            current_score=updated_session.current_score,
            score_breakdown=updated_session.score_breakdown,
            word_count=updated_session.word_count,
            reading_time_minutes=updated_session.reading_time_minutes,
            research_sources=updated_session.research_sources,
            citations_used=updated_session.citations_used,
            fact_check_status=updated_session.fact_check_status,
            ai_suggestions_count=updated_session.ai_suggestions_count,
            ai_rewrites_count=updated_session.ai_rewrites_count,
            created_at=updated_session.created_at.isoformat(),
            updated_at=updated_session.updated_at.isoformat(),
            last_saved_at=updated_session.last_saved_at.isoformat() if updated_session.last_saved_at else None
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to update writing session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update writing session")


@router.post("/ai-writer/sessions/{session_id}/ai-assist", response_model=AIAssistanceResponse)
async def get_ai_assistance(
    session_id: str,
    request: AIAssistanceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get AI assistance for content creation with RAG integration.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        writer_service = AIWriterService(db)
        assistance = await writer_service.get_ai_assistance(
            session_id=session.id,
            interaction_type=request.interaction_type,
            panel_context=request.panel_context,
            user_prompt=request.user_prompt,
            current_content=request.current_content,
            target_length=request.target_length,
            tone=request.tone,
            audience=request.audience
        )
        
        return AIAssistanceResponse(
            interaction_id=str(assistance.interaction_id),
            response_content=assistance.response_content,
            suggestions=assistance.suggestions,
            research_sources=assistance.research_sources,
            confidence_score=assistance.confidence_score,
            response_time_ms=assistance.response_time_ms,
            tokens_used=assistance.tokens_used
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to get AI assistance: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get AI assistance")


@router.post("/ai-writer/sessions/{session_id}/score", response_model=ContentScoreResponse)
async def score_content(
    session_id: str,
    score_request: ContentScoreRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get live content scoring and recommendations.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        writer_service = AIWriterService(db)
        score_result = await writer_service.score_content(
            session_id=session.id,
            content=score_request.content,
            content_type=score_request.content_type,
            target_audience=score_request.target_audience,
            seo_keywords=score_request.seo_keywords
        )
        
        return ContentScoreResponse(
            overall_score=score_result.overall_score,
            score_breakdown=score_result.score_breakdown,
            recommendations=score_result.recommendations,
            word_count=score_result.word_count,
            reading_time_minutes=score_result.reading_time_minutes,
            readability_grade=score_result.readability_grade
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to score content: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to score content")


@router.get("/ai-writer/sessions/{session_id}/versions")
async def get_session_versions(
    session_id: str,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get version history for a writing session.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        versions = writer_crud.get_session_versions(
            db=db,
            session_id=session.id,
            limit=limit
        )
        
        return {
            "versions": [
                {
                    "id": str(version.id),
                    "version_number": version.version_number,
                    "version_label": version.version_label,
                    "change_description": version.change_description,
                    "word_count": version.word_count,
                    "content_score": version.content_score,
                    "ai_assisted": version.ai_assisted,
                    "created_at": version.created_at.isoformat()
                }
                for version in versions
            ]
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to get session versions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get session versions")


@router.get("/ai-writer/templates", response_model=List[TemplateResponse])
async def list_content_templates(
    content_type: Optional[ContentType] = Query(None, description="Filter by content type"),
    category: Optional[str] = Query(None, description="Filter by category"),
    public_only: bool = Query(False, description="Show only public templates"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List available content templates.
    """
    try:
        templates = writer_crud.get_templates(
            db=db,
            user_id=current_user.id if not public_only else None,
            content_type=content_type,
            category=category,
            public_only=public_only
        )
        
        return [
            TemplateResponse(
                id=str(template.id),
                name=template.name,
                description=template.description,
                content_type=template.content_type,
                category=template.category,
                brief_template=template.brief_template,
                main_template=template.main_template,
                notes_template=template.notes_template,
                usage_count=template.usage_count,
                is_public=template.is_public,
                created_at=template.created_at.isoformat()
            )
            for template in templates
        ]
        
    except Exception as e:
        logger.error(f"Failed to list content templates: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list content templates")


@router.delete("/ai-writer/sessions/{session_id}")
async def delete_writing_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a writing session and all its data.
    """
    try:
        session = writer_crud.get_session(
            db=db,
            session_id=uuid.UUID(session_id),
            user_id=current_user.id
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="Writing session not found")
        
        writer_crud.delete_session(db=db, session_id=session.id)
        
        return {"message": "Writing session deleted successfully"}
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except Exception as e:
        logger.error(f"Failed to delete writing session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete writing session")




