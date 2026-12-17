"""Versioned, Store-native discovery signals for Market Intelligence.

This module defines persistence contracts only. It performs no network access,
provider calls, product promotion, scoring, approval, scheduling or publication.
"""
from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlsplit

from .store import digest, now

SCHEMA_VERSION = "ics.market-signal.v1"
KINDS = {"trend", "alert"}
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_GEO = re.compile(r"^[A-Z]{2}$")
_LOCALE = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")


def _text(value, field: str, limit: int, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"market_signal_invalid_{field}")
    return value.strip()


def _timestamp(value, field: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    raw = _text(value, field, 80)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"market_signal_invalid_{field}") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"market_signal_timezone_required_{field}")
    return parsed.isoformat()


def _https_url(value, field: str) -> str:
    raw = _text(value, field, 2048)
    try:
        parsed = urlsplit(raw)
        _ = parsed.port
    except ValueError:
        raise ValueError(f"market_signal_invalid_{field}") from None
    if (parsed.scheme.lower() != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.fragment):
        raise ValueError(f"market_signal_https_required_{field}")
    return raw


def build_signal(data: dict) -> dict:
    """Validate an unverified discovery signal and derive its deterministic ID."""
    if not isinstance(data, dict):
        raise ValueError("market_signal_invalid_payload")
    kind = data.get("signal_kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("market_signal_invalid_kind")

    provider = _text(data.get("provider"), "provider", 80)
    source_id = _text(data.get("source_id"), "source_id", 160)
    source_url = _https_url(data.get("source_url"), "source_url")
    canonical_url = _https_url(data.get("canonical_url"), "canonical_url")
    deduplication_key = _text(data.get("deduplication_key"), "deduplication_key", 500)
    title = _text(data.get("title"), "title", 500)
    summary_raw = data.get("summary")
    summary = "" if summary_raw is None else (_text(summary_raw, "summary", 2000) or "")
    observed_at = _timestamp(data.get("observed_at"), "observed_at")
    published_at = _timestamp(data.get("published_at"), "published_at", optional=True)
    geo = data.get("geo")
    locale = data.get("locale")
    traffic_label = data.get("traffic_label")

    if geo is not None and (not isinstance(geo, str) or not _GEO.fullmatch(geo)):
        raise ValueError("market_signal_invalid_geo")
    if locale is not None and (not isinstance(locale, str) or not _LOCALE.fullmatch(locale)):
        raise ValueError("market_signal_invalid_locale")
    if traffic_label is not None:
        traffic_label = _text(traffic_label, "traffic_label", 80)
    payload_sha256 = data.get("payload_sha256")
    if not isinstance(payload_sha256, str) or not _SHA256.fullmatch(payload_sha256):
        raise ValueError("market_signal_invalid_payload_sha256")

    body = {
        "schema_version": SCHEMA_VERSION,
        "signal_kind": kind,
        "provider": provider,
        "source_id": source_id,
        "source_url": source_url,
        "canonical_url": canonical_url,
        "deduplication_key": deduplication_key,
        "title": title,
        "summary": summary,
        "observed_at": observed_at,
        "published_at": published_at,
        "geo": geo,
        "locale": locale,
        "traffic_label": traffic_label,
        "payload_sha256": payload_sha256,
        "verification_status": "UNVERIFIED",
        "limitations": [
            "Discovery signal only; not proof of purchase intent, sales, demand or product claims.",
            "Source and claims require separate human review before commercial use.",
        ],
        "created_at": now(),
    }
    identity = {
        "schema_version": SCHEMA_VERSION,
        "signal_kind": kind,
        "provider": provider,
        "source_id": source_id,
        "deduplication_key": deduplication_key,
        "payload_sha256": payload_sha256,
    }
    body["id"] = "MS-" + digest(identity)[:24]
    return body


def save_signal(store, data: dict) -> dict:
    """Insert an immutable signal revision; identical repeats are idempotent."""
    candidate = build_signal(data)
    signal_id = candidate["id"]
    try:
        existing = store.get("market_signal", signal_id)
    except ValueError:
        existing = None
    if existing is not None:
        comparable = {key: value for key, value in existing.items()
                      if key not in ("id", "version", "created_at")}
        expected = {key: value for key, value in candidate.items()
                    if key not in ("id", "created_at")}
        if digest(comparable) != digest(expected):
            raise ValueError("market_signal_identity_conflict")
        return existing | {"insert_status": "already_exists"}
    body = {key: value for key, value in candidate.items() if key != "id"}
    saved = store.put("market_signal", signal_id, body, 0)
    return saved | {"insert_status": "stored"}


def list_signals(store, *, signal_kind: str | None = None, limit: int = 100) -> dict:
    """Read persisted signals without triggering collection or changing review state."""
    if signal_kind is not None and (
        not isinstance(signal_kind, str) or signal_kind not in KINDS
    ):
        raise ValueError("market_signal_invalid_kind")
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("market_signal_invalid_limit")
    rows = store.list("market_signal")
    if signal_kind is not None:
        rows = [row for row in rows if row.get("signal_kind") == signal_kind]
    rows.sort(key=lambda row: (row.get("observed_at", ""), row.get("id", "")), reverse=True)
    return {
        "schema_version": SCHEMA_VERSION,
        "count": min(len(rows), limit),
        "total": len(rows),
        "signals": rows[:limit],
        "collection_performed": False,
        "approval_performed": False,
    }
