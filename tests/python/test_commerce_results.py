import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


def result_row(**overrides):
    row = {
        "marketplace": "Amazon",
        "report_id": " report-001 ",
        "row_id": " row-001 ",
        "period": "2026-12-01/2026-12-15",
        "source": "https://www.amazon.com.br/associados/relatorio",
        "clicks": 12,
        "orders_attributed": 3,
        "orders_approved": 2,
        "cancelled": 1,
        "commission_pending_cents": 500,
        "commission_approved_cents": 1200,
        "commission_paid_cents": 0,
    }
    row.update(overrides)
    return row


class CommerceResultsImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "results.sqlite3")
        self.studio = Studio(self.store, settings=Settings())

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_import_normalizes_report_identity_and_is_idempotent(self):
        first = self.studio.results({"rows": [result_row()]})
        second = self.studio.results({"rows": [result_row(report_id="report-001", row_id="row-001")]})
        self.assertEqual(first, {"imported": 1, "attribution": "reported_only"})
        self.assertEqual(second, first)
        stored = self.store.list("result")
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0]["report_id"], "report-001")
        self.assertEqual(stored[0]["row_id"], "row-001")
        self.assertEqual(len(self.store.history("result", stored[0]["id"])), 1)

    def test_duplicate_identity_inside_one_batch_is_rejected_atomically(self):
        with self.assertRaisesRegex(ValueError, "linha duplicada"):
            self.studio.results({"rows": [result_row(), result_row()]})
        self.assertEqual(self.store.list("result"), [])

    def test_conflicting_duplicate_identity_inside_one_batch_is_rejected_atomically(self):
        with self.assertRaisesRegex(ValueError, "linha duplicada"):
            self.studio.results({"rows": [result_row(), result_row(clicks=99)]})
        self.assertEqual(self.store.list("result"), [])

    def test_origin_requires_bounded_native_evidence(self):
        with self.assertRaisesRegex(ValueError, "evidência do identificador nativo"):
            self.studio.results({"rows": [result_row(origin="instagram")]})
        with self.assertRaisesRegex(ValueError, "Texto obrigatório"):
            self.studio.results({"rows": [result_row(origin="instagram", native_origin_evidence=" ")]})
        self.assertEqual(self.store.list("result"), [])

    def test_unknown_metrics_remain_unknown_not_zero(self):
        row = result_row(clicks=None, orders_attributed=None, commission_pending_cents=None)
        self.studio.results({"rows": [row]})
        stored = self.store.list("result")[0]
        self.assertIsNone(stored["metrics"]["clicks"])
        self.assertIsNone(stored["metrics"]["orders_attributed"])
        self.assertIsNone(stored["metrics"]["commission_pending_cents"])

    def test_later_conflict_does_not_overwrite_original_report_line(self):
        self.studio.results({"rows": [result_row()]})
        with self.assertRaisesRegex(ValueError, "Linha conflitante"):
            self.studio.results({"rows": [result_row(report_id="report-001", row_id="row-001", clicks=999)]})
        stored = self.store.list("result")[0]
        self.assertEqual(stored["metrics"]["clicks"], 12)
        self.assertEqual(len(self.store.history("result", stored["id"])), 1)


if __name__ == "__main__":
    unittest.main()
