"""Offline tests for the fail-closed free-tier provider registry."""
import unittest
from datetime import date, timedelta

from affiliate_automation.llm.free_tier import (
    FreeTierPlan, FreeTierPolicyError, FreeTierRegistry,
    FreeTierOrchestrator, PreDispatchCapacityError, NoFreeCapacityError,
)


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
            self.plan(provider="primary", model="p/free", priority=1),
            self.plan(provider="backup", model="b/free", priority=2),
            self.plan(provider="stale", model="s/free", priority=0,
                      verified_on=date(2026, 12, 1)),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {
            "primary": Adapter("p/free"),
            "backup": Adapter("b/free"),
            "stale": Adapter("s/free"),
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
            self.plan(provider="primary", model="p/free", priority=1),
            self.plan(provider="backup", model="b/free", priority=2),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {"primary": Adapter("p/free"), "backup": Adapter("b/free")}
        usage = {name: {"calls": 0, "tokens_est": 0} for name in adapters}
        orchestrator = FreeTierOrchestrator(registry, adapters, lambda: usage)
        calls = []

        def dispatch(adapter, messages):
            calls.append(adapter.model)
            if adapter.model == "p/free":
                raise PreDispatchCapacityError("quota_rejected_before_dispatch")
            return {"model": adapter.model, "ok": True}

        result = orchestrator.execute([{"role": "user", "content": "x"}], dispatch=dispatch,
                                      today=date(2026, 12, 16))
        self.assertEqual(result, {"model": "b/free", "ok": True})
        self.assertEqual(calls, ["p/free", "b/free"])

    def test_orchestrator_never_fails_over_after_ambiguous_error(self):
        plans = [
            self.plan(provider="primary", model="p/free", priority=1),
            self.plan(provider="backup", model="b/free", priority=2),
        ]
        registry = FreeTierRegistry(plans)
        adapters = {"primary": Adapter("p/free"), "backup": Adapter("b/free")}
        usage = {name: {"calls": 0, "tokens_est": 0} for name in adapters}
        orchestrator = FreeTierOrchestrator(registry, adapters, lambda: usage)
        calls = []

        def dispatch(adapter, messages):
            calls.append(adapter.model)
            raise TimeoutError("dispatch outcome unknown")

        with self.assertRaises(TimeoutError):
            orchestrator.execute([{"role": "user", "content": "x"}], dispatch=dispatch,
                                 today=date(2026, 12, 16))
        self.assertEqual(calls, ["p/free"])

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


if __name__ == "__main__":
    unittest.main()
