"""Read-only evidence linkage; provenance is not commercial verification."""
from .commission_conditions import match_commission_conditions, _time
from .commission_scenarios import compare_commission_scenarios
from .research.evidence import resolve
from .profitability import calculate_affiliate_contribution, COST_FIELDS


def evaluate_commission_evidence(store, base, rules, context, as_of, references):
    """Use existing revision resolver; never approve, select or stack rates."""
    if not isinstance(base, dict) or set(base) != {"sale_price_cents", *COST_FIELDS}:
        raise ValueError("commission_invalid_base")
    calculate_affiliate_contribution(dict(base, commission_rate_bps=0))
    if not isinstance(rules, list) or len(rules) > 20:
        raise ValueError("commission_invalid_scenarios")
    matched = match_commission_conditions(rules, context, as_of)
    if not isinstance(references, dict):
        raise ValueError("commission_invalid_references")
    scenarios, provenance, blocked = [], [], []
    instant = _time(as_of)
    for rule in matched["matches"]:
        key = rule["rule_id"]
        ref = references.get(rule["source_ref"])
        if not isinstance(ref, dict) or ref.get("kind") != "research_evidence" or set(ref) != {"kind", "id", "version", "hash"}:
            blocked.append({"rule_id": key, "reason": "EVIDENCE_MISSING"})
            continue
        try:
            evidence = resolve(store, ref)
            source = resolve(store, dict(kind="research_source", id=evidence["source_id"],
                             version=evidence["source_version"], hash=evidence["source_hash"]))
            if source["marketplace"] != context["marketplace"]:
                raise ValueError("commission_marketplace_mismatch")
            for record in (source, evidence):
                if (record.get("conflict") or _time(record["observed_at"]) > instant
                        or not record.get("valid_until")
                        or instant >= _time(record["valid_until"])):
                    raise ValueError("commission_evidence_not_current")
            if evidence["url"] != source["url"]:
                raise ValueError("commission_source_mismatch")
        except (ValueError, KeyError, TypeError):
            blocked.append({"rule_id": key, "reason": "EVIDENCE_INVALID"})
            continue
        provenance.append({"rule_id": key, "evidence_ref": dict(ref),
                           "source_url": source["url"], "rate_verified": False})
        scenarios.append(dict(label=key, commission_rate_bps=rule["commission_rate_bps"],
                              condition="Hypothetical rate; source linked, rate not verified",
                              source_ref=rule["source_ref"]))
    comparison = compare_commission_scenarios(base, scenarios) if scenarios else None
    return {"matching": matched, "provenance": provenance, "blocked": blocked,
            "comparison": comparison, "commercial_approval": False, "selected_rate": None}
