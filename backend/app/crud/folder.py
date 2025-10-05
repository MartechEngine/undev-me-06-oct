from typing import List, Optional

from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.folder import Folder
from app.schemas.folder import FolderCreate, FolderUpdate


class CRUDFolder(CRUDBase[Folder, FolderCreate, FolderUpdate]):
    def create(self, db: Session, *, obj_in: FolderCreate) -> Folder:
        db_obj = Folder(
            name=obj_in.name,
            project_id=obj_in.project_id,
            parent_id=obj_in.parent_id
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_multi_by_project(
        self, db: Session, *, project_id: int, parent_id: Optional[int] = None, skip: int = 0, limit: int = 100
    ) -> List[Folder]:
        query = db.query(self.model).filter(Folder.project_id == project_id)
        if parent_id is None:
            query = query.filter(Folder.parent_id.is_(None))
        else:
            query = query.filter(Folder.parent_id == parent_id)
        return query.offset(skip).limit(limit).all()


folder = CRUDFolder(Folder)




