from __future__ import annotations

import importlib
from logging.config import fileConfig
import os
from pathlib import Path
import pkgutil
import sys

from alembic import context
from sqlalchemy import create_engine, pool

config = context.config

# Resolve the config file before changing the working directory. Running with
# -c backend/alembic.ini from the repository root is equivalent to running in
# backend/: app settings and relative SQLite paths use the backend directory.
if config.config_file_name is not None:
    fileConfig(str(Path(config.config_file_name).resolve()))

backend_dir = Path(__file__).resolve().parents[1]
os.chdir(backend_dir)
sys.path.insert(0, str(backend_dir))

# Register every ORM model without importing app.main or starting FastAPI.
# These imports create settings/engine objects, but do not open a DB connection
# or run application startup. Application environment settings must be valid.
from app import models
from app.core.config import settings
from app.db.migration_config import resolve_migration_url
from app.db.session import Base

for module in sorted(
    pkgutil.iter_modules(models.__path__, models.__name__ + "."),
    key=lambda item: item.name,
):
    importlib.import_module(module.name)

target_metadata = Base.metadata


def get_url() -> str:
    # Pydantic tracks explicitly supplied values (environment or backend/.env).
    # In particular, Compose sets DATABASE_URL but may not set DATABASE_URL_SYNC.
    # Derive the sync driver from that explicit async URL rather than accidentally
    # connecting to the default development database.
    supplied = settings.model_fields_set
    return resolve_migration_url(
        os.getenv("ALEMBIC_DATABASE_URL"),
        settings.DATABASE_URL_SYNC if "DATABASE_URL_SYNC" in supplied else None,
        settings.DATABASE_URL if "DATABASE_URL" in supplied else None,
    )


def run_migrations_offline() -> None:
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(get_url(), poolclass=pool.NullPool)
    try:
        with connectable.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
