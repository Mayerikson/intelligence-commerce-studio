"""Fail-closed free-tier provider eligibility and internal quota ceilings.

This module does not discover or assume provider quotas. Plans must be explicitly
verified and supplied by the operator/configuration layer. Unknown or stale plans
are ineligible. It is deliberately transport- and business-domain-neutral.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime, timezone
from math import floor
from typing import Iterable
from urllib.parse import urlsplit
from uuid import uuid4

from .runtime import Budget, LLMError, Runtime, canonical


class FreeTierPolicyError(ValueError):
    """A provider cannot be used under the zero-incremental-cost policy."""


@dataclass(frozen=True)
class FreeTierPlan:
    provider: str
    model: str
    billing_mode: str
    verified_on: date
    evidence_url: str
    evidence_kind: str
    account_region: str
    eligibility_verified: bool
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
        evidence = urlsplit(self.evidence_url) if isinstance(self.evidence_url, str) else None
        if (evidence is None or evidence.scheme != "https" or not evidence.hostname
                or evidence.username or evidence.password or evidence.port not in (None, 443)
                or self.evidence_kind not in {
                    "official_pricing", "official_limits", "official_account_dashboard"
                }
                or not isinstance(self.account_region, str) or not self.account_region.strip()
                or self.eligibility_verified is not True):
            raise FreeTierPolicyError("official_provider_evidence_required")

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
            if getattr(adapter, "available", True) is not True:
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



class PreDispatchCapacityError(FreeTierPolicyError):
    """Raised only when quota/capacity rejection is proven to precede network dispatch."""


class NoFreeCapacityError(FreeTierPolicyError):
    """No verified free provider can accept the task; caller must defer it."""


class FreeTierOrchestrator:
    """Conservative ordered dispatcher; ambiguous failures are never failed over.

    The injected dispatch callback MUST reserve quota atomically before any
    network operation and raise PreDispatchCapacityError only when it can
    prove no provider request was sent. Every other exception is propagated.
    This contract intentionally does not implement provider-specific transports.
    """

    def __init__(self, registry: FreeTierRegistry, adapters: dict[str, object],
                 usage_loader):
        if not callable(usage_loader):
            raise FreeTierPolicyError("usage_loader_required")
        self.registry = registry
        self.adapters = dict(adapters)
        self.usage_loader = usage_loader

    def execute(self, messages, *, dispatch, today=None):
        if not callable(dispatch):
            raise FreeTierPolicyError("dispatch_callback_required")
        usage = self.usage_loader()
        if not isinstance(usage, dict):
            raise NoFreeCapacityError("quota_usage_unknown")
        candidates = self.registry.eligible(self.adapters, usage, today=today)
        if not candidates:
            raise NoFreeCapacityError("no_verified_free_capacity")
        rejected = []
        while candidates:
            candidate = candidates[0]
            try:
                return dispatch(candidate.adapter, messages)
            except PreDispatchCapacityError:
                rejected.append(candidate.plan.provider)
                # Re-read authoritative usage before considering another route.
                usage = self.usage_loader()
                if not isinstance(usage, dict):
                    raise NoFreeCapacityError("quota_usage_unknown") from None
                candidates = [
                    item for item in self.registry.eligible(
                        self.adapters, usage, today=today
                    )
                    if item.plan.provider not in rejected
                ]
        raise NoFreeCapacityError("no_verified_free_capacity")



class FreeTierPersistentRuntime:
    """Connect the conservative dispatcher to the existing durable ICS ledger.

    Provider-specific reservations are committed before network dispatch. Only
    an atomic pre-dispatch quota rejection can advance to another provider.
    Prompts are never written to the ledger or deferred-task metadata.
    """

    def __init__(self, registry, adapters, ledger, limits, *, project="ics",
                 purpose="inference", namespace="public", config_version="1",
                 max_tokens=1200, model_daily_calls=None):
        from .persistence import Limits, label

        if not isinstance(limits, Limits):
            raise FreeTierPolicyError("invalid_ledger_limits")
        for value in (project, purpose, namespace, config_version):
            label(value)
        if type(max_tokens) is not int or not 1 <= max_tokens <= 2000:
            raise FreeTierPolicyError("invalid_execution_limits")
        if not adapters or any(getattr(item, "zero_cost", None) is not True
                               for item in adapters.values()):
            raise FreeTierPolicyError("paid_provider_denied")
        self.registry = registry
        self.adapters = dict(adapters)
        self.plan_by_provider = {plan.provider: plan for plan in registry.plans}
        self.ledger = ledger
        self.limits = limits
        self.project, self.purpose = project, purpose
        self.namespace, self.config_version = namespace, config_version
        self.max_tokens = max_tokens
        self.model_daily_calls = dict(model_daily_calls or {})
        if any(type(value) is not int or value < 0 for value in self.model_daily_calls.values()):
            raise FreeTierPolicyError("invalid_model_limits")

    def _usage(self):
        try:
            rows = self.ledger.history(self.project)
        except Exception:
            raise NoFreeCapacityError("quota_usage_unknown") from None
        today = datetime.now(timezone.utc).date().isoformat()
        usage = {name: {"calls": 0, "tokens_est": 0} for name in self.adapters}
        for row in rows:
            if row.get("day") != today:
                continue
            provider = row.get("provider")
            if provider not in usage:
                continue
            usage[provider]["calls"] += row.get("calls", 0)
            usage[provider]["tokens_est"] += row.get("tokens_est", 0)
        return usage

    def complete(self, messages, *, operation_id=None, json_mode=False,
                 cache_allowed=False):
        from .persistence import Limits, label

        operation_id = operation_id or uuid4().hex
        label(operation_id)
        if type(json_mode) is not bool or type(cache_allowed) is not bool:
            raise FreeTierPolicyError("invalid_execution_flags")
        if (not isinstance(messages, list) or len(messages) > 20
                or any(not isinstance(item, dict) or set(item) != {"role", "content"}
                       or item["role"] not in ("system", "user", "assistant")
                       or not isinstance(item["content"], str) for item in messages)):
            raise LLMError("invalid_messages")
        serialized = canonical(messages)
        if len(serialized.encode()) > 24000:
            raise LLMError("input_too_large")
        input_hash = hashlib.sha256(serialized.encode()).hexdigest()

        def dispatch(provider, request_messages):
            plan = self.plan_by_provider[provider.name]
            runtime = Runtime(
                [provider], project=self.project, purpose=self.purpose,
                budget=Budget(max_calls=1, max_tokens_est=26000, max_seconds=15),
                max_tokens=self.max_tokens, max_cache_entries=0,
            )
            cache_key = hashlib.sha256(canonical([
                self.project, self.purpose, self.namespace, self.config_version,
                provider.name, getattr(provider, "cache_identity", provider.name),
                provider.model, self.max_tokens, json_mode, input_hash,
            ]).encode()).hexdigest()
            self.ledger.check_operation(
                self.project, self.purpose, provider.name, operation_id, cache_key
            )
            token_est = len(serialized.encode()) + self.max_tokens
            provider_limits = Limits(
                daily_calls=min(self.limits.daily_calls, plan.internal_call_ceiling()),
                purpose_calls=self.limits.purpose_calls,
                model_calls=self.model_daily_calls.get(provider.model, self.limits.model_calls),
                daily_tokens=self.limits.daily_tokens,
                provider_daily_tokens=plan.internal_token_ceiling(),
            )
            try:
                reservation = self.ledger.reserve(
                    project=self.project, purpose=self.purpose,
                    provider=provider.name, model=provider.model,
                    run_id=runtime.run_id, operation_id=operation_id,
                    request_hash=cache_key, tokens_est=token_est,
                    limits=provider_limits, key=cache_key if cache_allowed else None,
                )
            except LLMError as exc:
                if str(exc) in ("daily_call_limit", "provider_daily_token_limit"):
                    raise PreDispatchCapacityError(
                        "quota_rejected_before_dispatch"
                    ) from None
                raise
            if reservation["status"] == "CACHE":
                cached = dict(reservation["result"])
                cached["transport_calls"] = 0
                return cached
            if reservation["status"] != "NEW":
                raise LLMError("operation_" + reservation["status"].lower())

            try:
                result = runtime.complete(request_messages, json_mode=json_mode)
            except BaseException:
                state = "FAILED" if any(
                    event.get("status") == "invalid_json" for event in runtime.events
                ) else "UNKNOWN"
                self.ledger.finish(reservation["id"], state)
                raise

            usage = result.get("usage", {})
            no_echo = not any(
                item["content"] and item["content"] in result["text"]
                for item in request_messages
            )
            self.ledger.finish(
                reservation["id"], "COMPLETED",
                tokens_actual=usage.get("total_tokens"),
                result=result if cache_allowed and no_echo else None,
                cache=(cache_key, self.namespace, self.config_version)
                if cache_allowed else None,
            )
            result["transport_calls"] = runtime.budget.calls
            return result

        orchestrator = FreeTierOrchestrator(
            self.registry, self.adapters, self._usage
        )
        return orchestrator.execute(messages, dispatch=dispatch)
