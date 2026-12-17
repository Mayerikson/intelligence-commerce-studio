"""Owner-only append-only ledger for Affiliate Pilot 001 evidence observations."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


FIELDS = frozenset({
    "product_identity", "variant", "resolved_listing_url", "price_brl", "seller",
    "commission_percent", "affiliate_program_eligibility", "channel_eligibility",
    "media_rights",
})
SOURCE_TYPES = frozenset({
    "official_marketplace_listing", "official_affiliate_dashboard",
    "official_program_terms", "seller_policy_or_profile", "rights_holder_permission",
})
BASE_HOSTS = {
    "official_marketplace_listing": (
        "amazon.com.br", "amazon.com", "mercadolivre.com.br", "mercadolibre.com",
    ),
    "official_affiliate_dashboard": (
        "associados.amazon.com.br", "affiliate-program.amazon.com",
        "afiliados.mercadolivre.com.br",
    ),
    "official_program_terms": (
        "associados.amazon.com.br", "affiliate-program.amazon.com",
        "afiliados.mercadolivre.com.br", "mercadolivre.com.br",
    ),
    "seller_policy_or_profile": (
        "amazon.com.br", "amazon.com", "mercadolivre.com.br", "mercadolibre.com",
    ),
}


def _canonical(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _timestamp(value: object) -> datetime:
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("invalid_evidence_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid_evidence_timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timezone_required")
    return parsed.astimezone(timezone.utc)


def _allowed_hosts(source_type: str) -> tuple[str, ...]:
    configured = tuple(
        host.strip().lower().rstrip(".")
        for host in os.getenv("ICS_EVIDENCE_ALLOWED_HOSTS", "").split(",")
        if host.strip()
    )
    return tuple(dict.fromkeys(BASE_HOSTS.get(source_type, ()) + configured))


def _validate_url(value: object, source_type: str) -> str:
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError("invalid_source_url")
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except ValueError as exc:
        raise ValueError("invalid_source_url") from exc
    if parsed.scheme.lower() != "https" or not host or parsed.username or parsed.password:
        raise ValueError("https_source_url_required")
    if port not in (None, 443) or parsed.fragment:
        raise ValueError("invalid_source_url")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("unapproved_source_host")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address and (not address.is_global):
        raise ValueError("unapproved_source_host")
    allowed = _allowed_hosts(source_type)
    if not any(host == item or host.endswith("." + item) for item in allowed):
        raise ValueError("unapproved_source_host")
    return value


class ProductEvidenceLedger:
    """Append-only observations; submission is never verification or approval."""

    def __init__(self, store, intake_path: Path):
        self.store = store
        self.intake_path = Path(intake_path)

    def _intake(self) -> dict:
        try:
            intake = json.loads(self.intake_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("product_evidence_intake_unavailable") from exc
        if intake.get("schema_version") != "ics.product-evidence-intake.v1":
            raise RuntimeError("product_evidence_intake_unavailable")
        return intake

    def submit(self, source_id: str, payload: dict, *, idempotency_key: str,
               actor_subject: str, expected_intake_sha256: str) -> tuple[dict, bool]:
        with self.store.atomic():
            self.store.lock_evidence_source(source_id)
            return self._submit_locked(
                source_id, payload, idempotency_key=idempotency_key,
                actor_subject=actor_subject, expected_intake_sha256=expected_intake_sha256,
            )

    def _submit_locked(self, source_id: str, payload: dict, *, idempotency_key: str,
                       actor_subject: str, expected_intake_sha256: str) -> tuple[dict, bool]:
        intake = self._intake()
        expected_sha = intake.get("source", {}).get("sha256")
        if not isinstance(expected_sha, str) or expected_intake_sha256 != expected_sha:
            raise ValueError("intake_version_conflict")
        if source_id not in {item.get("source_id") for item in intake.get("offers", [])}:
            raise KeyError("unknown_source_id")
        if not re.fullmatch(r"[A-Za-z0-9._~-]{16,128}", idempotency_key or ""):
            raise ValueError("invalid_idempotency_key")
        required = {"field_name", "source_type", "source_url", "observed_at", "valid_until", "fact", "limitation"}
        if not isinstance(payload, dict) or set(payload) != required:
            raise ValueError("invalid_evidence_schema")
        field_name = payload["field_name"]
        source_type = payload["source_type"]
        if not isinstance(field_name, str) or not isinstance(source_type, str) or field_name not in FIELDS or source_type not in SOURCE_TYPES:
            raise ValueError("invalid_evidence_classification")
        observed = _timestamp(payload["observed_at"])
        valid_until = _timestamp(payload["valid_until"])
        if valid_until <= observed:
            raise ValueError("invalid_evidence_validity")
        source_url = _validate_url(payload["source_url"], source_type)
        fact = payload["fact"]
        limitation = payload["limitation"]
        if not isinstance(fact, str) or not fact.strip() or len(fact) > 2000:
            raise ValueError("invalid_evidence_fact")
        if not isinstance(limitation, str) or not limitation.strip() or len(limitation) > 1000:
            raise ValueError("invalid_evidence_limitation")
        clean = {
            "source_id": source_id,
            "field_name": field_name,
            "source_type": source_type,
            "source_url": source_url,
            "observed_at": observed.isoformat(),
            "valid_until": valid_until.isoformat(),
            "fact": fact.strip(),
            "limitation": limitation.strip(),
        }
        payload_hash = hashlib.sha256(_canonical(clean).encode("utf-8")).hexdigest()
        key_hash = hashlib.sha256((source_id + "\0" + idempotency_key).encode("utf-8")).hexdigest()
        evidence_id = "PE-" + key_hash[:32]
        actor_ref = "owner:" + hashlib.sha256(actor_subject.encode("utf-8")).hexdigest()[:20]
        record = {
            **clean,
            "evidence_id": evidence_id,
            "actor_ref": actor_ref,
            "payload_sha256": payload_hash,
            "verification_status": "SUBMITTED_UNVERIFIED",
            "catalog_promotion": False,
        }
        try:
            saved = self.store.put("product_evidence_observation", evidence_id, record, 0, actor=actor_ref)
            return saved, False
        except ValueError:
            try:
                existing = self.store.get("product_evidence_observation", evidence_id)
            except ValueError:
                raise
            if existing.get("payload_sha256") != payload_hash:
                raise ValueError("idempotency_key_conflict")
            return existing, True

    def review(self, source_id: str, evidence_id: str, payload: dict, *,
               actor_subject: str) -> tuple[dict, bool]:
        """Record one immutable owner decision bound to the exact evidence hash."""
        with self.store.atomic():
            self.store.lock_evidence_source(source_id)
            return self._review_locked(
                source_id, evidence_id, payload, actor_subject=actor_subject
            )

    def _review_locked(self, source_id: str, evidence_id: str, payload: dict, *,
                       actor_subject: str) -> tuple[dict, bool]:
        if not isinstance(payload, dict) or set(payload) != {
            "decision", "evidence_sha256", "reviewer_note", "confirm"
        }:
            raise ValueError("invalid_evidence_review_schema")
        if payload["confirm"] is not True:
            raise ValueError("explicit_review_confirmation_required")
        decision = payload["decision"]
        if decision not in ("VERIFIED", "REJECTED"):
            raise ValueError("invalid_evidence_review_decision")
        note = payload["reviewer_note"]
        if not isinstance(note, str) or not note.strip() or len(note) > 1000:
            raise ValueError("invalid_evidence_review_note")
        if not re.fullmatch(r"PE-[a-f0-9]{32}", evidence_id or ""):
            raise KeyError("unknown_evidence")
        if source_id not in {item.get("source_id") for item in self._intake().get("offers", [])}:
            raise KeyError("unknown_source_id")
        try:
            evidence = self.store.get("product_evidence_observation", evidence_id)
        except ValueError as exc:
            raise KeyError("unknown_evidence") from exc
        if evidence.get("source_id") != source_id:
            raise KeyError("unknown_evidence")
        expected_hash = evidence.get("payload_sha256")
        if not isinstance(expected_hash, str) or payload["evidence_sha256"] != expected_hash:
            raise ValueError("evidence_revision_conflict")
        current = next((item for item in self.list_for_source(source_id)
                        if item.get("evidence_id") == evidence_id), None)
        if current is None:
            raise KeyError("unknown_evidence")
        reviewer_ref = "owner:" + hashlib.sha256(actor_subject.encode("utf-8")).hexdigest()[:20]
        review_id = "PR-" + hashlib.sha256(
            (evidence_id + "\0" + expected_hash).encode("utf-8")
        ).hexdigest()[:32]
        # Resolve an exact replay before evaluating current freshness. A replay
        # returns the immutable historical decision; it never creates a new
        # approval and remains available after the evidence expires.
        try:
            existing = self.store.get("product_evidence_review", review_id)
        except ValueError:
            existing = None
        if existing is not None:
            comparable = {key: value for key, value in existing.items()
                          if key not in ("id", "version", "reviewed_at")}
            expected = {
                "review_id": review_id,
                "source_id": source_id,
                "evidence_id": evidence_id,
                "evidence_sha256": expected_hash,
                "decision": decision,
                "reviewer_ref": reviewer_ref,
                "reviewer_note": note.strip(),
                "catalog_promotion": False,
            }
            if comparable != expected:
                raise ValueError("evidence_review_immutable")
            return existing, True
        # Rejection is an auditable human decision about unusable evidence.
        # Freshness/conflict restrictions apply only when asserting that evidence
        # is valid; they must never prevent an owner from explicitly rejecting it.
        if decision == "VERIFIED":
            now = datetime.now(timezone.utc)
            observed_at = _timestamp(current.get("observed_at"))
            if observed_at > now:
                raise ValueError("future_evidence_cannot_be_verified")
            if current.get("freshness_status") == "STALE":
                raise ValueError("stale_evidence_cannot_be_verified")
            if current.get("freshness_status") != "CURRENT":
                raise ValueError("unknown_evidence_freshness_cannot_be_verified")
            if current.get("conflict_status") == "CONFLICT":
                raise ValueError("conflicting_evidence_cannot_be_verified")
            if current.get("conflict_status") != "NO_CONFLICT_DETECTED":
                raise ValueError("unknown_evidence_conflict_state_cannot_be_verified")
        clean = {
            "review_id": review_id,
            "source_id": source_id,
            "evidence_id": evidence_id,
            "evidence_sha256": expected_hash,
            "decision": decision,
            "reviewer_ref": reviewer_ref,
            "reviewer_note": note.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "catalog_promotion": False,
        }
        try:
            return self.store.put(
                "product_evidence_review", review_id, clean, 0, actor=reviewer_ref
            ), False
        except ValueError:
            existing = self.store.get("product_evidence_review", review_id)
            comparable = {key: value for key, value in existing.items()
                          if key not in ("id", "version", "reviewed_at")}
            expected = {key: value for key, value in clean.items() if key != "reviewed_at"}
            if comparable != expected:
                raise ValueError("evidence_review_immutable")
            return existing, True

    def list_for_source(self, source_id: str) -> list[dict]:
        intake = self._intake()
        if source_id not in {item.get("source_id") for item in intake.get("offers", [])}:
            raise KeyError("unknown_source_id")
        rows = [
            item for item in self.store.list("product_evidence_observation")
            if item.get("source_id") == source_id
        ]
        # Expired observations remain in the audit ledger, but must not
        # permanently conflict with a newer, currently valid commercial fact.
        # Only observations whose validity window is active participate in the
        # current conflict set; overlapping active facts still fail closed.
        now = datetime.now(timezone.utc)
        reviews = {
            item.get("evidence_id"): item
            for item in self.store.list("product_evidence_review")
            if item.get("source_id") == source_id
        }
        by_field: dict[str, set[str]] = {}
        for item in rows:
            if _timestamp(item["valid_until"]) <= now:
                continue
            review = reviews.get(item["evidence_id"])
            # A hash-bound owner rejection resolves this observation as unusable.
            # Keep it in the immutable audit ledger, but do not let it poison the
            # conflict set for a subsequently submitted replacement fact.
            rejected = (
                review is not None
                and review.get("decision") == "REJECTED"
                and review.get("evidence_sha256") == item.get("payload_sha256")
            )
            if rejected:
                continue
            fact_hash = hashlib.sha256(item["fact"].strip().casefold().encode("utf-8")).hexdigest()
            by_field.setdefault(item["field_name"], set()).add(fact_hash)
        for item in rows:
            stale = _timestamp(item["valid_until"]) <= now
            review = reviews.get(item["evidence_id"])
            conflict = len(by_field.get(item["field_name"], set())) > 1
            item["freshness_status"] = "STALE" if stale else "CURRENT"
            item["conflict_status"] = "CONFLICT" if conflict else "NO_CONFLICT_DETECTED"
            item["review"] = review
            item["verification_status"] = (
                review["decision"] if review and review.get("evidence_sha256") == item.get("payload_sha256")
                else "SUBMITTED_UNVERIFIED"
            )
        return sorted(rows, key=lambda item: (item["field_name"], item["observed_at"], item["evidence_id"]))
