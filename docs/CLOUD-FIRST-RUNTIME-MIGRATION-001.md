# Cloud-First Runtime Migration 001

**Status:** approved direction; implementation plan  
**Branch:** architecture/cloud-first-runtime-001  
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

Baseline: R$ 0 incremental spend. Compare only platforms whose documented no-cost allowance can support persistent database/storage, worker/scheduler, secrets, HTTPS and backups. Oracle Always Free is a candidate only subject to region capacity, account eligibility and current quotas. Trial credits, sleeping instances, ephemeral disks or expiring databases are not production-ready. Produce a dated comparison of quotas, persistence, idle behavior, workers, backup/restore, region, egress, secrets and portability. Do not register accounts, provision resources, attach payment methods or incur charges without explicit approval. If no reliable zero-cost option satisfies minimum requirements, report the gap instead of silently selecting paid infrastructure.

## Delivery phases and acceptance gates

### Phase 0 — architecture and portability
Document the local/cloud boundary, map SQLite dependencies and define provider criteria. No production changes.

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

**Completion definition:** cloud-first means HTTPS browser access, durable remote database/object storage, workers and schedules independent of the owner's device, tested backups/restores, and transparent zero-cost limits. A Dockerfile alone is not deployment.
