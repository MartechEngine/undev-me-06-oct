from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime

class InvitationBase(BaseModel):
    email: EmailStr
    project_id: Optional[int] = None

class InvitationCreate(InvitationBase):
    pass

class InvitationUpdate(BaseModel):
    status: Optional[str] = None


class InvitationAccept(BaseModel):
    password: str

class InvitationOut(InvitationBase):
    id: int
    inviter_id: int
    status: str
    token: str
    created_at: datetime
    expires_at: datetime
    model_config = ConfigDict(from_attributes=True)




