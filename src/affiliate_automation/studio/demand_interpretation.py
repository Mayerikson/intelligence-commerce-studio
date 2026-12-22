"""Pure interpretation of reported demand indicators; no scoring or verification."""
from datetime import datetime

KINDS = {"search_interest", "cumulative_sales", "commercial_rank", "period_sales"}

def _time(value):
    if not isinstance(value, str):
        raise ValueError("demand_timestamp_required")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("demand_timezone_required")
    return result

def interpret_indicator(kind, value, *, observed_at, period_start=None, period_end=None):
    """Classify a reported metric, never establish its source or commercial truth."""
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("demand_unknown_kind")
    observed = _time(observed_at)
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError("demand_invalid_value")
    if kind == "commercial_rank" and value == 0:
        raise ValueError("demand_invalid_rank")
    if kind == "period_sales":
        start, end = _time(period_start), _time(period_end)
        if not start < end <= observed:
            raise ValueError("demand_invalid_period")
    elif period_start is not None or period_end is not None:
        raise ValueError("demand_unexpected_period")
    return {
        "kind": kind, "reported_value": value,
        "observed_at": observed.isoformat(),
        "period_start": start.isoformat() if kind == "period_sales" else None,
        "period_end": end.isoformat() if kind == "period_sales" else None,
        "reported_period_sales": value if kind == "period_sales" else None,
        "verified_period_sales": None,
        "verification_status": "UNVERIFIED",
        "ranking_eligible": False,
    }


def review_offer_indicator(store, *, offer_id, offer_version, evidence_ref,
                           kind, value, quote, as_of, period_start=None, period_end=None):
    """Read-only provenance association, not semantic verification."""
    from .research.evidence import resolve, verify_source_metadata
    if type(offer_version) is not int or offer_version < 1:
        raise ValueError("demand_invalid_offer_version")
    offer = store.get("offer", offer_id)
    if offer["version"] != offer_version:
        raise ValueError("demand_stale_offer")
    if (not isinstance(evidence_ref, dict)
            or set(evidence_ref) != {"kind", "id", "version", "hash"}
            or evidence_ref["kind"] != "research_evidence"
            or type(evidence_ref["version"]) is not int):
        raise ValueError("demand_invalid_reference")
    evidence = resolve(store, evidence_ref)
    source = resolve(store, {"kind": "research_source", "id": evidence["source_id"],
                             "version": evidence["source_version"], "hash": evidence["source_hash"]})
    verify_source_metadata(evidence, source)
    if source["marketplace"] != offer["marketplace"] or source["url"] != offer["url"]:
        raise ValueError("demand_offer_source_mismatch")
    current = _time(as_of)
    if (evidence.get("conflict") or not evidence.get("valid_until")
            or _time(evidence["observed_at"]) > current
            or current >= _time(evidence["valid_until"])):
        raise ValueError("demand_evidence_not_current")
    if not isinstance(quote, str) or not quote.strip() or len(quote) > 1000 or quote not in evidence["text"]:
        raise ValueError("demand_quote_missing")
    result = interpret_indicator(kind, value, observed_at=evidence["observed_at"],
                                 period_start=period_start, period_end=period_end)
    return result | {"offer_id": offer_id, "offer_version": offer_version,
                     "product_id": offer["product_id"], "evidence_ref": dict(evidence_ref),
                     "source_url": source["url"], "quote": quote,
                     "semantic_verification": False}
