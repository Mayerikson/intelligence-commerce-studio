"""PostgreSQL Store contract tests; run against disposable CI service database."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor

try:
    from affiliate_automation.studio.postgres_store import PostgresStore, digest
except ModuleNotFoundError:
    PostgresStore = None
    digest = None


DSN = os.environ.get("ICS_TEST_POSTGRES_DSN")


@unittest.skipUnless(DSN and PostgresStore is not None, "PostgreSQL DSN/driver not configured")
class PostgresStoreContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = PostgresStore(DSN)
        # Dedicated disposable CI database; clear only this test's namespaced records.
        with cls.store.atomic():
            cls.store.db.execute("DELETE FROM revisions WHERE kind LIKE 'contract-test-%'")
            cls.store.db.execute("DELETE FROM events WHERE action LIKE 'contract-test-%'")
            cls.store.db.execute("DELETE FROM quota WHERE provider LIKE 'contract-test-%'")

    @classmethod
    def tearDownClass(cls):
        cls.store.close()

    def test_ping_checks_database_connectivity(self):
        self.assertIsNone(self.store.ping())

    def test_migrations_are_idempotent_and_non_destructive(self):
        before = self.store.db.execute(
            "SELECT COUNT(*) AS n FROM ics_schema_migrations"
        ).fetchone()["n"]
        self.store.migrate()
        after = self.store.db.execute(
            "SELECT COUNT(*) AS n FROM ics_schema_migrations"
        ).fetchone()["n"]
        self.assertEqual(before, after)
        self.assertGreaterEqual(after, 1)

    def test_revision_history_hash_and_idempotent_put(self):
        kind, ident = "contract-test-product", "product-001"
        first = self.store.put(kind, ident, {"name": "Produto", "price": None}, expected=0)
        self.assertEqual(first["version"], 1)
        same = self.store.put(kind, ident, {"name": "Produto", "price": None}, expected=1)
        self.assertEqual(same["version"], 1)
        second = self.store.put(kind, ident, {"name": "Produto atualizado"}, expected=1)
        self.assertEqual(second["version"], 2)
        history = self.store.history(kind, ident)
        self.assertEqual([row["version"] for row in history], [1, 2])
        self.assertIsNone(history[0]["body"]["price"])
        matching = [e for e in self.store.events() if e["ref"] == ident]
        self.assertIn(digest({"name": "Produto", "price": None}), [e["hash"] for e in matching])
        self.assertEqual(self.store.get(kind, ident)["name"], "Produto atualizado")

    def test_optimistic_version_conflict_does_not_append_revision(self):
        kind, ident = "contract-test-conflict", "record-001"
        self.store.put(kind, ident, {"value": 1}, expected=0)
        with self.assertRaisesRegex(ValueError, "Versão mudou"):
            self.store.put(kind, ident, {"value": 2}, expected=0)
        self.assertEqual(len(self.store.history(kind, ident)), 1)

    def test_nested_transaction_rolls_back_revision_and_event(self):
        kind, ident = "contract-test-rollback", "record-001"
        with self.assertRaises(RuntimeError):
            with self.store.atomic():
                self.store.put(kind, ident, {"value": "must-rollback"}, expected=0)
                raise RuntimeError("rollback")
        with self.assertRaises(ValueError):
            self.store.get(kind, ident)
        self.assertFalse(any(e["ref"] == ident for e in self.store.events()))

    def test_quota_limit_is_atomic_across_connections(self):
        provider = "contract-test-concurrent"
        def reserve(_):
            store = PostgresStore(DSN)
            try:
                try:
                    store.reserve(provider, 1)
                    return "RESERVED"
                except ValueError:
                    return "BLOCKED"
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(reserve, range(6)))
        self.assertEqual(results.count("RESERVED"), 1)
        self.assertEqual(results.count("BLOCKED"), 5)

    def test_events_support_cursor_pagination(self):
        for index in range(5):
            self.store.put("contract-test-audit", f"event-{index}", {"index": index}, expected=0)
        first = self.store.events(limit=2)
        self.assertEqual(len(first), 3)
        visible = first[:2]
        second = self.store.events(limit=2, before_seq=visible[-1]["seq"])
        self.assertTrue(all(row["seq"] < visible[-1]["seq"] for row in second))
        self.assertEqual(len(second), 3)

    def test_invalid_or_missing_database_configuration_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "database_url_required"):
            PostgresStore("")
        with self.assertRaisesRegex(ValueError, "postgresql_url_required"):
            PostgresStore("sqlite:///not-allowed.db")


if __name__ == "__main__":
    unittest.main()
