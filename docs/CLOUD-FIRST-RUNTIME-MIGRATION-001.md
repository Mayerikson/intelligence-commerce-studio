# Cloud-First Runtime Migration 001

**Status:** owner-confirmed cloud-only target; Phase 0 complete; Phase 1 implementation in progress  
**Branch:** feat/cloud-native-runtime-001  
**Decision:** the owner's Windows computer is a development client only, never the production host, database, scheduler, worker or availability dependency.

## Verified current boundary

The current Streamlit interface and Studio web server are local-only. The web server binds to 127.0.0.1, checks exact Host/Origin and uses a process-local session. The local data store is SQLite on a local path; Windows ACL/POSIX permission helpers protect that private directory. The manual explicitly prohibits tunnels, reverse proxies and network exposure. The Dockerfile packages the finite CLI, not a production web service. Current GitHub Actions run offline test suites, not production deployments. Provider integrations are disabled by default and guarded by zero-cost settings.

Changing the bind address or exposing the existing app through a proxy is not an acceptable migration.

## Target architecture

Keep a private, single-workspace modular monolith. Do not introduce public registration, SaaS tenancy or billing.

- HTTPS web application with mature owner authentication, secure sessions, CSRF protection, rate limits and authorization on every write.
- PostgreSQL as the authoritative cloud database for revisions, events, quotas, approvals, campaign sources and job state. Retain SQLite for local development, fixtures and controlled import/export.
- Object storage for uploaded workbooks, media, exports and backup artifacts; persist hashes, metadata and object references in PostgreSQL.
- Separately supervised worker and persistent scheduler for research, scoring, content generation, evaluation, reporting and maintenance. Start with a database-backed queue if it avoids a paid Redis dependency; require leases, idempotency, bounded retries and dead-letter visibility.
- Provider gateway with OpenRouter preferred and Gemini alternate, plus independent search adapters. Free-only mode must fail closed; no paid fallback or silent model switch.
- Structured redacted logs, metrics, traces, model/prompt versions, token/cost ledger, approval audit and operational alerts.
- CI/CD builds and tests containers; deployment only after target and secrets are configured.

## Data portability

Introduce a repository/transaction interface so domain services no longer depend directly on sqlite3. Implement PostgreSQL additively; preserve the SQLite adapter. Use versioned, non-destructive migrations. Build a dry-run-first import utility that reports counts, hashes, conflicts and skipped rows. Preserve revision history, event hashes, quotas, provenance and UNKNOWN fields. Test backup and restore into an isolated database before any cutover. Keep the original local database untouched and recoverable.

## Security gates

- Owner-only managed identity; no static shared token as internet authentication.
- HTTPS, secure HttpOnly/SameSite cookies, CSRF protection, session expiry/revocation.
- Secrets in a deployment secret manager, never Git, logs, frontend or database.
- Least privilege; restrict database network access to web/worker identities.
- Validate and bound file uploads; SSRF protection and outbound egress allowlists.
- Per-workflow/provider budgets, token/request caps, concurrency, timeouts and retry limits.
- Automated encrypted backups with retention and a rehearsed restore.
- No public registration or partner accounts.

## Autonomy and approval

Agents should perform research, evidence collection, comparisons, scoring, draft creation, content adaptation, evaluation and reporting without manual copy/paste by the owner. Human approval is a policy gate for publication, commercial messages, spending, purchases, paid plans, account/security changes and other irreversible external actions. Routine internal reads, analysis, drafts, tests and reversible repository changes can proceed autonomously within bounded budgets and permissions.

## Hosting and cost decision

**Operating policy: free-first with owner-authorized, capped contingency execution.**

