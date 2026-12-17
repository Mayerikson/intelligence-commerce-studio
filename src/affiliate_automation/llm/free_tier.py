"""Fail-closed free-tier provider eligibility and internal quota ceilings.

This module does not discover or assume provider quotas. Plans must be explicitly
verified and supplied by the operator/configuration layer. Unknown or stale plans
are ineligible. It is deliberately transport- and business-domain-neutral.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from math import floor
import re
from typing import Iterable
from urllib.parse import urlsplit
from uuid import uuid4

from .runtime import Budget, PreDispatchCapacityError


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
    provider_family: str | None = None

    def __post_init__(self) -> None:
        if (not isinstance(self.provider, str)
                or not re.fullmatch(r"[a-z0-9_-]{1,40}", self.provider)
                or not isinstance(self.model, str)
                or not self.model.endswith(":free") or len(self.model) > 120):
            raise FreeTierPolicyError("verified_free_model_required")
        if self.billing_mode != "free_tier":
            raise FreeTierPolicyError("paid_or_unknown_billing_denied")
        if self.paid_fallbacks is not False:
            raise FreeTierPolicyError("paid_fallback_denied")
        if self.provider_family is not None and (
                not isinstance(self.provider_family, str)
                or not re.fullmatch(r"[a-z0-9_-]{1,40}", self.provider_family)):
            raise FreeTierPolicyError("invalid_provider_family")
        for value in (self.max_daily_calls, self.max_daily_tokens):
            if type(value) is not int or value < 0:
                raise FreeTierPolicyError("invalid_quota")
        if type(self.reserve_percent) is not int or not 1 <= self.reserve_percent <= 90:
            raise FreeTierPolicyError("invalid_safety_reserve")
        if type(self.priority) is not int or self.priority < 0:
            raise FreeTierPolicyError("invalid_priority")
        if type(self.verified_on) is not date:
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
    """Select verified providers while reusing the existing PersistentRuntime and Ledger."""

    def __init__(self, registry, adapters, ledger, limits, *, project="ics",
                 purpose="inference", namespace="public", config_version="1",
                 max_tokens=1200, model_daily_calls=None, account_ids=None,
                 task_router=None):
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
        self.task_router = task_router
        if task_router is not None:
            from .task_router import TaskModelRouter
            if not isinstance(task_router, TaskModelRouter):
                raise FreeTierPolicyError("invalid_task_router")
        self.plan_by_provider = {plan.provider: plan for plan in registry.plans}
        for provider, adapter in self.adapters.items():
            if (provider in self.plan_by_provider
                    and getattr(adapter, "name", None) != provider):
                raise FreeTierPolicyError("provider_adapter_identity_mismatch")
        self.ledger = ledger
        self.limits = limits
        self.project, self.purpose = project, purpose
        self.namespace, self.config_version = namespace, config_version
        self.max_tokens = max_tokens
        self.model_daily_calls = dict(model_daily_calls or {})
        if any(type(value) is not int or value < 0 for value in self.model_daily_calls.values()):
            raise FreeTierPolicyError("invalid_model_limits")
        self.account_ids = dict(account_ids or {})
        if set(self.account_ids) - set(self.adapters):
            raise FreeTierPolicyError("unknown_account_route")
        for provider in self.adapters:
            self.account_ids.setdefault(provider, provider)
        if any(not isinstance(value, str)
               or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,160}", value)
               for value in self.account_ids.values()):
            raise FreeTierPolicyError("invalid_account_identity")
        self.account_call_ceilings = {}
        self.account_token_ceilings = {}
        for plan in registry.plans:
            if plan.provider not in self.adapters:
                continue
            account_id = self.account_ids[plan.provider]
            self.account_call_ceilings[account_id] = min(
                self.account_call_ceilings.get(account_id, plan.internal_call_ceiling()),
                plan.internal_call_ceiling(),
            )
            self.account_token_ceilings[account_id] = min(
                self.account_token_ceilings.get(account_id, plan.internal_token_ceiling()),
                plan.internal_token_ceiling(),
            )

    def _usage(self):
        usage_by_account = {}
        usage = {}
        for provider in self.adapters:
            account_id = self.account_ids[provider]
            if account_id not in usage_by_account:
                aliases = sorted(
                    name for name in self.adapters
                    if name in self.plan_by_provider
                    and self.account_ids[name] == account_id
                )
                snapshot = None
                try:
                    for alias in aliases:
                        candidate = self.ledger.account_usage(
                            account_id, self.project, provider=alias
                        )
                        if candidate.get("reconciled") is not True:
                            raise FreeTierPolicyError("account_usage_unreconciled")
                        if snapshot is not None and (
                            candidate.get("calls") != snapshot.get("calls")
                            or candidate.get("tokens_est") != snapshot.get("tokens_est")
                        ):
                            raise FreeTierPolicyError("account_usage_alias_mismatch")
                        snapshot = candidate
                    if snapshot is None:
                        raise FreeTierPolicyError("account_usage_unknown")
                    usage_by_account[account_id] = snapshot
                except Exception:
                    usage_by_account[account_id] = {
                        "calls": "unknown", "tokens_est": None
                    }
            snapshot = usage_by_account[account_id]
            usage[provider] = {
                "calls": snapshot.get("calls", "unknown"),
                "tokens_est": snapshot.get("tokens_est"),
            }
        return usage

    def complete(self, messages, *, operation_id=None, json_mode=False,
                 cache_allowed=False, task_request=None):
        from .persistence import Limits, PersistentRuntime

        operation_id = operation_id or uuid4().hex
        registry = self.registry
        adapters = self.adapters
        usage_loader = self._usage
        selected_model = None
        request_max_tokens = self.max_tokens
        if self.task_router is None:
            if task_request is not None:
                raise FreeTierPolicyError("task_router_not_configured")
        else:
            from .task_router import TaskRequest
            if not isinstance(task_request, TaskRequest):
                raise FreeTierPolicyError("task_request_required")
            if type(json_mode) is not bool:
                raise FreeTierPolicyError("invalid_json_mode")
            if task_request.max_output_tokens > self.max_tokens:
                raise FreeTierPolicyError("task_output_exceeds_runtime_limit")
            request_max_tokens = task_request.max_output_tokens
            if json_mode and not task_request.requires_json:
                from dataclasses import replace
                task_request = replace(task_request, requires_json=True)
            json_mode = json_mode or task_request.requires_json
            from datetime import datetime, timedelta, timezone
            from .task_router import AccountUsage, ModelUsage
            history = self.ledger.history(self.project)
            cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
            account_snapshots = {}
            model_snapshots = {}
            for model in self.task_router.models:
                account = self.task_router.accounts.get(model.account_id)
                if account is None:
                    continue
                if account.account_id not in account_snapshots:
                    try:
                        aliases = [
                            plan.provider for key, plan in self.plan_by_provider.items()
                            if self.account_ids.get(key) == account.account_id
                        ]
                        if not aliases:
                            continue
                        raw = None
                        for alias in sorted(set(aliases)):
                            candidate = self.ledger.account_usage(
                                account.account_id, self.project, provider=alias
                            )
                            if raw is not None and (
                                candidate.get("calls") != raw.get("calls")
                                or candidate.get("tokens_est") != raw.get("tokens_est")
                                or candidate.get("reconciled") != raw.get("reconciled")
                            ):
                                raise FreeTierPolicyError("account_usage_alias_mismatch")
                            raw = candidate
                        if raw.get("reconciled") is not True:
                            continue
                        account_snapshots[account.account_id] = AccountUsage(
                            raw["calls"], raw["tokens_est"]
                        )
                    except Exception:
                        continue
                matching = []
                timestamps_valid = True
                for row in history:
                    if (row.get("account_id") != account.account_id
                            or row.get("model") != model.model_id):
                        continue
                    try:
                        created = datetime.fromisoformat(row["created_at"])
                        if created.tzinfo is None:
                            raise ValueError("naive_ledger_timestamp")
                    except (KeyError, TypeError, ValueError):
                        timestamps_valid = False
                        break
                    if created.astimezone(timezone.utc) >= cutoff:
                        matching.append(row)
                if timestamps_valid:
                    model_snapshots[model.route_id] = ModelUsage(
                        sum(row.get("calls", 1) for row in matching),
                        sum(row.get("tokens_est", 0) for row in matching),
                    )
            decision = self.task_router.select(
                task_request, account_usage=account_snapshots,
                model_usage=model_snapshots,
            )
            selected_model = next(
                (item for item in self.task_router.models
                 if item.route_id == decision.route_id),
                None,
            )
            if (selected_model is None
                    or selected_model.account_id != decision.account_id
                    or selected_model.model_id != decision.model_id):
                raise FreeTierPolicyError("task_route_runtime_binding_mismatch")
            matches = [
                key for key, candidate in self.adapters.items()
                if candidate.model == decision.model_id
                and self.account_ids.get(key) == decision.account_id
                and key in self.plan_by_provider
            ]
            if len(matches) != 1:
                raise FreeTierPolicyError("task_route_runtime_binding_mismatch")
            provider_key = matches[0]
            adapter = self.adapters[provider_key]
            plan = self.plan_by_provider[provider_key]
            if (plan.provider_family != decision.provider
                    or getattr(adapter, "provider_family", None) != decision.provider
                    or getattr(adapter, "name", None) != plan.provider
                    or not adapter.model.endswith(":free")):
                raise FreeTierPolicyError("task_route_runtime_binding_mismatch")
            # Task-routed calls are pinned to the deterministic eligible route.
            # Ambiguous outcomes never replay; a proven pre-dispatch rejection defers
            # rather than silently changing the task's model-quality decision.
            registry = FreeTierRegistry([plan], max_age_days=self.registry.max_age_days)
            adapters = {provider_key: adapter}
            usage_loader = lambda: {
                provider_key: {
                    "calls": account_snapshots[decision.account_id].calls,
                    "tokens_est": account_snapshots[decision.account_id].tokens_est,
                }
            }

        def dispatch(provider, request_messages):
            plan = self.plan_by_provider[provider.name]
            provider_limits = Limits(
                daily_calls=self.limits.daily_calls,
                purpose_calls=self.limits.purpose_calls,
                model_calls=self.model_daily_calls.get(provider.model, self.limits.model_calls),
                daily_tokens=self.limits.daily_tokens,
                provider_rolling_calls=self.account_call_ceilings[self.account_ids[provider.name]],
                provider_rolling_tokens=self.account_token_ceilings[self.account_ids[provider.name]],
                model_rolling_calls=(
                    selected_model.max_daily_calls if selected_model is not None else None
                ),
                model_rolling_tokens=(
                    selected_model.max_daily_tokens if selected_model is not None else None
                ),
            )
            persistent = PersistentRuntime(
                provider, self.ledger, provider_limits,
                project=self.project, purpose=self.purpose,
                namespace=self.namespace, config_version=self.config_version,
                max_tokens=request_max_tokens,
                budget=Budget(max_calls=1, max_tokens_est=26000, max_seconds=15),
                account_id=self.account_ids[provider.name],
            )
            return persistent.complete(
                request_messages,
                operation_id=operation_id,
                json_mode=json_mode,
                cache_allowed=cache_allowed,
                propagate_errors=True,
            )

        orchestrator = FreeTierOrchestrator(
            registry, adapters, usage_loader
        )
        return orchestrator.execute(messages, dispatch=dispatch)
