"""SQLite source-lock and transaction contract tests."""
import tempfile
import threading
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
