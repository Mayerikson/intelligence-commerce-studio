# ICS — Free-tier runtime, provider evidence and deferred tasks

## Purpose

The LLM dispatch path is fail-closed and operates under a zero-incremental-cost policy. It does not discover, infer or assume provider quotas. A provider is eligible only when its free-tier plan, official evidence reference, account region and account eligibility have been explicitly configured and are still fresh.

The configuration records an operator attestation and an evidence pointer. The application does **not** independently certify that the linked page is official or that an account remains eligible. The owner must inspect the source and confirm the actual account terms before enabling a plan.

## Configuration

Add one entry per provider to `Settings.free_tier_plans`:

```json
{
  "free_tier_plans": [
    {
      "provider": "<unique-provider-slug>",
      "model": "<provider/model:free>",
      "billing_mode": "free_tier",
      "verified_on": "YYYY-MM-DD",
      "evidence_url": "https://<official-provider-domain>/<pricing-or-limits-page>",
      "evidence_kind": "official_pricing",
      "account_region": "<actual-account-region>",
      "eligibility_verified": true,
      "max_daily_calls": 0,
      "max_daily_tokens": 0,
      "reserve_percent": 20,
      "priority": 10,
      "paid_fallbacks": false,
      "base_url": "https://openrouter.ai/api/v1",
      "api_key_env": "ICS_OPENROUTER_KEY"
    }
  ],
  "free_tier_max_age_days": 7
}
```

The numeric quota values above are placeholders, not provider recommendations. Replace them only with values supported by the cited official evidence and confirmed for the actual account. A zero quota is intentionally ineligible. The API credential itself must exist only in the named environment variable; never put the secret in settings, source control, logs or provider evidence records. This implementation intentionally accepts only the OpenRouter API endpoint because its request contract enforces `max_price=0` and disables provider fallbacks. Generic OpenAI-compatible endpoints are rejected until they have a dedicated adapter that can prove hard zero-cost behavior.
Each configured plan must use a distinct OpenRouter account credential. Do not create multiple plan entries for the same account under different aliases: that would split one account's quota across independent ledgers. Additional provider APIs require a dedicated adapter and independent quota reconciliation before activation.

Required controls:
- `billing_mode` must be exactly `free_tier`.
- `model` must identify a non-empty OpenRouter model name ending in `:free` (a bare `:free` label is invalid).
- `evidence_kind` must be `official_pricing`, `official_limits` or `official_account_dashboard`.
- `evidence_url` must be HTTPS.
- `account_region` must match the account actually used.
- `eligibility_verified` must be explicitly true.
- `paid_fallbacks` must be false.
- Evidence older than `free_tier_max_age_days`, future-dated evidence, missing credentials or unreconciled usage makes the provider ineligible.

## Dispatch and quota semantics

1. The registry orders only providers with fresh evidence, an available credential, a zero-cost model and known remaining capacity.
2. The existing `PersistentRuntime` reserves quota in the durable SQLite or PostgreSQL Ledger before transport dispatch.
3. Provider-specific call and token ceilings are enforced atomically over a conservative rolling 24-hour window, independent of the provider's calendar reset timezone. The configured reserve is withheld from the published quota.
4. A typed `PreDispatchCapacityError` is emitted only when the durable reservation proves that no request was sent. Only this condition can select the next eligible provider.
5. A timeout, transport error, HTTP response, malformed completion or other ambiguous outcome does not trigger another provider. The reservation remains `UNKNOWN` or `FAILED` as appropriate.
6. Global purpose/model/token limits are not treated as provider capacity failures and do not trigger fallback.
7. The structured Research workflow preflights provider model, evidence freshness, credential availability and reconciled free capacity before reserving its search quota; invalid setup blocks that structured workflow without consuming search quota.
8. The bounded Market Intelligence discovery agent treats search and inference as independent capabilities. If inference is unavailable, it keeps the original query and continues only explicitly authorized search; it does not synthesize with an unapproved or unavailable model.
9. If no verified free inference capacity exists, the inference task is deferred. Paid routing and paid provider fallbacks are disabled.

Quota reconciliation compares the shared daily counters with durable runtime ledger rows for the current and preceding UTC day, then computes consumption over the rolling 24-hour window. If the counts do not match, the consumed call count remains conservatively visible, token consumption is `UNKNOWN`, and the provider is blocked rather than treated as having zero usage.

## Deferred task queue

The durable `llm_deferred_task` store contains only:
- operation/task identifier;
- purpose;
- SHA-256 hash of the request payload;
- requested model label;
- state, reason, attempt count and timestamps.

It never stores prompts, completions, API keys or credentials. A deferred task can be resumed only by explicitly resubmitting the identical payload with the same `operation_id`. A changed payload conflicts. A `RUNNING` claim abandoned for 120 seconds is recovered as `UNKNOWN`; malformed persisted records fail closed. `UNKNOWN` and `COMPLETED` tasks cannot be replayed. There is no automatic retry worker and no automatic paid fallback.

## Owner Workspace

The owner-only `GET /api/llm/overview` endpoint (scope `ics:read`) reports:
- configured providers and their evidence references;
- verification dates, region and eligibility attestation;
- internal call/token ceilings and reconciled usage;
- runtime readiness, including disabled external access, missing inference authorization, stale evidence, duplicate providers, model/configuration mismatch, missing credentials and unknown/exhausted capacity;
- deferred task metadata.
The displayed `READY` state is derived from the same external-inference authorization and configured-model consistency gates used by the runtime. It is an operational configuration indicator, not proof that a live provider request will succeed.

The endpoint is read-only. It does not add or approve providers, change quotas, dispatch work or authorize paid usage.

## Verification required before production enablement

- Confirm each evidence URL and account eligibility manually.
- Confirm that quota values are current for the provider, model and region.
- Confirm the environment variable is configured in the deployment secret store.
- Run the Linux, Windows and PostgreSQL contracts on the exact PR head SHA.
- Verify that no provider request occurs after a failed pre-dispatch reservation.
- Verify that timeout/HTTP errors do not dispatch to another provider.
- Verify that the deferred queue survives process restart and does not contain prompt text.
- Inspect Owner Workspace indicators and confirm unknown usage remains unknown.

A green offline suite is necessary but is not evidence of live provider eligibility or production integration.
