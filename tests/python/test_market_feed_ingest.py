import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.market_feed_ingest import ingest_feed


RSS = b"""<rss version="2.0"><channel>
<item><title>Trend one</title><link>https://example.org/one</link><guid>one</guid></item>
<item><title>Trend two</title><link>https://example.org/two</link><guid>two</guid></item>
</channel></rss>"""

FEED = {
    "feed_url": "https://example.org/rss.xml",
    "provider": "curated_rss",
    "source_id": "example-feed",
    "geo": "BR",
    "locale": "pt-BR",
    "enabled": True,
}


class MarketFeedIngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "feed.sqlite3")
        self.addCleanup(self.store.close)

    def run_ingest(self, **changes):
        args = {
            "feeds": [FEED],
            "feed_url": FEED["feed_url"],
            "payload": RSS,
            "observed_at": "2026-12-17T04:00:00Z",
            "owner_authorized": True,
        }
        return ingest_feed(self.store, **(args | changes))

    def test_requires_explicit_owner_authorization(self):
        with self.assertRaisesRegex(ValueError, "owner_confirmation"):
            self.run_ingest(owner_authorized=False)
        self.assertEqual(self.store.list("market_signal"), [])

    def test_exact_allowlist_entry_required_and_enabled(self):
        with self.assertRaisesRegex(ValueError, "not_allowlisted"):
            self.run_ingest(feed_url="https://evil.example/rss.xml")
        disabled = FEED | {"enabled": False}
        with self.assertRaisesRegex(ValueError, "disabled"):
            self.run_ingest(feeds=[disabled])
        self.assertEqual(self.store.list("market_signal"), [])

    def test_feed_source_url_requires_https_host_without_credentials_or_fragment(self):
        invalid_urls = (
            "http://example.org/rss.xml",
            "javascript:alert(1)",
            "https:///missing-host",
            "https://user:pass@example.org/rss.xml",
            "https://example.org/rss.xml#fragment",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                changed = FEED | {"feed_url": url}
                with self.assertRaisesRegex(ValueError, "config_invalid_feed_url"):
                    self.run_ingest(feeds=[changed], feed_url=url)
        self.assertEqual(self.store.list("market_signal"), [])
        self.assertEqual(self.store.list("market_feed_run"), [])

    def test_import_is_idempotent_and_records_provenance(self):
        first = self.run_ingest()
        second = self.run_ingest(observed_at="2026-12-18T04:00:00Z")
        self.assertEqual(first["signal_count"], 2)
        self.assertEqual(first["inserted_count"], 2)
        self.assertEqual(second["inserted_count"], 0)
        self.assertEqual(second["duplicate_count"], 2)
        self.assertEqual(first["run"]["id"], second["run"]["id"])
        self.assertEqual(first["run"]["payload_sha256"], hashlib.sha256(RSS).hexdigest())
        self.assertFalse(first["network_request_performed"])
        self.assertFalse(first["commercial_approval_performed"])
        self.assertEqual(len(self.store.list("market_feed_run")), 1)

    def test_replay_with_changed_source_metadata_is_rejected(self):
        self.run_ingest()
        changed_source = FEED | {"geo": "US"}
        with self.assertRaisesRegex(ValueError, "run_identity_conflict"):
            self.run_ingest(feeds=[changed_source])

    def test_missing_description_is_preserved_as_empty_unknown_summary(self):
        payload = b"""<rss version="2.0"><channel>
        <item><title>Trend without description</title><link>https://example.org/no-description</link><guid>no-description</guid></item>
        </channel></rss>"""
        result = self.run_ingest(payload=payload)
        self.assertEqual(result["signal_count"], 1)
        self.assertEqual(result["signals"][0]["summary"], "")

    def test_import_failure_is_atomic(self):
        malformed = b"<rss><channel><item><title>bad</title></item></channel></rss>"
        with self.assertRaises(ValueError):
            self.run_ingest(payload=malformed)
        self.assertEqual(self.store.list("market_signal"), [])
        self.assertEqual(self.store.list("market_feed_run"), [])

    def test_no_network_is_used(self):
        with patch("urllib.request.build_opener", side_effect=AssertionError("network forbidden")):
            result = self.run_ingest()
        self.assertFalse(result["network_request_performed"])

    def test_payload_hash_change_creates_distinct_import_run(self):
        changed = RSS.replace(b"Trend one", b"Trend new")
        first = self.run_ingest()
        second = self.run_ingest(payload=changed)
        self.assertNotEqual(first["run"]["id"], second["run"]["id"])
        self.assertEqual(len(self.store.list("market_feed_run")), 2)


if __name__ == "__main__":
    unittest.main()
