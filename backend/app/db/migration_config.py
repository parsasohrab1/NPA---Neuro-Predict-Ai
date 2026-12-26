"""Select a migration database explicitly, without using application defaults."""

from __future__ import annotations


class MigrationConfigurationError(ValueError):
    """The migration target is absent or not a supported database URL."""


def resolve_migration_url(
    override: str | None,
    database_url_sync: str | None = None,
    database_url: str | None = None,
) -> str:
    """Select explicit override, explicit sync URL, or explicit app URL in order.

    Callers must pass None for settings that were not explicitly supplied.
    Normalize drivers used by this project for synchronous SQLAlchemy migrations.
    Do not log the URL; it can contain credentials.
    """
    for value in (override, database_url_sync, database_url):
        if value is not None:
            url = value.strip()
            break
    else:
        raise MigrationConfigurationError(
            "Set ALEMBIC_DATABASE_URL, DATABASE_URL_SYNC, or DATABASE_URL explicitly "
            "before running migrations; the default application URL is not used."
        )

    driver, separator, rest = url.partition("://")
    if not separator:
        raise MigrationConfigurationError("Invalid migration database URL.")
    drivers = {
        "postgresql+asyncpg": "postgresql+psycopg2",
        "postgresql": "postgresql",
        "postgresql+psycopg2": "postgresql+psycopg2",
        "postgresql+psycopg": "postgresql+psycopg",
        "sqlite+aiosqlite": "sqlite+pysqlite",
        "sqlite": "sqlite",
        "sqlite+pysqlite": "sqlite+pysqlite",
    }
    if driver not in drivers:
        raise MigrationConfigurationError("Unsupported migration database driver.")
    if not rest and driver not in {"sqlite", "sqlite+pysqlite", "sqlite+aiosqlite"}:
        raise MigrationConfigurationError("Invalid migration database URL.")
    return drivers[driver] + separator + rest
