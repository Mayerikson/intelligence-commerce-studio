"""Offline adversarial tests for deterministic account-scoped task routing."""
import unittest
from datetime import date, timedelta

from affiliate_automation.llm.task_router import (
    AccountUsage, ModelCapability, ModelUsage, ProviderAccount,
    TaskModelRouter, TaskRequest, TaskRoutingError,
)


TODAY = date(2026, 12, 17)


def account(**changes):
    values = dict(
        account_id="openrouter-account-a", provider="openrouter",
        billing_mode="free_tier", verified_on=TODAY,
        evidence_url="https://openrouter.ai/docs/limits",
        evidence_kind="official_limits", account_region="BR",
        eligibility_verified=True, max_daily_calls=100,
        max_daily_tokens=100_000, reserve_percent=20,
    )
    values.update(changes)
    return ProviderAccount(**values)


def model(route_id, model_id, *, account_id="openrouter-account-a",
          quality=None, priority=100, json_mode=True, verified_on=TODAY,
          max_calls=30, max_tokens=30_000):
    return ModelCapability(
        route_id=route_id, account_id=account_id, model_id=model_id,
        task_quality=quality or {"classify": 0.95, "summarize": 0.86},
        max_context_tokens=16_000, max_output_tokens=4_000,
        supports_json=json_mode, zero_cost=True, paid_fallbacks=False,
        verified_on=verified_on, benchmark_revision="bench-v1",
        priority=priority, max_daily_calls=max_calls,
        max_daily_tokens=max_tokens,
        evidence_url="https://openrouter.ai/models/vendor/model",
        evidence_kind="official_model_catalog",
    )


def usage(account_calls=0, account_tokens=0, **route_calls):
    return (
        {"openrouter-account-a": AccountUsage(account_calls, account_tokens)},
        {route: ModelUsage(calls, 0) for route, calls in route_calls.items()},
    )


