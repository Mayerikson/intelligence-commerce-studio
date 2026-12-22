"""Single-scope pilot economics; no attribution or settlement verification."""
from .profitability import _whole_cents


def pilot_economics(data):
    """Owner-reported totals for one compatible reporting scope, not a payout forecast."""
    fields = {"commission_pending_cents", "commission_approved_cents",
              "commission_paid_cents", "fixed_cost_cents", "variable_cost_cents",
              "orders_approved", "production_minutes"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("pilot_economics_invalid_fields")
    values = {key: None if data[key] is None else _whole_cents(data[key], key)
              for key in fields}
    fixed, variable = values["fixed_cost_cents"], values["variable_cost_cents"]
    paid = values["commission_paid_cents"]
    total = None if fixed is None or variable is None else fixed + variable
    net = None if total is None or paid is None else paid - total
    orders = values["orders_approved"]
    minutes = values["production_minutes"]
    return dict(values, currency="BRL", basis="owner_reported_scope",
                total_cost_cents=total, reported_cash_contribution_cents=net,
                cost_per_approved_order_cents=None if not orders or total is None else (total + orders // 2) // orders,
                reported_cash_contribution_per_hour_cents=None if not minutes or net is None else (net * 60 + minutes // 2) // minutes,
                independently_verified=False, ranking_eligible=False,
                scope_verified=False,
                caveat="Pending, approved and paid are not additive. Cash contribution is not accrued profit.")


def review_result_economics(store, *, result_id, result_version, fixed_cost_cents,
                            variable_cost_cents, production_minutes):
    """Use one stored report row; never aggregate overlapping report revisions."""
    if not isinstance(result_id, str) or not result_id.strip():
        raise ValueError("pilot_invalid_result_id")
    if type(result_version) is not int or result_version < 1:
        raise ValueError("pilot_invalid_result_version")
    with store.atomic():
        row = store.get("result", result_id)
        if row["version"] != result_version:
            raise ValueError("pilot_stale_result")
        metrics = row["metrics"]
        data = {key: metrics[key] for key in ("commission_pending_cents",
                "commission_approved_cents", "commission_paid_cents", "orders_approved")}
        data.update(fixed_cost_cents=fixed_cost_cents, variable_cost_cents=variable_cost_cents,
                    production_minutes=production_minutes)
        result = pilot_economics(data)
        return dict(result, result_id=row["id"], result_version=row["version"],
                    marketplace=row["marketplace"], report_id=row["report_id"],
                    row_id=row["row_id"], period=row["period"], source=row["source"],
                    attribution=row["attribution"], cost_scope_verified=False,
                    basis="stored_report_row_owner_costs")
