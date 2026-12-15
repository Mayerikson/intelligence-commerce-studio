"""PostgreSQL Store structural port contract; executed with the CI PostgreSQL adapter."""
import unittest
from affiliate_automation.studio.postgres_store import PostgresStore


class PostgresPortContractTests(unittest.TestCase):
    def test_postgres_store_declares_same_port(self):
        required = ("close", "atomic", "get", "list", "put", "reserve", "events", "history")
        self.assertTrue(all(callable(getattr(PostgresStore, name, None)) for name in required))
        self.assertEqual(PostgresStore.backend, "postgresql")


if __name__ == "__main__":
    unittest.main()
