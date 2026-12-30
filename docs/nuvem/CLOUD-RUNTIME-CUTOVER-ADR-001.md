# Cloud Runtime Cutover ADR 001 — PostgreSQL-backed hosted ICS

Date: 2026-12-15
Status: Architecture gate; implementation not authorized for production cutover
Scope: PR #57 / ICS-AFFILIATE-001 only

## Decision

Keep PostgreSQL adapters opt-in and keep the current application offline/local until the hosted runtime boundary is redesigned and tested. The next implementation increment must create an explicit persistence port and cloud runtime composition root. It must not merely replace the SQLite filename or expose the current local application to the internet.

## Verified baseline

- GitHub Actions PostgreSQL 16 contract run `49656399713` passed: Store 6/6 and LLM Ledger 5/5.
- PostgreSQL Store and LLM Ledger are separate adapters and are not currently selected by the application.
- The existing Streamlit entrypoint opens the private local Store and authenticates with `ICS_LOCAL_OPERATOR_TOKEN`; its UI explicitly states it has no OIDC or multi-user/cloud access.
- The HTTP server binds to `127.0.0.1`, checks the loopback Host/Origin and uses a same-process session token. It is intentionally not a public cloud server.
- `Studio` is typed around the concrete SQLite Store module; the OpenRouter provider constructs the SQLite Ledger from `store.path`.
- PostgreSQL Store currently exposes `db`/connection-oriented methods, while consumers and backup/export paths expect SQLite-specific attributes and local-file backup behavior. The PostgreSQL ledger does not yet implement the complete existing Ledger interface (including all retention/history semantics).
- The existing cloud migration documents describe adapters as prototypes, not production persistence.

## Required design before cutover

1. Define narrow persistence ports for Studio records, transactions, quotas, audit history, backup/restore and LLM ledger. Remove application dependence on `.path`, `.db`, raw SQL and local filesystem paths.
2. Add a single runtime composition root that chooses PostgreSQL only when an explicit cloud DATABASE_URL is present. Missing/invalid cloud configuration must fail closed; no silent SQLite fallback.
3. Split local owner authentication from hosted authentication. Hosted mode requires OIDC/session validation, CSRF/origin controls, secure cookies, role/tenant authorization and secret-manager injection. The local token/loopback trust model must never be reused as cloud authentication.
4. Replace local-file backup calls with managed PostgreSQL snapshots plus documented restore verification and retention. Verify export/import semantics separately.
5. Add hosted integration tests covering Studio service workflows, concurrent writes, quota/ledger atomicity, session isolation, authorization, migrations, backup/restore and process restart.
6. Only after those gates pass, select the lowest-cost suitable hosting plan and deployment topology. No paid resource, domain, DNS, payment method or production data migration is part of this ADR.

## Cost and operational guardrails

- No paid model or paid search API; preserve explicit zero-BRL inference budget.
- No always-on paid application server until revenue supports it. Evaluate a free-tier/sleeping app runtime and managed/free PostgreSQL allowances, verifying current quotas and inactivity behavior before selection.
- Set hard provider-side spending limits/alerts where available. If a provider cannot guarantee a zero-cost ceiling, do not activate it.
- Cloud availability is not guaranteed by a free tier. State cold-start, sleep, quota and backup limitations honestly.
- Never claim that the user's computer is required for hosted execution. GitHub-hosted CI is already executing independently in the cloud; production runtime is a separate pending deliverable.

## Acceptance criteria

- All existing service contract tests pass against both SQLite and PostgreSQL ports.
- No production code path accesses SQLite-only `.path` or `.db` attributes.
- Cloud mode refuses to start without valid PostgreSQL and hosted identity configuration.
- Hosted auth, tenant isolation, CSRF protections, migrations and restore drill pass CI/staging.
- No user/production data is migrated before a verified backup and rollback plan exists.
- Production deployment remains disabled until cost ceiling, provider limits and operational ownership are explicit.

## Next task

Implement the persistence ports and cloud composition root in a separate incremental commit on this PR, beginning with static dependency analysis and contract tests. Do not wire public ingress, weaken local security, deploy, migrate data, or activate paid resources in that increment.


## Implementation checkpoint — persistence ports (15/12/2026)

Added `studio/ports.py` defining runtime-checkable StorePort plus independent LedgerPort and provider-managed BackupPort contracts. `Studio` now types its persistence dependency against StorePort instead of the concrete SQLite Store. The SQLite adapter now exposes an explicit `backend='sqlite'` identity and `close()` lifecycle method. Added `tests/python/test_persistence_ports.py` to verify SQLite runtime conformance and the PostgreSQL adapter's required method surface without provisioning a database.

