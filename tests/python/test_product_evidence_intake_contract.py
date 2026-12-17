"""Contract tests for the six-offer Product Evidence Intake template."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INTAKE_PATH = ROOT / "experiments" / "affiliate-pilot-001" / "PRODUCT-EVIDENCE-INTAKE-001.json"
REGISTER_PATH = ROOT / "docs" / "campaign" / "CAMPAIGN-SOURCE-REGISTER-001.json"


class ProductEvidenceIntakeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.intake = json.loads(INTAKE_PATH.read_text(encoding="utf-8"))
        cls.register = json.loads(REGISTER_PATH.read_text(encoding="utf-8"))

    def test_intake_is_pinned_to_the_canonical_workbook(self):
        source = self.intake["source"]
        canonical = next(item for item in self.register["source_artifacts"]
                         if item["role"] == "canonical_campaign_source")
        self.assertEqual(source["filename"], canonical["filename"])
        self.assertEqual(source["sha256"], canonical["sha256"])
        self.assertEqual(source["sheet"], "Produtos e links")

    def test_six_original_links_and_physical_rows_are_preserved_exactly(self):
        source_rows = {item["id"]: item for item in self.register["selected_links"]}
        self.assertEqual(len(self.intake["offers"]), 6)
        self.assertEqual({item["source_id"] for item in self.intake["offers"]}, set(source_rows))
        for offer in self.intake["offers"]:
            source = source_rows[offer["source_id"]]
            self.assertEqual(offer["marketplace"], source["marketplace"])
            self.assertEqual(offer["original_affiliate_url"], source["original_url"])
            self.assertEqual(offer["source_sheet"], source["source_sheet"])
            self.assertEqual(offer["source_row"], source["source_row"])

    def test_all_commercial_facts_remain_unknown_and_unpromoted(self):
        unknown_fields = (
            "product_identity", "variant", "resolved_listing_url", "price_brl",
            "price_observed_at", "seller", "commission_percent", "commission_source",
            "seller_reputation", "fulfillment_shipping", "return_policy",
            "product_quality", "marketplace_fees", "ratings", "demand_signal",
            "owner_approval",
        )
        for offer in self.intake["offers"]:
            with self.subTest(source_id=offer["source_id"]):
                for field in unknown_fields:
                    self.assertIsNone(offer[field])
                self.assertEqual(offer["affiliate_program_eligibility"], "UNKNOWN")
                self.assertEqual(offer["channel_eligibility"], "UNKNOWN")
                self.assertEqual(offer["media_rights"], "UNKNOWN")
                self.assertEqual(offer["record_status"], "UNRESOLVED")
                self.assertIs(offer["catalog_promotion"], False)
                self.assertEqual(offer["evidence"], [])

    def test_evidence_policy_requires_attributable_sources_and_owner_gate(self):
        policy = self.intake["evidence_policy"]
        self.assertIsNone(policy["unknown_representation"])
        self.assertIn("source_url", policy["evidence_record_fields"])
        self.assertIn("observed_at", policy["evidence_record_fields"])
        self.assertIn("owner approval", policy["promotion_rule"].lower())
        self.assertIn("official_affiliate_dashboard", policy["allowed_source_types"])
        self.assertIn("official_program_terms", policy["allowed_source_types"])

    def test_packaged_intake_matches_the_canonical_experiment_manifest(self):
        packaged = ROOT / "src" / "affiliate_automation" / "studio" / "data" / "PRODUCT-EVIDENCE-INTAKE-001.json"
        self.assertEqual(json.loads(packaged.read_text(encoding="utf-8")), self.intake)

    def test_amazon_ranking_reference_is_not_a_seventh_offer(self):
        ids = {item["source_id"] for item in self.intake["offers"]}
        self.assertNotIn("PESQUISA", ids)
        self.assertEqual(self.intake["status"], "OWNER_EVIDENCE_REQUIRED")


if __name__ == "__main__":
    unittest.main()
