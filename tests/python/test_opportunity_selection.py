import unittest
from datetime import datetime, timezone

from affiliate_automation.studio.opportunity_selection import select_opportunities


AS_OF = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)


def row(product_id, *, points=90, classification="oportunidade prioritária",
        price=100, commission=10, available=True, observed_at="2026-12-14T12:00:00Z",
        product_status="candidate", complete=True):
    source = "https://seller.example.org/item"
    product = {
        "id": product_id, "name": product_id, "status": product_status, "version": 1,
        "evidence": [{"url": source, "observed_at": observed_at,
                      "fact": "Dado observado", "limitation": "Pode mudar"}],
    }
    offer = {
        "id": "O-" + product_id, "marketplace": "Amazon", "price": price, "version": 1,
        "commission_percent": commission, "available": available,
        "evidence": [{"url": source, "observed_at": observed_at,
                      "fact": "Oferta observada", "limitation": "Pode mudar"}],
    }
    criteria = {
        name: {"value": 90, "source": source, "reason": "Fixture sintética",
               "observed_at": observed_at}
        for name in ("demand", "affordability", "commission", "reputation",
                     "availability", "content")
    }
    score = {"points": points, "coverage": 1.0, "complete": complete,
             "classification": classification, "criteria": criteria}
    return {"product": product, "offer": offer, "price": price,
            "commission_percent": commission, "available": available,
            "commercial_score": score,
            "product_intelligence_assessment": {
                "product_id": product_id, "product_version": 1,
                "offer_id": offer["id"], "offer_version": 1,
                "stale": False, "requires_owner_approval": True,
                "assessment": {"decision": "shortlist", "score": "4.5"},
            }}


class OpportunitySelectionTests(unittest.TestCase):
    def test_ranks_complete_fresh_offers_deterministically(self):
        low = row("P-LOW", points=70, classification="oportunidade para teste")
        high = row("P-HIGH", points=95, price=50, commission=20)
        result = select_opportunities([low, high], as_of=AS_OF,
                                      freshness_window_days=30, limit=10)
        self.assertEqual([item["product_id"] for item in result["ranked"]],
                         ["P-HIGH", "P-LOW"])
        self.assertEqual(result["ranked"][0]["estimated_gross_commission_per_approved_sale"], "10.00")
        self.assertTrue(result["ranked"][0]["requires_owner_approval"])

    def test_unknown_availability_price_commission_and_incomplete_score_are_excluded(self):
        cases = [
            row("P-UNKNOWN-STOCK", available=None),
            row("P-UNKNOWN-PRICE", price=None),
            row("P-UNKNOWN-COMMISSION", commission=None),
            row("P-INCOMPLETE", complete=False),
        ]
        result = select_opportunities(cases, as_of=AS_OF,
                                      freshness_window_days=30)
        self.assertEqual(result["ranked"], [])
        self.assertEqual(result["excluded_count"], 4)

    def test_stale_or_future_evidence_is_excluded(self):
        stale = row("P-STALE", observed_at="2026-10-01T12:00:00Z")
        future = row("P-FUTURE", observed_at="2026-12-16T12:00:00Z")
        result = select_opportunities([stale, future], as_of=AS_OF,
                                      freshness_window_days=30)
        reasons = {item["product_id"]: item["blockers"] for item in result["excluded"]}
        self.assertIn("EVIDENCE_STALE", reasons["P-STALE"])
        self.assertIn("EVIDENCE_FROM_FUTURE", reasons["P-FUTURE"])

    def test_rejected_product_and_non_shortlist_classification_are_excluded(self):
        rejected = row("P-REJECTED", product_status="rejected")
        weak = row("P-WEAK", classification="baixa prioridade")
        result = select_opportunities([rejected, weak], as_of=AS_OF,
                                      freshness_window_days=30)
        self.assertEqual(result["ranked"], [])
        self.assertTrue(any("PRODUCT_REJECTED" in x["blockers"] for x in result["excluded"]))

    def test_zero_price_and_zero_commission_are_not_shortlistable(self):
        free = row("P-FREE", price=0)
        no_commission = row("P-NO-COMMISSION", commission=0)
        result = select_opportunities([free, no_commission], as_of=AS_OF,
                                      freshness_window_days=30)
        reasons = {item["product_id"]: item["blockers"] for item in result["excluded"]}
        self.assertIn("PRICE_NOT_POSITIVE", reasons["P-FREE"])
        self.assertIn("COMMISSION_NOT_POSITIVE", reasons["P-NO-COMMISSION"])

    def test_missing_stale_and_non_shortlisted_product_intelligence_are_excluded(self):
        missing = row("P-PI-MISSING")
        missing["product_intelligence_assessment"] = None
        stale = row("P-PI-STALE")
        stale["product_intelligence_assessment"]["stale"] = True
        hold = row("P-PI-HOLD")
        hold["product_intelligence_assessment"]["assessment"]["decision"] = "hold"
        result = select_opportunities([missing, stale, hold], as_of=AS_OF,
                                      freshness_window_days=30)
        self.assertEqual(result["ranked"], [])
        reasons = {item["product_id"]: item["blockers"] for item in result["excluded"]}
        self.assertIn("PRODUCT_INTELLIGENCE_MISSING", reasons["P-PI-MISSING"])
        self.assertIn("PRODUCT_INTELLIGENCE_STALE", reasons["P-PI-STALE"])
        self.assertIn("PRODUCT_INTELLIGENCE_NOT_SHORTLISTED", reasons["P-PI-HOLD"])

    def test_product_intelligence_score_breaks_ties_before_legacy_score(self):
        lower_pi = row("P-LOW-PI", points=99)
        lower_pi["product_intelligence_assessment"]["assessment"]["score"] = "4.1"
        higher_pi = row("P-HIGH-PI", points=80)
        higher_pi["product_intelligence_assessment"]["assessment"]["score"] = "4.8"
        result = select_opportunities([lower_pi, higher_pi], as_of=AS_OF,
                                      freshness_window_days=30)
        self.assertEqual(result["ranked"][0]["product_id"], "P-HIGH-PI")

    def test_limit_and_policy_inputs_are_validated(self):
        with self.assertRaises(ValueError):
            select_opportunities([], as_of=datetime(2026, 12, 15),
                                 freshness_window_days=30)
        with self.assertRaises(ValueError):
            select_opportunities([], as_of=AS_OF, freshness_window_days=0)
        with self.assertRaises(ValueError):
            select_opportunities([], as_of=AS_OF, freshness_window_days=30, limit=0)


if __name__ == "__main__":
    unittest.main()