**Boundary:** this is the first interface extraction, not full decoupling. Existing Streamlit/HTTP composition still creates SQLite; UI/local access and export/backup code still rely on SQLite-specific paths/connection behavior. OpenRouter still constructs the SQLite LLM Ledger from `store.path`. PostgreSQL adapter does not yet implement provider snapshot/restore. No cloud composition root, hosted authentication, deployment, public ingress, data migration, or paid resource activation has occurred. GitHub Actions for the current head has not yet been observed; this increment is not CI-certified.


## Persistence port and fail-closed factory checkpoint (15/12/2026)

Added `studio/runtime_factory.py` with explicit `ICS_RUNTIME_MODE=local|cloud` selection. Local mode continues to use SQLite. Cloud mode requires `DATABASE_URL` with a PostgreSQL scheme, imports only `PostgresStore`, sanitizes connection failures and never falls back to SQLite. Unsupported modes fail closed. Added tests for local compatibility, missing/invalid cloud DSN, unknown mode and sanitized database connection failure.

Completed first port slice: `StorePort`, `LedgerPort`, `BackupPort`; `Studio` accepts `StorePort`; SQLite Store exposes backend identity and close lifecycle. Structural and factory tests were added, and the PostgreSQL workflow path filters now include all new port/factory files and tests.

**Not yet integrated:** current Streamlit/HTTP entrypoints do not call `build_store`; provider construction still creates SQLite LLM `Ledger` via `store.path`; cloud identity/authentication, managed backup/restore, app-level service tests and deployment are still pending. Current head CI has not yet appeared in GitHub Actions. No deployment, ingress, data migration, or paid resource activation.


## Durable LLM ledger injection checkpoint (15/12/2026)

Removed the direct `Ledger(self.store.path)` construction from `OpenRouter`. The provider now accepts an injected durable ledger and fails closed when a Store-backed invocation has no ledger. `Studio` accepts an optional ledger dependency and passes it to the default OpenRouter provider. `runtime_factory.build_ledger()` now selects SQLite Ledger only for local SQLite Store, or PostgreSQL Ledger only for cloud PostgreSQL Store and a PostgreSQL `DATABASE_URL`; mismatched backends and missing configuration fail closed. Local path use is isolated to local mode. Added local ledger factory coverage and expanded the PostgreSQL workflow path filter for provider changes.

**Still not wired end-to-end:** the actual Streamlit/HTTP entrypoints do not yet call `build_store` + `build_ledger` and pass both into `Studio`; hosted identity, backup/restore, and cloud app contract tests remain pending. CI for the current complete head must pass before this increment is certified. No public ingress, deploy, data migration, or paid resources.


## Shared composition checkpoint (15/12/2026)

Added `studio/composition.py` to construct a coherent Store + Ledger + Studio runtime and close partial resources on failure. Local composition is wired and covered by tests. Cloud composition deliberately fails closed: it requires an explicit identity mode and then reports that the OIDC verifier is not implemented. An environment flag is not authentication.

The existing Streamlit UI remains local-only and unchanged. Its local token, loopback assumptions, private-store opener and local backup UI must not be exposed in cloud mode. The composition module is a server-side building block, not a deployed public entrypoint. Added composition tests and expanded the hosted PostgreSQL workflow to execute the new port, factory and composition tests.

CI for the latest branch head is not yet confirmed. No OIDC provider, public ingress, deployment, production data migration or paid resources were configured.


## OIDC cloud API boundary checkpoint (15/12/2026)

Added `studio/cloud_auth.py` implementing OIDC JWT access-token verification with pinned RS256 algorithm, HTTPS JWKS endpoint, issuer/audience validation, required exp/iat/iss/aud/sub claims, 30-second clock leeway, bounded token length, and scope extraction. Signing keys are resolved via PyJWT's JWKS client; failures are sanitized. Added optional `cloud` dependency extra containing PyJWT crypto and psycopg.

Added `studio/cloud_server.py`, a separate authenticated read-only API entrypoint. `/health` exposes only liveness; `/api/state` requires a verified Bearer token and `ics:read`; mutation methods return 405. Security headers and no-store are set; request logging is suppressed. Registered `ics-cloud-api` script. Cloud composition now requires an actual verifier object, not an environment flag. Existing Streamlit and loopback owner server remain local-only and untouched.

