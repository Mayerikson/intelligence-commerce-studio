"""PostgreSQL account-scoped ledger contract tests.

Set ICS_TEST_POSTGRES_DSN to a disposable PostgreSQL database. Tests use a
unique project namespace and never delete ledger rows or mutate provider data.
"""
import os
import threading
import unittest
from uuid import uuid4

from affiliate_automation.llm.persistence import Limits
from affiliate_automation.llm.runtime import LLMError

try:
    from affiliate_automation.llm.postgres_persistence import PostgresLedger
    from affiliate_automation.studio.postgres_store import PostgresStore
except ImportError:
    PostgresLedger = None
    PostgresStore = None


DSN = os.environ.get("ICS_TEST_POSTGRES_DSN", "").strip()
POSTGRES_AVAILABLE = PostgresLedger is not None and PostgresStore is not None


@unittest.skipUnless(
    DSN and POSTGRES_AVAILABLE,
    "PostgreSQL DSN and optional psycopg dependencies are required",
)
class PostgresAccountQuotaContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = PostgresStore(DSN)
        cls.project = "contract-" + uuid4().hex
        cls.ledger = PostgresLedger(DSN)

    @classmethod
    def tearDownClass(cls):
        cls.store.close()

    def reserve(self, provider, operation_id, account_id, limit=1):
        return self.ledger.reserve(
            project=self.project, purpose="account-quota-contract",
            provider=provider, model=provider + "/model:free",
            run_id="postgres-contract", operation_id=operation_id,
            request_hash=(("a" if provider == "route-a" else "b") * 64),
            tokens_est=10, limits=Limits(10, provider_rolling_calls=limit),
            account_id=account_id,
        )

    def test_multiple_model_routes_share_one_account_quota(self):
        account_id = "shared-" + uuid4().hex
        first = self.reserve("route-a", "first-" + uuid4().hex, account_id)
        self.assertEqual(first["status"], "NEW")
        with self.assertRaisesRegex(LLMError, "provider_rolling_call_limit"):
            self.reserve("route-b", "second-" + uuid4().hex, account_id)
        usage = self.ledger.account_usage(account_id, self.project)
        self.assertTrue(usage["reconciled"])
        self.assertEqual(usage["calls"], 1)
        self.assertEqual(usage["tokens_est"], 10)

    def test_concurrent_model_alias_reservations_cannot_exceed_account_ceiling(self):
        account_id = "parallel-" + uuid4().hex
        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def worker(provider):
            barrier.wait()
            try:
                result = self.reserve(provider, "parallel-" + uuid4().hex,
                                      account_id, limit=1)
                value = ("reserved", result["id"])
            except Exception as exc:
                value = ("blocked", str(exc))
            with lock:
                outcomes.append(value)

        threads = [
            threading.Thread(target=worker, args=("route-a",)),
            threading.Thread(target=worker, args=("route-b",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(item[0] == "reserved" for item in outcomes), 1)
        self.assertEqual(sum(item[0] == "blocked" for item in outcomes), 1)
        self.assertEqual(
            self.ledger.account_usage(account_id, self.project)["calls"], 1
        )

    def test_account_usage_rejects_provider_alias_mismatch(self):
        account_id = "usage-binding-" + uuid4().hex
        self.reserve("route-a", "usage-bind-" + uuid4().hex, account_id, limit=5)
        with self.assertRaisesRegex(LLMError, "account_identity_conflict"):
            self.ledger.account_usage(
                "different-" + uuid4().hex, self.project, provider="route-a"
            )

    def test_provider_alias_cannot_be_rebound(self):
        account_a = "binding-a-" + uuid4().hex
        self.reserve("route-a", "bind-a-" + uuid4().hex, account_a, limit=5)
        with self.assertRaisesRegex(LLMError, "account_identity_conflict"):
            self.reserve("route-a", "bind-b-" + uuid4().hex,
                         "binding-b-" + uuid4().hex, limit=5)


if __name__ == "__main__":
    unittest.main()