class TaskModelRouterTests(unittest.TestCase):
    def test_two_models_share_one_account_quota_snapshot(self):
        router = TaskModelRouter(
            [account()],
            [model("small", "vendor/small:free", priority=1),
             model("large", "vendor/large:free", priority=2)],
        )
        account_usage, model_usage = usage(account_calls=79, small=0, large=0)
        result = router.select(
            TaskRequest("classify", 100, 100),
            account_usage=account_usage, model_usage=model_usage, today=TODAY,
        )
        self.assertEqual(result.route_id, "small")
        self.assertEqual(result.account_calls_remaining, 1)
        self.assertEqual(result.model_tokens_remaining, 30_000)

    def test_account_quota_exhaustion_blocks_every_model_on_account(self):
        router = TaskModelRouter(
            [account()],
            [model("small", "vendor/small:free"),
             model("large", "vendor/large:free")],
        )
        account_usage, model_usage = usage(account_calls=80, small=0, large=0)
        with self.assertRaisesRegex(TaskRoutingError, "no_verified_route_for_task"):
            router.select(TaskRequest("classify", 100, 100),
                          account_usage=account_usage, model_usage=model_usage, today=TODAY)

    def test_selects_only_model_meeting_task_quality_threshold(self):
        router = TaskModelRouter(
            [account()],
            [model("slm", "vendor/slm:free", quality={"research_synthesis": 0.72}, priority=1),
             model("llm", "vendor/llm:free", quality={"research_synthesis": 0.91}, priority=2)],
        )
        account_usage, model_usage = usage(slm=0, llm=0)
        result = router.select(
            TaskRequest("research_synthesis", 1000, 800, minimum_quality=0.85),
            account_usage=account_usage, model_usage=model_usage, today=TODAY,
        )
        self.assertEqual(result.route_id, "llm")

    def test_unknown_account_usage_fails_closed(self):
        router = TaskModelRouter([account()], [model("small", "vendor/small:free")])
        with self.assertRaisesRegex(TaskRoutingError, "no_verified_route_for_task"):
            router.select(TaskRequest("classify", 10, 10),
                          account_usage={}, model_usage={"small": ModelUsage(0, 0)}, today=TODAY)

    def test_unknown_model_usage_fails_closed(self):
        router = TaskModelRouter([account()], [model("small", "vendor/small:free")])
        with self.assertRaisesRegex(TaskRoutingError, "no_verified_route_for_task"):
            router.select(TaskRequest("classify", 10, 10),
                          account_usage={"openrouter-account-a": AccountUsage(0, 0)},
                          model_usage={}, today=TODAY)

    def test_stale_account_or_model_evidence_blocks_route(self):
        stale = TODAY - timedelta(days=8)
        for accounts, models in (
            ([account(verified_on=stale)], [model("small", "vendor/small:free")]),
            ([account()], [model("small", "vendor/small:free", verified_on=stale)]),
        ):
            router = TaskModelRouter(accounts, models, max_evidence_age_days=7)
            account_usage, model_usage = usage(small=0)
            with self.assertRaises(TaskRoutingError):
                router.select(TaskRequest("classify", 10, 10),
                              account_usage=account_usage, model_usage=model_usage, today=TODAY)

    def test_paid_route_and_unknown_billing_are_rejected_at_ingestion(self):
        with self.assertRaises(TaskRoutingError):
            account(billing_mode="unknown")
        with self.assertRaises(TaskRoutingError):
            model("paid", "vendor/model")
        with self.assertRaises(TaskRoutingError):
            ModelCapability(
                route_id="paid", account_id="openrouter-account-a",
                model_id="vendor/model:free", task_quality={"classify": 0.99},
                max_context_tokens=1000, max_output_tokens=100,
                supports_json=True, zero_cost=True, paid_fallbacks=True,
                verified_on=TODAY, benchmark_revision="bench-v1",
                evidence_url="https://openrouter.ai/models/vendor/model",
                evidence_kind="official_model_catalog",
            )

    def test_model_level_quota_is_additional_to_account_quota(self):
        router = TaskModelRouter(
            [account()],
            [model("small", "vendor/small:free", max_calls=1)],
        )
        account_usage, model_usage = usage(small=1)
        with self.assertRaises(TaskRoutingError):
            router.select(TaskRequest("classify", 10, 10),
                          account_usage=account_usage, model_usage=model_usage, today=TODAY)

    def test_json_and_context_constraints_are_enforced(self):
        router = TaskModelRouter(
            [account()],
            [model("no-json", "vendor/no-json:free", json_mode=False)],
        )
        account_usage, model_usage = usage(**{"no-json": 0})
        with self.assertRaises(TaskRoutingError):
            router.select(TaskRequest("classify", 10, 10, requires_json=True),
                          account_usage=account_usage, model_usage=model_usage, today=TODAY)
        with self.assertRaises(TaskRoutingError):
            router.select(TaskRequest("classify", 15_000, 2_000),
                          account_usage=account_usage, model_usage=model_usage, today=TODAY)

    def test_duplicate_account_and_route_ids_are_rejected(self):
        with self.assertRaisesRegex(TaskRoutingError, "duplicate_account_identity"):
            TaskModelRouter([account(), account()], [])
        with self.assertRaisesRegex(TaskRoutingError, "duplicate_model_route"):
            TaskModelRouter([account()], [
                model("same", "vendor/a:free"), model("same", "vendor/b:free")
            ])

    def test_owner_report_is_read_only_and_excludes_secrets_and_prompts(self):
        router = TaskModelRouter(
            [account()],
            [model("small", "vendor/small:free")],
        )
        account_usage, model_usage = usage(account_calls=2, small=1)
        report = router.owner_report(
            account_usage=account_usage, model_usage=model_usage, today=TODAY
        )
        self.assertTrue(report["read_only"])
        self.assertFalse(report["contains_secrets"])
        self.assertFalse(report["contains_prompts"])
        self.assertEqual(report["routes"][0]["status"], "eligible_snapshot")
        self.assertEqual(report["routes"][0]["account_calls_remaining"], 78)
        self.assertNotIn("api_key", str(report).lower())
        self.assertNotIn("prompt", report["routes"][0])

    def test_owner_report_blocks_untrusted_model_evidence_and_exhausted_tokens(self):
        capability = ModelCapability(
            route_id="untrusted-route", account_id="openrouter-account-a",
            model_id="vendor/untrusted:free", task_quality={"classify": 0.95},
            max_context_tokens=16_000, max_output_tokens=4_000,
            supports_json=True, zero_cost=True, paid_fallbacks=False,
            verified_on=TODAY, benchmark_revision="bench-v1", priority=1,
            max_daily_calls=10, max_daily_tokens=100,
            evidence_url="https://example.invalid/models/vendor/untrusted",
            evidence_kind="official_model_catalog",
        )
        router = TaskModelRouter([account()], [capability])
        report = router.owner_report(
            account_usage={"openrouter-account-a": AccountUsage(0, 0)},
            model_usage={"untrusted-route": ModelUsage(0, 100)},
            today=TODAY,
        )
        route = report["routes"][0]
        self.assertEqual(route["status"], "blocked")
        self.assertIn("model_evidence_not_official", route["reason"])
        self.assertIn("model_token_ceiling_reached", route["reason"])
        self.assertEqual(route["model_tokens_remaining"], 0)

    def test_owner_report_marks_unknown_usage_blocked(self):
        router = TaskModelRouter(
            [account()], [model("small", "vendor/small:free")]
        )
        report = router.owner_report(
            account_usage={}, model_usage={}, today=TODAY
        )
        self.assertEqual(report["routes"][0]["status"], "blocked")
        self.assertIn("account_usage_unknown", report["routes"][0]["reason"])
        self.assertIn("model_usage_unknown", report["routes"][0]["reason"])

    def test_account_token_ceiling_blocks_route(self):
        router = TaskModelRouter([account()], [model("small", "vendor/small:free")])
        account_usage, model_usage = usage(account_tokens=79_950, small=0)
        with self.assertRaises(TaskRoutingError):
            router.select(TaskRequest("classify", 100, 100),
                          account_usage=account_usage, model_usage=model_usage, today=TODAY)


if __name__ == "__main__":
    unittest.main()
