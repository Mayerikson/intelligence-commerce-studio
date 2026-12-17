"""Offline tests for the fail-closed free-tier provider registry."""
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from affiliate_automation.llm.free_tier import (
    FreeTierPlan, FreeTierPolicyError, FreeTierRegistry,
    FreeTierOrchestrator, FreeTierPersistentRuntime,
    PreDispatchCapacityError, NoFreeCapacityError,
)
from affiliate_automation.llm.persistence import Ledger, Limits
from affiliate_automation.llm.runtime import Completion, LLMError
from affiliate_automation.llm.task_router import (
    AccountUsage, ModelCapability, ModelUsage, ProviderAccount,
    TaskModelRouter, TaskRequest,
)
from affiliate_automation.studio.store import Store


class Adapter:
    zero_cost = True
    paid_fallbacks = False

    def __init__(self, model):
        self.model = model


class FreeTierRegistryTests(unittest.TestCase):
    def plan(self, **changes):
        values = dict(
            provider="openrouter", model="example/model:free",
            billing_mode="free_tier", verified_on=date(2026, 12, 16),
            evidence_url="https://provider.example/official/pricing",
            evidence_kind="official_pricing", account_region="BR",
            eligibility_verified=True,
            max_daily_calls=100, max_daily_tokens=100_000,
            reserve_percent=20, priority=10, paid_fallbacks=False,
        )
        values.update(changes)
        return FreeTierPlan(**values)

    def test_internal_ceiling_keeps_safety_reserve(self):
        plan = self.plan()
        self.assertEqual(plan.internal_call_ceiling(), 80)
        self.assertEqual(plan.internal_token_ceiling(), 80_000)

    def test_unknown_paid_and_paid_fallback_plans_are_rejected(self):
        for changes in (
            {"billing_mode": "unknown"},
            {"billing_mode": "paid"},
            {"model": "vendor/paid-model"},
            {"paid_fallbacks": True},
            {"reserve_percent": 0},
        ):
            with self.subTest(changes=changes), self.assertRaises(FreeTierPolicyError):
                self.plan(**changes)

    def test_stale_and_future_verification_are_not_eligible(self):
        registry = FreeTierRegistry([self.plan()], max_age_days=7)
        adapter = Adapter("example/model:free")
        self.assertEqual(registry.eligible(
            {"openrouter": adapter}, {}, today=date(2026, 12, 24)), [])
        future = FreeTierRegistry([self.plan(verified_on=date(2026, 12, 17))])
        self.assertEqual(future.eligible(
            {"openrouter": adapter}, {}, today=date(2026, 12, 16)), [])

    def test_paid_or_wrong_model_adapter_is_never_selected(self):
        registry = FreeTierRegistry([self.plan()])
        paid = Adapter("example/model:free")
        paid.zero_cost = False
        wrong = Adapter("example/model")
        self.assertEqual(registry.eligible({"openrouter": paid}, {}), [])
        self.assertEqual(registry.eligible({"openrouter": wrong}, {}), [])

    def test_quota_headroom_blocks_before_internal_ceiling(self):
        registry = FreeTierRegistry([self.plan()])
        adapter = Adapter("example/model:free")
        self.assertEqual(registry.eligible(
            {"openrouter": adapter},
            {"openrouter": {"calls": 80, "tokens_est": 0}},
        ), [])
        self.assertEqual(registry.eligible(
            {"openrouter": adapter},
            {"openrouter": {"calls": 0, "tokens_est": 80_000}},
        ), [])

    def test_fallback_order_contains_only_verified_free_capacity(self):
        plans = [
            self.plan(provider="primary", model="p/model:free", priority=1),
            self.plan(provider="backup", model="b/model:free", priority=2),
            self.plan(provider="stale", model="s/model:free", priority=0,
                      verified_on=date(2026, 12, 1)),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {
            "primary": Adapter("p/model:free"),
            "backup": Adapter("b/model:free"),
            "stale": Adapter("s/model:free"),
        }
        usage = {name: {"calls": 0, "tokens_est": 0} for name in adapters}
        eligible = registry.eligible(adapters, usage, today=date(2026, 12, 16))
        self.assertEqual([item.plan.provider for item in eligible], ["primary", "backup"])

    def test_unknown_usage_and_missing_adapter_fail_closed(self):
        registry = FreeTierRegistry([self.plan()])
        adapter = Adapter("example/model:free")
        self.assertEqual(registry.eligible(
            {"openrouter": adapter},
            {"openrouter": {"calls": "unknown", "tokens_est": 0}},
        ), [])
        with self.assertRaisesRegex(FreeTierPolicyError, "no_verified_free_capacity"):
            registry.select({}, {})


    def test_orchestrator_fails_over_only_on_proven_pre_dispatch_capacity(self):
        plans = [
            self.plan(provider="primary", model="p/model:free", priority=1),
            self.plan(provider="backup", model="b/model:free", priority=2),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {"primary": Adapter("p/model:free"), "backup": Adapter("b/model:free")}
        usage = {name: {"calls": 0, "tokens_est": 0} for name in adapters}
        orchestrator = FreeTierOrchestrator(registry, adapters, lambda: usage)
        calls = []

        def dispatch(adapter, messages):
            calls.append(adapter.model)
            if adapter.model == "p/model:free":
                raise PreDispatchCapacityError("quota_rejected_before_dispatch")
            return {"model": adapter.model, "ok": True}

        result = orchestrator.execute([{"role": "user", "content": "x"}], dispatch=dispatch,
                                      today=date(2026, 12, 16))
        self.assertEqual(result, {"model": "b/model:free", "ok": True})
        self.assertEqual(calls, ["p/model:free", "b/model:free"])

    def test_orchestrator_never_fails_over_after_ambiguous_error(self):
        plans = [
            self.plan(provider="primary", model="p/model:free", priority=1),
            self.plan(provider="backup", model="b/model:free", priority=2),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {"primary": Adapter("p/model:free"), "backup": Adapter("b/model:free")}
        usage = {name: {"calls": 0, "tokens_est": 0} for name in adapters}
        orchestrator = FreeTierOrchestrator(registry, adapters, lambda: usage)
        calls = []

        def dispatch(adapter, messages):
            calls.append(adapter.model)
            raise TimeoutError("dispatch outcome unknown")

        with self.assertRaises(TimeoutError):
            orchestrator.execute([{"role": "user", "content": "x"}], dispatch=dispatch,
                                 today=date(2026, 12, 16))
        self.assertEqual(calls, ["p/model:free"])

    def test_orchestrator_defers_when_no_verified_capacity(self):
        registry = FreeTierRegistry([self.plan()])
        adapters = {"openrouter": Adapter("example/model:free")}
        orchestrator = FreeTierOrchestrator(registry, adapters, lambda: {})
        with self.assertRaisesRegex(NoFreeCapacityError, "no_verified_free_capacity"):
            orchestrator.execute([], dispatch=lambda adapter, messages: "must-not-run",
                                 today=date(2026, 12, 16))

    def test_duplicate_provider_rejected(self):
        with self.assertRaisesRegex(FreeTierPolicyError, "duplicate_provider"):
            FreeTierRegistry([self.plan(), self.plan()])



class PersistentAdapter:
    zero_cost = True
    paid_fallbacks = False

    def __init__(self, name, model, *, fail=False, provider_family=None):
        self.name, self.model = name, model
        self.provider_family = provider_family
        self.scope = "test-scope-" + name
        self.available = True
        self.fail = fail
        self.calls = 0
        self.last_json_mode = None
        self.last_max_tokens = None

    def complete(self, messages, **kwargs):
        self.calls += 1
        self.last_json_mode = kwargs.get("json_mode")
        self.last_max_tokens = kwargs.get("max_tokens")
        if self.fail:
            raise TimeoutError("ambiguous network outcome")
        return Completion('{"ok":true}', self.model, {"total_tokens": 5})


class PersistentFreeTierRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "studio.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(self.store.close)
        self.ledger = Ledger(self.path)

    def plan(self, provider, model, priority, *, provider_family=None):
        return FreeTierPlan(
            provider=provider, model=model, billing_mode="free_tier",
            verified_on=date.today(),
            evidence_url="https://provider.example/official/limits",
            evidence_kind="official_limits", account_region="BR",
            eligibility_verified=True, max_daily_calls=100,
            max_daily_tokens=100_000, reserve_percent=20, priority=priority,
            provider_family=provider_family,
        )

    def runtime(self, adapters):
        registry = FreeTierRegistry([
            self.plan(name, adapter.model, index)
            for index, (name, adapter) in enumerate(adapters.items(), start=1)
        ])
        return FreeTierPersistentRuntime(
            registry, adapters, self.ledger, Limits(6),
            purpose="contract_test", max_tokens=100,
        )

    def test_atomic_pre_dispatch_rejection_uses_next_verified_provider(self):
        primary = PersistentAdapter("primary", "primary/model:free")
        backup = PersistentAdapter("backup", "backup/model:free")
        for index in range(6):
            reservation = self.ledger.reserve(
                project="ics", purpose="contract_test", provider="primary",
                model="primary/model:free", run_id="seed",
                operation_id=f"seed-{index}", request_hash=f"{index:064x}",
                tokens_est=1, limits=Limits(6),
            )
            self.ledger.finish(reservation["id"], "FAILED")

        result = self.runtime({"primary": primary, "backup": backup}).complete(
            [{"role": "user", "content": "safe test"}],
            operation_id="pre-dispatch-fallback",
        )
        self.assertEqual(result["model"], "backup/model:free")
        self.assertEqual(primary.calls, 0)
        self.assertEqual(backup.calls, 1)
        history = self.ledger.history()
        backup_rows = [row for row in history if row["provider"] == "backup"]
        self.assertEqual(len(history), 7)
        self.assertEqual(len(backup_rows), 1)
        self.assertEqual(backup_rows[0]["state"], "COMPLETED")

    def test_global_purpose_limit_does_not_trigger_provider_fallback(self):
        primary = PersistentAdapter("primary", "primary/model:free")
        backup = PersistentAdapter("backup", "backup/model:free")
        registry = FreeTierRegistry([
            self.plan("primary", primary.model, 1),
            self.plan("backup", backup.model, 2),
        ])
        runtime = FreeTierPersistentRuntime(
            registry, {"primary": primary, "backup": backup}, self.ledger,
            Limits(6, purpose_calls=0), purpose="contract_test", max_tokens=100,
        )
        with self.assertRaises(LLMError):
            runtime.complete(
                [{"role": "user", "content": "safe test"}],
                operation_id="global-purpose-limit",
            )
        self.assertEqual(primary.calls, 0)
        self.assertEqual(backup.calls, 0)
        self.assertEqual(self.ledger.history(), [])

    def test_timeout_is_unknown_and_never_fails_over(self):
        primary = PersistentAdapter("primary", "primary/model:free", fail=True)
        backup = PersistentAdapter("backup", "backup/model:free")
        with self.assertRaises(LLMError):
            self.runtime({"primary": primary, "backup": backup}).complete(
                [{"role": "user", "content": "safe test"}],
                operation_id="ambiguous-timeout",
            )
        self.assertEqual(primary.calls, 1)
        self.assertEqual(backup.calls, 0)
        history = self.ledger.history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["provider"], "primary")
        self.assertEqual(history[0]["state"], "UNKNOWN")


    def test_account_quota_is_shared_across_provider_aliases(self):
        primary = PersistentAdapter("primary", "primary/model:free")
        alias = PersistentAdapter("alias", "alias/model:free")
        plans = [
            self.plan("primary", primary.model, 1),
            self.plan("alias", alias.model, 2),
        ]
        # One shared account pool with an internal ceiling of one call.
        plans = [
            FreeTierPlan(
                provider=plan.provider, model=plan.model,
                billing_mode=plan.billing_mode, verified_on=plan.verified_on,
                evidence_url=plan.evidence_url, evidence_kind=plan.evidence_kind,
                account_region=plan.account_region, eligibility_verified=True,
                max_daily_calls=2, max_daily_tokens=100_000,
                reserve_percent=50, priority=plan.priority,
            )
            for plan in plans
        ]
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry(plans), {"primary": primary, "alias": alias},
            self.ledger, Limits(10), purpose="contract_test",
            account_ids={"primary": "shared-openrouter-account",
                         "alias": "shared-openrouter-account"},
        )
        first = runtime.complete(
            [{"role": "user", "content": "first"}],
            operation_id="shared-account-first",
        )
        self.assertEqual(first["model"], "primary/model:free")
        primary.available = False
        with self.assertRaises(NoFreeCapacityError):
            runtime.complete(
                [{"role": "user", "content": "second"}],
                operation_id="shared-account-second",
            )
        self.assertEqual(alias.calls, 0)
        rows = self.ledger.history()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["account_id"], "shared-openrouter-account")
        self.assertEqual(
            self.ledger.account_usage("shared-openrouter-account")["calls"], 1
        )

    def test_concurrent_model_alias_reservations_share_atomic_account_ceiling(self):
        import threading

        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def reserve(provider, model, operation_id):
            barrier.wait()
            try:
                result = self.ledger.reserve(
                    project="ics", purpose="contract_test", provider=provider,
                    model=model, run_id="parallel", operation_id=operation_id,
                    request_hash=(("a" if provider == "alpha" else "b") * 64),
                    tokens_est=10, limits=Limits(10, provider_rolling_calls=1),
                    account_id="one-shared-account",
                )
                outcome = ("reserved", result["id"])
            except LLMError as exc:
                outcome = ("blocked", str(exc))
            with lock:
                outcomes.append(outcome)

        threads = [
            threading.Thread(target=reserve, args=("alpha", "alpha/model:free", "parallel-a")),
            threading.Thread(target=reserve, args=("beta", "beta/model:free", "parallel-b")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(item[0] == "reserved" for item in outcomes), 1)
        self.assertEqual(sum(item[0] == "blocked" for item in outcomes), 1)
        self.assertEqual(self.ledger.account_usage("one-shared-account")["calls"], 1)


    def test_concurrent_model_alias_reservations_enforce_atomic_model_ceilings(self):
        import threading

        def race(account_id, provider_prefix, tokens_est, limits):
            barrier = threading.Barrier(2)
            outcomes = []
            lock = threading.Lock()

            def reserve(provider):
                barrier.wait()
                try:
                    result = self.ledger.reserve(
                        project="ics", purpose="contract_test", provider=provider,
                        model="shared/model:free", run_id=provider_prefix,
                        operation_id=f"{provider_prefix}-{provider}",
                        request_hash=("a" if provider.endswith("route-a") else "b") * 64,
                        tokens_est=tokens_est, limits=limits, account_id=account_id,
                    )
                    outcome = ("reserved", result["id"])
                except LLMError as exc:
                    outcome = ("blocked", str(exc))
                with lock:
                    outcomes.append(outcome)

            threads = [
                threading.Thread(target=reserve, args=(f"{provider_prefix}-route-a",)),
                threading.Thread(target=reserve, args=(f"{provider_prefix}-route-b",)),
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=10)
            self.assertTrue(all(not thread.is_alive() for thread in threads))
            self.assertEqual(sum(item[0] == "reserved" for item in outcomes), 1)
            self.assertEqual(sum(item[0] == "blocked" for item in outcomes), 1)
            return outcomes

        call_results = race(
            "model-call-account", "model-call", 10,
            Limits(10, model_rolling_calls=1),
        )
        self.assertEqual(
            [item[1] for item in call_results if item[0] == "blocked"],
            ["model_rolling_call_limit"],
        )

        token_results = race(
            "model-token-account", "model-token", 60,
            Limits(10, model_rolling_tokens=100),
        )
        self.assertEqual(
            [item[1] for item in token_results if item[0] == "blocked"],
            ["model_rolling_token_limit"],
        )
        token_rows = [
            row for row in self.ledger.history()
            if row["account_id"] == "model-token-account"
        ]
        self.assertEqual(sum(row["tokens_est"] for row in token_rows), 60)

    def test_provider_alias_cannot_be_rebound_to_a_second_account(self):
        args = dict(
            project="ics", purpose="contract_test", provider="alpha",
            model="alpha/model:free", run_id="alias-binding",
            operation_id="alias-binding-first", request_hash="d"*64,
            tokens_est=10, limits=Limits(10),
        )
        self.ledger.reserve(**args, account_id="account-a")
        with self.assertRaisesRegex(LLMError, "account_identity_conflict"):
            self.ledger.reserve(
                **{**args, "operation_id": "alias-binding-second",
                   "request_hash": "e"*64},
                account_id="account-b",
            )

    def test_legacy_provider_usage_cannot_be_silently_reassigned(self):
        args = dict(
            project="ics", purpose="contract_test", provider="legacy",
            model="legacy/model:free", run_id="legacy-binding",
            operation_id="legacy-binding-first", request_hash="f"*64,
            tokens_est=10, limits=Limits(10),
        )
        self.ledger.reserve(**args)
        with self.assertRaisesRegex(LLMError, "account_identity_conflict"):
            self.ledger.reserve(
                **{**args, "operation_id": "legacy-binding-second",
                   "request_hash": "1"*64},
                account_id="new-shared-account",
            )

    def test_task_router_provider_identity_must_match_runtime_plan(self):
        account_id = "provider-binding-account"
        for suffix, plan_family, adapter_family in (
            ("plan-mismatch", "other-provider", "openrouter"),
            ("adapter-mismatch", "openrouter", "other-provider"),
        ):
            adapter = PersistentAdapter(
                "other-provider", "vendor/model:free",
                provider_family=adapter_family,
            )
            router = TaskModelRouter(
                [ProviderAccount(
                    account_id=account_id, provider="openrouter",
                    billing_mode="free_tier", verified_on=date.today(),
                    evidence_url="https://openrouter.ai/docs/limits",
                    evidence_kind="official_limits", account_region="BR",
                    eligibility_verified=True, max_daily_calls=100,
                    max_daily_tokens=100_000, reserve_percent=20,
                )],
                [ModelCapability(
                    route_id=f"{suffix}-route", account_id=account_id,
                    model_id=adapter.model, task_quality={"classify": 0.95},
                    max_context_tokens=16_000, max_output_tokens=4_000,
                    supports_json=True, zero_cost=True, paid_fallbacks=False,
                    verified_on=date.today(), benchmark_revision="provider-binding-v1",
                    priority=1, max_daily_calls=20, max_daily_tokens=20_000,
                    evidence_url="https://openrouter.ai/models/vendor/model",
                )],
            )
            runtime = FreeTierPersistentRuntime(
                FreeTierRegistry([
                    self.plan("other-provider", adapter.model, 1,
                              provider_family=plan_family)
                ]),
                {"other-provider": adapter}, self.ledger, Limits(10),
                purpose="task_router_contract",
                account_ids={"other-provider": account_id}, task_router=router,
            )
            with self.assertRaisesRegex(
                FreeTierPolicyError, "task_route_runtime_binding_mismatch"
            ):
                runtime.complete(
                    [{"role": "user", "content": "must not dispatch"}],
                    operation_id=f"provider-binding-{suffix}",
                    task_request=TaskRequest("classify", 10, 10),
                )
            self.assertEqual(adapter.calls, 0)
            self.assertEqual(self.ledger.history("ics"), [])

    def test_task_router_selects_verified_model_and_dispatches_only_that_route(self):
        small = PersistentAdapter("openrouter-small", "vendor/small:free", provider_family="openrouter")
        large = PersistentAdapter("openrouter-large", "vendor/large:free", provider_family="openrouter")
        account_id = "shared-task-router-account"
        plans = [
            self.plan("openrouter-small", small.model, 1, provider_family="openrouter"),
            self.plan("openrouter-large", large.model, 2, provider_family="openrouter"),
        ]
        router = TaskModelRouter(
            [ProviderAccount(
                account_id=account_id, provider="openrouter",
                billing_mode="free_tier", verified_on=date.today(),
                evidence_url="https://openrouter.ai/docs/limits",
                evidence_kind="official_limits", account_region="BR",
                eligibility_verified=True, max_daily_calls=100,
                max_daily_tokens=100_000, reserve_percent=20,
            )],
            [
                ModelCapability(
                    route_id="small-route", account_id=account_id,
                    model_id=small.model, task_quality={"classify": 0.96},
                    max_context_tokens=16_000, max_output_tokens=4_000,
                    supports_json=True, zero_cost=True, paid_fallbacks=False,
                    verified_on=date.today(), benchmark_revision="offline-test-v1",
                    priority=1, max_daily_calls=30, max_daily_tokens=30_000,
                    evidence_url="https://openrouter.ai/models/vendor/small",
                ),
                ModelCapability(
                    route_id="large-route", account_id=account_id,
                    model_id=large.model, task_quality={"classify": 0.90},
                    max_context_tokens=32_000, max_output_tokens=8_000,
                    supports_json=True, zero_cost=True, paid_fallbacks=False,
                    verified_on=date.today(), benchmark_revision="offline-test-v1",
                    priority=2, max_daily_calls=20, max_daily_tokens=40_000,
                    evidence_url="https://openrouter.ai/models/vendor/large",
                ),
            ],
        )
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry(plans),
            {"openrouter-small": small, "openrouter-large": large},
            self.ledger, Limits(10), purpose="task_router_contract",
            account_ids={"openrouter-small": account_id,
                         "openrouter-large": account_id},
            task_router=router,
        )
        captured_limits = []
        original_reserve = self.ledger.reserve

        def capture_reserve(**kwargs):
            captured_limits.append(kwargs["limits"])
            return original_reserve(**kwargs)

        self.ledger.reserve = capture_reserve
        try:
            result = runtime.complete(
                [{"role": "user", "content": "classify safely"}],
                operation_id="task-router-integration",
                task_request=TaskRequest("classify", 100, 100, minimum_quality=0.85,
                                           requires_json=True),
            )
        finally:
            self.ledger.reserve = original_reserve
        self.assertEqual(len(captured_limits), 1)
        self.assertEqual(captured_limits[0].model_rolling_calls, 30)
        self.assertEqual(captured_limits[0].model_rolling_tokens, 30_000)
        self.assertEqual(result["model"], "vendor/small:free")
        self.assertEqual(small.calls, 1)
        self.assertEqual(large.calls, 0)
        self.assertTrue(small.last_json_mode)
        self.assertEqual(small.last_max_tokens, 100)
        row = self.ledger.history("ics")[-1]
        self.assertEqual(row["account_id"], account_id)
        self.assertEqual(row["model"], "vendor/small:free")

    def test_task_model_quota_uses_rolling_24h_not_lifetime_history(self):
        from datetime import datetime, timedelta, timezone
        import sqlite3

        adapter = PersistentAdapter("openrouter-small", "vendor/small:free", provider_family="openrouter")
        account_id = "rolling-model-quota-account"
        self.ledger.reserve(
            project="ics", purpose="task_router_contract",
            provider="openrouter-small", model=adapter.model,
            run_id="historical", operation_id="historical-model-call",
            request_hash="a" * 64, tokens_est=10, limits=Limits(10),
            account_id=account_id,
        )
        old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
        old_day = old[:10]
        with closing(sqlite3.connect(self.path)) as connection:
            with connection:
                connection.execute(
                    "UPDATE runtime_ledger SET day=?,created_at=? WHERE operation_id=?",
                    (old_day, old, "historical-model-call"),
                )
                connection.execute(
                    "UPDATE quota SET day=? WHERE provider=? AND day=?",
                    (old_day, account_id, datetime.now(timezone.utc).date().isoformat()),
                )
        router = TaskModelRouter(
            [ProviderAccount(
                account_id=account_id, provider="openrouter",
                billing_mode="free_tier", verified_on=date.today(),
                evidence_url="https://openrouter.ai/docs/limits",
                evidence_kind="official_limits", account_region="BR",
                eligibility_verified=True, max_daily_calls=100,
                max_daily_tokens=100_000, reserve_percent=20,
            )],
            [ModelCapability(
                route_id="small-route", account_id=account_id,
                model_id=adapter.model, task_quality={"classify": 0.95},
                max_context_tokens=16_000, max_output_tokens=4_000,
                supports_json=True, zero_cost=True, paid_fallbacks=False,
                verified_on=date.today(), benchmark_revision="rolling-v1",
                priority=1, max_daily_calls=1, max_daily_tokens=30_000,
                evidence_url="https://openrouter.ai/models/vendor/small",
            )],
        )
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry([self.plan("openrouter-small", adapter.model, 1, provider_family="openrouter")]),
            {"openrouter-small": adapter}, self.ledger, Limits(10),
            purpose="task_router_contract",
            account_ids={"openrouter-small": account_id}, task_router=router,
        )
        result = runtime.complete(
            [{"role": "user", "content": "classify"}],
            operation_id="current-model-call",
            task_request=TaskRequest("classify", 10, 10),
        )
        self.assertEqual(result["model"], adapter.model)
        self.assertEqual(adapter.calls, 1)

    def test_model_rolling_quotas_are_enforced_atomically_across_aliases(self):
        import threading

        account_id = "model-rolling-account"
        model_id = "shared/model:free"
        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def reserve(provider):
            barrier.wait()
            try:
                result = self.ledger.reserve(
                    project="ics", purpose="model_rolling_contract",
                    provider=provider, model=model_id, run_id="parallel-model",
                    operation_id=f"parallel-{provider}",
                    request_hash=("a" if provider == "route-a" else "b") * 64,
                    tokens_est=10,
                    limits=Limits(
                        10, model_rolling_calls=1, model_rolling_tokens=100
                    ),
                    account_id=account_id,
                )
                outcome = ("reserved", result["id"])
            except LLMError as exc:
                outcome = ("blocked", str(exc))
            with lock:
                outcomes.append(outcome)

        threads = [
            threading.Thread(target=reserve, args=("route-a",)),
            threading.Thread(target=reserve, args=("route-b",)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(item[0] == "reserved" for item in outcomes), 1)
        self.assertEqual(
            [item[1] for item in outcomes if item[0] == "blocked"],
            ["model_rolling_call_limit"],
        )

        token_account = "model-token-account"
        self.ledger.reserve(
            project="ics", purpose="model_rolling_contract", provider="token-a",
            model=model_id, run_id="token-model", operation_id="token-first",
            request_hash="c" * 64, tokens_est=60,
            limits=Limits(10, model_rolling_tokens=100), account_id=token_account,
        )
        with self.assertRaisesRegex(LLMError, "model_rolling_token_limit"):
            self.ledger.reserve(
                project="ics", purpose="model_rolling_contract", provider="token-b",
                model=model_id, run_id="token-model", operation_id="token-second",
                request_hash="d" * 64, tokens_est=50,
                limits=Limits(10, model_rolling_tokens=100), account_id=token_account,
            )

    def test_all_provider_aliases_are_reconciled_before_selection(self):
        primary = PersistentAdapter("primary", "primary/model:free")
        primary.available = False
        alias = PersistentAdapter("alias", "alias/model:free")
        account_id = "alias-reconciliation-account"
        self.ledger.reserve(
            project="ics", purpose="contract_test", provider="alias",
            model=alias.model, run_id="legacy-alias", operation_id="legacy-alias-call",
            request_hash="e" * 64, tokens_est=10, limits=Limits(10),
            account_id="different-account",
        )
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry([
                self.plan("primary", primary.model, 1),
                self.plan("alias", alias.model, 2),
            ]),
            {"primary": primary, "alias": alias}, self.ledger, Limits(10),
            purpose="contract_test",
            account_ids={"primary": account_id, "alias": account_id},
        )
        with self.assertRaises(NoFreeCapacityError):
            runtime.complete(
                [{"role": "user", "content": "must remain blocked"}],
                operation_id="alias-conflict-block",
            )
        self.assertEqual(primary.calls, 0)
        self.assertEqual(alias.calls, 0)

    def test_runtime_json_mode_requires_a_json_capable_task_route(self):
        no_json = PersistentAdapter("openrouter-no-json", "vendor/no-json:free", provider_family="openrouter")
        json_capable = PersistentAdapter("openrouter-json", "vendor/json:free", provider_family="openrouter")
        account_id = "json-mode-account"
        plans = [
            self.plan("openrouter-no-json", no_json.model, 1, provider_family="openrouter"),
            self.plan("openrouter-json", json_capable.model, 2, provider_family="openrouter"),
        ]
        router = TaskModelRouter(
            [ProviderAccount(
                account_id=account_id, provider="openrouter",
                billing_mode="free_tier", verified_on=date.today(),
                evidence_url="https://openrouter.ai/docs/limits",
                evidence_kind="official_limits", account_region="BR",
                eligibility_verified=True, max_daily_calls=100,
                max_daily_tokens=100_000, reserve_percent=20,
            )],
            [
                ModelCapability(
                    route_id="no-json-route", account_id=account_id,
                    model_id=no_json.model, task_quality={"classify": 0.95},
                    max_context_tokens=16_000, max_output_tokens=4_000,
                    supports_json=False, zero_cost=True, paid_fallbacks=False,
                    verified_on=date.today(), benchmark_revision="json-mode-v1",
                    priority=1, max_daily_calls=20, max_daily_tokens=20_000,
                    evidence_url="https://openrouter.ai/models/vendor/no-json",
                ),
                ModelCapability(
                    route_id="json-route", account_id=account_id,
                    model_id=json_capable.model, task_quality={"classify": 0.90},
                    max_context_tokens=16_000, max_output_tokens=4_000,
                    supports_json=True, zero_cost=True, paid_fallbacks=False,
                    verified_on=date.today(), benchmark_revision="json-mode-v1",
                    priority=2, max_daily_calls=20, max_daily_tokens=20_000,
                    evidence_url="https://openrouter.ai/models/vendor/json",
                ),
            ],
        )
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry(plans),
            {"openrouter-no-json": no_json, "openrouter-json": json_capable},
            self.ledger, Limits(10), purpose="task_router_contract",
            account_ids={"openrouter-no-json": account_id,
                         "openrouter-json": account_id},
            task_router=router,
        )
        result = runtime.complete(
            [{"role": "user", "content": "return JSON"}],
            operation_id="runtime-json-mode-binding",
            json_mode=True,
            task_request=TaskRequest("classify", 100, 100, requires_json=False),
        )
        self.assertEqual(result["model"], json_capable.model)
        self.assertEqual(no_json.calls, 0)
        self.assertEqual(json_capable.calls, 1)
        self.assertTrue(json_capable.last_json_mode)

    def test_task_router_rejects_output_above_runtime_limit(self):
        adapter = PersistentAdapter("openrouter-small", "vendor/small:free", provider_family="openrouter")
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry([self.plan("openrouter-small", adapter.model, 1, provider_family="openrouter")]),
            {"openrouter-small": adapter}, self.ledger, Limits(10),
            purpose="task_router_contract",
            task_router=TaskModelRouter([], []), max_tokens=100,
        )
        with self.assertRaisesRegex(FreeTierPolicyError, "task_output_exceeds_runtime_limit"):
            runtime.complete(
                [{"role": "user", "content": "test"}],
                task_request=TaskRequest("classify", 10, 101),
            )

    def test_task_router_enabled_requires_explicit_task_request(self):
        adapter = PersistentAdapter("openrouter-small", "vendor/small:free", provider_family="openrouter")
        runtime = FreeTierPersistentRuntime(
            FreeTierRegistry([self.plan("openrouter-small", adapter.model, 1, provider_family="openrouter")]),
            {"openrouter-small": adapter}, self.ledger, Limits(10),
            purpose="task_router_contract",
            task_router=TaskModelRouter([], []),
        )
        with self.assertRaisesRegex(FreeTierPolicyError, "task_request_required"):
            runtime.complete([{"role": "user", "content": "test"}])

    def test_account_usage_rejects_provider_alias_mismatch(self):
        args = dict(
            project="ics", purpose="contract_test", provider="legacy-route",
            model="legacy-route/model:free", run_id="usage-binding",
            operation_id="usage-binding-first", request_hash="2"*64,
            tokens_est=10, limits=Limits(10),
        )
        self.ledger.reserve(**args)
        with self.assertRaisesRegex(LLMError, "account_identity_conflict"):
            self.ledger.account_usage(
                "different-account", "ics", provider="legacy-route"
            )

    def test_legacy_ledger_rows_are_backfilled_to_provider_account_identity(self):
        import sqlite3
        legacy_path = Path(self.tmp.name) / "legacy.sqlite3"
        with closing(sqlite3.connect(legacy_path)) as connection:
            with connection:
                connection.execute(
                    "CREATE TABLE quota(day TEXT NOT NULL,provider TEXT NOT NULL,"
                    "used INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,provider))"
                )
                connection.execute(
                    """CREATE TABLE runtime_ledger(
                    id TEXT PRIMARY KEY,project TEXT NOT NULL,purpose TEXT NOT NULL,
                    provider TEXT NOT NULL,model TEXT NOT NULL,day TEXT NOT NULL,
                    run_id TEXT NOT NULL,operation_id TEXT NOT NULL,request_hash TEXT NOT NULL,
                    calls INTEGER NOT NULL CHECK(calls=1),tokens_est INTEGER NOT NULL,
                    tokens_actual INTEGER,state TEXT NOT NULL,created_at TEXT NOT NULL,
                    finished_at TEXT,UNIQUE(project,purpose,provider,operation_id))"""
                )
                connection.execute(
                    "INSERT INTO runtime_ledger VALUES(?,?,?,?,?,?,?,?,?,1,?,NULL,?,?,NULL)",
                    ("legacy-id","ics","contract_test","legacy-provider",
                     "legacy/model:free","2026-12-17","legacy-run","legacy-operation",
                     "c"*64,10,"COMPLETED","2026-12-17T00:00:00+00:00"),
                )
        migrated = Ledger(legacy_path)
        row = migrated.history("ics")[0]
        self.assertEqual(row["account_id"], "legacy-provider")


if __name__ == "__main__":
    unittest.main()
