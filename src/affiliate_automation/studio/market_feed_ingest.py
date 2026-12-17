"""Owner-confirmed, allowlisted feed ingestion from supplied bytes.

This is a controlled import boundary, not a network fetcher. The caller must
obtain the feed payload through an independently approved transport or import it
from a local file. This module performs no DNS, HTTP, redirects or scheduling.
"""
from __future__ import annotations

import hashlib
from urllib.parse import urlsplit

from .market_feed_parser import parse_feed
from .market_signals import save_signal
from .store import digest


def _feed_config(value: dict) -> dict:
    if not isinstance(value, dict):
        raise ValueError("market_feed_config_invalid")
    required = {"feed_url", "provider", "source_id"}
    if not required.issubset(value) or set(value) - (required | {"geo", "locale", "enabled"}):
        raise ValueError("market_feed_config_invalid")
    if value.get("enabled") is not True:
        raise ValueError("market_feed_disabled")
    for key, limit in (("feed_url", 2048), ("provider", 80), ("source_id", 160)):
        item = value.get(key)
        if not isinstance(item, str) or not item.strip() or len(item) > limit:
            raise ValueError(f"market_feed_config_invalid_{key}")
    # The URL is provenance metadata only; it is never fetched by this importer.
    # Enforce HTTPS at the server boundary rather than relying on browser checks.
    try:
        parsed = urlsplit(value["feed_url"])
        valid_source_url = (
            parsed.scheme.lower() == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and not parsed.fragment
        )
    except ValueError:
        valid_source_url = False
    if not valid_source_url:
        raise ValueError("market_feed_config_invalid_feed_url")
    return value


def ingest_feed(store, *, feeds: list[dict], feed_url: str, payload: bytes | str,
                observed_at: str, owner_authorized: bool) -> dict:
    """Persist signals from one exact allowlisted feed after explicit owner action."""
    if owner_authorized is not True:
        raise ValueError("market_feed_owner_confirmation_required")
    if not isinstance(feeds, list) or not 1 <= len(feeds) <= 50:
        raise ValueError("market_feed_allowlist_invalid")
    selected = []
    for raw in feeds:
        config = _feed_config(raw)
        if config["feed_url"] == feed_url:
            selected.append(config)
    if len(selected) != 1:
        raise ValueError("market_feed_not_allowlisted_or_ambiguous")
    config = selected[0]
    raw_payload = payload.encode("utf-8") if isinstance(payload, str) else payload
    if not isinstance(raw_payload, bytes):
        raise ValueError("market_feed_payload_must_be_bytes_or_text")
    payload_hash = hashlib.sha256(raw_payload).hexdigest()
    signals = parse_feed(
        raw_payload,
        feed_url=config["feed_url"],
        provider=config["provider"],
        source_id=config["source_id"],
        observed_at=observed_at,
        geo=config.get("geo"),
        locale=config.get("locale"),
    )
    # Feeds may omit descriptions; preserve that as UNKNOWN/empty, not a fabricated summary.
    signals = [
        signal | {"summary": None}
        if signal.get("summary") is None or (
            isinstance(signal.get("summary"), str) and not signal["summary"].strip()
        )
        else signal
        for signal in signals
    ]
    run_id = "MFR-" + digest({
        "source_id": config["source_id"],
        "payload_sha256": payload_hash,
    })[:24]
    with store.atomic():
        try:
            prior = store.get("market_feed_run", run_id)
        except ValueError:
            prior = None
        if prior is not None:
            expected_source = {
                "feed_url": config["feed_url"],
                "provider": config["provider"],
                "geo": config.get("geo"),
                "locale": config.get("locale"),
            }
            stored_source = {
                key: prior.get(key)
                for key in ("feed_url", "provider", "geo", "locale")
            }
            if (prior.get("payload_sha256") != payload_hash
                    or stored_source != expected_source):
                raise ValueError("market_feed_run_identity_conflict")
            saved = []
            for signal_id in prior.get("signal_ids", []):
                record = store.get("market_signal", signal_id)
                saved.append(record | {"insert_status": "already_exists"})
            run = prior
        else:
            saved = [save_signal(store, signal) for signal in signals]
            run = store.put("market_feed_run", run_id, {
                "schema_version": "ics.market-feed-run.v1",
                "source_id": config["source_id"],
                "feed_url": config["feed_url"],
                "provider": config["provider"],
                "geo": config.get("geo"),
                "locale": config.get("locale"),
                "payload_sha256": payload_hash,
                "signal_ids": [item["id"] for item in saved],
                "signal_count": len(saved),
                "status": "IMPORTED_UNVERIFIED",
                "network_request_performed": False,
                "owner_authorized": True,
            }, 0)
    return {
        "run": run,
        "signals": saved,
        "signal_count": len(saved),
        "inserted_count": sum(item.get("insert_status") == "stored" for item in saved),
        "duplicate_count": sum(item.get("insert_status") == "already_exists" for item in saved),
        "network_request_performed": False,
        "commercial_approval_performed": False,
    }
