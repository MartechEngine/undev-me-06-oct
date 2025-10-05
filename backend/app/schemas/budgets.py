from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from decimal import Decimal


class BudgetReserveRequest(BaseModel):
    project_id: int
    envelope_id: str  # stable id for the budget envelope (e.g., scan_id or job_id)
    purpose: Optional[str] = None
    estimated_credits: int
    ttl_seconds: Optional[int] = 900
    idempotency_key: Optional[str] = None


class BudgetCommitRequest(BaseModel):
    reservation_key: str
    actual_credits: Optional[int] = None  # default: commit remaining
    idempotency_key: Optional[str] = None


class BudgetRefundRequest(BaseModel):
    reservation_key: str
    refund_credits: Optional[int] = None  # default: refund remaining
    reason: Optional[str] = None
    idempotency_key: Optional[str] = None


class BudgetEnvelopeOut(BaseModel):
    envelope_id: str
    project_id: int
    reservation_key: str
    reserved: int
    committed: int
    refunded: int
    saved: int
    status: str
    expires_at: datetime
    model_config = ConfigDict(from_attributes=True)


class BudgetMutationResponse(BaseModel):
    envelope: BudgetEnvelopeOut
    balance: Decimal




