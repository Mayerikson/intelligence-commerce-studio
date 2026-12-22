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
