from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User as UserModel
from app.schemas.user import User as UserSchema, UserUpdate
from app.auth import actions

router = APIRouter()


@router.get("/me", response_model=UserSchema)
def read_me(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    # current_user is an ORM model; FastAPI + Pydantic will handle conversion via orm_mode
    return current_user


@router.put("/me", response_model=UserSchema)
def update_me(
    *,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
    user_in: UserUpdate,
):
    """Update own user profile."""
    user = actions.update_user(db, db_obj=current_user, obj_in=user_in)
    return user