Tests added for HTTP authentication boundary, public health isolation, read-only methods and composition verifier requirement. PostgreSQL workflow includes these tests. CI for latest head remains unconfirmed. Cloud API is a read-only foundation, not full product UI or write-capable operations. It must run behind a managed TLS ingress; no TLS is terminated by this process. No provider configured, no deploy, no public ingress, no data migration or paid resource activated.


## Cloud identity authorization checkpoint (15/12/2026)

Hardened the read-only cloud state endpoint with an explicit single-owner subject allowlist (`ICS_CLOUD_OWNER_SUBJECT`). A valid OIDC token and `ics:read` scope are no longer sufficient by themselves: the token subject must match the configured owner. Server startup fails if this owner binding is absent. Added an HTTP test proving a different authenticated subject receives 403. This is intentionally single-owner mode; it is not multi-tenant isolation. Do not onboard additional users or partners until tenant-scoped persistence and authorization are designed and tested.

No write endpoint was added. Existing mutations remain 405. No provider configuration, public ingress, deployment, data migration or paid service activation. Latest CI for the current head remains unverified.


## First scoped commercial write endpoint (15/12/2026)

Added `POST /api/products` as the first write operation in the cloud API. It requires a valid OIDC bearer token, the dedicated `ics:products:write` scope, and an exact match to `ICS_CLOUD_OWNER_SUBJECT`. It accepts only `application/json`, limits request bodies to 32 KiB, requires a JSON object, and delegates domain validation to `Studio.product`. Responses are no-store and generic errors avoid leaking internal details. Other mutation paths remain unavailable.

Added HTTP tests for content-type enforcement, successful owner-scoped product creation, rejection of a different authenticated subject, and continued blocking of unimplemented mutations. This remains single-owner and is not tenant-safe for multiple users. No production identity provider configured, no deployment, no ingress, no database migration, no paid resources. CI for latest branch head still requires hosted verification.


## Offer API increment (15/12/2026)

Added `POST /api/offers` guarded by `ics:offers:write` and the configured owner subject, delegating validation to `Studio.offer`. Added `PUT /api/offers/{offer_id}/link` guarded by the same dedicated scope; offer ID is taken from the path and passed to `Studio.link`, which enforces current version, approved manual destination checks, marketplace restrictions and allowed channels. Both operations require JSON and enforce a 32 KiB body limit. Other mutation routes remain unavailable. HTTP tests cover offer creation and affiliate-link validation. Still single-owner only; not multi-tenant. CI on the latest commit has not yet been checked. No merge, deployment, ingress, migration or paid resource activation.


## Research and content API increment (15/12/2026)

Added `POST /api/research` (scope `ics:research:run`) delegating to `Studio.research`, and `POST /api/content` (scope `ics:content:generate`) delegating to `Studio.generate`. Content generation returns a draft and explicitly reports `publication: DISABLED`; no automatic publishing is exposed. Both endpoints require OIDC owner authorization, JSON content type, bounded request body, and domain validation. Tests cover dedicated scope enforcement and the non-publishing response. No campaign mutation or external publishing endpoints have been opened. CI for latest head remains to be checked.


## Content approval and campaign workflow API increment (15/12/2026)

Added owner-scoped `POST /api/campaigns` requiring `ics:campaigns:write`; added `POST /api/campaigns/{id}/approve` requiring the separate `ics:campaigns:approve`; added `POST /api/content/{id}/approve` requiring `ics:content:approve`. These delegate to Studio domain methods, preserving version checks, evidence checks, required human review flags and destination confirmation. Responses explicitly state `publication: DISABLED`; approval is for manual export workflow only and does not publish. Added HTTP tests for campaign creation/approval and denial when approval scope is absent. No public publishing route added. Hosted CI still needs verification.


## Authenticated campaign ZIP export (15/12/2026)

Added `GET /api/campaigns/{id}/export`, requiring a verified OIDC token, exact configured owner subject and dedicated `ics:campaigns:export` scope. The endpoint delegates to `Studio.export`, which verifies current campaign/content approvals and writes an export ledger record with the archive SHA-256. The API returns a base64-encoded ZIP payload, filename, media type, SHA-256 and `publication: NOT_PUBLISHED`; it does not call any publisher. Added HTTP tests for byte integrity, response metadata and rejection without the export scope. Latest hosted CI has not yet been verified.


## Affiliate results import API (15/12/2026)

Added `POST /api/results`, requiring OIDC, configured owner subject and dedicated `ics:results:import` scope. The endpoint delegates to `Studio.results`, which validates marketplace, report and row identifiers, bounded metrics, source URL and native-origin evidence, then imports the batch atomically with conflict detection and immutable history. The API labels attribution `reported_only`; imported reports are not represented as independently verified sales or commissions. HTTP tests cover scope denial and successful delegation. Hosted CI on the latest branch head still needs verification.


