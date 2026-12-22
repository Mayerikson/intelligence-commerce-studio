"""Explicit hypothetical commission scenarios; never selects a commercial rate."""
from .profitability import calculate_affiliate_contribution, COST_FIELDS


def compare_commission_scenarios(base, scenarios):
    """Compare owner-supplied rates without inferring eligibility or stacking."""
    if not isinstance(base, dict) or set(base) != {"sale_price_cents", *COST_FIELDS}:
        raise ValueError("commission_invalid_base")
    if not isinstance(scenarios, list) or not 1 <= len(scenarios) <= 20:
        raise ValueError("commission_invalid_scenarios")
    results = []
    seen = set()
    for scenario in scenarios:
        if not isinstance(scenario, dict) or set(scenario) != {
            "label", "commission_rate_bps", "condition", "source_ref"
        }:
            raise ValueError("commission_invalid_scenario")
        for key in ("label", "condition", "source_ref"):
            value = scenario[key]
            if not isinstance(value, str) or not 1 <= len(value.strip()) <= 500:
                raise ValueError("commission_invalid_metadata")
        label = scenario["label"].strip()
        if label.casefold() in seen:
            raise ValueError("commission_duplicate_scenario")
        seen.add(label.casefold())
        estimate = calculate_affiliate_contribution(
            dict(base, commission_rate_bps=scenario["commission_rate_bps"]))
        results.append({"label": label, "condition": scenario["condition"].strip(),
                        "source_ref": scenario["source_ref"].strip(),
                        "eligibility": "UNKNOWN", "estimate": estimate})
    return {"schema_version": "ics.commission-scenarios.v1",
            "scenarios": results, "selected_rate": None,
            "commercial_approval": False, "actual_payout": False}
