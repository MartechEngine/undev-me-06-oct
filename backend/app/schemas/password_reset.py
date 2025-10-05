from __future__ import annotations

from pydantic import BaseModel, Field


class PasswordResetRequest(BaseModel):
    email: str = Field(..., description="User email to send reset link to")


class PasswordResetConfirm(BaseModel):
    token: str = Field(..., description="Password reset token from email link")
    new_password: str = Field(..., min_length=8, description="New password")
