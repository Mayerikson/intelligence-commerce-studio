"""Deterministic nine-field commercial evidence gate.

This module is deliberately side-effect free. It evaluates only evidence already
stored in the owner-scoped ProductEvidenceLedger; it never fetches URLs, infers
facts, mutates catalog records, or grants approval.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Iterable

REQUIRED_FIELDS = (
    "product_identity",
    "variant",
    "resolved_listing_url",
    "price_brl",
    "seller",
    "commission_percent",
    "affiliate_program_eligibility",
    "channel_eligibility",
    "media_rights",
)

ALLOWED_SOURCE_TYPES = {
    "product_identity": frozenset({"official_marketplace_listing"}),
    "variant": frozenset({"official_marketplace_listing"}),
    "resolved_listing_url": frozenset({"official_marketplace_listing"}),
    "price_brl": frozenset({"official_marketplace_listing"}),
    "seller": frozenset({"official_marketplace_listing", "seller_policy_or_profile"}),
    "commission_percent": frozenset({"official_affiliate_dashboard", "official_program_terms"}),
    "affiliate_program_eligibility": frozenset({"official_affiliate_dashboard", "official_program_terms"}),
    "channel_eligibility": frozenset({"official_affiliate_dashboard", "official_program_terms"}),
    "media_rights": frozenset({"rights_holder_permission"}),
}


def _parse_utc(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def evaluate_source_readiness(
    observations: Iterable[dict],
    *,
    now: datetime | None = None,
    expected_source_id: str | None = None,
) -> dict:
    """Return per-field blockers; READY means evidence-complete, never auto-approved.

    A field passes only with at least one current, non-conflicting, explicitly
    VERIFIED observation whose immutable review references the exact payload hash,
    whose source type is appropriate for that field, and whose source ID matches the
    caller's expected intake source when one is supplied.
    """
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("timezone_required")
    instant = instant.astimezone(timezone.utc)

    grouped = {field: [] for field in REQUIRED_FIELDS}
    identity_signatures = {}
    for item in observations:
        if not isinstance(item, dict):
            continue
        field = item.get("field_name")
        if field in grouped:
            grouped[field].append(item)
        evidence_id = item.get("evidence_id")
        if isinstance(evidence_id, str):
            signature = (
                item.get("source_id"),
                field,
                item.get("payload_sha256"),
            )
            identity_signatures.setdefault(evidence_id, set()).add(signature)
    reused_evidence_ids = {
        evidence_id for evidence_id, signatures in identity_signatures.items()
        if len(signatures) > 1
    }

    fields = {}
    blockers = []
    for field in REQUIRED_FIELDS:
        candidates = grouped[field]
        accepted = []
        reasons = set()
        for item in candidates:
            expiry = _parse_utc(item.get("valid_until"))
            observed = _parse_utc(item.get("observed_at"))
            payload_hash = item.get("payload_sha256")
            review = item.get("review")
            if not observed or not expiry or expiry <= observed:
                reasons.add("INVALID_VALIDITY_WINDOW")
                continue
            if observed > instant:
                reasons.add("OBSERVATION_FROM_FUTURE")
                continue
            if expiry <= instant:
                reasons.add("EVIDENCE_EXPIRED")
                continue
            if item.get("conflict_status") != "NO_CONFLICT_DETECTED":
                reasons.add("EVIDENCE_CONFLICT")
                continue
            if item.get("freshness_status") != "CURRENT":
                reasons.add("EVIDENCE_EXPIRED")
                continue
            if item.get("source_type") not in ALLOWED_SOURCE_TYPES[field]:
                reasons.add("SOURCE_TYPE_NOT_AUTHORIZED")
                continue
            evidence_id = item.get("evidence_id")
            if isinstance(evidence_id, str) and evidence_id in reused_evidence_ids:
                reasons.add("EVIDENCE_ID_REUSED")
                continue
            if not isinstance(evidence_id, str) or not re.fullmatch(r"PE-[a-f0-9]{32}", evidence_id):
                reasons.add("EVIDENCE_ID_INVALID")
                continue
            if not isinstance(payload_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", payload_hash):
                reasons.add("EVIDENCE_HASH_INVALID")
                continue
            source_id = item.get("source_id")
            review_time = _parse_utc(review.get("reviewed_at")) if isinstance(review, dict) else None
            if not isinstance(source_id, str) or not source_id.strip():
                reasons.add("EVIDENCE_SOURCE_ID_INVALID")
                continue
            if expected_source_id is not None and source_id != expected_source_id:
                reasons.add("EVIDENCE_SOURCE_MISMATCH")
                continue
            if (not isinstance(review, dict)
                    or not re.fullmatch(r"PR-[a-f0-9]{32}", str(review.get("review_id", "")))
                    or review.get("evidence_id") != evidence_id
                    or review.get("source_id") != source_id
                    or review.get("decision") != "VERIFIED"
                    or review.get("evidence_sha256") != payload_hash
                    or not re.fullmatch(r"owner:[a-f0-9]{20}", str(review.get("reviewer_ref", "")))
                    or not review_time
                    or review_time < observed
                    or review_time > instant
                    or not isinstance(review.get("reviewer_note"), str)
                    or not review.get("reviewer_note", "").strip()
                    or review.get("catalog_promotion") is not False
                    or item.get("verification_status") != "VERIFIED"):
                reasons.add("HUMAN_REVIEW_REQUIRED")
                continue
            accepted.append(item)

        # An unresolved conflict blocks the field even when another observation
        # is otherwise valid. A clean duplicate must not silently mask conflicting
        # commercial facts for the same required field.
        if "EVIDENCE_CONFLICT" in reasons:
            accepted = []
        if accepted:
            ordered = sorted(accepted, key=lambda item: item["evidence_id"])
            fields[field] = {
                "status": "VERIFIED_CURRENT",
                "evidence_ids": [item["evidence_id"] for item in ordered],
                # Preserve exact immutable payload versions in downstream approval
                # snapshots; IDs alone are insufficient for independent audit.
                "evidence_sha256": {
                    item["evidence_id"]: item["payload_sha256"] for item in ordered
                },
            }
        else:
            if not candidates:
                reasons.add("EVIDENCE_MISSING")
            field_reasons = sorted(reasons)
            fields[field] = {"status": "BLOCKED", "blockers": field_reasons}
            blockers.extend(f"{field}:{reason}" for reason in field_reasons)

    return {
        "schema_version": "ics.product-evidence-gate.v1",
        "status": "EVIDENCE_COMPLETE" if not blockers else "BLOCKED",
        "approval_granted": False,
        "catalog_promotion": False,
        "required_field_count": len(REQUIRED_FIELDS),
        "verified_field_count": sum(
            value["status"] == "VERIFIED_CURRENT" for value in fields.values()
        ),
        "fields": fields,
        "blockers": sorted(blockers),
    }
