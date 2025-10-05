from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Any, Dict

class CreditLedgerBase(BaseModel):
    amount: int
    transaction_type: str
    description: Optional[str] = None

class CreditLedgerEntry(CreditLedgerBase):
    id: int
    user_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CreditBalance(BaseModel):
    balance: int


# Phase 0.6: Credit Reservations

class ReserveRequest(BaseModel):
    reservation_key: str
    amount: int
    ttl_seconds: Optional[int] = 900
    meta: Optional[Dict[str, Any]] = None


class CommitRequest(BaseModel):
    reservation_key: str
    amount: Optional[int] = None


class RefundRequest(BaseModel):
    reservation_key: str
    amount: Optional[int] = None


class CreditReservationOut(BaseModel):
    id: int
    reservation_key: str
    user_id: int
    reserved_amount: int
    committed_amount: int
    refunded_amount: int
    status: str
    expires_at: datetime
    meta: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class ReserveResponse(BaseModel):
    reservation: CreditReservationOut
    available: int
    balance: int


class ReservationMutationResponse(BaseModel):
    reservation: CreditReservationOut
    balance: int


class ConsumeRequest(BaseModel):
    amount: int
    description: Optional[str] = None


class ConsumeResponse(BaseModel):
    balance: int




