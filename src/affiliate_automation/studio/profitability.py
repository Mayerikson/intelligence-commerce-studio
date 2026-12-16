"""Evidence-conscious affiliate contribution estimates; never realized income."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

VERSION = "affiliate-contribution-v2"
# Inputs are owner-entered deductions; zero must be explicit in the scenario form.
COST_FIELDS = ("production_cost_cents", "promotion_cost_cents", "marketplace_fee_cents", "payment_processing_cost_cents", "shipping_cost_cents", "return_reserve_cents", "tax_cost_cents", "other_operating_cost_cents")


def _whole_cents(value, field: str) -> int:
    if type(value) is not int or value < 0 or value > 100_000_000_00:
        raise ValueError(f"{field}_must_be_nonnegative_integer_cents")
    return value


def _basis_points(value, field: str) -> int:
    if type(value) is not int or not 0 <= value <= 10_000:
        raise ValueError(f"{field}_must_be_integer_basis_points_0_to_10000")
    return value


def calculate_affiliate_contribution(data: dict) -> dict:
    """Calculate a scenario from explicitly supplied inputs, using integer BRL cents.

    Every deduction is an explicit owner-supplied scenario input. Zero is a
    stated zero, not a missing value. This is not a payout forecast: it excludes
    unprovided platform rules, realized refunds, chargebacks and payment timing.
    """
    if not isinstance(data, dict):
        raise ValueError("profitability_input_must_be_object")
    sale_price = _whole_cents(data.get("sale_price_cents"), "sale_price_cents")
    if sale_price == 0:
        raise ValueError("sale_price_must_be_positive")
    commission_bps = _basis_points(data.get("commission_rate_bps"), "commission_rate_bps")
    costs = {field: _whole_cents(data.get(field), field) for field in COST_FIELDS}
    commission = int((Decimal(sale_price) * Decimal(commission_bps) / Decimal(10_000))
                     .quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    total_costs = sum(costs.values())
    contribution = commission - total_costs
    margin = None if commission == 0 else float(
        (Decimal(contribution) * Decimal(100) / Decimal(commission))
        .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    )
    return {
        "version": VERSION,
        "currency": "BRL",
        "basis": "scenario_estimate",
        "sale_price_cents": sale_price,
        "commission_rate_bps": commission_bps,
        "estimated_gross_commission_cents": commission,
        "costs_cents": costs,
        "cost_categories": {
            "production": costs["production_cost_cents"],
            "promotion": costs["promotion_cost_cents"],
            "marketplace_fee": costs["marketplace_fee_cents"],
            "payment_processing": costs["payment_processing_cost_cents"],
            "shipping": costs["shipping_cost_cents"],
            "return_reserve": costs["return_reserve_cents"],
            "tax": costs["tax_cost_cents"],
            "other_operating": costs["other_operating_cost_cents"],
        },
        "estimated_operating_costs_cents": total_costs,
        "estimated_net_contribution_cents": contribution,
        "estimated_contribution_margin_percent": margin,
        "actual_payout": False,
        "independently_verified": False,
        "excluded_factors": [
            "marketplace eligibility and commission adjustments",
            "realized refunds, cancellations and chargebacks (only a reserve is modeled)",
            "tax treatment beyond the owner-entered tax estimate",
            "payment timing and settlement status",
            "marketplace and payment fees not explicitly entered",
            "shipping costs not explicitly entered",
        ],
        "caveat": "Scenario estimate from owner-supplied inputs; not realized income or a guaranteed payout.",
    }
