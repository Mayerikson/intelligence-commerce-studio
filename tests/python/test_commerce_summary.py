"""One traceable cycle with synthetic fixtures: no figure here is a real sale."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.studio.commerce_summary import period_range, summarize
from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
import test_studio  # module import: its own tests must not run twice


def row(**changes):
    return {"marketplace": "Amazon", "report_id": "dez-v1", "row_id": "1",
            "period": "2026-12-01/2026-12-15", "source": "https://associados.amazon.com.br/",
            "clicks": 35, "orders_attributed": 2, "orders_approved": 1, "cancelled": 0,
            "commission_pending_cents": 600, "commission_approved_cents": 650,
            "commission_paid_cents": 0} | changes


def settlement(**changes):
    return {"marketplace": "Amazon", "report_id": "dez-v1", "row_id": "1", "status": "PENDING",
            "amount_cents": 1250, "observed_at": "2026-12-16T12:00:00Z",
            "evidence_url": "https://associados.amazon.com.br/r", "external_reference": "pedido-1",
            "evidence_note": "Fixture sintética"} | changes


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "summary.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store, settings=Settings())

    def load(self, *rows):
        self.studio.results({"rows": list(rows)})
        return summarize(self.store)

    def test_a_replacing_report_counts_once_and_history_stays(self):
        self.load(row())
        summary = self.load(row(report_id="dez-v2", clicks=40, replaces_report_id="dez-v1"))
        self.assertEqual(summary["totals"]["clicks"], 40)
        self.assertEqual((summary["rows"], summary["rows_excluded"]["replaced"]), (1, 1))
        self.assertEqual(len(self.store.list("result")), 2)
        summary = self.load(row(report_id="dez-v3", clicks=41, replaces_report_id="dez-v2"))
        self.assertEqual(summary["totals"]["clicks"], 41)

    def test_overlapping_reports_are_unknown_instead_of_added(self):
        self.load(row())
        summary = self.load(row(report_id="dez-completo", period="2026-12", clicks=60),
                            row(report_id="ml", marketplace="Mercado Livre", clicks=5))
        self.assertIsNone(summary["totals"]["clicks"])
        self.assertIsNone(summary["by_marketplace"]["Amazon"]["clicks"])
        self.assertEqual(summary["by_marketplace"]["Mercado Livre"]["clicks"], 5)
        self.assertEqual(summary["overlapping_marketplaces"], ["Amazon"])

    def test_separate_periods_are_added_and_unclear_periods_are_not(self):
        self.load(row())
        self.assertEqual(self.load(row(report_id="b", period="2026-12-16/2026-12-31"))["totals"]["clicks"], 70)
        self.assertIsNone(self.load(row(report_id="c", period="janeiro"))["totals"]["clicks"])

    def test_period_formats(self):
        self.assertEqual([str(x) for x in period_range("2026-02")], ["2026-02-01", "2026-02-28"])
        for bad in ("2026-13", "2026-12-31/2026-12-01", "x", None, "2026-12-01/2026-12-02/2026-12-03"):
            self.assertIsNone(period_range(bad))

    def test_synthetic_rows_and_commissions_never_reach_the_totals(self):
        summary = self.load(row(data_class="SYNTHETIC"))
        self.assertEqual((summary["data_status"], summary["totals"]["clicks"]), ("NO_REPORTS", None))
        self.assertEqual(summary["rows_excluded"]["synthetic"], 1)
        self.studio.reconcile_commission(settlement(status="RECEIVED"))
        reconciliation = summarize(self.store)["reconciliation"]
        self.assertIsNone(reconciliation["amounts_cents_by_status"]["RECEIVED"])
        self.assertEqual(reconciliation["synthetic_records_excluded"], 1)
        with self.assertRaisesRegex(ValueError, "mesma classe"):
            self.load(row(report_id="real", data_class="REPORTED", replaces_report_id="dez-v1"))

    def test_bad_revisions_change_nothing(self):
        self.load(row())
        self.load(row(report_id="v2", replaces_report_id="dez-v1"))
        cases = [("não encontrado", [row(report_id="x", replaces_report_id="nada")]),
                 ("si mesmo", [row(report_id="x", replaces_report_id="x")]),
                 ("já substituído", [row(report_id="x", replaces_report_id="dez-v1")]),
                 ("divergem", [row(row_id="2", replaces_report_id="v2")]),
                 ("divergem", [row(report_id="x"), row(report_id="x", row_id="2", data_class="REPORTED")]),
                 ("Classe", [row(report_id="x", data_class="REAL")])]
        for message, rows in cases:
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.load(*rows)
        self.assertEqual(len(self.store.list("result")), 2)

    def amounts(self):
        found = summarize(self.store)["reconciliation"]["amounts_cents_by_status"]
        return {key: value for key, value in found.items() if value is not None}

    def test_one_commission_moves_from_pending_to_received(self):
        self.load(row())
        self.studio.reconcile_commission(settlement())
        self.assertEqual(self.amounts(), {"PENDING": 1250})
        for day, status, cents in ((20, "APPROVED", 1200), (21, "PAID", 1200), (22, "RECEIVED", 1200)):
            self.studio.reconcile_commission(settlement(
                status=status, amount_cents=cents, observed_at=f"2027-02-{day}T12:00:00Z"))
            self.assertEqual(self.amounts(), {status: cents})
        saved = self.store.list("commission_settlement")[0]
        self.assertEqual(len(self.store.history("commission_settlement", saved["id"])), 4)

    def test_impossible_or_backdated_changes_are_refused(self):
        self.load(row())
        self.studio.reconcile_commission(settlement(status="CANCELLED"))
        with self.assertRaisesRegex(ValueError, "não pode passar"):
            self.studio.reconcile_commission(settlement(status="PAID", observed_at="2027-01-01T00:00:00Z"))
        self.studio.reconcile_commission(settlement(external_reference="p2"))
        with self.assertRaisesRegex(ValueError, "posterior"):
            self.studio.reconcile_commission(settlement(
                external_reference="p2", status="APPROVED", observed_at="2026-12-16T09:00:00-03:00"))

    def test_a_commission_registered_again_under_a_replacing_report_counts_once(self):
        self.load(row())
        self.studio.reconcile_commission(settlement())
        self.load(row(report_id="v2", replaces_report_id="dez-v1"))
        self.assertEqual(self.amounts(), {"PENDING": 1250})
        self.studio.reconcile_commission(settlement(report_id="v2", status="PAID", observed_at="2027-02-01T00:00:00Z"))
        self.assertEqual(self.amounts(), {"PAID": 1250})

    def test_the_same_payment_reference_in_unrelated_reports_is_not_merged(self):
        self.load(row(), row(report_id="jan", period="2027-01"))
        self.studio.reconcile_commission(settlement())
        self.studio.reconcile_commission(settlement(report_id="jan"))
        self.assertEqual(self.amounts(), {"PENDING": 2500})


class TraceableCycleTests(unittest.TestCase):
    """From product to commission, reusing the catalog, content and campaign flow."""

    def setUp(self):
        self.case = test_studio.StudioTests("test_publication_registry_has_no_external_action")
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.addCleanup(self.case.tearDown)
        self.studio, self.store = self.case.s, self.case.store

    def publish(self):
        product, offer, content = self.case.setup_content()
        campaign = self.studio.campaign({"name": "Teste", "content_ids": [content["id"]]})
        campaign = self.studio.approve_campaign(
            {"id": campaign["id"], "version": campaign["version"], "destinations_checked": True})
        with patch("urllib.request.build_opener", side_effect=AssertionError("network")):
            return product, offer, content, campaign, self.studio.publication({
                "campaign_id": campaign["id"], "content_id": content["id"], "channel": "Instagram",
                "responsible": "owner", "url": "https://www.instagram.com/p/example",
                "published_at": "2026-12-13T12:00:00Z", "source_note": "Somente fixture"})

    def test_result_is_traced_back_to_product_link_campaign_and_content(self):
        product, offer, content, campaign, publication = self.publish()
        market = self.store.get("offer", offer["id"])["marketplace"]
        linked = row(marketplace=market, publication_id=publication["id"],
                     native_origin_evidence="Etiqueta do relatório: teste-01")
        self.studio.results({"rows": [linked, row(marketplace=market, row_id="2")]})
        summary = summarize(self.store)
        found = summary["by_publication"][0]
        self.assertEqual(
            (found["publication_id"], found["campaign_id"], found["content_id"], found["product_id"], found["offer_id"]),
            (publication["id"], campaign["id"], content["id"], product["id"], offer["id"]))
        self.assertEqual(found["affiliate_url"], self.store.get("offer", offer["id"])["affiliate_url"])
        self.assertEqual((found["metrics"]["clicks"], found["orders_per_click"]), (35, 0.0571))
        self.assertEqual(summary["rows_without_publication"], 1)
        self.assertEqual(found["attribution"], "reported_only")

    def test_historical_publication_keeps_original_link_after_offer_revision(self):
        product, offer, content, campaign, publication = self.publish()
        replacement = self.studio.link({
            "offer_id": offer["id"], "version": offer["version"],
            "affiliate_url": "https://link.amazon/fixture-replacement",
            "resolved_url": offer["url"], "note": "Synthetic replacement for regression",
            "channels": ["Instagram"], "destination_matches": True,
            "official_generator": True, "tag_preserved": True, "channel_allowed": True,
        })
        self.assertNotEqual(offer["affiliate_url"], replacement["affiliate_url"])
        report = row(marketplace=offer["marketplace"], publication_id=publication["id"],
                     native_origin_evidence="Synthetic integration test only")
        self.studio.results({"rows": [report]})
        found = summarize(self.store)["by_publication"][0]
        self.assertEqual(found["affiliate_url"], offer["affiliate_url"])
        self.assertEqual(found["offer_version"], offer["version"])
        self.assertEqual(found["product_version"], product["version"])
        self.assertEqual(found["trace_status"], "VERSION_BOUND")
        self.assertEqual(self.store.get("offer", offer["id"])["affiliate_url"], replacement["affiliate_url"])
        self.studio.results({"rows": [report]})
        self.assertEqual(len(self.store.list("result")), 1)

    def test_missing_historical_revision_does_not_use_latest_or_drop_report(self):
        _, offer, content, _, publication = self.publish()
        report = row(marketplace=offer["marketplace"], publication_id=publication["id"],
                     native_origin_evidence="Synthetic fixture")
        self.studio.results({"rows": [report]})
        real_history = self.store.history

        def incomplete(kind, record_id):
            if kind == "offer" and record_id == offer["id"]:
                return [r for r in real_history(kind, record_id) if r["version"] != offer["version"]]
            return real_history(kind, record_id)

        with patch.object(self.store, "history", side_effect=incomplete):
            found = summarize(self.store)["by_publication"][0]
            self.assertIsNone(found["affiliate_url"])
            self.assertIsNone(found["marketplace"])
            self.assertEqual(found["trace_status"], "UNKNOWN")
            self.assertEqual(found["metrics"]["clicks"], 35)
            with self.assertRaisesRegex(ValueError, "Histórico da publicação não verificável"):
                self.studio.results({"rows": [report | {"row_id": "another"}]})
        self.assertEqual(len(self.store.list("result")), 1)

    def test_a_link_needs_evidence_an_existing_publication_and_the_same_program(self):
        *_, offer, _, _, publication = self.publish()
        market = self.store.get("offer", offer["id"])["marketplace"]
        other = "Amazon" if market != "Amazon" else "Mercado Livre"
        proof = {"native_origin_evidence": "Etiqueta teste-01"}
        for message, changes in (("como o relatório identifica", {"publication_id": publication["id"]}),
                                 ("não encontrado", {"publication_id": "PUB-nada"} | proof),
                                 ("outro programa", {"publication_id": publication["id"], "marketplace": other} | proof)):
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.studio.results({"rows": [row(marketplace=market) | changes]})
        self.assertEqual(self.store.list("result"), [])


if __name__ == "__main__":
    unittest.main()
