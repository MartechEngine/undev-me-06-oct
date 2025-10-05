from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime
from .user import User
from app.models.content import ContentStatus

# Schemas for ContentDraft
class ContentDraftBase(BaseModel):
    content: Optional[str] = None
    version: int

class ContentDraftCreate(ContentDraftBase):
    pass

class ContentDraftUpdate(ContentDraftBase):
    pass

class ContentDraftInDBBase(ContentDraftBase):
    id: int
    brief_id: int
    seo_analysis: Optional[dict] = None
    overall_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ContentDraft(ContentDraftInDBBase):
    pass

# Schemas for ContentBrief
class ContentBriefBase(BaseModel):
    title: str
    status: Optional[ContentStatus] = ContentStatus.idea
    target_keyword: Optional[str] = None
    content_type: Optional[str] = None
    word_count_target: Optional[int] = None
    brief_content: Optional[str] = None
    outline: Optional[dict] = None
    scheduled_for: Optional[datetime] = None
    assignee_id: Optional[int] = None

class ContentBriefCreate(ContentBriefBase):
    pass

class ContentBriefUpdate(ContentBriefBase):
    title: Optional[str] = None # Allow partial updates

class ContentBriefInDBBase(ContentBriefBase):
    id: int
    project_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    assignee: Optional[User] = None
    drafts: List[ContentDraft] = []

    model_config = ConfigDict(from_attributes=True)

class ContentBrief(ContentBriefInDBBase):
    pass




