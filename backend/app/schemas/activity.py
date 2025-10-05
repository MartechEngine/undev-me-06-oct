from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import List, Optional, Any, Dict

class ActivityBase(BaseModel):
    event_type: str
    message: str
    project_id: int
    event_metadata: Optional[Dict[str, Any]] = None

class ActivityCreate(ActivityBase):
    pass

class ActivityResponse(ActivityBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ActivityListResponse(BaseModel):
    activities: List[ActivityResponse]
    total: int




