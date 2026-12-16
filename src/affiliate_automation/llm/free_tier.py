"""Fail-closed free-tier provider eligibility and internal quota ceilings.

This module does not discover or assume provider quotas. Plans must be explicitly
verified and supplied by the operator/configuration layer. Unknown or stale plans
are ineligible. It is deliberately transport- and business-domain-neutral.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from math import floor
from typing import Iterable


class FreeTierPolicyError(ValueError):
    """A provider cannot be used under the zero-incremental-cost policy."""


@dataclass(frozen=True)
class FreeTierPlan:
    provider: str
    model: str
    billing_mode: str
    verified_on: date
    max_daily_calls: int
    max_daily_tokens: int
    reserve_percent: int = 20
    priority: int = 100
    paid_fallbacks: bool = False

    def __post_init__(self) -> None:
        if not self.provider or not self.model:
            raise FreeTierPolicyError("provider_identity_required")
        if self.billing_mode != "free_tier":
            raise FreeTierPolicyError("paid_or_unknown_billing_denied")
        if self.paid_fallbacks is not False:
            raise FreeTierPolicyError("paid_fallback_denied")
        for value in (self.max_daily_calls, self.max_daily_tokens):
            if type(value) is not int or value < 0:
                raise FreeTierPolicyError("invalid_quota")
        if type(self.reserve_percent) is not int or not 1 <= self.reserve_percent <= 90:
            raise FreeTierPolicyError("invalid_safety_reserve")
        if type(self.priority) is not int or self.priority < 0:
            raise FreeTierPolicyError("invalid_priority")
        if not isinstance(self.verified_on, date):
            raise FreeTierPolicyError("verification_date_required")

    def internal_call_ceiling(self) -> int:
        return floor(self.max_daily_calls * (100 - self.reserve_percent) / 100)

    def internal_token_ceiling(self) -> int:
        return floor(self.max_daily_tokens * (100 - self.reserve_percent) / 100)


@dataclass(frozen=True)
class EligibleProvider:
    plan: FreeTierPlan
    adapter: object
    remaining_calls: int
    remaining_tokens: int


class FreeTierRegistry:
    """Resolve only fresh, explicitly verified, zero-price provider plans."""

    def __init__(self, plans: Iterable[FreeTierPlan], *, max_age_days: int = 7):
        if type(max_age_days) is not int or max_age_days < 1:
            raise FreeTierPolicyError("invalid_verification_age")
        self.max_age_days = max_age_days
        items = tuple(plans)
        if len({p.provider for p in items}) != len(items):
            raise FreeTierPolicyError("duplicate_provider")
        self.plans = items

    def eligible(
        self,
        adapters: dict[str, object],
        usage: dict[str, dict[str, int]],
        *,
        today: date | None = None,
    ) -> list[EligibleProvider]:
        current = today or datetime.now(timezone.utc).date()
        result: list[EligibleProvider] = []
        for plan in sorted(self.plans, key=lambda p: (p.priority, p.provider)):
            age = (current - plan.verified_on).days
            if age < 0 or age > self.max_age_days:
                continue
            adapter = adapters.get(plan.provider)
            if adapter is None:
                continue
            if getattr(adapter, "zero_cost", None) is not True:
                continue
            if getattr(adapter, "model", None) != plan.model:
                continue
            if getattr(adapter, "paid_fallbacks", False) is not False:
                continue
            # Missing provider counters mean usage is unknown, never zero.
            consumed = usage.get(plan.provider)
            if not isinstance(consumed, dict) or "calls" not in consumed or "tokens_est" not in consumed:
                continue
            calls = consumed["calls"]
            tokens = consumed["tokens_est"]
            if type(calls) is not int or type(tokens) is not int or calls < 0 or tokens < 0:
                continue
            remaining_calls = plan.internal_call_ceiling() - calls
            remaining_tokens = plan.internal_token_ceiling() - tokens
            if remaining_calls <= 0 or remaining_tokens <= 0:
                continue
            result.append(EligibleProvider(plan, adapter, remaining_calls, remaining_tokens))
        return result

    def select(self, adapters, usage, *, today=None) -> EligibleProvider:
        candidates = self.eligible(adapters, usage, today=today)
        if not candidates:
            raise FreeTierPolicyError("no_verified_free_capacity")
        return candidates[0]
