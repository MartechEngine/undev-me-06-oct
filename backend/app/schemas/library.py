from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


class LibraryItemBase(BaseModel):
    type: str
    title: str
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class LibraryItemCreate(LibraryItemBase):
    pass


class LibraryItemUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class LibraryItemResponse(LibraryItemBase):
    id: int
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LibraryVersionCreate(BaseModel):
    schema_id: str
    content: Dict[str, Any]


class LibraryVersionResponse(BaseModel):
    id: int
    library_item_id: int
    version: int
    schema_id: str
    content: Dict[str, Any]
    created_by: Optional[int]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)




