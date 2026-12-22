import unittest

from affiliate_automation.studio.marketplace_registry import (
    CAPABILITIES, MarketplaceCandidate, candidate_registry,
)
from affiliate_automation.studio.providers import MARKETPLACES, marketplace_url


class MarketplaceRegistryTests(unittest.TestCase):
    def test_candidate_has_no_operational_permissions(self):
        row = candidate_registry([MarketplaceCandidate("shein", "SHEIN")])["shein"]
        self.assertEqual(row["state"], "UNVERIFIED")
        self.assertEqual(row["capabilities"], dict.fromkeys(CAPABILITIES, False))
        self.assertEqual(row["allowed_hosts"], [])
        self.assertFalse(row["zero_cost_verified"])

    def test_multiple_candidates(self):
        rows = candidate_registry([MarketplaceCandidate("shein", "SHEIN"),
                                   MarketplaceCandidate("other-shop", "Other Shop")])
        self.assertEqual(set(rows), {"shein", "other-shop"})

    def test_duplicate_and_reserved_ids(self):
        candidate = MarketplaceCandidate("shein", "SHEIN")
        with self.assertRaises(ValueError):
            candidate_registry([candidate, candidate])
        for name in ("amazon", "mercado-livre", "shopee", "tiktok-shop"):
            with self.assertRaises(ValueError):
                MarketplaceCandidate(name, "Replacement")

    def test_invalid_inputs(self):
        for name in ("", "SHEIN", "../shop", "a b"):
            with self.assertRaises(ValueError):
                MarketplaceCandidate(name, "Shop")
        with self.assertRaises(ValueError):
            MarketplaceCandidate("shop", "Shop", "US")
        with self.assertRaises(ValueError):
            candidate_registry([{"program_id": "shop", "capabilities": {"catalog": True}}])

    def test_snapshot_mutation_does_not_grant_permissions(self):
        candidate = MarketplaceCandidate("shein", "SHEIN")
        candidate.record()["capabilities"]["catalog"] = True
        self.assertFalse(candidate.record()["capabilities"]["catalog"])

    def test_legacy_registry_unchanged(self):
        self.assertEqual(set(MARKETPLACES), {"Amazon", "Mercado Livre", "Shopee", "TikTok Shop"})
        url = "https://www.amazon.com.br/dp/example"
        self.assertEqual(marketplace_url("Amazon", url), url)
        with self.assertRaises(ValueError):
            marketplace_url("SHEIN", "https://example.com/product")
