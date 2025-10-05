"""
CRUD operations for AI Writer Studio functionality.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from datetime import datetime
import uuid

from app.models.ai_writer_studio import (
    WritingSession, ContentVersion, AIWriterInteraction, ContentTemplate,
    ContentScoreHistory, ContentType, ContentStatus
)


def create_session(
    db: Session,
    user_id: int,
    title: str,
    content_type: str,
    project_id: Optional[int] = None,
    brief_content: Optional[str] = None,
    main_content: Optional[str] = None,
    notes_content: Optional[str] = None
) -> WritingSession:
    """Create a new writing session."""
    session = WritingSession(
        user_id=user_id,
        project_id=project_id,
        title=title,
        content_type=content_type,
        status=ContentStatus.DRAFT,
        brief_content=brief_content,
        main_content=main_content,
        notes_content=notes_content,
        word_count=len((main_content or "").split()) if main_content else 0
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(
    db: Session,
    session_id: uuid.UUID,
    user_id: int
) -> Optional[WritingSession]:
    """Get a writing session by ID, ensuring user ownership."""
    return db.query(WritingSession).filter(
        WritingSession.id == session_id,
        WritingSession.user_id == user_id
    ).first()


def get_user_sessions(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    content_type: Optional[ContentType] = None,
    status: Optional[ContentStatus] = None,
    limit: int = 20,
    offset: int = 0
) -> List[WritingSession]:
    """Get writing sessions for a user with filtering."""
    query = db.query(WritingSession).filter(WritingSession.user_id == user_id)
    
    if project_id:
        query = query.filter(WritingSession.project_id == project_id)
    
    if content_type:
        query = query.filter(WritingSession.content_type == content_type)
    
    if status:
        query = query.filter(WritingSession.status == status)
    
    return query.order_by(desc(WritingSession.updated_at)).offset(offset).limit(limit).all()


def update_session(
    db: Session,
    session_id: uuid.UUID,
    update_data: Dict[str, Any]
) -> WritingSession:
    """Update a writing session."""
    session = db.query(WritingSession).filter(WritingSession.id == session_id).first()
    
    if not session:
        return None
    
    # Calculate word count if main content is updated
    if 'main_content' in update_data and update_data['main_content']:
        update_data['word_count'] = len(update_data['main_content'].split())
        # Estimate reading time (average 200 words per minute)
        update_data['reading_time_minutes'] = update_data['word_count'] / 200.0
    
    # Update fields
    for field, value in update_data.items():
        if hasattr(session, field):
            setattr(session, field, value)
    
    session.last_saved_at = datetime.utcnow()
    db.commit()
    db.refresh(session)
    return session


def delete_session(db: Session, session_id: uuid.UUID):
    """Delete a writing session and all related data."""
    session = db.query(WritingSession).filter(WritingSession.id == session_id).first()
    if session:
        db.delete(session)
        db.commit()


def create_version(
    db: Session,
    session_id: uuid.UUID,
    version_number: int,
    brief_content: Optional[str] = None,
    main_content: Optional[str] = None,
    notes_content: Optional[str] = None,
    version_label: Optional[str] = None,
    change_description: Optional[str] = None,
    changes_made: Optional[Dict[str, Any]] = None,
    ai_assisted: bool = False
) -> ContentVersion:
    """Create a new content version."""
    word_count = len((main_content or "").split()) if main_content else 0
    
    version = ContentVersion(
        session_id=session_id,
        version_number=version_number,
        version_label=version_label,
        change_description=change_description,
        brief_content=brief_content,
        main_content=main_content,
        notes_content=notes_content,
        word_count=word_count,
        changes_made=changes_made,
        ai_assisted=ai_assisted
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def get_session_versions(
    db: Session,
    session_id: uuid.UUID,
    limit: int = 10
) -> List[ContentVersion]:
    """Get version history for a session."""
    return db.query(ContentVersion).filter(
        ContentVersion.session_id == session_id
    ).order_by(desc(ContentVersion.version_number)).limit(limit).all()


def create_ai_interaction(
    db: Session,
    session_id: uuid.UUID,
    interaction_type: str,
    user_prompt: Optional[str] = None,
    ai_response: Optional[str] = None,
    panel_context: Optional[str] = None,
    rag_sources_used: Optional[Dict[str, Any]] = None,
    project_memory_used: Optional[Dict[str, Any]] = None,
    response_time_ms: Optional[int] = None,
    tokens_used: int = 0,
    model_used: Optional[str] = None
) -> AIWriterInteraction:
    """Create a new AI interaction record."""
    interaction = AIWriterInteraction(
        session_id=session_id,
        interaction_type=interaction_type,
        user_prompt=user_prompt,
        ai_response=ai_response,
        panel_context=panel_context,
        rag_sources_used=rag_sources_used,
        project_memory_used=project_memory_used,
        response_time_ms=response_time_ms,
        tokens_used=tokens_used,
        model_used=model_used
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def update_ai_interaction_feedback(
    db: Session,
    interaction_id: uuid.UUID,
    user_accepted: Optional[bool] = None,
    user_rating: Optional[int] = None,
    user_feedback: Optional[str] = None
):
    """Update user feedback for an AI interaction."""
    interaction = db.query(AIWriterInteraction).filter(
        AIWriterInteraction.id == interaction_id
    ).first()
    
    if interaction:
        if user_accepted is not None:
            interaction.user_accepted = user_accepted
        if user_rating is not None:
            interaction.user_rating = user_rating
        if user_feedback is not None:
            interaction.user_feedback = user_feedback
        db.commit()


def create_template(
    db: Session,
    user_id: int,
    name: str,
    content_type: str,
    description: Optional[str] = None,
    category: Optional[str] = None,
    brief_template: Optional[str] = None,
    main_template: Optional[str] = None,
    notes_template: Optional[str] = None,
    scoring_criteria: Optional[Dict[str, Any]] = None,
    suggested_length: Optional[int] = None,
    target_audience: Optional[str] = None,
    is_public: bool = False
) -> ContentTemplate:
    """Create a new content template."""
    template = ContentTemplate(
        user_id=user_id,
        name=name,
        description=description,
        content_type=content_type,
        category=category,
        brief_template=brief_template,
        main_template=main_template,
        notes_template=notes_template,
        scoring_criteria=scoring_criteria,
        suggested_length=suggested_length,
        target_audience=target_audience,
        is_public=is_public
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


def get_templates(
    db: Session,
    user_id: Optional[int] = None,
    content_type: Optional[ContentType] = None,
    category: Optional[str] = None,
    public_only: bool = False
) -> List[ContentTemplate]:
    """Get content templates with filtering."""
    query = db.query(ContentTemplate)
    
    if public_only:
        query = query.filter(ContentTemplate.is_public == True)
    elif user_id:
        query = query.filter(
            (ContentTemplate.user_id == user_id) | (ContentTemplate.is_public == True)
        )
    
    if content_type:
        query = query.filter(ContentTemplate.content_type == content_type)
    
    if category:
        query = query.filter(ContentTemplate.category == category)
    
    return query.order_by(desc(ContentTemplate.usage_count), ContentTemplate.name).all()


def increment_template_usage(db: Session, template_id: uuid.UUID):
    """Increment the usage count for a template."""
    template = db.query(ContentTemplate).filter(ContentTemplate.id == template_id).first()
    if template:
        template.usage_count += 1
        db.commit()


def create_score_history(
    db: Session,
    session_id: uuid.UUID,
    overall_score: float,
    score_breakdown: Dict[str, Any],
    word_count: int,
    content_type: str,
    readability_score: Optional[float] = None,
    seo_score: Optional[float] = None,
    engagement_score: Optional[float] = None,
    clarity_score: Optional[float] = None,
    tone_score: Optional[float] = None,
    paragraph_count: Optional[int] = None,
    sentence_count: Optional[int] = None,
    scoring_model: Optional[str] = None
) -> ContentScoreHistory:
    """Create a new content score history record."""
    score_history = ContentScoreHistory(
        session_id=session_id,
        overall_score=overall_score,
        score_breakdown=score_breakdown,
        word_count=word_count,
        content_type=content_type,
        readability_score=readability_score,
        seo_score=seo_score,
        engagement_score=engagement_score,
        clarity_score=clarity_score,
        tone_score=tone_score,
        paragraph_count=paragraph_count,
        sentence_count=sentence_count,
        scoring_model=scoring_model
    )
    db.add(score_history)
    db.commit()
    db.refresh(score_history)
    return score_history


def get_session_score_history(
    db: Session,
    session_id: uuid.UUID,
    limit: int = 10
) -> List[ContentScoreHistory]:
    """Get score history for a session."""
    return db.query(ContentScoreHistory).filter(
        ContentScoreHistory.session_id == session_id
    ).order_by(desc(ContentScoreHistory.created_at)).limit(limit).all()




