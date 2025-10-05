from typing import Optional, Literal
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ImportJobOut(BaseModel):
    job_id: str
    project_id: int
    type: Literal["backlinks", "keywords"]
    state: str
    processed_rows: int
    total_rows: Optional[int] = None
    invalid_rows: int
    error_report_url: Optional[str] = None
    queued_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class ImportAccepted(BaseModel):
    job_id: str
    queued_at: Optional[datetime] = None




