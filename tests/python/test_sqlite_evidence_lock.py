"""SQLite source-lock and transaction contract tests."""
import json
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.studio import product_evidence_ledger

from affiliate_automation.studio.product_evidence_ledger import ProductEvidenceLedger
from affiliate_automation.studio.store import Store


class SQLiteEvidenceLockTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tempdir.name) / "store.sqlite3"
        self.store = Store(self.path)

    def tearDown(self):
        self.store.close()
        self.tempdir.cleanup()

    def test_source_lock_requires_an_active_transaction(self):
        with self.assertRaisesRegex(
            RuntimeError, "evidence_source_lock_requires_transaction"
        ):
            self.store.lock_evidence_source("ML01")
        with self.store.atomic():
            self.store.lock_evidence_source("ML01")

    def test_immediate_transaction_serializes_a_second_connection_writer(self):
        attempted = threading.Event()
        completed = threading.Event()
        errors = []

        def competing_writer():
            other = Store(self.path)
            try:
                attempted.set()
                with other.atomic():
                    other.lock_evidence_source("ML01")
                    other.put(
                        "contract-test-evidence-lock",
                        "writer-1",
                        {"value": "committed"},
                        expected=0,
                    )
                completed.set()
            except Exception as exc:  # surfaced in the parent test
                errors.append(exc)
                completed.set()
            finally:
                other.close()

        worker = threading.Thread(target=competing_writer, daemon=True)
        with self.store.atomic():
            self.store.lock_evidence_source("ML01")
            worker.start()
            self.assertTrue(attempted.wait(2), "competing writer did not start")
            self.assertFalse(
                completed.wait(0.2),
                "second SQLite writer passed the active BEGIN IMMEDIATE lock",
            )

        worker.join(5)
        self.assertFalse(worker.is_alive(), "competing writer did not finish")
        self.assertFalse(errors, f"competing writer failed: {errors!r}")
        saved = self.store.get("contract-test-evidence-lock", "writer-1")
        self.assertEqual(saved["value"], "committed")


class SQLiteEvidenceLedgerContractTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.store = Store(self.root / "ledger.sqlite3")
        self.intake_path = self.root / "intake.json"
        self.intake_sha = "a" * 64
        self.intake_path.write_text(json.dumps({
            "schema_version": "ics.product-evidence-intake.v1",
            "source": {"sha256": self.intake_sha},
            "offers": [{"source_id": "ML01"}],
        }), encoding="utf-8")
        self.ledger = ProductEvidenceLedger(self.store, self.intake_path)
        now = datetime.now(timezone.utc)
        self.payload = {
            "field_name": "price_brl",
            "source_type": "official_marketplace_listing",
            "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
            "observed_at": now.isoformat(),
            "valid_until": (now + timedelta(days=7)).isoformat(),
            "fact": "Preço observado: R$ 120,00",
            "limitation": "Preço pode mudar.",
        }

    def tearDown(self):
        self.store.close()
        self.tempdir.cleanup()

    def test_submission_is_idempotent_and_rejects_payload_reuse(self):
        first, replay = self.ledger.submit(
            "ML01", self.payload, idempotency_key="price-check-20261217",
            actor_subject="owner-123", expected_intake_sha256=self.intake_sha,
        )
        second, replayed = self.ledger.submit(
            "ML01", self.payload, idempotency_key="price-check-20261217",
            actor_subject="owner-123", expected_intake_sha256=self.intake_sha,
        )
        self.assertFalse(replay)
        self.assertTrue(replayed)
        self.assertEqual(first["evidence_id"], second["evidence_id"])
        self.assertEqual(first["payload_sha256"], second["payload_sha256"])

        changed = dict(self.payload, fact="Preço observado: R$ 125,00")
        with self.assertRaisesRegex(ValueError, "idempotency_key_conflict"):
            self.ledger.submit(
                "ML01", changed, idempotency_key="price-check-20261217",
                actor_subject="owner-123", expected_intake_sha256=self.intake_sha,
            )

    def test_concurrent_owner_review_is_idempotent_across_connections(self):
        evidence, _ = self.ledger.submit(
            "ML01", self.payload, idempotency_key="sqlite-review-race-20261217",
            actor_subject="owner-sqlite-race", expected_intake_sha256=self.intake_sha,
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Conferido na página oficial.",
            "confirm": True,
        }

        def review_once(_):
            connection = Store(self.root / "ledger.sqlite3")
            try:
                return ProductEvidenceLedger(
                    connection, self.intake_path
                ).review(
                    "ML01", evidence["evidence_id"], review_payload,
                    actor_subject="owner-sqlite-race",
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(review_once, range(6)))

        review_ids = {record["review_id"] for record, _ in results}
        hashes = {record["evidence_sha256"] for record, _ in results}
        self.assertEqual(len(review_ids), 1)
        self.assertEqual(hashes, {evidence["payload_sha256"]})
        self.assertEqual(sum(not replay for _, replay in results), 1)
        self.assertEqual(sum(replay for _, replay in results), 5)
        self.assertTrue(all(record["decision"] == "VERIFIED" for record, _ in results))

    def test_conflicting_concurrent_owner_reviews_allow_only_one_decision(self):
        evidence, _ = self.ledger.submit(
            "ML01", self.payload, idempotency_key="sqlite-review-conflict-20261217",
            actor_subject="owner-sqlite-conflict", expected_intake_sha256=self.intake_sha,
        )
        decisions = ("VERIFIED", "REJECTED")

        def review_once(decision):
            connection = Store(self.root / "ledger.sqlite3")
            try:
                payload = {
                    "decision": decision,
                    "evidence_sha256": evidence["payload_sha256"],
                    "reviewer_note": "Decisão concorrente auditável.",
                    "confirm": True,
                }
                return ProductEvidenceLedger(connection, self.intake_path).review(
                    "ML01", evidence["evidence_id"], payload,
                    actor_subject="owner-sqlite-conflict",
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(review_once, decision) for decision in decisions]
            outcomes = []
            for future in futures:
                try:
                    outcomes.append(("accepted", future.result()))
                except ValueError as exc:
                    outcomes.append(("rejected", str(exc)))

        self.assertEqual(sum(kind == "accepted" for kind, _ in outcomes), 1)
        self.assertEqual(sum(kind == "rejected" for kind, _ in outcomes), 1)
        rejected = [value for kind, value in outcomes if kind == "rejected"]
        self.assertTrue(any("evidence_review_immutable" in value for value in rejected))
        stored = self.ledger.list_for_source("ML01")
        review = next(row["review"] for row in stored if row["evidence_id"] == evidence["evidence_id"])
        self.assertIn(review["decision"], decisions)

    def test_stale_evidence_cannot_be_verified_but_can_be_rejected(self):
        now = datetime.now(timezone.utc)
        stale_payload = dict(
            self.payload,
            observed_at=(now - timedelta(days=8)).isoformat(),
            valid_until=(now - timedelta(days=1)).isoformat(),
        )
        evidence, _ = self.ledger.submit(
            "ML01", stale_payload, idempotency_key="sqlite-stale-review-20261217",
            actor_subject="owner-stale-review", expected_intake_sha256=self.intake_sha,
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Tentativa de validar evidência vencida.",
            "confirm": True,
        }
        with self.assertRaisesRegex(ValueError, "stale_evidence_cannot_be_verified"):
            self.ledger.review(
                "ML01", evidence["evidence_id"], review_payload,
                actor_subject="owner-stale-review",
            )
        rejected, replay = self.ledger.review(
            "ML01", evidence["evidence_id"],
            dict(review_payload, decision="REJECTED"),
            actor_subject="owner-stale-review",
        )
        self.assertFalse(replay)
        self.assertEqual(rejected["decision"], "REJECTED")

    def test_verified_review_replay_survives_evidence_expiry(self):
        evidence, _ = self.ledger.submit(
            "ML01", self.payload, idempotency_key="sqlite-expiry-replay-20261217",
            actor_subject="owner-expiry-replay", expected_intake_sha256=self.intake_sha,
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Verificado enquanto vigente.",
            "confirm": True,
        }
        original, replay = self.ledger.review(
            "ML01", evidence["evidence_id"], review_payload,
            actor_subject="owner-expiry-replay",
        )
        self.assertFalse(replay)

        class FutureDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.now(tz) + timedelta(days=8)

        with patch.object(product_evidence_ledger, "datetime", FutureDateTime):
            historical, was_replay = self.ledger.review(
                "ML01", evidence["evidence_id"], review_payload,
                actor_subject="owner-expiry-replay",
            )
        self.assertTrue(was_replay)
        self.assertEqual(historical["review_id"], original["review_id"])
        self.assertEqual(historical["reviewed_at"], original["reviewed_at"])
        self.assertEqual(historical["decision"], "VERIFIED")

    def test_owner_review_is_idempotent_and_immutable(self):
        evidence, _ = self.ledger.submit(
            "ML01", self.payload, idempotency_key="price-review-20261217",
            actor_subject="owner-123", expected_intake_sha256=self.intake_sha,
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Conferido na página oficial.",
            "confirm": True,
        }
        first, replay = self.ledger.review(
            "ML01", evidence["evidence_id"], review_payload, actor_subject="owner-123",
        )
        second, replayed = self.ledger.review(
            "ML01", evidence["evidence_id"], review_payload, actor_subject="owner-123",
        )
        self.assertFalse(replay)
        self.assertTrue(replayed)
        self.assertEqual(first["review_id"], second["review_id"])
        self.assertEqual(first["evidence_sha256"], evidence["payload_sha256"])

        changed_decision = dict(review_payload, decision="REJECTED")
        with self.assertRaisesRegex(ValueError, "evidence_review_immutable"):
            self.ledger.review(
                "ML01", evidence["evidence_id"], changed_decision,
                actor_subject="owner-123",
            )


if __name__ == "__main__":
    unittest.main()
