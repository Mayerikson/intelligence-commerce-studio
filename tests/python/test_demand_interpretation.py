import unittest
from affiliate_automation.studio.demand_interpretation import interpret_indicator

class DemandInterpretationTests(unittest.TestCase):
    def test_non_period_metrics_never_imply_sales(self):
        for kind in ("search_interest", "cumulative_sales", "commercial_rank"):
            result = interpret_indicator(kind, 10, observed_at="2026-12-22T00:00:00Z")
            self.assertIsNone(result["reported_period_sales"])
            self.assertIsNone(result["verified_period_sales"])
            self.assertFalse(result["ranking_eligible"])

    def test_reported_zero_is_not_unknown_or_verified(self):
        for value in (0, None, 42):
            result = interpret_indicator("period_sales", value,
                observed_at="2026-12-22T00:00:00Z",
                period_start="2026-12-15T00:00:00Z",
                period_end="2026-12-22T00:00:00Z")
            self.assertEqual(result["reported_period_sales"], value)
            self.assertIsNone(result["verified_period_sales"])

    def test_invalid_values_and_periods(self):
        for kind, value in (("commercial_rank", 0), ("cumulative_sales", -1),
                            ("search_interest", True), ("unknown", 1)):
            with self.assertRaises(ValueError):
                interpret_indicator(kind, value, observed_at="2026-12-22T00:00:00Z")
        with self.assertRaises(ValueError):
            interpret_indicator("period_sales", 1, observed_at="2026-12-22T00:00:00Z",
                period_start="2026-12-15T00:00:00Z", period_end="2026-12-23T00:00:00Z")
        with self.assertRaises(ValueError):
            interpret_indicator("search_interest", 1, observed_at="2026-12-22")
        with self.assertRaises(ValueError):
            interpret_indicator("cumulative_sales", 1, observed_at="2026-12-22T00:00:00Z",
                period_start="2026-12-15T00:00:00Z")


    def test_offer_evidence_review(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from affiliate_automation.studio.store import Store
        from affiliate_automation.studio.research.evidence import acquire, reference
        from affiliate_automation.studio.demand_interpretation import review_offer_indicator
        with TemporaryDirectory() as directory:
            store = Store(Path(directory) / "demand.db")
            try:
                url = "https://amazon.com.br/example"
                offer = store.put("offer", "O-test", {"product_id": "P-test",
                    "marketplace": "amazon", "url": url})
                evidence = acquire(store, {"url": url, "excerpt": "Fixture: 42 sales in seven days",
                    "observed_at": "2026-12-22T00:00:00Z",
                    "valid_until": "2027-01-01T00:00:00Z"}, "amazon", "fixture")
                ref = reference("research_evidence", evidence)
                args = dict(offer_id=offer["id"], offer_version=offer["version"],
                    evidence_ref=ref, kind="period_sales", value=42,
                    quote="42 sales in seven days", as_of="2026-12-23T00:00:00Z",
                    period_start="2026-12-15T00:00:00Z", period_end="2026-12-22T00:00:00Z")
                before = store.list("offer")
                result = review_offer_indicator(store, **args)
                self.assertEqual(result["reported_period_sales"], 42)
                self.assertEqual(result["product_id"], "P-test")
                self.assertIsNone(result["verified_period_sales"])
                self.assertFalse(result["ranking_eligible"])
                self.assertFalse(result["semantic_verification"])
                for changes in ({"offer_version": 2}, {"quote": "missing"},
                                {"as_of": "2027-01-01T00:00:00Z"},
                                {"as_of": "2026-12-21T00:00:00Z"},
                                {"evidence_ref": ref | {"hash": "0" * 64}}):
                    with self.assertRaises(ValueError):
                        review_offer_indicator(store, **(args | changes))
                self.assertEqual(store.list("offer"), before)
                store.put("offer", "O-test", {"product_id": "P-test",
                    "marketplace": "amazon", "url": "https://amazon.com.br/other"}, 1)
                with self.assertRaisesRegex(ValueError, "demand_offer_source_mismatch"):
                    review_offer_indicator(store, **(args | {"offer_version": 2}))
            finally:
                store.close()


    def test_studio_review_contract(self):
        from unittest.mock import Mock, patch
        from contextlib import nullcontext
        from affiliate_automation.studio.service import Studio
        studio = Mock()
        studio.store.atomic.return_value = nullcontext()
        payload = dict(offer_id="O-test", offer_version=1, evidence_ref={},
                       kind="cumulative_sales", value=42, quote="fixture",
                       as_of="2026-12-22T00:00:00Z")
        with patch("affiliate_automation.studio.demand_interpretation.review_offer_indicator") as review:
            review.return_value = {"ranking_eligible": False}
            self.assertEqual(Studio.offer_demand_review(studio, payload), review.return_value)
            review.assert_called_once_with(studio.store, **payload)
            studio.store.atomic.assert_called_once()
            with self.assertRaises(ValueError):
                Studio.offer_demand_review(studio, payload | {"approve": True})
            with self.assertRaises(ValueError):
                Studio.offer_demand_review(studio, {})
            self.assertEqual(review.call_count, 1)
