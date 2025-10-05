from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.crud.credit_pack import list_credit_packs
from app.schemas.credit_pack import CreditPack as CreditPackSchema

router = APIRouter()


@router.get("/", response_model=List[CreditPackSchema])
def read_credit_packs(db: Session = Depends(get_db), only_active: bool = True):
    return list_credit_packs(db, only_active=only_active)




