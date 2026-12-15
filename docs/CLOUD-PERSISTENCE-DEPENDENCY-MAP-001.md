# Cloud Persistence Dependency Map 001

**Baseline:** `main` at `e54019f039544208a90a7b6884b351d37c18cdc8` (2026-12-15).
**Status:** PHASE 0 source inventory complete; Phase 1 partial implementation exists on `feat/cloud-native-runtime-001`.
**Production rule:** cloud-only. The owner's PC is never a production host, database, worker, scheduler or availability dependency.

## Confirmed local-only boundaries

| Area | Current implementation | Cloud migration requirement |
|---|---|---|
| Streamlit UI | `studio/streamlit_app.py` | Cloud web entrypoint; remove local token/path assumptions; owner-only managed identity |
| HTTP UI | `studio/web.py` binds to `127.0.0.1`, exact Host/Origin and process-local session | Replace with HTTPS reverse-proxy-aware cloud app, managed sessions, CSRF, expiry/revocation and rate limits; do not change bind address as a shortcut |
| Main domain store | `studio/store.py` directly owns `sqlite3.Connection`, SQLite DDL, qmark placeholders, savepoints, `INSERT OR IGNORE`, and `PRAGMA` backup/integrity | Define repository + transaction contracts; add PostgreSQL implementation with versioned migrations and concurrency-safe writes; retain SQLite adapter for tests/dev/import only |
| LLM quota/cache ledger | `llm/persistence.py` directly owns SQLite connection, `BEGIN IMMEDIATE`, `sqlite_master`, `INSERT OR REPLACE`, `INSERT OR IGNORE`, lease recovery and quota rows | Independent PostgreSQL repository/transaction implementation; preserve atomic reservation, idempotency, leases, UNKNOWN semantics and no-refund behavior |
| UI startup/auth | `streamlit_app.py` imports `local_access`, `ICS_LOCAL_OPERATOR_TOKEN`, `LOCALAPPDATA`/home path and opens private SQLite | Cloud auth adapter; database URL from secret manager; no local fallback in production |
| Local security helper | `studio/local_access.py` includes NTFS/POSIX ACL and local SQLite backup | Keep only as dev/legacy compatibility; production uses managed identity, DB roles, network policy and encrypted remote backups |
| Runtime packaging | Current `Dockerfile` packages finite CLI and `/data` volume | Separate web and worker entrypoints, health/readiness checks, non-root containers and persistent remote services |
| CI | `studio-offline.yml` tests Ubuntu/Windows offline behavior | Add PostgreSQL service-container contract tests, container build, security checks and migration/restore tests; CI is not production deployment |

## SQLite dependency inventory

### Main Store
- `revisions`: append-only versioned entity JSON.
- `events`: ordered audit events and SHA-256 body hashes.
- `quota`: per-day/provider counters.
- API methods: `atomic`, `get`, `list`, `put`, `reserve`, `backup`, `events`, `history`.
- Compatibility risks: connection exposed as `store.db`; nested savepoint semantics; SQLite-specific DDL and backup API; conditional quota increment currently expressed in SQLite SQL.

### LLM PersistentRuntime Ledger
- Tables include `runtime_migrations`, `runtime_ledger`, `runtime_claims`, `runtime_cache` and quota interaction.
- Critical invariants: reserve before dispatch; unique idempotency keys; atomic quota reservation; expired/interrupted reservations become UNKNOWN; no automatic refund or replay; cache opt-in only; secrets/prompts not persisted.
- The existing ledger must be migrated independently but consistently with the main Store; it must not be collapsed into an unbounded shared cache.

### Other paths
- `tests/python/test_local_access.py` verifies local OS ACLs and SQLite backup. Preserve these as development/legacy tests, and add cloud identity/DB backup tests rather than treating ACL tests as production acceptance.
- `studio/streamlit_app.py` directly assumes local filesystem for database and backup. Workbook/media/exports require durable object storage or a bounded, ephemeral upload path followed by durable object persistence.
- `studio/web.py` is loopback-only and process-session-based; it is not safe to expose via reverse proxy.

## Phase 1 implementation checkpoint

A first PostgreSQL `PostgresStore` adapter now exists at `src/affiliate_automation/studio/postgres_store.py`. It implements versioned additive migrations, append-only revisions/events, optimistic version checks, per-record advisory locks, atomic quota reservations and transaction contexts. Contract tests and a disposable PostgreSQL 16 CI workflow have been added. The optional driver is `.[postgres]`. A companion `llm/postgres_persistence.py` implements PostgreSQL reservations, quota locking, idempotency, lease recovery, cache integrity/eviction and ledger history. Both adapters have disposable-service contract tests in CI.

**Limitations:** the current Streamlit/HTTP application still instantiates SQLite; `studio/providers.py` still creates the LLM ledger from `store.path`; the LLM ledger has a PostgreSQL adapter prototype, but runtime provider wiring still constructs the SQLite ledger. Therefore this is a persistence prototype only, not production cloud persistence. The new hosted CI job must pass before adapter correctness is claimed. Backup/restore is intentionally delegated to managed PostgreSQL snapshots and is not yet implemented/tested.

## Phase 1 implementation order

1. Define narrow protocols for Store repositories and transaction boundaries without changing domain contracts.
2. Implement PostgreSQL schema/migrations and adapter for revisions/events/quota.
3. Implement PostgreSQL LLM ledger adapter preserving leases, idempotency, quota atomicity and UNKNOWN recovery.
4. Run the existing domain suite against SQLite and PostgreSQL contract fixtures.
5. Add concurrency tests for quota reservations, duplicate operation IDs, event ordering, savepoint/rollback behavior and process restart.
6. Add encrypted backup/restore verification into a disposable PostgreSQL database; prove row counts, event hashes and revision history.
7. Only after both adapters pass, wire cloud configuration fail-closed. Production must reject SQLite paths and missing DATABASE_URL rather than silently fall back.

## Non-goals / prohibited shortcuts

- Do not expose the existing loopback server by changing `127.0.0.1` to `0.0.0.0`.
- Do not point SQLite at a network share or attach ephemeral container storage as production persistence.
- Do not copy local ACL/token authentication into cloud.
- Do not migrate or delete any owner data before a dry run, checksums, isolated restore and explicit cutover gate.
- Do not select or provision a paid provider. No account registration, DNS, payment method, paid API, or production deployment is authorized by the cloud-only architecture approval alone.
- Do not invent a numeric contingency cap. Require the owner to set a BRL ceiling, duration, allowed provider/services and per-run limits before any paid contingency run.

## Exit criteria

Phase 1 is complete only when both repositories pass the same contract suite on SQLite and PostgreSQL; transaction/concurrency/idempotency/restart tests pass; a verified PostgreSQL backup restores with matching revision/event hashes; and production configuration fails closed if PostgreSQL is absent. No claim of cloud operation is valid until Phase 2/3 services are deployed and Phase 5 cutover gates pass.