- Normal mode has a hard R$ 0 recurring-spend ceiling. Use free tiers, cached/reusable results, deterministic processing and queued work.
- The system must alert the owner when a free quota is near exhaustion, exhausted, a provider is unavailable, or work is accumulating. The alert must identify affected tasks, what remains operational, recovery expectations and the optional contingency.
- Provide an owner-controlled **Contingency Cloud Run** option, OFF by default. It is temporary execution for exceptional integration/workload windows, not a standing subscription or always-on paid worker.
- Before activation, require explicit authorization of: maximum total budget in BRL, maximum duration/window, allowed providers/services, per-run or per-task limits and expiry. Show an estimate and obtain confirmation before starting.
- Enforce a hard spending cap in the ICS gateway and, where supported, the provider billing controls. If an enforceable cap cannot be verified, paid contingency stays disabled. No auto top-up, overage, paid fallback or renewal.
- Stop scheduling paid jobs at the budget, duration or expiry boundary. Persist checkpoints, safely finish or cancel in-flight work, queue remaining tasks and report actual usage.
- Continuous paid infrastructure may be proposed only after verified realized net operating revenue can cover its forecast cost. Require a separate owner approval and a new budget; never use projected revenue as evidence.
- The owner may revoke authorization at any time. Audit enablement, changes, runs, stops and cost estimates.

Baseline: R$ 0 incremental spend. Compare only platforms whose documented no-cost allowance can support persistent database/storage, worker/scheduler, secrets, HTTPS and backups. Oracle Always Free is a candidate only subject to region capacity, account eligibility and current quotas. Trial credits, sleeping instances, ephemeral disks or expiring databases are not production-ready. Produce a dated comparison of quotas, persistence, idle behavior, workers, backup/restore, region, egress, secrets and portability. Do not register accounts, provision resources, attach payment methods or incur charges without explicit approval. If no reliable zero-cost option satisfies minimum requirements, report the gap instead of silently selecting paid infrastructure.

## Delivery phases and acceptance gates

### Phase 0 — architecture and portability
Document the local/cloud boundary, map SQLite dependencies, define provider criteria and specify the zero-cost/contingency policy. No production changes.

### Phase 1 — persistence
Repository protocol, PostgreSQL adapter, versioned migrations, transaction/concurrency/idempotency tests, backup/restore. Acceptance: domain suite passes against both adapters and restore/integrity checks pass.

### Phase 2 — cloud web and identity
Containerized web app, managed owner authentication, HTTPS, CSRF/session controls, health/readiness endpoints and separate worker. Acceptance: security and authorization tests pass; no unauthenticated data exposure.

### Phase 3 — jobs and AI gateway
Durable queue/scheduler, OpenRouter/Gemini/search adapters, quota/cost ledger and evals. Acceptance: restart/replay, provider outage, budget exhaustion and prompt-injection tests pass.

### Phase 4 — staging migration
Select a no-cost target only after provider comparison and explicit environment authorization. Import sanitized data; run e2e and restore tests; rehearse rollback.

### Phase 5 — production cutover
Explicit go/no-go, verified data migration, HTTPS/domain, approved providers and owner-only access. Acceptance: the owner uses a browser from any device and app/database/workers/schedules continue with the owner's computer powered off.

## Guardrails

No merge of PR #49 or #54 in this architecture change; no changes to PR #44; no paid hosting, domains, API credits, account registration or payment methods; no deployment, DNS changes, publication, marketplace account access, destructive migration or local data deletion.

## Immediate engineering tasks

1. Map direct SQLite calls and transaction assumptions in Store, runtime ledger, quota and backup.
2. Define repository/transaction protocols preserving append-only revisions and event integrity.
3. Prototype PostgreSQL using disposable CI service containers.
4. Replace local-only authentication assumptions with an identity-provider boundary.
5. Separate web and worker container entrypoints; add health checks and non-root runtime.
6. Add deployment templates only after hosting comparison.
7. Implement a cost/quota state machine (FREE, QUOTA_WARNING, FREE_EXHAUSTED, CONTINGENCY_AWAITING_APPROVAL, CONTINGENCY_ACTIVE, CONTINGENCY_CAPPED, RECOVERY) with durable audit events.
8. Add alert delivery adapters and an owner-facing contingency authorization screen; no paid execution until a provider hard cap and budget verification are demonstrated.
9. Add tests for quota exhaustion, provider outage, alert delivery failure, stale approval, revoked authorization, budget boundary, duration expiry, restart/replay and zero-cost default.

