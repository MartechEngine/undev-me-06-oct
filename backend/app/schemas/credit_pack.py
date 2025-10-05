from pydantic import BaseModel, ConfigDict
from typing import Optional


class CreditPack(BaseModel):
    id: int
    sku: str
    name: str
    credits_awarded: int
    currency: str
    price_subunits: int
    bonus_percentage: float
    is_active: bool
    model_config = ConfigDict(from_attributes=True)




