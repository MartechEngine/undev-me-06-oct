from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.auth.security import get_password_hash

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

def create_user(db: Session, user: UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = User(email=user.email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user(db: Session, db_obj: User, obj_in: UserUpdate) -> User:
    if obj_in.password:
        hashed_password = get_password_hash(obj_in.password)
        db_obj.hashed_password = hashed_password
    # Add other fields to update here if necessary
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def update_user_password(db: Session, db_obj: User, *, new_password: str) -> User:
    hashed_password = get_password_hash(new_password)
    db_obj.hashed_password = hashed_password
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj





