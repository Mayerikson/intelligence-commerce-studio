"""Offline tests for the fail-closed free-tier provider registry."""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from affiliate_automation.llm.free_tier import (
    FreeTierPlan, FreeTierPolicyError, FreeTierRegistry,
    FreeTierOrchestrator, FreeTierPersistentRuntime,
    PreDispatchCapacityError, NoFreeCapacityError,
)
from affiliate_automation.llm.persistence import Ledger, Limits
from affiliate_automation.llm.runtime import Completion, LLMError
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

    def __init__(self, name, model, *, fail=False):
        self.name, self.model = name, model
        self.scope = "test-scope-" + name
        self.available = True
        self.fail = fail
        self.calls = 0

    def complete(self, messages, **kwargs):
        self.calls += 1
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

    def plan(self, provider, model, priority):
        return FreeTierPlan(
            provider=provider, model=model, billing_mode="free_tier",
            verified_on=date.today(),
            evidence_url="https://provider.example/official/limits",
            evidence_kind="official_limits", account_region="BR",
            eligibility_verified=True, max_daily_calls=100,
            max_daily_tokens=100_000, reserve_percent=20, priority=priority,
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


if __name__ == "__main__":
    unittest.main()
