import unittest

from affiliate_automation.studio.pilot_economics import pilot_economics


class PilotEconomicsTests(unittest.TestCase):
    def fixture(self, **overrides):
        return dict(dict(commission_pending_cents=500, commission_approved_cents=800,
                         commission_paid_cents=0, fixed_cost_cents=2000,
                         variable_cost_cents=0, orders_approved=0,
                         production_minutes=60), **overrides)

    def test_zero_orders_preserve_fixed_cost(self):
        result = pilot_economics(self.fixture())
        self.assertEqual(result["reported_cash_contribution_cents"], -2000)
        self.assertIsNone(result["cost_per_approved_order_cents"])
        self.assertFalse(result["ranking_eligible"])

    def test_paid_not_sum_of_statuses(self):
        result = pilot_economics(self.fixture(commission_paid_cents=3000,
                                             orders_approved=10, variable_cost_cents=500))
        self.assertEqual(result["reported_cash_contribution_cents"], 500)
        self.assertEqual(result["cost_per_approved_order_cents"], 250)

    def test_unknown_not_zero(self):
        for key in ("commission_paid_cents", "fixed_cost_cents", "variable_cost_cents"):
            self.assertIsNone(pilot_economics(self.fixture(**{key: None}))["reported_cash_contribution_cents"])

    def test_invalid_inputs(self):
        for value in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                pilot_economics(self.fixture(fixed_cost_cents=value))
        with self.assertRaises(ValueError):
            pilot_economics(self.fixture(extra=True))
