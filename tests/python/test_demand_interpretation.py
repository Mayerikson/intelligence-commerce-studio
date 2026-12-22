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
