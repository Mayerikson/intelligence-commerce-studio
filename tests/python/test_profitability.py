"""Deterministic tests for affiliate contribution estimates."""
import unittest

from affiliate_automation.studio.profitability import (
    VERSION, calculate_affiliate_contribution,
)


class AffiliateProfitabilityTests(unittest.TestCase):
    def test_calculates_gross_commission_and_net_contribution_in_cents(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 19990,
            "commission_rate_bps": 1200,
            "production_cost_cents": 150,
            "promotion_cost_cents": 300,
            "other_operating_cost_cents": 50,
        })
        self.assertEqual(result["version"], VERSION)
        self.assertEqual(result["estimated_gross_commission_cents"], 2399)
        self.assertEqual(result["estimated_operating_costs_cents"], 500)
        self.assertEqual(result["estimated_net_contribution_cents"], 1899)
        self.assertEqual(result["estimated_contribution_margin_percent"], 79.16)
        self.assertFalse(result["actual_payout"])

    def test_zero_commission_has_undefined_margin_not_division_error(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 0,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "other_operating_cost_cents": 0,
        })
        self.assertEqual(result["estimated_gross_commission_cents"], 0)
        self.assertIsNone(result["estimated_contribution_margin_percent"])

    def test_costs_can_exceed_commission_and_show_negative_contribution(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 500,
            "production_cost_cents": 100, "promotion_cost_cents": 600,
            "other_operating_cost_cents": 0,
        })
        self.assertEqual(result["estimated_net_contribution_cents"], -200)
        self.assertEqual(result["estimated_contribution_margin_percent"], -40.0)

    def test_rejects_missing_or_float_money_values(self):
        with self.assertRaises(ValueError):
            calculate_affiliate_contribution({"sale_price_cents": 10000})
        with self.assertRaises(ValueError):
            calculate_affiliate_contribution({
                "sale_price_cents": 100.5, "commission_rate_bps": 1000,
                "production_cost_cents": 0, "promotion_cost_cents": 0,
                "other_operating_cost_cents": 0,
            })

    def test_rejects_boolean_and_out_of_range_commission(self):
        for rate in (True, -1, 10001):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                calculate_affiliate_contribution({
                    "sale_price_cents": 10000, "commission_rate_bps": rate,
                    "production_cost_cents": 0, "promotion_cost_cents": 0,
                    "other_operating_cost_cents": 0,
                })

    def test_marks_exclusions_and_never_claims_realized_payout(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 1000,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "other_operating_cost_cents": 0,
        })
        self.assertIn("refunds, cancellations and chargebacks", result["excluded_factors"])
        self.assertFalse(result["independently_verified"])
        self.assertEqual(result["basis"], "scenario_estimate")


if __name__ == '__main__':
    unittest.main()