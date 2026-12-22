import unittest
from affiliate_automation.studio.commission_conditions import match_commission_conditions


class CommissionConditionsTests(unittest.TestCase):
    def setUp(self):
        self.context = dict(marketplace="shein", category="home", buyer_profile="new", campaign=None)
        self.rule = dict(rule_id="fixture", conditions=dict(self.context),
                         valid_from="2026-12-01T00:00:00Z", valid_until="2027-01-01T00:00:00Z",
                         source_ref="hypothetical fixture", commission_rate_bps=1000)
        self.now = "2026-12-22T00:00:00Z"

    def test_overlap_never_selects_or_stacks(self):
        result = match_commission_conditions([self.rule, dict(self.rule, rule_id="other")], self.context, self.now)
        self.assertEqual(len(result["matches"]), 2)
        self.assertIsNone(result["selected_rate"])
        self.assertFalse(result["commercial_approval"])

    def test_unknown_buyer_is_not_a_match(self):
        result = match_commission_conditions([self.rule], dict(self.context, buyer_profile=None), self.now)
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["unresolved"], ["fixture"])

    def test_expiry_and_mismatch(self):
        result = match_commission_conditions([self.rule], self.context, self.rule["valid_until"])
        self.assertEqual(result["excluded"][0]["reason"], "OUTSIDE_VALIDITY")
        result = match_commission_conditions([self.rule], dict(self.context, buyer_profile="existing"), self.now)
        self.assertEqual(result["excluded"][0]["reason"], "CONDITION_MISMATCH")

    def test_invalid_rule_rejected(self):
        for rule in (dict(self.rule, valid_until=self.rule["valid_from"]),
                     dict(self.rule, commission_rate_bps=True),
                     dict(self.rule, source_ref="")):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                match_commission_conditions([rule], self.context, self.now)
