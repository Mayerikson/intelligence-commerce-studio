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


    def test_stored_result_review(self):
        import tempfile
        from pathlib import Path
        from affiliate_automation.studio.store import Store
        from affiliate_automation.studio.service import Studio
        from affiliate_automation.studio.providers import Settings
        from affiliate_automation.studio.pilot_economics import review_result_economics
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "pilot.db")
            try:
                studio = Studio(store, settings=Settings())
                studio.results({"rows": [{
                    "marketplace": "Amazon", "report_id": "fixture-report",
                    "row_id": "fixture-row", "period": "2026-12-01/2026-12-15",
                    "source": "https://www.amazon.com.br/associados/relatorio",
                    "orders_approved": 2, "commission_paid_cents": 1200,
                    "commission_pending_cents": 500, "commission_approved_cents": 1500,
                }]})
                before = store.list("result")
                row = before[0]
                args = dict(result_id=row["id"], result_version=row["version"],
                            fixed_cost_cents=200, variable_cost_cents=100,
                            production_minutes=60)
                review = review_result_economics(store, **args)
                self.assertEqual(review["reported_cash_contribution_cents"], 900)
                self.assertEqual(review["period"], row["period"])
                self.assertEqual(review["attribution"], "reported_only")
                self.assertFalse(review["cost_scope_verified"])
                self.assertFalse(review["ranking_eligible"])
                with self.assertRaises(ValueError):
                    review_result_economics(store, **dict(args, result_version=2))
                self.assertEqual(store.list("result"), before)
            finally:
                store.close()


    def test_derived_unit_metrics_are_whole_cents(self):
        result = pilot_economics(self.fixture(fixed_cost_cents=100, variable_cost_cents=0,
                                              orders_approved=3, commission_paid_cents=0,
                                              production_minutes=7))
        self.assertEqual(result["cost_per_approved_order_cents"], 33)
        self.assertEqual(result["reported_cash_contribution_per_hour_cents"], -857)
        self.assertIs(type(result["cost_per_approved_order_cents"]), int)
        self.assertIs(type(result["reported_cash_contribution_per_hour_cents"]), int)

    def test_unknown_orders_and_zero_time_are_not_divided(self):
        result = pilot_economics(self.fixture(orders_approved=None, production_minutes=0,
                                              commission_paid_cents=None))
        self.assertIsNone(result["cost_per_approved_order_cents"])
        self.assertIsNone(result["reported_cash_contribution_cents"])
        self.assertIsNone(result["reported_cash_contribution_per_hour_cents"])
        self.assertEqual(result["commission_pending_cents"], 500)
        self.assertEqual(result["commission_approved_cents"], 800)

    def test_paid_commission_is_not_inferred_from_approved(self):
        result = pilot_economics(self.fixture(commission_paid_cents=None,
                                              commission_approved_cents=9000))
        self.assertIsNone(result["reported_cash_contribution_cents"])
        self.assertEqual(result["commission_approved_cents"], 9000)

    def test_zero_orders_keep_fixed_cost_and_no_unit_cost(self):
        result = pilot_economics(self.fixture(orders_approved=0, fixed_cost_cents=2500))
        self.assertEqual(result["total_cost_cents"], 2500)
        self.assertIsNone(result["cost_per_approved_order_cents"])

    def test_studio_pilot_economics_contract(self):
        from unittest.mock import Mock, patch
        from affiliate_automation.studio.service import Studio
        studio = Mock()
        payload = dict(result_id="M-fixture", result_version=1,
                       fixed_cost_cents=100, variable_cost_cents=50,
                       production_minutes=30)
        with patch("affiliate_automation.studio.pilot_economics.review_result_economics") as review:
            review.return_value = {"ranking_eligible": False}
            self.assertEqual(Studio.pilot_result_economics(studio, payload), review.return_value)
            review.assert_called_once_with(studio.store, **payload)
            with self.assertRaises(ValueError):
                Studio.pilot_result_economics(studio, payload | {"approve": True})
            with self.assertRaises(ValueError):
                Studio.pilot_result_economics(studio, {})
            self.assertEqual(review.call_count, 1)
