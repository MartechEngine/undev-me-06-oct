from __future__ import annotations

from logging.config import fileConfig
from typing import Optional

from alembic import context
from sqlalchemy import create_engine, pool, text

# Import app settings and metadata
from app.core.config import settings
from app.db.base import Base

# this is the Alembic Config object, which provides access to the values within
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# target_metadata is used for 'autogenerate' support.
target_metadata = Base.metadata


def get_url() -> str:
    # Use application settings for DB connection
    return settings.DATABASE_URL


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.
    """

    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
        context.execute(
            """
            DO $$
            BEGIN
                CREATE EXTENSION IF NOT EXISTS vector;
            EXCEPTION
                WHEN undefined_file THEN
                    RAISE NOTICE 'pgvector extension not installed; skipping';
            END
            $$;
            """
        )
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.
    """

    connectable = create_engine(get_url(), poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            # Ensure required extensions
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto;"))
            connection.execute(text(
                """
                DO $$
                BEGIN
                    CREATE EXTENSION IF NOT EXISTS vector;
                EXCEPTION
                    WHEN undefined_file THEN
                        RAISE NOTICE 'pgvector extension not installed; skipping';
                END
                $$;
                """
            ))
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

