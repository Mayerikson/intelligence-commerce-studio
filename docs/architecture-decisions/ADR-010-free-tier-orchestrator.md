# ADR-010 — Free-Tier Orchestrator and zero-incremental-cost policy

- Status: PROPOSED / implementation in progress
- Date: 2026-12-16
- Scope: ICS now; provider-neutral contract designed for later Biblr adoption under its own repository/issue governance.
- Financial invariant: incremental cash spend for AI and infrastructure is BRL 0.

## Context

The current ICS mainline already contains an isolated inference runtime, OpenRouter adapter, durable SQLite/PostgreSQL reservation ledgers, per-provider daily call accounting, purpose/model/token limits, idempotency, conservative UNKNOWN recovery, and opt-in response caching. Those capabilities must be reused, not duplicated.

The missing layer is a centrally governed, provider-neutral free-tier registry that verifies current plan eligibility, records verification age, defines conservative internal ceilings below published quotas, and selects only providers with known remaining capacity. A free model name alone is not evidence of a zero-cost route.

## Decision

1. Reuse affiliate_automation.llm.Runtime, PersistentRuntime, Ledger, PostgresLedger, and the existing Studio quota table as the execution and accounting primitives.
2. Add a provider registry whose plans explicitly identify provider/model, billing mode, verification date, daily call/token quotas, reserve percentage and priority.
3. Reject paid/unknown billing modes, paid fallback flags, invalid quotas and duplicate provider identities at configuration time.
4. Treat plans older than the configured verification age, future-dated plans, missing adapters, mismatched models, adapters not declaring zero_cost is True, unknown usage, or exhausted internal ceilings as ineligible.
5. Keep a safety reserve (default 20% in the first policy implementation). Internal ceilings are computed below the provider's published quota; the published quota is never the operating target.
6. Provider failover must be conservative: only pre-dispatch, known quota/capacity rejection may advance to the next eligible free provider. A timeout, connection loss after dispatch, malformed response, or other uncertain result consumes the reservation and becomes UNKNOWN/FAILED; it must not be replayed automatically against another provider.
7. When no verified free capacity remains, queue/defer the task or use a deterministic/local path. Never call a paid endpoint, trial, credit balance, second account, key rotation, proxy or other quota-circumvention route.
8. Never assume free-tier limits are permanent. Store the source/evidence and last verification timestamp with deployment configuration; refresh before expiry. Unknown or stale plans are disabled.
9. The registry and policy engine are transport-neutral. ICS integrates it first. Biblr adoption requires a separately reviewed change under Biblr's own issue/repository controls; no direct cross-repository code mutation is part of this ICS change.
10. Existing human gates remain: no automatic publication, DMs, purchases, financial transactions, provider account creation, paid upgrades or production deployment.

## Current implementation status

- Existing runtime and persistent ledgers: PRESENT on main.
- New free_tier.py registry eligibility and internal ceiling policy: IMPLEMENTED on feature branch.
- Offline unit tests for freshness, quota headroom, adapter identity, paid-route rejection, duplicate providers and fallback ordering: IMPLEMENTED on feature branch.
- Provider-plan evidence ingestion and account/region verification: NOT IMPLEMENTED.
- Durable provider-plan registry UI and owner alerts: NOT IMPLEMENTED.
- Multi-provider dispatch/failover integrated into the production ICS call path: NOT IMPLEMENTED.
- Queue/defer integration for exhausted capacity: NOT IMPLEMENTED.
- Biblr integration: DEFERRED to its own approved issue.

## Acceptance criteria before production activation

- Provider plan evidence (official terms/limits, region/account eligibility, reset windows, rate limits, model ID and billing conditions) is recorded and current.
- A plan with unknown/stale evidence or unknown quota is blocked before network dispatch.
- Daily provider call/token usage is reserved atomically before dispatch, with the internal reserve applied across concurrent requests and all ICS workers.
- No timeout/ambiguous post-dispatch error is automatically retried or failed over.
- Only explicitly verified free routes are eligible; paid fallback is impossible by configuration and tests.
- Exhaustion queues/defer tasks without network dispatch.
- Exact-SHA Linux and Windows tests cover policy and persistence boundaries.
- Owner Workspace exposes usage, remaining internal headroom, verification age, blocked routes and reset metadata without exposing credentials or prompts.
- Hosted staging, actual account/region eligibility, backup/restore and independent review gates remain mandatory before merge/deployment.

## Consequences

This decision prevents unexpected spend but may pause work when free quotas are exhausted or provider terms cannot be verified. That is intentional: availability is subordinate to the R$ 0 invariant.
