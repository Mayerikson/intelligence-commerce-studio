import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.research.evidence import acquire, reference
from affiliate_automation.studio.profitability import COST_FIELDS
from affiliate_automation.studio.commission_evidence import evaluate_commission_evidence


class CommissionEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = Store(Path(self.directory.name) / "test.sqlite3")
        self.addCleanup(self.store.close)
        self.base = dict.fromkeys(COST_FIELDS, 0)
        self.base["sale_price_cents"] = 10000
        self.context = dict(marketplace="Amazon", category="home", buyer_profile="new", campaign=None)
        self.rule = dict(rule_id="fixture", conditions=dict(self.context),
                         valid_from="2026-12-01T00:00:00Z", valid_until="2027-02-01T00:00:00Z",
                         source_ref="fixture-source", commission_rate_bps=1000)
        self.instant = "2026-12-22T00:00:00Z"
        evidence = acquire(self.store, dict(url="https://amazon.com.br/example",
                           excerpt="Hypothetical fixture, not a verified rate",
                           observed_at="2026-12-01T00:00:00Z",
                           valid_until="2027-01-01T00:00:00Z"), "Amazon", "manual")
        self.refs = {"fixture-source": reference("research_evidence", evidence)}

    def evaluate(self, refs=None, instant=None):
        return evaluate_commission_evidence(self.store, self.base, [self.rule],
                    self.context, instant or self.instant, self.refs if refs is None else refs)

    def test_linked_source_does_not_verify_rate(self):
        result = self.evaluate()
        self.assertFalse(result["provenance"][0]["rate_verified"])
        self.assertIsNone(result["selected_rate"])
        self.assertFalse(result["commercial_approval"])
        self.assertEqual(result["comparison"]["scenarios"][0]["estimate"]
                         ["estimated_net_contribution_cents"], 1000)

    def test_missing_and_tampered_reference(self):
        self.assertEqual(self.evaluate({})["blocked"][0]["reason"], "EVIDENCE_MISSING")
        bad = {"fixture-source": dict(self.refs["fixture-source"], hash="invalid")}
        result = self.evaluate(bad)
        self.assertEqual(result["blocked"][0]["reason"], "EVIDENCE_INVALID")
        self.assertIsNone(result["comparison"])

    def test_expired_evidence_blocks_current_rule(self):
        result = self.evaluate(instant="2027-01-02T00:00:00Z")
        self.assertEqual(result["blocked"][0]["reason"], "EVIDENCE_INVALID")
        self.assertIsNone(result["comparison"])

    def test_invalid_costs_rejected_even_without_matching_rules(self):
        base = dict(self.base, tax_cost_cents=-1)
        with self.assertRaises(ValueError):
            evaluate_commission_evidence(self.store, base, [], self.context,
                                         self.instant, {})

    def test_comparison_rule_limit_is_enforced_before_matching(self):
        with self.assertRaisesRegex(ValueError, "commission_invalid_scenarios"):
            evaluate_commission_evidence(self.store, self.base, [self.rule] * 21,
                                         self.context, self.instant, self.refs)
