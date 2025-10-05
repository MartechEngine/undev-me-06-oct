from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.content import ContentBrief, ContentDraft
from app.schemas.content import ContentBriefCreate, ContentBriefUpdate, ContentDraftCreate, ContentDraftUpdate

class ContentService:
    def __init__(self, db: Session):
        self.db = db

    # ContentBrief operations
    def get_brief(self, brief_id: int) -> Optional[ContentBrief]:
        return self.db.query(ContentBrief).filter(ContentBrief.id == brief_id).first()

    def get_briefs_by_project(self, project_id: int) -> List[ContentBrief]:
        return self.db.query(ContentBrief).filter(ContentBrief.project_id == project_id).all()

    def create_brief(self, project_id: int, user_id: int, brief_in: ContentBriefCreate) -> ContentBrief:
        db_brief = ContentBrief(**brief_in.dict(), project_id=project_id, user_id=user_id)
        self.db.add(db_brief)
        self.db.commit()
        self.db.refresh(db_brief)
        return db_brief

    def update_brief(self, brief_id: int, brief_in: ContentBriefUpdate) -> Optional[ContentBrief]:
        db_brief = self.get_brief(brief_id)
        if db_brief:
            update_data = brief_in.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(db_brief, field, value)
            self.db.commit()
            self.db.refresh(db_brief)
        return db_brief

    def delete_brief(self, brief_id: int) -> Optional[ContentBrief]:
        db_brief = self.get_brief(brief_id)
        if db_brief:
            self.db.delete(db_brief)
            self.db.commit()
        return db_brief

    # ContentDraft operations
    def get_draft(self, draft_id: int) -> Optional[ContentDraft]:
        return self.db.query(ContentDraft).filter(ContentDraft.id == draft_id).first()

    def get_drafts_by_brief(self, brief_id: int) -> List[ContentDraft]:
        return self.db.query(ContentDraft).filter(ContentDraft.brief_id == brief_id).order_by(ContentDraft.version.desc()).all()

    def create_draft(self, brief_id: int, draft_in: ContentDraftCreate) -> ContentDraft:
        db_draft = ContentDraft(**draft_in.dict(), brief_id=brief_id)
        self.db.add(db_draft)
        self.db.commit()
        self.db.refresh(db_draft)
        return db_draft

    def update_draft(self, draft_id: int, draft_in: ContentDraftUpdate) -> Optional[ContentDraft]:
        db_draft = self.get_draft(draft_id)
        if db_draft:
            update_data = draft_in.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(db_draft, field, value)
            self.db.commit()
            self.db.refresh(db_draft)
        return db_draft

    def get_draft_with_brief(self, draft_id: int) -> Optional[ContentDraft]:
        return self.db.query(ContentDraft).filter(ContentDraft.id == draft_id).first()

    def update_brief_outline(self, brief_id: int, outline: dict) -> Optional[ContentBrief]:
        db_brief = self.get_brief(brief_id)
        if db_brief:
            db_brief.outline = outline
            self.db.commit()
            self.db.refresh(db_brief)
        return db_brief

    def update_draft_analysis(self, draft_id: int, analysis: dict) -> Optional[ContentDraft]:
        db_draft = self.get_draft(draft_id)
        if db_draft:
            db_draft.seo_analysis = analysis
            db_draft.overall_score = analysis.get('overall_score')
            self.db.commit()
            self.db.refresh(db_draft)
        return db_draft




