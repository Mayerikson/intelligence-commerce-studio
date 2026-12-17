import hashlib
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.market_signals import (
    SCHEMA_VERSION, build_signal, list_signals, save_signal,
)


def signal(**changes):
    payload = {
        "signal_kind": "trend",
        "provider": "google_trends_rss",
        "source_id": "trends-br",
        "source_url": "https://trends.google.com/trending/rss?geo=BR",
        "canonical_url": "https://trends.google.com/trending/rss?geo=BR",
        "deduplication_key": "topic-123",
        "title": "Produto em alta",
        "summary": "Sinal preliminar",
        "observed_at": "2026-12-17T03:00:00Z",
        "published_at": None,
        "geo": "BR",
        "locale": "pt-BR",
        "traffic_label": "10K+",
        "payload_sha256": hashlib.sha256(b"fixture").hexdigest(),
    }
    return payload | changes


class MarketSignalContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "signals.sqlite3")
        self.addCleanup(self.store.close)

    def test_builds_versioned_unverified_signal(self):
        result = build_signal(signal())
        self.assertEqual(result["schema_version"], SCHEMA_VERSION)
        self.assertTrue(result["id"].startswith("MS-"))
        self.assertEqual(result["verification_status"], "UNVERIFIED")
        self.assertEqual(len(result["limitations"]), 2)

    def test_deterministic_identity_and_payload_revision(self):
        first = build_signal(signal())
        same = build_signal(signal())
        changed = build_signal(signal(payload_sha256=hashlib.sha256(b"new").hexdigest()))
        self.assertEqual(first["id"], same["id"])
        self.assertNotEqual(first["id"], changed["id"])

    def test_rejects_non_https_urls_and_embedded_credentials(self):
        for url in (
            "http://example.com/feed",
            "https://user:pass@example.com/feed",
            "https://example.com/feed#client-state",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                build_signal(signal(source_url=url))

    def test_rejects_invalid_kind_geo_locale_hash_and_timezone(self):
        cases = (
            {"signal_kind": "product_approved"},
            {"signal_kind": ["trend"]},
            {"signal_kind": {"unexpected": "object"}},
            {"geo": "BRA"},
            {"locale": "pt-br"},
            {"payload_sha256": "not-a-hash"},
            {"observed_at": "2026-12-17T03:00:00"},
        )
        for change in cases:
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_signal(signal(**change))

    def test_rejects_unbounded_text_and_bad_timestamp(self):
        with self.assertRaises(ValueError):
            build_signal(signal(title="x" * 501))
        with self.assertRaises(ValueError):
            build_signal(signal(published_at="not-a-date"))

    def test_store_insert_is_idempotent_and_never_approves(self):
        first = save_signal(self.store, signal())
        second = save_signal(self.store, signal())
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["version"], second["version"])
        self.assertEqual(first["insert_status"], "stored")
        self.assertEqual(second["insert_status"], "already_exists")
        self.assertEqual(self.store.get("market_signal", first["id"])["verification_status"], "UNVERIFIED")

    def test_payload_change_creates_new_immutable_signal(self):
        first = save_signal(self.store, signal())
        second = save_signal(self.store, signal(payload_sha256=hashlib.sha256(b"new").hexdigest()))
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(len(self.store.list("market_signal")), 2)

    def test_list_is_read_only_and_filters_by_kind(self):
        save_signal(self.store, signal())
        save_signal(self.store, signal(signal_kind="alert", deduplication_key="alert-1"))
        result = list_signals(self.store, signal_kind="alert")
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["signals"][0]["signal_kind"], "alert")
        self.assertFalse(result["collection_performed"])
        self.assertFalse(result["approval_performed"])
        self.assertEqual(self.store.db.execute(
            "SELECT COUNT(*) FROM quota"
        ).fetchone()[0], 0)

    def test_list_rejects_non_string_signal_kind(self):
        for value in (["alert"], {"kind": "alert"}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid_kind"):
                list_signals(self.store, signal_kind=value)

    def test_invalid_list_limit_rejected(self):
        for value in (0, 501, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                list_signals(self.store, limit=value)


if __name__ == "__main__":
    unittest.main()
