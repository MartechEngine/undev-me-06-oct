from typing import Optional, Any

from pydantic import BaseModel, ConfigDict


# Shared properties
class ReportTemplateBase(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    default_parameters: Optional[dict] = None


# Properties to receive on item creation
class ReportTemplateCreate(ReportTemplateBase):
    name: str


# Properties to receive on item update
class ReportTemplateUpdate(ReportTemplateBase):
    pass


# Properties shared by models in DB
class ReportTemplateInDBBase(ReportTemplateBase):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


# Properties to return to client
class ReportTemplate(ReportTemplateInDBBase):
    pass


# Properties stored in DB
class ReportTemplateInDB(ReportTemplateInDBBase):
    pass




