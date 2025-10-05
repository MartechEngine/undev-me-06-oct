from pydantic import BaseModel
from typing import Optional

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None


class TokenPair(BaseModel):
    access_token: str
    token_type: str
    # In production, refresh_token is set via HttpOnly cookie; included here optionally (e.g., DEV)
    refresh_token: Optional[str] = None




