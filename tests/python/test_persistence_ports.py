"""Structural persistence-port checks; no network or paid services."""
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.ports import StorePort
from affiliate_automation.studio.store import Store


class PersistencePortTests(unittest.TestCase):
    def test_sqlite_store_satisfies_application_port(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "studio.sqlite3")
            try:
                self.assertIsInstance(store, StorePort)
                self.assertEqual(store.backend, "sqlite")
                saved = store.put("port-test", "one", {"value": 1}, expected=0)
                self.assertEqual(store.get("port-test", "one"), saved)
                self.assertEqual(store.history("port-test", "one")[0]["body"], {"value": 1})
            finally:
                store.close()

    def test_postgres_store_declares_same_port_when_driver_is_installed(self):
        try:
            from affiliate_automation.studio.postgres_store import PostgresStore
        except ModuleNotFoundError:
            self.skipTest("PostgreSQL optional dependency not installed")
        required = ("close", "atomic", "get", "list", "put", "reserve", "events", "history")
        self.assertTrue(all(callable(getattr(PostgresStore, name, None)) for name in required))
        self.assertEqual(PostgresStore.backend, "postgresql"))


if __name__ == "__main__":
    unittest.main()
