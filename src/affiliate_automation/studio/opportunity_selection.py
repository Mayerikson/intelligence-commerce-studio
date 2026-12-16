"""Deterministic opportunity shortlist over persisted, evidence-backed offers.

This is a review queue, not a sales forecast or an autonomous product approval.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


_ALLOWED_CLASSIFICATIONS = {"oportunidade prioritária", "oportunidade para teste"}


def _aware_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _money(value: Any) -> Decimal | None:
    if type(value) not in (int, float, Decimal):
        return None
    try:
        amount = Decimal(str(value))
    except Exception:
        return None
    if not amount.is_finite() or amount < 0:
        return None
    return amount


def _candidate_evidence_dates(row: dict[str, Any]) -> tuple[list[datetime], list[str]]:
    dates: list[datetime] = []
    errors: list[str] = []
    for scope in ("product", "offer"):
        evidence = (row.get(scope) or {}).get("evidence") or []
        if not evidence:
            errors.append(f"{scope.upper()}_EVIDENCE_MISSING")
            continue
        for index, item in enumerate(evidence):
            stamp = _aware_timestamp((item or {}).get("observed_at"))
            if stamp is None:
                errors.append(f"{scope.upper()}_EVIDENCE_TIMESTAMP_INVALID_{index + 1}")
            else:
                dates.append(stamp)

    score = row.get("commercial_score") or {}
    criteria = score.get("criteria") or {}
    if not score.get("complete") or len(criteria) != 6:
        errors.append("COMMERCIAL_SCORE_INCOMPLETE")
    for name, item in criteria.items():
        if not isinstance(item, dict) or item.get("value") is None:
            errors.append(f"SCORE_CRITERION_UNKNOWN_{name.upper()}")
            continue
        stamp = _aware_timestamp(item.get("observed_at"))
        if stamp is None:
            errors.append(f"SCORE_CRITERION_TIMESTAMP_INVALID_{name.upper()}")
        else:
            dates.append(stamp)
        if not item.get("source") or not item.get("reason"):
            errors.append(f"SCORE_CRITERION_PROVENANCE_MISSING_{name.upper()}")
    return dates, errors


def _evaluate(row: dict[str, Any], *, as_of: datetime,
              freshness_window: timedelta) -> dict[str, Any]:
    product = row.get("product") or {}
    offer = row.get("offer") or {}
    score = row.get("commercial_score") or {}
    blockers: list[str] = []

    if product.get("status") == "rejected":
        blockers.append("PRODUCT_REJECTED")
    if product.get("status") not in ("candidate", "approved", "rejected"):
        blockers.append("PRODUCT_STATUS_UNKNOWN")
    if row.get("available") is not True:
        blockers.append("AVAILABILITY_NOT_CONFIRMED")
    price = _money(row.get("price"))
    commission = _money(row.get("commission_percent"))
    if price is None:
        blockers.append("PRICE_UNKNOWN")
    elif price <= 0:
        blockers.append("PRICE_NOT_POSITIVE")
    if commission is None or commission > 100:
        blockers.append("COMMISSION_UNKNOWN_OR_INVALID")
    elif commission <= 0:
        blockers.append("COMMISSION_NOT_POSITIVE")
    points = _money(score.get("points"))
    if points is None or points > 100:
        blockers.append("COMMERCIAL_SCORE_UNKNOWN_OR_INVALID")
    if score.get("classification") not in _ALLOWED_CLASSIFICATIONS:
        blockers.append("CLASSIFICATION_NOT_SHORTLISTABLE")
    pi = row.get("product_intelligence_assessment")
    pi_score = None
    if not isinstance(pi, dict):
        blockers.append("PRODUCT_INTELLIGENCE_MISSING")
    else:
        pi_result = pi.get("assessment") or {}
        if pi.get("stale") is True:
            blockers.append("PRODUCT_INTELLIGENCE_STALE")
        if pi.get("product_version") != product.get("version") or pi.get("offer_version") != offer.get("version"):
            blockers.append("PRODUCT_INTELLIGENCE_VERSION_MISMATCH")
        if pi_result.get("decision") != "shortlist":
            blockers.append("PRODUCT_INTELLIGENCE_NOT_SHORTLISTED")
        raw_pi_score = pi_result.get("score")
        try:
            pi_score = (Decimal(str(raw_pi_score))
                        if type(raw_pi_score) in (str, int, float, Decimal) else None)
        except Exception:
            pi_score = None
        if pi_score is None or not pi_score.is_finite() or not Decimal("0") <= pi_score <= Decimal("5"):
            blockers.append("PRODUCT_INTELLIGENCE_SCORE_UNKNOWN_OR_INVALID")
            pi_score = None
        if pi.get("requires_owner_approval") is not True:
            blockers.append("PRODUCT_INTELLIGENCE_APPROVAL_POLICY_INVALID")

    dates, evidence_errors = _candidate_evidence_dates(row)
    blockers.extend(evidence_errors)
    oldest = min(dates) if dates else None
    newest = max(dates) if dates else None
    if dates and any(stamp > as_of for stamp in dates):
        blockers.append("EVIDENCE_FROM_FUTURE")
    if oldest is not None and as_of - oldest > freshness_window:
        blockers.append("EVIDENCE_STALE")

    estimated_commission = None
    if price is not None and commission is not None and commission <= 100:
        estimated_commission = (price * commission / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    return {
        "product_id": product.get("id"),
        "product_name": product.get("name"),
        "offer_id": offer.get("id"),
        "marketplace": offer.get("marketplace"),
        "classification": score.get("classification"),
        "commercial_score": score.get("points"),
        "product_intelligence_score": str(pi_score) if pi_score is not None else None,
        "product_intelligence_decision": ((pi.get("assessment") or {}).get("decision") if isinstance(pi, dict) else None),
        "coverage": score.get("coverage"),
        "price": str(price) if price is not None else None,
        "commission_percent": str(commission) if commission is not None else None,
        "estimated_gross_commission_per_approved_sale": (
            str(estimated_commission) if estimated_commission is not None else None
        ),
        "oldest_evidence_at": oldest.isoformat() if oldest else None,
        "newest_evidence_at": newest.isoformat() if newest else None,
        "blockers": tuple(sorted(set(blockers))),
        "eligible_for_owner_review": not blockers,
        "requires_owner_approval": True,
    }


def select_opportunities(rows: list[dict[str, Any]], *, as_of: datetime,
                         freshness_window_days: int, limit: int = 10) -> dict[str, Any]:
    """Return a reproducible shortlist and explicit exclusions without mutating data."""
    if not isinstance(as_of, datetime) or as_of.tzinfo is None:
        raise ValueError("as_of deve ser datetime com timezone")
    if type(freshness_window_days) is not int or not 1 <= freshness_window_days <= 365:
        raise ValueError("freshness_window_days deve ficar entre 1 e 365")
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("limit deve ficar entre 1 e 50")

    reference = as_of.astimezone(timezone.utc)
    freshness = timedelta(days=freshness_window_days)
    evaluated = [_evaluate(row, as_of=reference, freshness_window=freshness) for row in rows]
    eligible = [item for item in evaluated if item["eligible_for_owner_review"]]
    eligible.sort(key=lambda item: (
        0 if item["classification"] == "oportunidade prioritária" else 1,
        -Decimal(str(item["product_intelligence_score"])),
        -Decimal(str(item["commercial_score"])),
        -Decimal(item["estimated_gross_commission_per_approved_sale"]),
        item["oldest_evidence_at"],
        str(item["product_id"] or ""),
        str(item["offer_id"] or ""),
    ))
    ranked = []
    for position, item in enumerate(eligible[:limit], start=1):
        ranked.append(item | {"rank": position})
    excluded = [item for item in evaluated if not item["eligible_for_owner_review"]]
    excluded.sort(key=lambda item: (str(item["product_id"] or ""), str(item["offer_id"] or "")))
    return {
        "policy_version": "opportunity-shortlist-v1",
        "as_of": reference.isoformat(),
        "freshness_window_days": freshness_window_days,
        "ranked": ranked,
        "excluded": excluded,
        "candidate_count": len(rows),
        "eligible_count": len(eligible),
        "excluded_count": len(excluded),
        "caveat": (
            "Curadoria determinística baseada nos dados registrados; não prevê vendas, "
            "não confirma demanda e não aprova produtos ou publicações."
        ),
    }
