from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class ProjectBase(BaseModel):
    name: str

class ProjectCreate(ProjectBase):
    primary_domain: str = Field(..., min_length=1, max_length=512)

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    primary_domain: Optional[str] = None


class ProjectDomainTypeEnum(str, Enum):
    primary = "primary"
    competitor = "competitor"


class ProjectDomainCreate(BaseModel):
    domain: str
    type: ProjectDomainTypeEnum = ProjectDomainTypeEnum.competitor
    position: Optional[int] = None
    integrations: Optional[Dict[str, object]] = None


class ProjectDomainUpdate(BaseModel):
    promote_to_primary: Optional[bool] = None
    position: Optional[int] = None
    integrations: Optional[Dict[str, object]] = None


class ProjectDomainOut(BaseModel):
    id: int
    project_id: int
    domain: str
    type: ProjectDomainTypeEnum
    position: int
    is_primary: bool
    validation_state: str
    integrations: Dict[str, object]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class ProjectDomainSuggestionOut(BaseModel):
    domain: str
    confidence: float


class ProjectOut(ProjectBase):
    id: int
    status: str
    primary_domain: Optional[str] = None
    primary_domain_id: Optional[int] = None
    domains: Optional[List[ProjectDomainOut]] = None
    model_config = ConfigDict(from_attributes=True)


class DomainValidationRequest(BaseModel):
    domain_id: Optional[int] = None
    primary_domain: Optional[str] = None
    method: Optional[str] = None


class DomainValidationResponse(BaseModel):
    id: int
    project_id: int
    domain_id: Optional[int]
    domain: Optional[str] = None
    primary_domain: Optional[str]
    method: str
    status: str
    message: Optional[str]
    checks: Dict[str, object]
    created_at: datetime
    updated_at: datetime
