from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# Shared properties
class FolderBase(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[int] = None

# Properties to receive on folder creation
class FolderCreate(FolderBase):
    name: str
    project_id: int

# Properties to receive on folder update
class FolderUpdate(FolderBase):
    pass

# Properties shared by models stored in DB
class FolderInDBBase(FolderBase):
    id: int
    name: str
    project_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Properties to return to client
class Folder(FolderInDBBase):
    pass

# Properties to return to client with children
class FolderResponse(Folder):
    children: List['FolderResponse'] = []

# Update forward reference
FolderResponse.model_rebuild()




