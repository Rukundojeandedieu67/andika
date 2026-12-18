"""Alembic migration environment.

The database URL comes from application settings. `alembic.ini` keeps only a
placeholder so migration files and configuration do not store secrets.
"""

from __future__ import annotations

import logging
import sys
from logging.config import fileConfig
from pathlib import Path
from urllib.parse import urlparse

from alembic import context
from sqlalchemy import create_engine, pool

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import app.models  # noqa: F401
from app.core.config import get_settings
from app.database.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()
logger = logging.getLogger(__name__)


def migration_database_url() -> str:
    if settings.migration_database_url is None:
        logger.warning(
            "MIGRATION_DATABASE_URL is unset; Alembic is using DATABASE_URL. "
            "That database role must have schema migration privileges."
        )
        return settings.database_url
    return settings.migration_database_url


def run_migrations_offline() -> None:
    """Emit SQL without opening a database connection."""

    context.configure(
        url=migration_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the configured PostgreSQL database."""

    migration_url = migration_database_url()
    connect_args: dict[str, object] = {"connect_timeout": 3}
    if urlparse(migration_url).port == 6543:
        connect_args["prepare_threshold"] = None
    connectable = create_engine(
        migration_url,
        poolclass=pool.NullPool,
        connect_args=connect_args,
    )
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
