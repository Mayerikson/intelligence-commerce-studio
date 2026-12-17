import json
import unittest
from datetime import date, timedelta
from pathlib import Path


REGISTER_PATH = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "campaign"
    / "CAMPAIGN-SOURCE-REGISTER-001.json"
)


class CampaignSourceRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = json.loads(REGISTER_PATH.read_text(encoding="utf-8"))

    def test_source_artifact_fingerprints_are_well_formed_and_pinned(self):
        self.assertEqual(
            self.register["schema_version"],
            "ics.campaign-source-register.v1",
        )
        artifacts = {
            item["filename"]: item
            for item in self.register["source_artifacts"]
        }
        self.assertEqual(
            artifacts["ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx"]["sha256"],
            "d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31",
        )
        self.assertEqual(
            artifacts["ICS_Plano_Simples_WhatsApp_15-31_Dez_2026.xlsx"]["sha256"],
            "7b4ade9903bf684e5a169505e1c645b9446693a6184504b1e726bea987bc2009",
        )
        for artifact in artifacts.values():
            self.assertRegex(artifact["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(artifact["bytes"], 0)

    def test_exact_six_affiliate_urls_remain_unresolved_and_unpromoted(self):
        expected = {
            "ML01": ("mercado_livre", "https://meli.la/2Fdj1dD"),
            "ML02": ("mercado_livre", "https://meli.la/1PTD8JD"),
            "ML03": ("mercado_livre", "https://meli.la/1ASrpVG"),
            "ML04": ("mercado_livre", "https://meli.la/1LedRtv"),
            "AMZ01": ("amazon", "https://link.amazon/B0eb33ksD"),
            "AMZ02": ("amazon", "https://link.amazon/B09YHpGoX"),
        }
        links = {
            item["id"]: item
            for item in self.register["selected_links"]
        }
        self.assertEqual(set(links), set(expected))
        for identifier, (marketplace, original_url) in expected.items():
            with self.subTest(identifier=identifier):
                item = links[identifier]
                self.assertEqual(item["marketplace"], marketplace)
                self.assertEqual(item["original_url"], original_url)
                self.assertEqual(item["product_identity"], "UNKNOWN")
                self.assertEqual(item["variant"], "UNKNOWN")
                self.assertIsNone(item["price_brl"])
                self.assertIsNone(item["commission_percent"])
                self.assertEqual(item["seller"], "UNKNOWN")
                self.assertEqual(item["record_status"], "UNRESOLVED")
                self.assertFalse(item["promotion_to_catalog"])
                self.assertEqual(item["category_status"], "UNVERIFIED_HINT")

    def test_amazon_ranking_reference_is_not_a_product_offer(self):
        reference = self.register["non_product_reference"]
        self.assertEqual(reference["id"], "PESQUISA")
        self.assertEqual(reference["classification"], "REFERENCE_NOT_PRODUCT")
        self.assertNotIn(
            reference["id"],
            {item["id"] for item in self.register["selected_links"]},
        )

    def test_canonical_seventeen_day_schedule_is_preserved_as_planning_only(self):
        schedule = self.register["schedule"]
        rows = schedule["rows"]
        self.assertEqual(schedule["planned_rows"], 17)
        self.assertEqual(len(rows), 17)
        expected_dates = [
            (date(2026, 12, 15) + timedelta(days=offset)).isoformat()
            for offset in range(17)
        ]
        self.assertEqual([row["date"] for row in rows], expected_dates)
        self.assertTrue(all(row["planning_status"] == "Planejado" for row in rows))
        self.assertTrue(all(row["link_check_status"] == "Pendente" for row in rows))
        self.assertTrue(
            all(row["publication_evidence"] == "NOT_RECORDED" for row in rows)
        )

    def test_results_tab_is_a_blank_template_not_performance_evidence(self):
        results = self.register["results_template"]
        self.assertEqual(results["rows"], 17)
        self.assertEqual(results["metrics_status"], "NOT_RECORDED_IN_SOURCE")

    def test_simplified_schedule_is_kept_separate(self):
        simplified = self.register["simplified_schedule"]
        self.assertFalse(simplified["merge_into_17_day_schedule"])
        self.assertEqual(
            simplified["main_post_dates"],
            [
                "2026-12-16",
                "2026-12-18",
                "2026-12-21",
                "2026-12-23",
                "2026-12-25",
                "2026-12-28",
            ],
        )
        self.assertEqual(simplified["repeat_date"], "2026-12-30")

    def test_reconciliation_never_resolves_or_promotes_source_records(self):
        constraints = self.register["constraints"]
        self.assertEqual(
            constraints["short_link_resolution"],
            "NOT_AUTHORIZED_IN_THIS_RECONCILIATION",
        )
        self.assertEqual(constraints["scraping"], "NOT_PERFORMED")
        self.assertFalse(constraints["product_identity_inference"])
        self.assertFalse(constraints["prices_or_commissions_inference"])
        self.assertFalse(constraints["catalog_promotion"])
        self.assertFalse(constraints["publication_or_external_account_actions"])


if __name__ == "__main__":
    unittest.main()
