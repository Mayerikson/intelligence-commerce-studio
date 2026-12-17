import hashlib
import unittest

from affiliate_automation.studio.market_feed_parser import (
    MAX_ENTRIES, MAX_FEED_BYTES, parse_feed,
)


RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel>
<title>Example</title>
<item><title>Oferta em alta</title><link>https://example.org/story/1</link>
<guid>story-1</guid><pubDate>Wed, 17 Dec 2026 03:00:00 GMT</pubDate>
<description>Resumo do sinal.</description></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
<title>Example</title><entry><title>Topic update</title>
<link href="/entry/2" rel="alternate"/>
<id>tag:example.org,2026:2</id><updated>2026-12-17T03:00:00Z</updated>
<summary>Atom summary</summary></entry></feed>"""


def parse(payload, **changes):
    args = {
        "feed_url": "https://example.org/feed.xml",
        "provider": "curated_rss",
        "source_id": "example-feed",
        "observed_at": "2026-12-17T03:10:00Z",
        "geo": "BR",
        "locale": "pt-BR",
    }
    return parse_feed(payload, **(args | changes))


class MarketFeedParserTests(unittest.TestCase):
    def test_rss_extracts_validated_unverified_signal(self):
        rows = parse(RSS)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["signal_kind"], "alert")
        self.assertEqual(row["canonical_url"], "https://example.org/story/1")
        self.assertEqual(row["deduplication_key"], "story-1")
        self.assertEqual(row["verification_status"], "UNVERIFIED")
        self.assertEqual(row["published_at"], "2026-12-17T03:00:00+00:00")

    def test_atom_resolves_relative_link_against_https_feed(self):
        rows = parse(ATOM)
        self.assertEqual(rows[0]["canonical_url"], "https://example.org/entry/2")
        self.assertEqual(rows[0]["deduplication_key"], "tag:example.org,2026:2")

    def test_payload_hash_is_bound_to_source_signal(self):
        row = parse(RSS)[0]
        self.assertEqual(row["payload_sha256"], hashlib.sha256(RSS).hexdigest())

    def test_rejects_dtd_and_entity_declarations(self):
        payload = b'<!DOCTYPE rss [<!ENTITY x "boom">]><rss><channel/></rss>'
        with self.assertRaisesRegex(ValueError, "dtd_or_entity"):
            parse(payload)

    def test_rejects_invalid_xml_and_unsupported_root(self):
        for payload in (b"<rss>", b"<html><body>no</body></html>"):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse(payload)

    def test_rejects_non_https_feed_and_entry_links(self):
        with self.assertRaises(ValueError):
            parse(RSS, feed_url="http://example.org/feed.xml")
        bad = RSS.replace(b"https://example.org/story/1", b"http://example.org/story/1")
        with self.assertRaises(ValueError):
            parse(bad)

    def test_rejects_embedded_credentials(self):
        with self.assertRaises(ValueError):
            parse(RSS, feed_url="https://user:pass@example.org/feed.xml")
        with self.assertRaises(ValueError):
            parse(RSS, feed_url="https://example.org/feed.xml#client-state")
        fragmented = RSS.replace(b"https://example.org/story/1", b"https://example.org/story/1#client-state")
        with self.assertRaises(ValueError):
            parse(fragmented)

    def test_rejects_payload_over_limit_and_wrong_type(self):
        with self.assertRaisesRegex(ValueError, "size_limit"):
            parse(b"x" * (MAX_FEED_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "must_be_bytes"):
            parse(123)

    def test_rejects_too_many_entries(self):
        items = b"".join(
            b"<item><title>T</title><link>https://example.org/%d</link></item>" % i
            for i in range(MAX_ENTRIES + 1)
        )
        payload = b"<rss><channel>" + items + b"</channel></rss>"
        with self.assertRaisesRegex(ValueError, "entry_limit"):
            parse(payload)

    def test_missing_title_is_skipped_and_bad_timezone_is_rejected(self):
        no_title = b"<rss><channel><item><link>https://example.org/a</link></item></channel></rss>"
        self.assertEqual(parse(no_title), [])
        with self.assertRaises(ValueError):
            parse(RSS, observed_at="2026-12-17T03:00:00")

    def test_naive_publication_timestamp_is_not_localized(self):
        payload = RSS.replace(
            b"Wed, 17 Dec 2026 03:00:00 GMT",
            b"Wed, 17 Dec 2026 03:00:00",
        )
        self.assertIsNone(parse(payload)[0]["published_at"])


if __name__ == "__main__":
    unittest.main()
