import unittest
from affiliate_automation.studio.profitability import COST_FIELDS
from affiliate_automation.studio.commission_scenarios import compare_commission_scenarios


class CommissionScenarioTests(unittest.TestCase):
    def setUp(self):
        self.base = dict.fromkeys(COST_FIELDS, 0)
        self.base.update(sale_price_cents=10000, production_cost_cents=300)
        self.first = dict(label="new", commission_rate_bps=1000,
                          condition="hypothetical new buyer", source_ref="fixture")

    def test_scenarios_reuse_net_calculation_without_selecting_rate(self):
        result = compare_commission_scenarios(self.base, [
            self.first, dict(self.first, label="existing", commission_rate_bps=200)])
        self.assertEqual([s["estimate"]["estimated_net_contribution_cents"]
                          for s in result["scenarios"]], [700, -100])
        self.assertIsNone(result["selected_rate"])
        self.assertFalse(result["commercial_approval"])
        self.assertTrue(all(s["eligibility"] == "UNKNOWN" for s in result["scenarios"]))

    def test_invalid_and_duplicate_scenarios(self):
        for scenarios in ([self.first, self.first], [dict(self.first, commission_rate_bps=True)],
                          [dict(self.first, source_ref="")], [dict(self.first, approved=True)]):
            with self.subTest(scenarios=scenarios), self.assertRaises(ValueError):
                compare_commission_scenarios(self.base, scenarios)

    def test_missing_cost_not_assumed_zero(self):
        del self.base["tax_cost_cents"]
        with self.assertRaises(ValueError):
            compare_commission_scenarios(self.base, [self.first])
