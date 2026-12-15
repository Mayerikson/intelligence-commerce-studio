"""Runtime factory tests; cloud mode must never silently use SQLite."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from affiliate_automation.studio.runtime_factory import (
    RuntimeConfigurationError, build_store, build_ledger,
)


class RuntimeFactoryTests(unittest.TestCase):
    def test_local_mode_remains_explicit_and_compatible(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "local.sqlite3")
            store = build_store({"ICS_RUNTIME_MODE": "local", "ICS_DATABASE_PATH": path})
            try:
                self.assertEqual(store.backend, "sqlite")
            finally:
                store.close()

    def test_cloud_mode_requires_postgresql_url_and_never_falls_back(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_database_url_required"):
            build_store({"ICS_RUNTIME_MODE": "cloud"})
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_database_url_required"):
            build_store({"ICS_RUNTIME_MODE": "cloud", "DATABASE_URL": "sqlite:///local.db"})

    def test_unknown_runtime_mode_fails_closed(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "unsupported_runtime_mode"):
            build_store({"ICS_RUNTIME_MODE": "desktop"})

    def test_cloud_connection_failure_is_sanitized(self):
        class BrokenPostgresStore:
            def __init__(self, dsn):
                raise OSError("secret-host and credentials")
        module = SimpleNamespace(PostgresStore=BrokenPostgresStore)
        with patch.dict("sys.modules", {"affiliate_automation.studio.postgres_store": module}):
            with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_database_unavailable") as error:
                build_store({"ICS_RUNTIME_MODE": "cloud", "DATABASE_URL": "postgresql://user:secret@host/db"})
            self.assertNotIn("secret", str(error.exception))


    def test_local_ledger_uses_local_store_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "local.sqlite3")
            store = build_store({"ICS_RUNTIME_MODE": "local", "ICS_DATABASE_PATH": path})
            try:
                ledger = build_ledger(store, {"ICS_RUNTIME_MODE": "local"})
                self.assertEqual(ledger.path, Path(path))
            finally:
                store.close()

    def test_cloud_ledger_requires_postgres_store_and_dsn(self):
        class FakeStore:
            backend = "sqlite"
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_store_required_for_cloud_ledger"):
            build_ledger(FakeStore(), {"ICS_RUNTIME_MODE": "cloud",
                                       "DATABASE_URL": "postgresql://user:secret@host/db"})


if __name__ == "__main__":
    unittest.main()
