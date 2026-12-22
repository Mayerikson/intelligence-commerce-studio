"""PostgreSQL Store contract tests; run against disposable CI service database."""
import json
import os
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.studio import product_evidence_ledger

from affiliate_automation.postgres_security import postgres_connect_options
from affiliate_automation.studio.product_evidence_ledger import ProductEvidenceLedger

try:
    from affiliate_automation.studio.postgres_store import PostgresStore, digest
except ModuleNotFoundError:
    PostgresStore = None
    digest = None


DSN = os.environ.get("ICS_TEST_POSTGRES_DSN")


class PostgresSecurityPolicyTests(unittest.TestCase):
    def test_remote_database_defaults_to_encrypted_transport(self):
        self.assertEqual(
            postgres_connect_options("postgresql://user:secret@db.example.net:5432/ics"),
            {"sslmode": "require"},
        )

    def test_remote_database_rejects_plaintext_or_downgrade_modes(self):
        for mode in ("disable", "allow", "prefer", ""):
            with self.subTest(mode=mode):
                dsn = f"postgresql://user:secret@db.example.net:5432/ics?sslmode={mode}"
                with self.assertRaisesRegex(ValueError, "postgresql_tls_required"):
                    postgres_connect_options(dsn)

    def test_remote_database_preserves_verified_tls_modes(self):
        for mode in ("require", "verify-ca", "verify-full"):
            with self.subTest(mode=mode):
                dsn = f"postgresql://user:secret@db.example.net:5432/ics?sslmode={mode}"
                self.assertEqual(postgres_connect_options(dsn), {"sslmode": mode})

    def test_loopback_service_database_remains_compatible_with_local_ci(self):
        self.assertEqual(
            postgres_connect_options("postgresql://ics_test:ics_test_only@localhost:5432/ics_test"),
            {},
        )
        self.assertEqual(
            postgres_connect_options("postgresql://ics_test:ics_test_only@127.0.0.1:5432/ics_test?sslmode=disable"),
            {"sslmode": "disable"},
        )

    def test_duplicate_sslmode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "postgresql_sslmode_invalid"):
            postgres_connect_options(
                "postgresql://user:secret@db.example.net:5432/ics?sslmode=require&sslmode=disable"
            )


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

    def test_marketplace_candidate_persists_without_activation(self):
        from affiliate_automation.studio.service import Studio
        program_id = "contract-" + uuid.uuid4().hex
        saved = Studio(self.store).marketplace_candidate_register({
            "program_id": program_id, "display_name": "Contract fixture"})
        self.assertEqual(saved["state"], "UNVERIFIED")
        connection = PostgresStore(DSN)
        try:
            studio = Studio(connection)
            rows = [row for row in studio.marketplace_candidate_list()
                    if row["program_id"] == program_id]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["version"], 1)
            self.assertFalse(any(rows[0]["capabilities"].values()))
            with self.assertRaises(ValueError):
                studio.marketplace_candidate_register({
                    "program_id": program_id, "display_name": "Duplicate"})
            with self.assertRaises(ValueError):
                studio.marketplace_candidate_register({
                    "program_id": program_id + "-x", "display_name": "Injection",
                    "capabilities": {"catalog": True}})
            rows = [row for row in studio.marketplace_candidate_list()
                    if row["program_id"] == program_id]
            self.assertEqual(rows[0]["version"], 1)
            self.assertEqual(rows[0]["display_name"], "Contract fixture")
        finally:
            connection.close()

    def test_product_evidence_ledger_idempotency_and_immutable_review(self):
        source_id = "ML01"
        token = uuid.uuid4().hex
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "a" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            ledger = ProductEvidenceLedger(self.store, intake_path)
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": now.isoformat(),
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }
            evidence, replay = ledger.submit(
                source_id, payload, idempotency_key="pg-contract-" + token,
                actor_subject="owner-contract-test",
                expected_intake_sha256="a" * 64,
            )
            replayed, was_replay = ledger.submit(
                source_id, payload, idempotency_key="pg-contract-" + token,
                actor_subject="owner-contract-test",
                expected_intake_sha256="a" * 64,
            )
            self.assertFalse(replay)
            self.assertTrue(was_replay)
            self.assertEqual(evidence["evidence_id"], replayed["evidence_id"])
            self.assertEqual(evidence["payload_sha256"], replayed["payload_sha256"])

            review_payload = {
                "decision": "VERIFIED",
                "evidence_sha256": evidence["payload_sha256"],
                "reviewer_note": "Conferido na página oficial.",
                "confirm": True,
            }
            review, review_replay = ledger.review(
                source_id, evidence["evidence_id"], review_payload,
                actor_subject="owner-contract-test",
            )
            same_review, same_review_replay = ledger.review(
                source_id, evidence["evidence_id"], review_payload,
                actor_subject="owner-contract-test",
            )
            self.assertFalse(review_replay)
            self.assertTrue(same_review_replay)
            self.assertEqual(review["review_id"], same_review["review_id"])
            self.assertEqual(review["evidence_sha256"], evidence["payload_sha256"])

            with self.assertRaisesRegex(ValueError, "evidence_review_immutable"):
                ledger.review(
                    source_id, evidence["evidence_id"],
                    dict(review_payload, decision="REJECTED"),
                    actor_subject="owner-contract-test",
                )

    def test_concurrent_evidence_submission_is_idempotent_across_connections(self):
        source_id = "ML01"
        token = "pg-race-" + uuid.uuid4().hex
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "b" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": now.isoformat(),
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }

            def submit_once(_):
                connection = PostgresStore(DSN)
                try:
                    ledger = ProductEvidenceLedger(connection, intake_path)
                    return ledger.submit(
                        source_id, payload, idempotency_key=token,
                        actor_subject="owner-concurrent-contract",
                        expected_intake_sha256="b" * 64,
                    )
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(submit_once, range(6)))

        evidence_ids = {record["evidence_id"] for record, _ in results}
        hashes = {record["payload_sha256"] for record, _ in results}
        self.assertEqual(len(evidence_ids), 1)
        self.assertEqual(len(hashes), 1)
        self.assertEqual(sum(not replay for _, replay in results), 1)
        self.assertEqual(sum(replay for _, replay in results), 5)

    def test_concurrent_owner_review_is_idempotent_across_connections(self):
        source_id = "ML01"
        token = uuid.uuid4().hex
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "c" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": now.isoformat(),
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }
            evidence, _ = ProductEvidenceLedger(
                self.store, intake_path
            ).submit(
                source_id, payload, idempotency_key="review-race-" + token,
                actor_subject="owner-review-race",
                expected_intake_sha256="c" * 64,
            )
            review_payload = {
                "decision": "VERIFIED",
                "evidence_sha256": evidence["payload_sha256"],
                "reviewer_note": "Conferido na página oficial.",
                "confirm": True,
            }

            def review_once(_):
                connection = PostgresStore(DSN)
                try:
                    return ProductEvidenceLedger(
                        connection, intake_path
                    ).review(
                        source_id, evidence["evidence_id"], review_payload,
                        actor_subject="owner-review-race",
                    )
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(review_once, range(6)))

        review_ids = {record["review_id"] for record, _ in results}
        evidence_hashes = {record["evidence_sha256"] for record, _ in results}
        self.assertEqual(len(review_ids), 1)
        self.assertEqual(len(evidence_hashes), 1)
        self.assertEqual(sum(not replay for _, replay in results), 1)
        self.assertEqual(sum(replay for _, replay in results), 5)
        self.assertTrue(all(record["decision"] == "VERIFIED" for record, _ in results))

    def test_conflicting_concurrent_owner_reviews_allow_only_one_decision(self):
        source_id = "ML01"
        token = uuid.uuid4().hex
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "d" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": now.isoformat(),
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }
            evidence, _ = ProductEvidenceLedger(self.store, intake_path).submit(
                source_id, payload, idempotency_key="pg-conflict-" + token,
                actor_subject="owner-pg-conflict", expected_intake_sha256="d" * 64,
            )

            def review_once(decision):
                connection = PostgresStore(DSN)
                try:
                    review_payload = {
                        "decision": decision,
                        "evidence_sha256": evidence["payload_sha256"],
                        "reviewer_note": "Decisão concorrente auditável.",
                        "confirm": True,
                    }
                    return ProductEvidenceLedger(connection, intake_path).review(
                        source_id, evidence["evidence_id"], review_payload,
                        actor_subject="owner-pg-conflict",
                    )
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(review_once, decision) for decision in ("VERIFIED", "REJECTED")]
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
            records = ProductEvidenceLedger(self.store, intake_path).list_for_source(source_id)
            stored = next(row["review"] for row in records if row["evidence_id"] == evidence["evidence_id"])
            self.assertIn(stored["decision"], ("VERIFIED", "REJECTED"))

    def test_stale_evidence_cannot_be_verified_but_can_be_rejected(self):
        source_id = "ML01"
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "e" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": (now - timedelta(days=8)).isoformat(),
                "valid_until": (now - timedelta(days=1)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }
            ledger = ProductEvidenceLedger(self.store, intake_path)
            evidence, _ = ledger.submit(
                source_id, payload, idempotency_key="pg-stale-" + uuid.uuid4().hex,
                actor_subject="owner-pg-stale", expected_intake_sha256="e" * 64,
            )
            review_payload = {
                "decision": "VERIFIED",
                "evidence_sha256": evidence["payload_sha256"],
                "reviewer_note": "Tentativa de validar evidência vencida.",
                "confirm": True,
            }
            with self.assertRaisesRegex(ValueError, "stale_evidence_cannot_be_verified"):
                ledger.review(
                    source_id, evidence["evidence_id"], review_payload,
                    actor_subject="owner-pg-stale",
                )
            rejected, replay = ledger.review(
                source_id, evidence["evidence_id"],
                dict(review_payload, decision="REJECTED"),
                actor_subject="owner-pg-stale",
            )
            self.assertFalse(replay)
            self.assertEqual(rejected["decision"], "REJECTED")

    def test_verified_review_replay_survives_evidence_expiry(self):
        source_id = "ML01"
        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "source": {"sha256": "f" * 64},
                "offers": [{"source_id": source_id}],
            }), encoding="utf-8")
            payload = {
                "field_name": "price_brl",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": now.isoformat(),
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "fact": "Preço observado: R$ 120,00",
                "limitation": "Preço pode mudar.",
            }
            ledger = ProductEvidenceLedger(self.store, intake_path)
            evidence, _ = ledger.submit(
                source_id, payload, idempotency_key="pg-expiry-" + uuid.uuid4().hex,
                actor_subject="owner-pg-expiry", expected_intake_sha256="f" * 64,
            )
            review_payload = {
                "decision": "VERIFIED",
                "evidence_sha256": evidence["payload_sha256"],
                "reviewer_note": "Verificado enquanto vigente.",
                "confirm": True,
            }
            original, replay = ledger.review(
                source_id, evidence["evidence_id"], review_payload,
                actor_subject="owner-pg-expiry",
            )
            self.assertFalse(replay)

            class FutureDateTime(datetime):
                @classmethod
                def now(cls, tz=None):
                    return datetime.now(tz) + timedelta(days=8)

            with patch.object(product_evidence_ledger, "datetime", FutureDateTime):
                historical, was_replay = ledger.review(
                    source_id, evidence["evidence_id"], review_payload,
                    actor_subject="owner-pg-expiry",
                )
            self.assertTrue(was_replay)
            self.assertEqual(historical["review_id"], original["review_id"])
            self.assertEqual(historical["reviewed_at"], original["reviewed_at"])
            self.assertEqual(historical["decision"], "VERIFIED")

    def test_ping_checks_database_connectivity(self):
        self.assertIsNone(self.store.ping())

    def test_evidence_source_advisory_lock_requires_and_uses_transaction(self):
        with self.assertRaisesRegex(RuntimeError, "evidence_source_lock_requires_transaction"):
            self.store.lock_evidence_source("ML01")
        with self.store.atomic():
            self.store.lock_evidence_source("ML01")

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
