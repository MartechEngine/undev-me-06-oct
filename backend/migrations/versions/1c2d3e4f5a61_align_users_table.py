"""
Align users table schema with User model.

Revision ID: 1c2d3e4f5a61
Revises: 1b2c3d4e5f60
Create Date: 2025-09-08 21:43:00
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '1c2d3e4f5a61'
down_revision = '1b2c3d4e5f60'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add missing columns to users table if not present
    op.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='hashed_password'
        ) THEN
            ALTER TABLE users ADD COLUMN hashed_password VARCHAR NOT NULL DEFAULT '';
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_active'
        ) THEN
            ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_verified'
        ) THEN
            ALTER TABLE users ADD COLUMN is_verified BOOLEAN NOT NULL DEFAULT FALSE;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_2fa_enabled'
        ) THEN
            ALTER TABLE users ADD COLUMN is_2fa_enabled BOOLEAN NOT NULL DEFAULT FALSE;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='created_at'
        ) THEN
            ALTER TABLE users ADD COLUMN created_at TIMESTAMPTZ DEFAULT now();
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='updated_at'
        ) THEN
            ALTER TABLE users ADD COLUMN updated_at TIMESTAMPTZ DEFAULT now();
        END IF;
    END
    $$;
    """)

    # Ensure email uniqueness via unique index if not already present
    op.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_indexes WHERE tablename = 'users' AND indexname = 'uq_users_email'
        ) THEN
            CREATE UNIQUE INDEX uq_users_email ON users (email);
        END IF;
    END
    $$;
    """)


def downgrade() -> None:
    # Downgrade: drop added columns and index if exist (non-destructive tables remain)
    op.execute("""
    DO $$
    BEGIN
        IF EXISTS (
            SELECT 1 FROM pg_indexes WHERE tablename = 'users' AND indexname = 'uq_users_email'
        ) THEN
            DROP INDEX uq_users_email;
        END IF;

        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='updated_at'
        ) THEN
            ALTER TABLE users DROP COLUMN updated_at;
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='created_at'
        ) THEN
            ALTER TABLE users DROP COLUMN created_at;
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_2fa_enabled'
        ) THEN
            ALTER TABLE users DROP COLUMN is_2fa_enabled;
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_verified'
        ) THEN
            ALTER TABLE users DROP COLUMN is_verified;
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='is_active'
        ) THEN
            ALTER TABLE users DROP COLUMN is_active;
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='hashed_password'
        ) THEN
            ALTER TABLE users DROP COLUMN hashed_password;
        END IF;
    END
    $$;
    """)
