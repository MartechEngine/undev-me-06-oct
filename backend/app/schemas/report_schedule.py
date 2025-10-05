from typing import Optional, List

from pydantic import BaseModel, EmailStr, ConfigDict


# Shared properties
class ReportScheduleBase(BaseModel):
    project_id: Optional[int] = None
    report_template_id: Optional[int] = None
    recipients: Optional[List[EmailStr]] = None
    frequency: Optional[str] = None
    day_of_week: Optional[int] = None
    day_of_month: Optional[int] = None


# Properties to receive on item creation
class ReportScheduleCreate(ReportScheduleBase):
    project_id: int
    report_template_id: int
    recipients: List[EmailStr]
    frequency: str


# Properties to receive on item update
class ReportScheduleUpdate(ReportScheduleBase):
    pass


# Properties shared by models in DB
class ReportScheduleInDBBase(ReportScheduleBase):
    id: int
    project_id: int
    report_template_id: int
    recipients: List[EmailStr]
    frequency: str

    model_config = ConfigDict(from_attributes=True)


# Properties to return to client
class ReportSchedule(ReportScheduleInDBBase):
    pass


# Properties stored in DB
class ReportScheduleInDB(ReportScheduleInDBBase):
    pass




