# ADR-012 — Task-based model routing and account-scoped quota governance

- Status: PROPOSED
- Date: 2026-12-17
- Scope: ICS first; provider-neutral contract may be adopted by Biblr and PIA only through their own repository changes.
- Financial invariant: incremental AI spend remains BRL 0.
- Relationship: extends ADR-010; does not replace the existing Runtime, PersistentRuntime, FreeTierRegistry, SQLite/PostgreSQL ledgers or authorization policy.

## Context

The current mainline already contains and uses the free-tier execution path:
- `Studio OpenRouter` configuration builds `FreeTierPlan` records and OpenRouter adapters.
- `FreeTierPersistentRuntime` selects an eligible route and invokes the existing `PersistentRuntime`.
- The persistent ledger reserves before dispatch and reconciles usage.
- Only a proven pre-dispatch provider-capacity rejection may advance to another eligible route.
- Timeouts, HTTP failures and ambiguous outcomes are not replayed.
- The OpenRouter adapter sets `max_price.prompt=0`, `max_price.completion=0` and `allow_fallbacks=false`.

The current plan model binds one provider identity to one model and the current configuration rejects duplicate credential fingerprints across plans. That is conservative for quota accounting, but it does not yet express the desired architecture cleanly: one OpenRouter account credential available to multiple projects and multiple model choices, with model selection based on task type and without multiplying the account's quota.

A model router must not be implemented by creating aliases for one account. That would split accounting and could exceed the account's real free allowance.

## Decision proposal

### 1. Separate account, adapter and model identities

Introduce three distinct identities:

- **Provider account**: the actual OpenRouter account and its credential reference. It owns the authoritative account-level quota and reconciliation identity.
- **Model adapter**: a configured route through that account to one exact model ID. Multiple adapters may reference the same account.
- **Model capability profile**: reviewed metadata describing supported task classes, context/output limits, modality, structured-output support, latency/quality benchmark results, verification date and eligibility state.

Credential material remains in each deployment's secret manager/environment injection. Reusing one account key across projects means injecting the same secret reference/value into each authorized project environment; it does not mean committing a key, copying it into source, exposing it to a browser, or sharing a runtime database.

### 2. Aggregate quota by account, not by model alias

All model adapters backed by the same OpenRouter account must reserve against one shared account-level ledger identity. Per-model and per-purpose ceilings remain additional, stricter limits.

Required invariant:

`account_reserved + account_consumed <= verified_account_ceiling`

The ceiling must be below the provider-published quota by the configured safety reserve (initial default 20%). Unknown usage, unreconciled counters, stale plan evidence or account identity ambiguity blocks every model route for that account.

Do not count the same account's quota independently for different model IDs. Do not rotate keys, create accounts, use aliases, proxies or other quota-circumvention mechanisms.

### 3. Deterministic task routing; no LLM needed to choose an LLM

The first router must use explicit task metadata and deterministic policy, not a model-generated routing decision. Each caller supplies a bounded task class and constraints. Examples:

- `extract_structured`
- `classify`
- `summarize`
- `research_synthesis`
- `long_form_script`
- `code_generation`
- `complex_reasoning`

The router filters candidates by verified free eligibility, capability compatibility, context/output limits, data-handling policy and remaining account quota. It then ranks only the eligible candidates using benchmark evidence for the requested task class.

Use the least capable/lowest-cost eligible model that meets the acceptance threshold. Since this release is zero-incremental-cost only, price is a hard gate, not a ranking bonus. A larger LLM is not selected merely because it is larger.

If no model meets the threshold, defer the task or return a typed unavailable result. Do not silently downgrade factual quality or switch to a paid model.

### 4. SLM and LLM policy

SLM/LLM is descriptive metadata, not a trust or quality guarantee. A small model may be preferred for classification, extraction and short summaries when it passes the task-specific benchmark. A larger model may be selected for complex synthesis or long-form reasoning only when it is eligible and demonstrates a measurable quality advantage.

No model is promoted based solely on provider marketing, model name, popularity or an LLM's self-assessment.

### 5. Benchmark contract

Maintain fixed, versioned fixtures per task class. Record:
- exact provider account reference (non-secret ID), provider and model ID;
- prompt/fixture hash, task class and router policy version;
- schema/contract pass rate and evidence-grounding score;
- human quality score where semantic quality matters;
- latency, timeout/failure rate, input/output token usage;
- verified pricing/billing mode, account region, evidence URL and verification date.

Benchmarks must be offline by default. Live calls require a separately enabled, explicitly zero-cost route and bounded call/token reservations. Synthetic benchmark data only; no private campaign or customer data.

### 6. Dispatch and recovery

Reuse the current `FreeTierPersistentRuntime` and ledger ports. The router may select a candidate, but it must not bypass the existing reservation path.

- Reserve account, model and purpose ceilings atomically before transport.
- Fail over only after a typed, proven pre-dispatch capacity rejection.
- Do not fail over after timeout, connection loss, HTTP response, malformed completion or any ambiguous/post-dispatch outcome.
- Persist deferrals without storing prompts or completions.
- Preserve idempotency and UNKNOWN recovery.
- Keep global purpose/model/token policy failures distinct from provider capacity failures.

### 7. Images, audio and video remain separate

This ADR covers text inference only. Image generation/search, speech synthesis, transcription and video rendering have independent provider registries, rights checks, budgets and artifact storage. A text model must never be selected as an image or media renderer.

### 8. Cross-project reuse boundary

ICS is the reference implementation. Biblr and PIA may consume the contract later through separately reviewed repository-specific PRs. Do not share SQLite files, PostgreSQL schemas, credentials, task queues or project budgets across repositories. A shared secret manager may distribute a single account credential reference, while each project retains independent authorization, task identity, audit trail and budget reservation against the account-level ceiling.

## Implementation sequence

1. Add account identity and shared account quota reservation/reconciliation without changing current single-account behavior.
2. Add model capability profiles and deterministic task-class routing behind a disabled-by-default feature flag.
3. Add offline tests for same-account multi-model aggregation, concurrent reservations, duplicate account aliases, stale evidence, unknown usage, paid route rejection and no ambiguous failover.
4. Add fixed task benchmarks and a read-only owner report showing route decision, evidence age, account headroom and reason for rejection. Never expose credentials or prompts.
5. Enable only after exact-HEAD Linux, Windows and PostgreSQL contract workflows pass and a real account's official quota/region/eligibility evidence is owner-verified.

## Non-goals

- No new paid provider, billing, trial or GPU service.
- No automatic provider discovery that assumes a model is free.
- No automatic model-generated routing policy.
- No local SLM downloads or local inference.
- No OmniRoute dependency unless a later benchmark proves it materially improves routing while preserving these invariants.
- No changes to Biblr or PIA in this ADR.
- No image, voice, video or publication activation.

## Acceptance criteria

- One OpenRouter account can expose multiple model routes without multiplying account quota.
- Account quota reservation is atomic across models and concurrent workers.
- Per-model and per-purpose limits are independently enforced.
- Every selected model is explicitly verified as zero-incremental-cost for the actual account and region.
- The router selects by task class and measured capability, not model size or marketing claims.
- No paid route, paid fallback, key rotation or quota circumvention is possible.
- Ambiguous dispatch outcomes are never replayed.
- No model is enabled by default merely because it appears in a catalog.
- Existing ICS workflows remain unchanged when the router is disabled.
