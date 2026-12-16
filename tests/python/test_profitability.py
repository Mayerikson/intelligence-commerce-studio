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
            "marketplace_fee_cents": 200,
            "payment_processing_cost_cents": 50,
            "shipping_cost_cents": 150,
            "return_reserve_cents": 100,
            "tax_cost_cents": 0,
            "other_operating_cost_cents": 50,
        })
        self.assertEqual(result["version"], VERSION)
        self.assertEqual(result["estimated_gross_commission_cents"], 2399)
        self.assertEqual(result["estimated_operating_costs_cents"], 1000)
        self.assertEqual(result["cost_categories"]["marketplace_fee"], 200)
        self.assertEqual(result["cost_categories"]["shipping"], 150)
        self.assertEqual(result["cost_categories"]["return_reserve"], 100)
        self.assertEqual(result["estimated_net_contribution_cents"], 1399)
        self.assertEqual(result["estimated_contribution_margin_percent"], 58.32)
        self.assertFalse(result["actual_payout"])

    def test_zero_commission_has_undefined_margin_not_division_error(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 0,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0,
            "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0,
            "return_reserve_cents": 0,
            "tax_cost_cents": 0,
            "other_operating_cost_cents": 0,
        })
        self.assertEqual(result["estimated_gross_commission_cents"], 0)
        self.assertIsNone(result["estimated_contribution_margin_percent"])

    def test_costs_can_exceed_commission_and_show_negative_contribution(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 500,
            "production_cost_cents": 100, "promotion_cost_cents": 600,
            "marketplace_fee_cents": 0,
            "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0,
            "return_reserve_cents": 0,
            "tax_cost_cents": 0,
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
            "marketplace_fee_cents": 0,
            "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0,
            "return_reserve_cents": 0,
            "tax_cost_cents": 0,
                "other_operating_cost_cents": 0,
            })

    def test_requires_explicit_value_or_zero_for_every_deduction(self):
        base = {
            "sale_price_cents": 10000, "commission_rate_bps": 1000,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        }
        for field in (
            "production_cost_cents", "promotion_cost_cents", "marketplace_fee_cents",
            "payment_processing_cost_cents", "shipping_cost_cents",
            "return_reserve_cents", "tax_cost_cents", "other_operating_cost_cents",
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                calculate_affiliate_contribution({key: value for key, value in base.items() if key != field})

    def test_rejects_boolean_deduction_even_though_bool_is_an_int_subclass(self):
        base = {
            "sale_price_cents": 10000, "commission_rate_bps": 1000,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        }
        base["shipping_cost_cents"] = True
        with self.assertRaisesRegex(ValueError, "shipping_cost_cents"):
            calculate_affiliate_contribution(base)

    def test_rejects_boolean_and_out_of_range_commission(self):
        for rate in (True, -1, 10001):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                calculate_affiliate_contribution({
                    "sale_price_cents": 10000, "commission_rate_bps": rate,
                    "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0,
            "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0,
            "return_reserve_cents": 0,
            "tax_cost_cents": 0,
                    "other_operating_cost_cents": 0,
                })

    def test_marks_exclusions_and_never_claims_realized_payout(self):
        result = calculate_affiliate_contribution({
            "sale_price_cents": 10000, "commission_rate_bps": 1000,
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0,
            "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0,
            "return_reserve_cents": 0,
            "tax_cost_cents": 0,
            "other_operating_cost_cents": 0,
        })
        self.assertTrue(any("refunds, cancellations and chargebacks" in item for item in result["excluded_factors"]))
        self.assertFalse(result["independently_verified"])
        self.assertEqual(result["basis"], "scenario_estimate")


if __name__ == '__main__':
    unittest.main()