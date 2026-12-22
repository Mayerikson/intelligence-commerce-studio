import unittest

from affiliate_automation.studio.marketplace_registry import (
    MarketplaceCandidate, candidate_registry, research_domain, research_marketplaces,
)


class MarketplaceResearchPolicyTests(unittest.TestCase):
    def test_legacy_domains_preserved(self):
        self.assertEqual(research_marketplaces(), {"Amazon", "Mercado Livre"})
        self.assertEqual(research_domain("Amazon"), "amazon.com.br")
        self.assertEqual(research_domain("Mercado Livre"), "mercadolivre.com.br")

    def test_candidates_cannot_extend_research_permissions(self):
        candidate_registry([MarketplaceCandidate("shein", "SHEIN")])
        for market in ("SHEIN", "shein", "Shopee", "TikTok Shop", "unknown"):
            with self.subTest(market=market), self.assertRaises(ValueError):
                research_domain(market)
