"""Pure conditional rate matching; no evidence verification or commercial approval."""
from datetime import datetime
from .profitability import _basis_points

DIMENSIONS = ("marketplace", "category", "buyer_profile", "campaign")


def _time(value):
    if not isinstance(value, str):
        raise ValueError("commission_invalid_time")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("commission_timezone_required")
    return parsed


def match_commission_conditions(rules, context, as_of):
    """Return matching hypothetical rules, never pick or stack rates.

    None in a rule means unrestricted; None in context means unknown.
    Validity is a half-open interval [valid_from, valid_until).
    """
    instant = _time(as_of)
    if not isinstance(context, dict) or set(context) != set(DIMENSIONS):
        raise ValueError("commission_invalid_context")
    if any(v is not None and (not isinstance(v, str) or not v.strip()) for v in context.values()):
        raise ValueError("commission_invalid_context")
    if not isinstance(rules, list) or len(rules) > 100:
        raise ValueError("commission_invalid_rules")
    matches, unresolved, excluded = [], [], []
    seen = set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {
            "rule_id", "conditions", "valid_from", "valid_until", "source_ref", "commission_rate_bps"
        }:
            raise ValueError("commission_invalid_rule")
        key = rule["rule_id"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("commission_invalid_rule_id")
        seen.add(key)
        source = rule["source_ref"]
        if not isinstance(source, str) or not source.strip():
            raise ValueError("commission_source_required")
        _basis_points(rule["commission_rate_bps"], "commission_rate_bps")
        conditions = rule["conditions"]
        if not isinstance(conditions, dict) or set(conditions) != set(DIMENSIONS):
            raise ValueError("commission_invalid_conditions")
        if any(v is not None and (not isinstance(v, str) or not v.strip()) for v in conditions.values()):
            raise ValueError("commission_invalid_conditions")
        if conditions["marketplace"] is None:
            raise ValueError("commission_marketplace_required")
        start, end = _time(rule["valid_from"]), _time(rule["valid_until"])
        if start >= end:
            raise ValueError("commission_invalid_interval")
        if not start <= instant < end:
            excluded.append({"rule_id": key, "reason": "OUTSIDE_VALIDITY"})
        elif any(v is not None and context[d] is not None and context[d] != v for d, v in conditions.items()):
            excluded.append({"rule_id": key, "reason": "CONDITION_MISMATCH"})
        elif any(v is not None and context[d] is None for d, v in conditions.items()):
            unresolved.append(key)
        else:
            matches.append({"rule_id": key, "commission_rate_bps": rule["commission_rate_bps"],
                            "source_ref": source, "evidence_verified": False})
    return {"matches": matches, "unresolved": unresolved, "excluded": excluded,
            "selected_rate": None, "commercial_approval": False,
            "eligibility": "UNKNOWN"}
