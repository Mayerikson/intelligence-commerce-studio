"""PostgreSQL LLM ledger contract tests against disposable CI database."""
import os
import time
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

try:
    from affiliate_automation.studio.postgres_store import PostgresStore
    from affiliate_automation.llm.postgres_persistence import PostgresLedger
    from affiliate_automation.llm.persistence import Limits
    from affiliate_automation.llm.runtime import LLMError
except ModuleNotFoundError:
    PostgresStore = PostgresLedger = Limits = LLMError = None


DSN = os.environ.get("ICS_TEST_POSTGRES_DSN")


@unittest.skipUnless(DSN and PostgresStore is not None, "PostgreSQL DSN/driver not configured")
class PostgresLedgerContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = PostgresStore(DSN)
        cls.ledger = PostgresLedger(DSN)

    @classmethod
    def tearDownClass(cls):
        cls.store.close()

    def reserve(self, operation_id, *, key=None, limits=None, request_hash="a" * 64):
        return self.ledger.reserve(
            project="ics", purpose="contract_test", provider="test-provider",
            model="test/model:free", run_id="ci-run", operation_id=operation_id,
            request_hash=request_hash, tokens_est=25,
            limits=limits or Limits(20), key=key,
        )

    def test_idempotency_and_operation_conflict(self):
        first = self.reserve("idem-001")
        again = self.reserve("idem-001")
        self.assertEqual(first["id"], again["id"])
        with self.assertRaises(LLMError):
            self.reserve("idem-001", request_hash="b" * 64)

    def test_provider_token_ceiling_is_atomic_and_provider_scoped(self):
        provider = "token-cap-" + uuid4().hex
        first = self.ledger.reserve(
            project="ics", purpose="provider_token_test", provider=provider,
            model="test/model:free", run_id="ci-run", operation_id="token-1",
            request_hash="1" * 64, tokens_est=25,
            limits=Limits(20, provider_rolling_tokens=25),
        )
        self.assertEqual(first["status"], "NEW")
        usage = self.ledger.provider_usage("ics")
        self.assertEqual(usage[provider]["calls"], 1)
        self.assertEqual(usage[provider]["tokens_est"], 25)
        with self.assertRaisesRegex(LLMError, "provider_rolling_token_limit"):
            self.ledger.reserve(
                project="ics", purpose="provider_token_test", provider=provider,
                model="test/model:free", run_id="ci-run", operation_id="token-2",
                request_hash="2" * 64, tokens_est=1,
                limits=Limits(20, provider_rolling_tokens=25),
            )
        backup = self.ledger.reserve(
            project="ics", purpose="provider_token_test", provider=provider + "-backup",
            model="test/model:free", run_id="ci-run", operation_id="token-3",
            request_hash="3" * 64, tokens_est=1,
            limits=Limits(20, provider_rolling_tokens=25),
        )
        self.assertEqual(backup["status"], "NEW")

    def test_provider_usage_uses_rolling_24h_across_utc_day_boundary(self):
        provider = "rolling-window-" + uuid4().hex
        now = datetime.now(timezone.utc)
        with self.ledger._connect() as c:
            with c.transaction():
                for index, (created, tokens) in enumerate((
                    (now - timedelta(hours=25), 100),
                    (now - timedelta(hours=23), 10),
                )):
                    day = created.date().isoformat()
                    stamp = created.isoformat(timespec="seconds")
                    c.execute(
                        "INSERT INTO quota(day,provider,used) VALUES(%s,%s,1) "
                        "ON CONFLICT(day,provider) DO UPDATE SET used=quota.used+1",
                        (day, provider),
                    )
                    c.execute(
                        "INSERT INTO runtime_ledger(id,project,purpose,provider,model,day,run_id,"
                        "operation_id,request_hash,calls,tokens_est,tokens_actual,state,created_at,finished_at) "
                        "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s,NULL,'COMPLETED',%s,%s)",
                        (uuid4().hex, "ics", "rolling_window_test", provider,
                         "test/model:free", day, "seed", f"rolling-{index}",
                         f"{index:064x}", tokens, stamp, stamp),
                    )
        usage = self.ledger.provider_usage("ics")
        self.assertEqual(usage[provider]["calls"], 1)
        self.assertEqual(usage[provider]["tokens_est"], 10)

    def test_quota_reservation_is_atomic_across_connections(self):
        def attempt(index):
            ledger = PostgresLedger(DSN)
            try:
                try:
                    return ledger.reserve(
                        project="ics", purpose="quota_test", provider="quota-provider",
                        model="test/model:free", run_id="ci", operation_id=f"quota-{index}",
                        request_hash=(f"{index:064x}"), tokens_est=1,
                        limits=Limits(1),
                    )["status"]
                except LLMError:
                    return "BLOCKED"
            finally:
                del ledger
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(attempt, range(6)))
        self.assertEqual(results.count("NEW"), 1)
        self.assertEqual(results.count("BLOCKED"), 5)

    def test_unknown_recovery_never_replays_or_refunds(self):
        result = self.reserve("unknown-001", key="unknown-key-001")
        with self.ledger._connect() as c:
            c.execute("UPDATE runtime_claims SET lease_until=%s WHERE key=%s",
                      (time.time() - 1, "unknown-key-001"))
        self.ledger.recover()
        history = self.ledger.history()
        record = next(row for row in history if row["id"] == result["id"])
        self.assertEqual(record["state"], "UNKNOWN")
        retry = self.reserve("unknown-002", key="unknown-key-001")
        self.assertEqual(retry["status"], "UNKNOWN")
        self.assertEqual(next(row for row in self.ledger.history() if row["id"] == result["id"])["state"], "UNKNOWN")

    def test_opt_in_cache_integrity_and_invalidation(self):
        result = self.reserve("cache-001", key="cache-key-001")
        payload = {"text": "safe output", "model": "test/model:free",
                   "usage": {"total_tokens": 7, "untrusted": "discard"}}
        self.ledger.finish(
            result["id"], "COMPLETED", tokens_actual=7, result=payload,
            cache=("cache-key-001", "contract-test", "1"),
        )
        cached = self.ledger.lookup("cache-key-001")
        self.assertEqual(cached["text"], "safe output")
        self.assertNotIn("untrusted", cached["usage"])
        self.ledger.invalidate(project="ics", purpose="contract_test",
                               namespace="contract-test")
        self.assertIsNone(self.ledger.lookup("cache-key-001"))

    def test_failed_transaction_rolls_back_quota_and_reservation(self):
        before = len(self.ledger.history())
        with self.assertRaises(RuntimeError):
            with self.ledger._connect() as c:
                with c.transaction():
                    c.execute(
                        "INSERT INTO quota(day,provider,used) VALUES('2000-01-01','rollback-test',1)"
                    )
                    raise RuntimeError("rollback")
        self.assertEqual(len(self.ledger.history()), before)
        with self.ledger._connect() as c:
            self.assertIsNone(c.execute(
                "SELECT 1 FROM quota WHERE provider='rollback-test'"
            ).fetchone())


if __name__ == "__main__":
    unittest.main()
