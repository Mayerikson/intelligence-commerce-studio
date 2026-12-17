"""Bounded offline RSS 2.0 / Atom parser for Market Intelligence.

The parser accepts caller-supplied bytes only. It never fetches URLs, follows
redirects, resolves external entities, or schedules collection.
"""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import re
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

from .market_signals import build_signal

MAX_FEED_BYTES = 1_000_000
MAX_ENTRIES = 200
MAX_TITLE_CHARS = 500
MAX_SUMMARY_CHARS = 2_000
MAX_ID_CHARS = 500
_FORBIDDEN_XML = re.compile(br"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(node: ET.Element, names: set[str]) -> str:
    for child in list(node):
        if _local(child.tag) in names:
            value = " ".join("".join(child.itertext()).split())
            if value:
                return value
    return ""


def _published(value: str | None) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value.strip())
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc).isoformat()


def _safe_https_url(value: str, field: str) -> str:
    raw = value.strip()
    try:
        parsed = urlsplit(raw)
        _ = parsed.port
    except ValueError:
        raise ValueError(f"market_feed_invalid_{field}") from None
    if (parsed.scheme.lower() != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.fragment):
        raise ValueError(f"market_feed_https_required_{field}")
    return raw


def _entry_link(entry: ET.Element, base_url: str) -> str:
    if _local(entry.tag) == "entry":
        for child in list(entry):
            if _local(child.tag) == "link":
                href = child.attrib.get("href", "")
                rel = child.attrib.get("rel", "alternate")
                if href and rel in ("alternate", ""):
                    return _safe_https_url(urljoin(base_url, href), "entry_url")
    else:
        value = _child_text(entry, {"link"})
        if value:
            return _safe_https_url(urljoin(base_url, value), "entry_url")
    raise ValueError("market_feed_entry_link_missing")


def parse_feed(
    payload: bytes | str,
    *,
    feed_url: str,
    provider: str,
    source_id: str,
    observed_at: str,
    geo: str | None = None,
    locale: str | None = None,
) -> list[dict]:
    """Parse a bounded RSS/Atom document into validated UNVERIFIED signals."""
    feed_url = _safe_https_url(feed_url, "feed_url")
    if isinstance(payload, str):
        raw = payload.encode("utf-8")
    elif isinstance(payload, bytes):
        raw = payload
    else:
        raise ValueError("market_feed_payload_must_be_bytes_or_text")
    if not raw or len(raw) > MAX_FEED_BYTES:
        raise ValueError("market_feed_size_limit")
    if _FORBIDDEN_XML.search(raw):
        raise ValueError("market_feed_dtd_or_entity_forbidden")

    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ValueError("market_feed_invalid_xml") from None

    root_name = _local(root.tag)
    entries: list[ET.Element]
    kind: str
    if root_name == "rss":
        channel = next((node for node in list(root) if _local(node.tag) == "channel"), None)
        if channel is None:
            raise ValueError("market_feed_rss_channel_missing")
        entries = [node for node in list(channel) if _local(node.tag) == "item"]
        kind = "alert"
    elif root_name == "feed":
        entries = [node for node in list(root) if _local(node.tag) == "entry"]
        kind = "alert"
    else:
        raise ValueError("market_feed_unsupported_format")

    if len(entries) > MAX_ENTRIES:
        raise ValueError("market_feed_entry_limit")

    payload_hash = hashlib.sha256(raw).hexdigest()
    signals = []
    for entry in entries:
        title = _child_text(entry, {"title"})
        if not title:
            continue
        title = title[:MAX_TITLE_CHARS]
        summary = _child_text(entry, {"description", "summary", "content"})
        summary = summary[:MAX_SUMMARY_CHARS]
        link = _entry_link(entry, feed_url)
        identity = _child_text(entry, {"guid", "id"})
        published_raw = _child_text(entry, {"pubdate", "published", "updated", "date"})
        published_at = _published(published_raw)
        dedup = identity.strip() if identity else "|".join((link, published_at or title))
        dedup = dedup[:MAX_ID_CHARS]
        signal = build_signal({
            "signal_kind": kind,
            "provider": provider,
            "source_id": source_id,
            "source_url": feed_url,
            "canonical_url": link,
            "deduplication_key": dedup,
            "title": title,
            "summary": summary or None,
            "observed_at": observed_at,
            "published_at": published_at,
            "geo": geo,
            "locale": locale,
            "traffic_label": None,
            "payload_sha256": payload_hash,
        })
        signals.append(signal)
    return signals
