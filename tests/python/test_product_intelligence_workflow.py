import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


EVIDENCE = [
    {"url": "https://seller.example.org/product", "observed_at": "2026-12-14T12:00:00Z",
     "fact": "Preço observado R$ 49,90", "limitation": "Preço pode mudar"},
    {"url": "https://affiliate.example.org/panel", "observed_at": "2026-12-14T12:05:00Z",
     "fact": "Painel informa elegibilidade aprovada e comissão de 8,5%", "limitation": "Fixture sintética; validar no programa real"},
    {"url": "https://seller.example.org/media-terms", "observed_at": "2026-12-14T12:10:00Z",
     "fact": "Termos de mídia consultados", "limitation": "Confirmar licença para cada canal"},
]


def assessment_data(product, offer):
    return {
        "product_id": product["id"], "product_version": product["version"],
        "offer_id": offer["id"], "offer_version": offer["version"],
        "eligibility": "eligible",
        "eligibility_evidence_ids": ["O-" + offer["id"] + "-2"],
        "commission_source": "Painel oficial do programa",
        "commission_evidence_ids": ["O-" + offer["id"] + "-2"],
        "media_rights_notes": "Termos consultados; validar uso por canal.",
        "media_rights_evidence_ids": ["O-" + offer["id"] + "-3"],
        "price_observed_at": "2026-12-14T12:00:00Z",
        "price_evidence_ids": ["O-" + offer["id"] + "-1"],
        "criteria": [
            {"name": "utility", "weight": "3", "score": "5",
             "evidence_ids": ["P-" + product["id"] + "-1"], "rationale": "Evidência observada"},
            {"name": "demonstrability", "weight": "2", "score": "4",
             "evidence_ids": ["O-" + offer["id"] + "-3"], "rationale": "Termos documentados"},
            {"name": "price", "weight": "1", "score": "3",
             "evidence_ids": ["O-" + offer["id"] + "-1"], "rationale": "Preço observado"},
        ],
        "shortlist_threshold": "4",
    }


class ProductIntelligenceWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "studio.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store)
        product = self.studio.product({
            "id": "PI-P1", "name": "Produto PI teste",
            "category": "Casa e organização", "status": "candidate",
            "evidence": [EVIDENCE[0]],
        })
        offer = self.studio.offer({
            "product_id": product["id"], "marketplace": "Amazon",
            "external_id": "PI-SKU-1", "url": "https://www.amazon.com.br/dp/PI-SKU-1",
            "price": 49.90, "commission_percent": 8.5, "available": True,
            "evidence": EVIDENCE,
        })
        self.product = product
        self.offer = offer

    def test_assessment_persists_owner_rubric_and_source_links(self):
        result = self.studio.product_intelligence_assess(
            assessment_data(self.product, self.offer)
        )
        self.assertEqual(result["assessment"]["decision"], "shortlist")
        self.assertEqual(result["assessment"]["score"], "4.33")
        self.assertTrue(result["requires_owner_approval"])
        self.assertEqual(len(result["evidence"]), 4)
        self.assertEqual(result["inputs"]["commission_evidence_ids"],
                         ["O-" + self.offer["id"] + "-2"])
        self.assertFalse(self.studio.product_intelligence_list()[0]["stale"])

    def test_identical_assessment_is_idempotent(self):
        data = assessment_data(self.product, self.offer)
        first = self.studio.product_intelligence_assess(data)
        second = self.studio.product_intelligence_assess(data)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.store.list("product_intelligence_assessment")), 1)

    def test_stale_product_or_offer_revision_is_rejected(self):
        data = assessment_data(self.product, self.offer)
        self.studio.product(self.product | {"audience": "Público atualizado"})
        with self.assertRaisesRegex(ValueError, "Produto mudou"):
            self.studio.product_intelligence_assess(data)
        refreshed_product = self.store.get("product", self.product["id"])
        data = assessment_data(refreshed_product, self.offer)
        self.studio.offer(self.offer | {"price": 59.90})
        with self.assertRaisesRegex(ValueError, "Oferta mudou"):
            self.studio.product_intelligence_assess(data)

    def test_unknown_eligibility_holds_even_with_complete_numeric_score(self):
        data = assessment_data(self.product, self.offer)
        data["eligibility"] = "unknown"
        data["eligibility_evidence_ids"] = []
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["assessment"]["decision"], "hold")
        self.assertIn("AFFILIATE_ELIGIBILITY_UNKNOWN",
                      result["assessment"]["blocking_gates"])

    def test_unlinked_or_missing_price_evidence_is_rejected(self):
        data = assessment_data(self.product, self.offer)
        data["price_evidence_ids"] = ["O-NOT-FOUND-1"]
        with self.assertRaisesRegex(ValueError, "inexistente"):
            self.studio.product_intelligence_assess(data)
        data = assessment_data(self.product, self.offer)
        data["price_evidence_ids"] = ["O-" + self.offer["id"] + "-2"]
        with self.assertRaisesRegex(ValueError, "corresponder"):
            self.studio.product_intelligence_assess(data)

    def test_unknown_or_unavailable_offer_cannot_be_shortlisted(self):
        data = assessment_data(self.product, self.offer)
        self.studio.offer(self.offer | {"available": None})
        current_offer = self.store.get("offer", self.offer["id"])
        data = assessment_data(self.product, current_offer)
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["assessment"]["decision"], "hold")
        self.assertIn("OFFER_AVAILABILITY_UNKNOWN", result["assessment"]["blocking_gates"])

    def test_rejected_catalog_product_cannot_be_shortlisted(self):
        self.studio.product(self.product | {"status": "rejected"})
        refreshed = self.store.get("product", self.product["id"])
        with self.assertRaisesRegex(ValueError, "Produto rejeitado"):
            self.studio.product_intelligence_assess(assessment_data(refreshed, self.offer))

    def test_readiness_report_lists_missing_inputs_without_inventing_score(self):
        rows = self.studio.product_intelligence_readiness()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["product_id"], self.product["id"])
        self.assertEqual(row["offer_id"], self.offer["id"])
        self.assertEqual(row["readiness"], "ACTION_REQUIRED")
        self.assertIn("PI_ASSESSMENT_NOT_CREATED", row["gaps"])
        self.assertIn("AFFILIATE_LINK_NOT_VALIDATED", row["gaps"])
        self.assertIsNone(row["assessment_decision"])
        self.assertNotIn("score", row)

    def test_readiness_report_tracks_assessment_and_current_versions(self):
        self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        rows = self.studio.product_intelligence_readiness()
        self.assertEqual(rows[0]["assessment_decision"], "shortlist")
        self.assertFalse(rows[0]["assessment_stale"])
        self.assertFalse(rows[0]["approval_current"])
        self.assertIn("PI_OWNER_APPROVAL_REQUIRED", rows[0]["gaps"])
        self.studio.offer(self.offer | {"price": 51.0})
        refreshed = self.studio.product_intelligence_readiness()[0]
        self.assertTrue(refreshed["assessment_stale"])
        self.assertIn("PI_ASSESSMENT_STALE", refreshed["gaps"])

    def test_readiness_checks_claim_specific_evidence_and_reports_latest_observation(self):
        data = assessment_data(self.product, self.offer)
        data["eligibility"] = "unknown"
        data["eligibility_evidence_ids"] = []
        data["media_rights_notes"] = None
        data["media_rights_evidence_ids"] = []
        result = self.studio.product_intelligence_assess(data)
        row = self.studio.product_intelligence_readiness()[0]
        self.assertEqual(row["assessment_id"], result["id"])
        self.assertEqual(row["assessment_count"], 1)
        self.assertEqual(row["latest_evidence_observed_at"], "2026-12-14T12:10:00Z")
        self.assertIn("AFFILIATE_ELIGIBILITY_NOT_CONFIRMED", row["gaps"])
        self.assertIn("ELIGIBILITY_EVIDENCE_MISSING", row["gaps"])
        self.assertIn("MEDIA_RIGHTS_UNKNOWN", row["gaps"])
        self.assertIn("MEDIA_RIGHTS_EVIDENCE_MISSING", row["gaps"])

    def test_assessment_rejects_known_commission_without_source_evidence(self):
        data = assessment_data(self.product, self.offer)
        data["commission_evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "commission_evidence_ids exige ao menos uma evidência"):
            self.studio.product_intelligence_assess(data)

    def test_readiness_assessment_is_scoped_to_each_offer_not_only_product(self):
        other_offer = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-2", "url": "https://www.mercadolivre.com.br/PI-SKU-2",
            "price": 59.90, "commission_percent": 6.0, "available": True,
            "evidence": EVIDENCE,
        })
        self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        rows = {row["offer_id"]: row for row in self.studio.product_intelligence_readiness()}
        self.assertEqual(rows[self.offer["id"]]["assessment_decision"], "shortlist")
        self.assertEqual(rows[self.offer["id"]]["assessment_count"], 1)
        self.assertIsNone(rows[other_offer["id"]]["assessment_id"])
        self.assertIn("PI_ASSESSMENT_NOT_CREATED", rows[other_offer["id"]]["gaps"])

    def test_marketplace_comparison_ranks_only_offers_for_same_product(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-LOWER", "url": "https://www.mercadolivre.com.br/PI-SKU-LOWER",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["comparison_status"], "COMPARABLE_OFFERS")
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertEqual(rows[self.offer["id"]]["price_rank"], 2)
        self.assertEqual(rows[second["id"]]["price_rank"], 1)
        self.assertEqual(rows[self.offer["id"]]["commission_rank"], 1)
        self.assertEqual(rows[second["id"]]["commission_rank"], 2)
        self.assertEqual(rows[second["id"]]["delta_vs_lowest_brl"], 0.0)
        self.assertIn("Frete, taxas, devoluções", groups[0]["limitations"][2])

    def test_marketplace_comparison_assigns_equal_values_equal_ranks(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-TIE-1", "url": "https://www.mercadolivre.com.br/PI-SKU-TIE-1",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        third = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Shopee",
            "external_id": "PI-SKU-TIE-2", "url": "https://shopee.com.br/PI-SKU-TIE-2",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertEqual(rows[second["id"]]["price_rank"], 1)
        self.assertEqual(rows[third["id"]]["price_rank"], 1)
        self.assertEqual(rows[second["id"]]["commission_rank"], 2)
        self.assertEqual(rows[third["id"]]["commission_rank"], 2)

    def test_marketplace_comparison_keeps_unknown_values_unranked(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Shopee",
            "external_id": "PI-SKU-UNKNOWN", "url": "https://shopee.com.br/PI-SKU-UNKNOWN",
            "price": None, "commission_percent": None, "available": None,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertIsNone(rows[second["id"]]["price_rank"])
        self.assertIsNone(rows[second["id"]]["commission_rank"])
        self.assertIsNone(rows[second["id"]]["price_brl"])

    def test_assessment_is_marked_stale_after_product_or_offer_changes(self):
        result = self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        self.studio.offer(self.offer | {"price": 55})
        rows = self.studio.product_intelligence_list()
        self.assertEqual(rows[0]["id"], result["id"])
        self.assertTrue(rows[0]["stale"])


if __name__ == "__main__":
    unittest.main()
