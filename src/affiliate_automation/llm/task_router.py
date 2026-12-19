"""Deterministic, fail-closed task routing across verified zero-cost model routes.

This module only chooses a route. It never dispatches network requests, reads
credentials, mutates quotas, or bypasses FreeTierPersistentRuntime/Ledger.
Account-level usage must be loaded from the authoritative shared account ledger.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Mapping
from urllib.parse import urlsplit


OFFICIAL_EVIDENCE_DOMAINS = {"openrouter": ("openrouter.ai",)}


TASK_CLASSES = frozenset({
    "extract_structured",
    "classify",
    "summarize",
    "research_synthesis",
    "long_form_script",
    "code_generation",
    "complex_reasoning",
})


class TaskRoutingError(ValueError):
    """No safe, verified route can satisfy the requested task."""


@dataclass(frozen=True)
class ProviderAccount:
    account_id: str
    provider: str
    billing_mode: str
    verified_on: date
    evidence_url: str
    evidence_kind: str
    account_region: str
    eligibility_verified: bool
    max_daily_calls: int
    max_daily_tokens: int
    reserve_percent: int = 20

    def __post_init__(self):
        if not isinstance(self.account_id, str) or not self.account_id.strip() or len(self.account_id) > 100:
            raise TaskRoutingError("invalid_account_identity")
        if not isinstance(self.provider, str) or not self.provider.strip() or len(self.provider) > 40:
            raise TaskRoutingError("invalid_provider")
        if self.billing_mode != "free_tier":
            raise TaskRoutingError("zero_cost_account_required")
        if type(self.verified_on) is not date:
            raise TaskRoutingError("account_evidence_date_required")
        parsed = urlsplit(self.evidence_url) if isinstance(self.evidence_url, str) else None
        if (parsed is None or parsed.scheme != "https" or not parsed.hostname
                or parsed.username or parsed.password or parsed.fragment
                or parsed.port not in (None, 443)):
            raise TaskRoutingError("official_account_evidence_required")
        allowed_domains = OFFICIAL_EVIDENCE_DOMAINS.get(self.provider, ())
        if (self.evidence_kind not in {
                "official_pricing", "official_limits", "official_account_dashboard"
            } or not any(parsed.hostname == domain or parsed.hostname.endswith("." + domain)
                         for domain in allowed_domains)):
            raise TaskRoutingError("official_account_evidence_required")
        if (not isinstance(self.account_region, str) or not self.account_region.strip()
                or self.eligibility_verified is not True):
            raise TaskRoutingError("account_eligibility_unverified")
        for value in (self.max_daily_calls, self.max_daily_tokens):
            if type(value) is not int or value < 0:
                raise TaskRoutingError("invalid_account_quota")
        if type(self.reserve_percent) is not int or not 1 <= self.reserve_percent <= 90:
            raise TaskRoutingError("invalid_account_reserve")

    @property
    def call_ceiling(self):
        return self.max_daily_calls * (100 - self.reserve_percent) // 100

    @property
    def token_ceiling(self):
        return self.max_daily_tokens * (100 - self.reserve_percent) // 100


@dataclass(frozen=True)
class ModelCapability:
    """Verified route capability; max_daily_* ceilings are enforced as rolling 24-hour limits."""

    route_id: str
    account_id: str
    model_id: str
    task_quality: Mapping[str, float]
    max_context_tokens: int
    max_output_tokens: int
    supports_json: bool
    zero_cost: bool
    paid_fallbacks: bool
    verified_on: date
    benchmark_revision: str
    priority: int = 100
    max_daily_calls: int | None = None
    max_daily_tokens: int | None = None
    evidence_url: str = ""
    evidence_kind: str = "official_model_catalog"

    def __post_init__(self):
        for value in (self.route_id, self.account_id, self.model_id, self.benchmark_revision):
            if not isinstance(value, str) or not value.strip() or len(value) > 160:
                raise TaskRoutingError("invalid_model_capability_identity")
        if not self.model_id.endswith(":free"):
            raise TaskRoutingError("verified_free_model_required")
        if self.zero_cost is not True or self.paid_fallbacks is not False:
            raise TaskRoutingError("paid_route_denied")
        if type(self.verified_on) is not date:
            raise TaskRoutingError("model_verification_date_required")
        evidence = urlsplit(self.evidence_url) if isinstance(self.evidence_url, str) else None
        if (evidence is None or evidence.scheme != "https" or not evidence.hostname
                or evidence.username or evidence.password or evidence.fragment
                or evidence.port not in (None, 443)
                or self.evidence_kind != "official_model_catalog"):
            raise TaskRoutingError("official_model_evidence_required")
        for value in (self.max_context_tokens, self.max_output_tokens):
            if type(value) is not int or value < 1:
                raise TaskRoutingError("invalid_model_limits")
        if type(self.supports_json) is not bool or type(self.priority) is not int or self.priority < 0:
            raise TaskRoutingError("invalid_model_capability")
        for value in (self.max_daily_calls, self.max_daily_tokens):
            if value is not None and (type(value) is not int or value < 0):
                raise TaskRoutingError("invalid_model_quota")
        if not isinstance(self.task_quality, Mapping) or not self.task_quality:
            raise TaskRoutingError("task_benchmark_required")
        for task, score in self.task_quality.items():
            if task not in TASK_CLASSES or type(score) not in (int, float) or not 0 <= score <= 1:
                raise TaskRoutingError("invalid_task_benchmark")


@dataclass(frozen=True)
class TaskRequest:
    task_class: str
    input_tokens: int
    max_output_tokens: int
    minimum_quality: float = 0.8
    requires_json: bool = False

    def __post_init__(self):
        if self.task_class not in TASK_CLASSES:
            raise TaskRoutingError("unsupported_task_class")
        if type(self.input_tokens) is not int or self.input_tokens < 0:
            raise TaskRoutingError("invalid_task_token_estimate")
        if type(self.max_output_tokens) is not int or self.max_output_tokens < 1:
            raise TaskRoutingError("invalid_task_token_estimate")
        if (type(self.minimum_quality) not in (int, float)
                or not 0 <= self.minimum_quality <= 1):
            raise TaskRoutingError("invalid_quality_threshold")
        if type(self.requires_json) is not bool:
            raise TaskRoutingError("invalid_task_constraints")


@dataclass(frozen=True)
class AccountUsage:
    calls: int
    tokens_est: int

    def __post_init__(self):
        for value in (self.calls, self.tokens_est):
            if type(value) is not int or value < 0:
                raise TaskRoutingError("account_usage_unknown")


@dataclass(frozen=True)
class ModelUsage:
    calls: int
    tokens_est: int

    def __post_init__(self):
        for value in (self.calls, self.tokens_est):
            if type(value) is not int or value < 0:
                raise TaskRoutingError("model_usage_unknown")


@dataclass(frozen=True)
class RouteDecision:
    route_id: str
    account_id: str
    provider: str
    model_id: str
    task_class: str
    benchmark_score: float
    account_calls_remaining: int
    account_tokens_remaining: int
    model_calls_remaining: int
    model_tokens_remaining: int
    reason: str = "highest_priority_eligible_route"


class TaskModelRouter:
    """Choose the lowest-priority-number qualified route; never dispatch it."""

    def __init__(self, accounts, models, *, max_evidence_age_days=7):
        if type(max_evidence_age_days) is not int or max_evidence_age_days < 1:
            raise TaskRoutingError("invalid_evidence_age")
        self.max_evidence_age_days = max_evidence_age_days
        self.accounts = {}
        for account in accounts:
            if account.account_id in self.accounts:
                raise TaskRoutingError("duplicate_account_identity")
            self.accounts[account.account_id] = account
        self.models = tuple(models)
        route_ids = [model.route_id for model in self.models]
        if len(route_ids) != len(set(route_ids)):
            raise TaskRoutingError("duplicate_model_route")

    def select(self, task, *, account_usage, model_usage, today=None):
        if not isinstance(task, TaskRequest):
            raise TaskRoutingError("task_request_required")
        if not isinstance(account_usage, Mapping) or not isinstance(model_usage, Mapping):
            raise TaskRoutingError("usage_snapshot_required")
        current = today or datetime.now(timezone.utc).date()
        candidates = []
        for model in self.models:
            account = self.accounts.get(model.account_id)
            if account is None:
                continue
            account_age = (current - account.verified_on).days
            model_age = (current - model.verified_on).days
            if not 0 <= account_age <= self.max_evidence_age_days:
                continue
            if not 0 <= model_age <= self.max_evidence_age_days:
                continue
            model_evidence = urlsplit(model.evidence_url)
            allowed_domains = OFFICIAL_EVIDENCE_DOMAINS.get(account.provider, ())
            if not any(model_evidence.hostname == domain
                       or model_evidence.hostname.endswith("." + domain)
                       for domain in allowed_domains):
                continue
            if model.zero_cost is not True or model.paid_fallbacks is not False:
                continue
            if task.requires_json and not model.supports_json:
                continue
            if task.input_tokens + task.max_output_tokens > model.max_context_tokens:
                continue
            if task.max_output_tokens > model.max_output_tokens:
                continue
            score = model.task_quality.get(task.task_class)
            if score is None or score < task.minimum_quality:
                continue
            # Every model under an account consumes the same account-level pool.
            account_snapshot = account_usage.get(account.account_id)
            model_snapshot = model_usage.get(model.route_id)
            if not isinstance(account_snapshot, AccountUsage) or not isinstance(model_snapshot, ModelUsage):
                continue
            calls_left = account.call_ceiling - account_snapshot.calls
            tokens_left = account.token_ceiling - account_snapshot.tokens_est
            model_calls_left = (model.max_daily_calls - model_snapshot.calls
                                 if model.max_daily_calls is not None else -1)
            model_tokens_left = (model.max_daily_tokens - model_snapshot.tokens_est
                                 if model.max_daily_tokens is not None else -1)
            estimate = task.input_tokens + task.max_output_tokens
            if (calls_left <= 0 or tokens_left < estimate
                    or (model.max_daily_calls is not None and model_calls_left <= 0)
                    or (model.max_daily_tokens is not None and model_tokens_left < estimate)):
                continue
            candidates.append((model.priority, -score, model.route_id, account,
                               model, calls_left, tokens_left, model_calls_left,
                               model_tokens_left))
        if not candidates:
            raise TaskRoutingError("no_verified_route_for_task")
        _, neg_score, _, account, model, calls_left, tokens_left, model_calls_left, model_tokens_left = sorted(candidates)[0]
        return RouteDecision(
            route_id=model.route_id,
            account_id=account.account_id,
            provider=account.provider,
            model_id=model.model_id,
            task_class=task.task_class,
            benchmark_score=-neg_score,
            account_calls_remaining=calls_left,
            account_tokens_remaining=tokens_left,
            model_calls_remaining=model_calls_left,
            model_tokens_remaining=model_tokens_left,
        )

    def owner_report(self, *, account_usage, model_usage, today=None):
        """Return a sanitized read-only route inventory; never include secrets or prompts."""
        current = today or datetime.now(timezone.utc).date()
        report = []
        for model in sorted(self.models, key=lambda item: (item.priority, item.route_id)):
            account = self.accounts.get(model.account_id)
            if account is None:
                report.append({
                    "route_id": model.route_id, "model_id": model.model_id,
                    "account_id": model.account_id, "status": "blocked",
                    "reason": "account_not_registered",
                })
                continue
            account_age = (current - account.verified_on).days
            model_age = (current - model.verified_on).days
            account_snapshot = account_usage.get(account.account_id) if isinstance(account_usage, Mapping) else None
            model_snapshot = model_usage.get(model.route_id) if isinstance(model_usage, Mapping) else None
            reasons = []
            model_evidence = urlsplit(model.evidence_url)
            allowed_domains = OFFICIAL_EVIDENCE_DOMAINS.get(account.provider, ())
            if not any(model_evidence.hostname == domain
                       or model_evidence.hostname.endswith("." + domain)
                       for domain in allowed_domains):
                reasons.append("model_evidence_not_official")
            if not 0 <= account_age <= self.max_evidence_age_days:
                reasons.append("account_evidence_stale_or_future")
            if not 0 <= model_age <= self.max_evidence_age_days:
                reasons.append("model_evidence_stale_or_future")
            if not isinstance(account_snapshot, AccountUsage):
                reasons.append("account_usage_unknown")
            if not isinstance(model_snapshot, ModelUsage):
                reasons.append("model_usage_unknown")
            calls_left = tokens_left = model_calls_left = model_tokens_left = None
            if isinstance(account_snapshot, AccountUsage):
                calls_left = max(0, account.call_ceiling - account_snapshot.calls)
                tokens_left = max(0, account.token_ceiling - account_snapshot.tokens_est)
                if calls_left == 0:
                    reasons.append("account_call_ceiling_reached")
                if tokens_left == 0:
                    reasons.append("account_token_ceiling_reached")
            if isinstance(model_snapshot, ModelUsage):
                if model.max_daily_calls is not None:
                    model_calls_left = max(0, model.max_daily_calls - model_snapshot.calls)
                    if model_calls_left == 0:
                        reasons.append("model_call_ceiling_reached")
                if model.max_daily_tokens is not None:
                    model_tokens_left = max(0, model.max_daily_tokens - model_snapshot.tokens_est)
                    if model_tokens_left == 0:
                        reasons.append("model_token_ceiling_reached")
            report.append({
                "route_id": model.route_id,
                "model_id": model.model_id,
                "provider": account.provider,
                "account_id": account.account_id,
                "status": "eligible_snapshot" if not reasons else "blocked",
                "reason": "snapshot_checks_passed" if not reasons else ",".join(sorted(set(reasons))),
                "account_evidence_age_days": account_age,
                "model_evidence_age_days": model_age,
                "account_evidence_kind": account.evidence_kind,
                "model_evidence_kind": model.evidence_kind,
                "account_calls_remaining": calls_left,
                "account_tokens_remaining": tokens_left,
                "model_calls_remaining": model_calls_left,
                "model_tokens_remaining": model_tokens_left,
                "priority": model.priority,
                "task_classes": sorted(model.task_quality),
                "zero_cost": model.zero_cost,
                "paid_fallbacks": model.paid_fallbacks,
            })
        return {
            "generated_on": current.isoformat(),
            "read_only": True,
            "contains_secrets": False,
            "contains_prompts": False,
            "routes": report,
        }