## Owner-scoped reported performance dashboard (15/12/2026)

Added `GET /api/dashboard`, requiring OIDC, configured owner subject and dedicated `ics:dashboard:read` scope. It aggregates imported marketplace result rows by marketplace and in total: clicks, attributed/approved/cancelled orders and pending/approved/paid commissions (integer BRL cents). Response explicitly marks `attribution: reported_only` and `independently_verified: false`; it does not represent imported reports as reconciled revenue. Added HTTP tests for aggregate arithmetic, marketplace grouping and scope denial. Latest hosted CI remains unverified.


## Scoped audit events endpoint (15/12/2026)

Added `GET /api/audit`, requiring OIDC, configured owner subject and dedicated `ics:audit:read` scope. It exposes the existing append-only event records separately from the full commercial state and returns count plus a completeness indicator for the current 100-event window. This endpoint does not mutate records. Added HTTP tests for successful retrieval and missing-scope denial. Pagination and export of full audit history remain future work; the current store contract returns only its latest 100 events.


## Cursor-paginated audit history (15/12/2026)

Extended both SQLite and PostgreSQL Store adapters with `events(limit=50, before_seq=None)`, validating page sizes (1–100) and positive sequence cursors. The cloud `GET /api/audit` endpoint now accepts `limit` and `before_seq`, returns `has_more` and `next_before_seq`, and rejects unknown or malformed pagination parameters. Ordering is descending by immutable event sequence and subsequent pages use strict `seq < cursor` to avoid overlap. Added cloud HTTP tests for multiple pages, final-page behavior and invalid limits, plus PostgreSQL Store contract coverage. This removes the former hard 100-event API ceiling while retaining bounded responses.


## Commission reconciliation records (15/12/2026)

Added `POST /api/reconciliation`, protected by OIDC, configured owner subject and dedicated `ics:reconciliation:write` scope. A reconciliation observation must reference an existing imported marketplace result row and include marketplace/report/row identifiers, external settlement reference, status (`PENDING`, `APPROVED`, `PAID`, `CANCELLED`, `REVERSED`), integer BRL cents, observation timestamp and evidence URL. Settlement references are deterministic and idempotent; conflicting reuse is rejected. Records are append-only Store entities. Dashboard now reports operator-evidence settlement totals by status separately from marketplace-reported commissions, and explicitly marks them as not independently verified. This records operator-supplied evidence; it does not automatically verify marketplace payouts or infer state transitions.


## CI regression repair — durable LLM Ledger wiring (15/12/2026)

The Market Intelligence Pilot workflow exposed a compatibility regression: `OpenRouter(store=...)` no longer resolved the durable Ledger and instead failed closed, breaking legacy offline facade tests. Restored the intended adapter composition by resolving `build_ledger(store)` only after inference authorization preflight succeeds. Local mode derives the SQLite Ledger from the local Store; cloud mode requires the matching PostgreSQL Store and `DATABASE_URL`, with no SQLite fallback. Also corrected the runtime-factory test to mock the lazily imported PostgreSQL adapter module rather than patching an attribute that is not imported at module load. This addresses the identified root causes; the new GitHub Actions runs must confirm the fix before merge.


## Offline and PostgreSQL CI suite separation (15/12/2026)

The offline regression runner previously discovered PostgreSQL-only contract tests without a configured DSN/driver, causing 13 intentional skips and a failing no-skips policy. The suite now filters the dedicated PostgreSQL contract modules from offline discovery; it does not mark them skipped or weaken assertions. The optional-driver structural test was moved out of the offline persistence-port module into test_postgres_port_contract.py. The PostgreSQL service workflow now explicitly runs that structural contract alongside Store, Ledger, persistence-port, runtime-factory, composition and cloud-server tests. This preserves strict no-skips semantics in offline CI while keeping database-dependent contracts mandatory in the dedicated PostgreSQL service job.


## Market Intelligence offline matrix correction (15/12/2026)

The Market Intelligence Pilot workflow embeds its own unittest discovery in `.github/workflows/studio-offline.yml`; updating `tools/verify_mvp_regressions.py` alone did not affect this job. The Linux full-baseline matrix now filters the three dedicated PostgreSQL contract modules (including `_FailedTest` import placeholders) from offline discovery. The Windows matrix retains its narrower explicit offline test list. PostgreSQL contracts remain mandatory in `postgres-contract.yml`, which passed on the preceding head. This corrects the actual workflow that produced the missing-psycopg failure; fresh Actions runs are required to confirm.