**Completion definition:** cloud-first means HTTPS browser access, durable remote database/object storage, workers and schedules independent of the owner's device, tested backups/restores, and transparent zero-cost limits. A Dockerfile alone is not deployment.


## Owner confirmation — 2026-12-15

The owner reconfirmed that production must be cloud-only. Do not ask the owner to run commands, install dependencies, host the service, import data from the PC or keep the PC powered on. All development checks should run through GitHub-hosted CI and authorized cloud tooling.

The exact cost policy is **Option D / Zero Cost First + Paid Contingency**:

- Normal operation: R$ 0 recurring spend.
- Contingency: temporary cloud execution only, OFF by default; alert the owner when necessary.
- Before a paid contingency run, obtain a separate explicit approval specifying a hard total BRL cap, duration/window, permitted provider/services, per-run/task limits and expiry. The numeric cap is not yet set; never invent one.
- Continuous paid infrastructure is permitted for consideration only after sufficient realized net revenue, and requires separate approval and a new budget. Projected revenue is not sufficient.
- No auto-renewal, auto top-up, overage or silent paid fallback.

PostgreSQL is the intended authoritative production database. SQLite remains a development/test/controlled import-export adapter only. Streamlit Community Cloud was previously selected as a candidate web destination, but persistence, background workers, scheduler, secrets and backup capabilities must be verified before it can be accepted as a complete target. Oracle Always Free remains a conditional candidate, not a provisioned resource or approved paid fallback. No provider account registration, payment method, resource provisioning, DNS or production deployment is authorized by this confirmation.

## Implementation checkpoint — 2026-12-15

- Phase 0 source inventory: COMPLETE. See [Cloud Persistence Dependency Map 001](CLOUD-PERSISTENCE-DEPENDENCY-MAP-001.md).
- Phase 1 PostgreSQL adapter/migrations/contracts: NOT STARTED; this branch begins the implementation work.
- Current main is not cloud production-ready. Streamlit and the HTTP server are local-only; both use local token/session assumptions and SQLite filesystem paths. The existing Dockerfile is a finite CLI image, not the cloud web/worker deployment.
- Branch: `feat/cloud-native-runtime-001`, created from main `e54019f039544208a90a7b6884b351d37c18cdc8`.
- Agent guidance now explicitly prohibits treating the owner's PC or local SQLite as production dependencies.

**Implementation checkpoint:** Added `studio/postgres_store.py` with versioned additive schema, append-only revisions/events, advisory-lock optimistic writes, atomic quota reservations and nested transaction support. Added an optional `psycopg` extra, PostgreSQL contract tests and a disposable PostgreSQL 16 GitHub Actions workflow. The adapter is not yet wired into the web app or LLM ledger. SQLite remains the active app backend. Hosted CI evidence is pending.

**Next action:** complete PostgreSQL LLM ledger parity and run both adapter contract suites against disposable CI services; do not claim cloud readiness or deploy. Do not deploy or provision cloud resources until the provider comparison and explicit authorization gates are satisfied.


**CI finding (15/12/2026):** The first hosted PostgreSQL Store run reached PostgreSQL 16 and passed migration, rollback, optimistic concurrency, quota concurrency and invalid-DSN checks. One assertion failed because the test selected the newest revision event but compared it to the first revision hash. The assertion now checks that the first revision hash exists in the append-only event history. The workflow path filter now includes the PostgreSQL LLM adapter and its contract test. The corrected commit is pushed; a hosted run for the corrected head is not yet visible, so the fix is not certified. The first run stopped at the Store suite; the LLM ledger suite did not execute.