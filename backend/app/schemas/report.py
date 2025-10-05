from typing import Optional, Any
from datetime import datetime

from pydantic import BaseModel, ConfigDict


# Shared properties
class ReportBase(BaseModel):
    name: Optional[str] = None
    project_id: Optional[int] = None
    report_template_id: Optional[int] = None
    parameters: Optional[dict] = None
    status: Optional[str] = None


# Properties to receive on item creation
class ReportCreate(ReportBase):
    name: str
    project_id: int
    report_template_id: int


# Properties to receive on item update
class ReportUpdate(ReportBase):
    pass


# Properties shared by models in DB
class ReportInDBBase(ReportBase):
    id: int
    name: str
    project_id: int
    report_template_id: int
    generated_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)


# Properties to return to client
class Report(ReportInDBBase):
    pass


# Properties stored in DB
class ReportInDB(ReportInDBBase):
    pass




