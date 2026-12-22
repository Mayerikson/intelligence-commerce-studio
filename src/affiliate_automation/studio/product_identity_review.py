"""Conservative read-only identity hints; never establish product equivalence."""
import unicodedata
from collections import defaultdict


def normalized_name(value):
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def identity_review(products):
    """Group exact normalized names within a category for owner review only."""
    groups = defaultdict(list)
    for product in products:
        name = normalized_name(product.get("name"))
        category = product.get("category")
        if name and isinstance(category, str) and category and product.get("id"):
            groups[(category, name)].append(product)
    candidates = []
    for (category, name), rows in sorted(groups.items()):
        ids = sorted({row["id"] for row in rows})
        if len(ids) > 1:
            candidates.append(dict(category=category, normalized_name=name,
                                   product_ids=ids, reason="NORMALIZED_NAME_COLLISION",
                                   equivalence="UNKNOWN", requires_owner_review=True))
    return dict(policy_version="product-identity-review-v1", candidates=candidates,
                automatic_merge=False)


def canonical_gtin(value):
    """Validate GTIN-8/12/13/14 and return its zero-padded 14-digit form.

    A valid checksum is not evidence of assignment or product equivalence.
    """
    if not isinstance(value, str) or len(value) not in (8, 12, 13, 14):
        raise ValueError("invalid_gtin")
    if not value.isascii() or not value.isdigit() or not any(c != "0" for c in value):
        raise ValueError("invalid_gtin")
    total = sum(int(digit) * (3 if index % 2 == 0 else 1)
                for index, digit in enumerate(reversed(value[:-1])))
    if (10 - total % 10) % 10 != int(value[-1]):
        raise ValueError("invalid_gtin_checksum")
    return value.zfill(14)


VARIANT_FIELDS = ("brand", "manufacturer", "mpn", "capacity", "dimensions",
                  "voltage", "pack_quantity", "size", "color")


def compare_variants(left, right):
    """Compare supplied textual attributes, not independently verified facts.

    Missing values stay unknown; no unit conversion or fuzzy equivalence.
    """
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError("invalid_variant_attributes")
    if set(left).difference(VARIANT_FIELDS) or set(right).difference(VARIANT_FIELDS):
        raise ValueError("unknown_variant_attribute")
    matching, different, unknown = [], [], []
    for field in VARIANT_FIELDS:
        values = (left.get(field), right.get(field))
        if any(v is not None and (not isinstance(v, str) or len(v) > 200)
               for v in values):
            raise ValueError("invalid_variant_value")
        a, b = (normalized_name(v) for v in values)
        if not a or not b:
            unknown.append(field)
        elif a == b:
            matching.append(field)
        else:
            different.append(field)
    return dict(matching=matching, different=different, unknown=unknown,
                status="REVIEW_DIFFERENCES" if different else "INSUFFICIENT_PROOF",
                equivalence="UNKNOWN", automatic_merge=False)


def link_identity_observation(store, observation, as_of):
    """Link a supplied literal to current evidence, without verifying identity."""
    from .research.evidence import resolve, verify_source_metadata
    from .commission_conditions import _time

    if not isinstance(observation, dict) or set(observation) != {"field", "value", "reference"}:
        raise ValueError("invalid_identity_observation")
    field, value, ref = (observation[k] for k in ("field", "value", "reference"))
    if field not in ("gtin", *VARIANT_FIELDS):
        raise ValueError("invalid_identity_field")
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError("invalid_identity_value")
    normalized = canonical_gtin(value) if field == "gtin" else normalized_name(value)
    if not isinstance(ref, dict) or set(ref) != {"kind", "id", "version", "hash"} or ref.get("kind") != "research_evidence":
        raise ValueError("invalid_identity_reference")
    instant = _time(as_of)
    evidence = resolve(store, ref)
    source = resolve(store, dict(kind="research_source", id=evidence["source_id"],
                                 version=evidence["source_version"], hash=evidence["source_hash"]))
    verify_source_metadata(evidence, source)
    for record in (evidence, source):
        if (record.get("conflict") or _time(record["observed_at"]) > instant
                or not record.get("valid_until") or instant >= _time(record["valid_until"])):
            raise ValueError("identity_evidence_not_current")
    if value not in evidence["text"]:
        raise ValueError("identity_literal_not_in_evidence")
    return dict(field=field, value=value, normalized_value=normalized,
                evidence_ref=dict(ref), source_url=source["url"],
                identity_verified=False, automatic_merge=False)
