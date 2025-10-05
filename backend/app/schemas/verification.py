from pydantic import BaseModel, EmailStr
from decimal import Decimal
from typing import Optional

class VerificationIssueRequest(BaseModel):
    email: EmailStr

class VerificationIssueResponse(BaseModel):
    detail: str
    dev_token: Optional[str] = None
    note: Optional[str] = None

class VerificationConfirmRequest(BaseModel):
    token: str

class VerificationConfirmResponse(BaseModel):
    verified: bool
    awarded_bonus: bool
    balance: Decimal
    note: Optional[str] = None




