"""
Seed a default admin user and assign RBAC role.
Usage: docker-compose -f docker-compose.dev.yml exec backend python -m scripts.seed_admin --email admin@example.com --password "StrongPass!23"
"""
import argparse
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
import sqlalchemy as sa

from app.db.session import SessionLocal
from app.models.user import User
from app.auth.security import get_password_hash

# Optional: RBAC imports if tables present
try:
    from app.models.rbac import Role, UserRole
    RBAC_AVAILABLE = True
except Exception:
    RBAC_AVAILABLE = False


def get_or_create_admin_role(db: Session) -> Optional[int]:
    if not RBAC_AVAILABLE:
        return None
    role = db.query(Role).filter(Role.name == "super_admin").first()
    if not role:
        role = Role(name="super_admin", display_name="Super Admin", role_type="super_admin", is_system_role=True)
        db.add(role)
        db.commit()
        db.refresh(role)
    return role.id


def seed_admin(email: str, password: str) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            print(f"Admin user already exists: {email} (id={user.id})")
            return
        # Insert via SQL to ensure server-side timestamps and avoid NOT NULL issues
        hashed = get_password_hash(password)
        res = db.execute(
            sa.text(
                """
                INSERT INTO users (email, hashed_password, is_active, is_verified, is_2fa_enabled, updated_at)
                VALUES (:email, :hp, TRUE, TRUE, FALSE, now())
                RETURNING id
                """
            ),
            {"email": email, "hp": hashed},
        )
        user_id = res.scalar()
        db.commit()
        user = db.query(User).filter(User.id == user_id).first()
        print(f"Created admin user id={user.id} email={email}")

        role_id = get_or_create_admin_role(db)
        if RBAC_AVAILABLE and role_id:
            db.add(UserRole(user_id=user.id, role_id=role_id))
            db.commit()
            print("Assigned super_admin role")
        else:
            print("RBAC tables not available or role assignment skipped.")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    seed_admin(args.email, args.password)
