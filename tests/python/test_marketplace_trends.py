import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.studio.marketplace_trends import (
    collect_trends, parse_trends, persist_trends,
)
from affiliate_automation.studio.policy import AuthorizationPolicy, ProviderBlocked
from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.store import Store


SOURCE = "https://api.mercadolibre.com/trends/MLB"
ROWS = [
    {"keyword": "organizador de cozinha", "url": "https://lista.mercadolivre.com.br/organizador#trend"},
    {"keyword": "mini mop", "url": "https://lista.mercadolivre.com.br/mini-mop"},
]
PAYLOAD = json.dumps(ROWS).encode()


class Policy:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = 0

    def require_marketplace_trends(self):
        self.calls += 1
        if not self.allowed:
            raise ProviderBlocked("blocked")


class MercadoLivreTrendsTests(unittest.TestCase):
    def test_parses_keyword_as_unverified_discovery_signal(self):
        signals = parse_trends(PAYLOAD, source_url=SOURCE, observed_at="2026-12-17T22:00:00Z")
        self.assertEqual(len(signals), 2)
        self.assertEqual(signals[0]["title"], "organizador de cozinha")
        self.assertEqual(signals[0]["canonical_url"], "https://lista.mercadolivre.com.br/organizador")
        self.assertEqual(signals[0]["verification_status"], "UNVERIFIED")
        self.assertIn("não representa vendas", signals[0]["summary"])

    def test_rank_segments_match_official_50_item_contract(self):
        rows = [{"keyword": f"term-{i}", "url": f"https://lista.mercadolivre.com.br/term-{i}"} for i in range(1, 51)]
        signals = parse_trends(json.dumps(rows).encode(), source_url=SOURCE, observed_at="2026-12-17T22:00:00Z")
        self.assertEqual(signals[0]["traffic_label"], "growth")
        self.assertEqual(signals[9]["traffic_label"], "growth")
        self.assertEqual(signals[10]["traffic_label"], "most_wanted")
        self.assertEqual(signals[29]["traffic_label"], "most_wanted")
        self.assertEqual(signals[30]["traffic_label"], "popular")
        self.assertEqual(signals[49]["traffic_label"], "popular")

    def test_rejects_invalid_urls_and_unknown_fragment(self):
        for url in (
            "http://lista.mercadolivre.com.br/item",
            "https://evil.example/item",
            "https://user:pass@lista.mercadolivre.com.br/item",
            "https://lista.mercadolivre.com.br/item#other",
        ):
            with self.subTest(url=url):
                rows = [{"keyword": "item", "url": url}]
                with self.assertRaises(ValueError):
                    parse_trends(json.dumps(rows).encode(), source_url=SOURCE, observed_at="2026-12-17T22:00:00Z")

    def test_rejects_bad_payload_and_naive_timestamp(self):
        for payload, observed in ((b"{", "2026-12-17T22:00:00Z"), (b"[]", "2026-12-17T22:00:00"), (b"[]", None)):
            with self.subTest(observed=observed), self.assertRaises(ValueError):
                parse_trends(payload, source_url=SOURCE, observed_at=observed)

    def test_real_policy_requires_all_explicit_authorization_flags(self):
        env = {
            "ICS_MERCADO_LIVRE_TRENDS_AUTHORIZED": "1",
            "ICS_MERCADO_LIVRE_TRENDS_ZERO_COST_CONFIRMED": "1",
        }
        with patch.dict(os.environ, env, clear=True):
            missing_setting = AuthorizationPolicy(Settings(
                external_enabled=True, research_external_authorized=True,
            ))
            with self.assertRaises(ProviderBlocked):
                missing_setting.require_marketplace_trends()
            authorized = AuthorizationPolicy(Settings(
                external_enabled=True, research_external_authorized=True,
                mercado_livre_trends_authorized=True,
            ))
            authorized.require_marketplace_trends()

    def test_policy_blocks_before_token_or_transport_access(self):
        policy = Policy(False)
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ProviderBlocked):
                collect_trends(policy, observed_at="2026-12-17T22:00:00Z", transport=lambda *_: self.fail("network"))
        self.assertEqual(policy.calls, 1)

    def test_rejects_noncanonical_source_endpoint(self):
        for source in (
            "http://api.mercadolibre.com/trends/MLB",
            "https://user:pass@api.mercadolibre.com/trends/MLB",
            "https://api.mercadolibre.com.evil.example/trends/MLB",
            "https://api.mercadolibre.com/trends/MLB?next=1",
            "https://api.mercadolibre.com/items/MLB123",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse_trends(PAYLOAD, source_url=source, observed_at="2026-12-17T22:00:00Z")

    def test_collect_uses_fixed_endpoint_and_bearer_without_logging_token(self):
        policy = Policy()
        calls = []
        def transport(url, token, timeout):
            calls.append((url, token, timeout))
            return PAYLOAD
        with patch.dict(os.environ, {"ICS_MERCADO_LIVRE_ACCESS_TOKEN": "secret-token"}):
            signals = collect_trends(policy, observed_at="2026-12-17T22:00:00Z", transport=transport)
        self.assertEqual(calls, [(SOURCE, "secret-token", 12)])
        self.assertEqual(len(signals), 2)
        self.assertNotIn("secret-token", repr(signals))

    def test_persist_requires_owner_and_never_approves_products(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "trends.sqlite3")
            try:
                signals = parse_trends(PAYLOAD, source_url=SOURCE, observed_at="2026-12-17T22:00:00Z")
                with self.assertRaises(ProviderBlocked):
                    persist_trends(store, signals, owner_authorized=False)
                result = persist_trends(store, signals, owner_authorized=True)
                self.assertEqual(result["inserted_count"], 2)
                self.assertFalse(result["commercial_approval_performed"])
                self.assertFalse(result["product_promotion_performed"])
                self.assertEqual(len(store.list("market_signal")), 2)
            finally:
                # Windows cannot remove the temporary directory while SQLite holds the file.
                store.close()


if __name__ == "__main__":
    unittest.main()
