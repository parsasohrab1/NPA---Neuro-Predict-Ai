"""URL selection tests: no database engine or connection is needed."""
import unittest

from app.db.migration_config import MigrationConfigurationError, resolve_migration_url


class MigrationConfigTests(unittest.TestCase):
    def test_explicit_override_wins(self):
        self.assertEqual(
            resolve_migration_url("sqlite:///override.db", "sqlite:///sync.db", "sqlite:///app.db"),
            "sqlite:///override.db",
        )

    def test_explicit_sync_url_wins_over_app_url(self):
        self.assertEqual(
            resolve_migration_url(None, "postgresql://db/sync", "postgresql+asyncpg://db/app"),
            "postgresql://db/sync",
        )

    def test_explicit_async_postgresql_uses_sync_driver_and_same_target(self):
        self.assertEqual(
            resolve_migration_url(None, None, "postgresql+asyncpg://user:dummy%40pass@host:5432/research?sslmode=require"),
            "postgresql+psycopg2://user:dummy%40pass@host:5432/research?sslmode=require",
        )

    def test_explicit_async_sqlite_uses_sync_driver(self):
        self.assertEqual(
            resolve_migration_url(None, None, "sqlite+aiosqlite:///./research.db"),
            "sqlite+pysqlite:///./research.db",
        )

    def test_explicit_in_memory_sqlite_url_is_valid(self):
        self.assertEqual(resolve_migration_url('sqlite://'), 'sqlite://')

    def test_no_default_connection(self):
        with self.assertRaises(MigrationConfigurationError):
            resolve_migration_url(None)

    def test_blank_override_fails_closed(self):
        with self.assertRaises(MigrationConfigurationError):
            resolve_migration_url("", "sqlite:///fallback.db")

    def test_unsupported_scheme_does_not_echo_url(self):
        with self.assertRaises(MigrationConfigurationError) as error:
            resolve_migration_url("unsupported://user:dummy@host/db")
        self.assertNotIn("dummy", str(error.exception))


if __name__ == "__main__":
    unittest.main()
