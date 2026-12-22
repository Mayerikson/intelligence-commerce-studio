import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.profitability import COST_FIELDS
from affiliate_automation.studio.research.evidence import acquire, reference


class ConditionalProfitabilityServiceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / "test.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store)
        self.store.put("product", "P-test", {"category": "home"}, 0)
        self.offer = self.store.put("offer", "O-test", {
            "product_id": "P-test", "marketplace": "Amazon", "price": 100}, 0)
        evidence = acquire(self.store, {
            "url": "https://amazon.com.br/example", "excerpt": "Hypothetical fixture",
            "observed_at": "2026-12-01T00:00:00Z", "valid_until": "2027-01-01T00:00:00Z"
        }, "Amazon", "manual")
        self.payload = dict.fromkeys(COST_FIELDS, 0)
        self.payload.update(offer_id="O-test", offer_version=1, buyer_profile="new",
                            campaign=None, as_of="2026-12-22T00:00:00Z",
                            references={"fixture": reference("research_evidence", evidence)},
                            rules=[dict(rule_id="test", conditions=dict(marketplace="Amazon",
                                category="home", buyer_profile="new", campaign=None),
                                valid_from="2026-12-01T00:00:00Z", valid_until="2027-01-01T00:00:00Z",
                                source_ref="fixture", commission_rate_bps=1000)])

    def test_canonical_price_and_versions_without_mutation(self):
        result = self.studio.conditional_profitability(self.payload)
        self.assertEqual(result["offer_version"], 1)
        self.assertEqual(result["product_version"], 1)
        self.assertFalse(result["ranking_eligible"])
        self.assertEqual(result["comparison"]["scenarios"][0]["estimate"]
                         ["estimated_net_contribution_cents"], 1000)
        self.assertEqual(self.store.get("offer", "O-test")["version"], 1)
        self.assertEqual(self.store.list("profitability_analysis"), [])

    def test_evidence_picker_returns_immutable_reference(self):
        options = self.studio.conditional_evidence_options()
        self.assertEqual(len(options), 1)
        self.assertEqual(options[0]["reference"], self.payload["references"]["fixture"])
        self.assertEqual(options[0]["marketplace"], "Amazon")
        self.assertNotIn("text", options[0])

    def test_stale_offer_rejected(self):
        self.store.put("offer", "O-test", dict(self.offer, price=200), 1)
        with self.assertRaisesRegex(ValueError, "commission_stale_offer"):
            self.studio.conditional_profitability(self.payload)

    def test_price_override_rejected(self):
        with self.assertRaisesRegex(ValueError, "commission_invalid_request"):
            self.studio.conditional_profitability(dict(self.payload, sale_price_cents=1))
