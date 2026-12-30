# ICS Cloud-first architecture reconciliation — 2026-12-16

**Repository:** Mayerikson/intelligence-commerce-studio  
**Canonical branch:** main  
**Canonical delivery tracker:** [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)  
**Owner decision:** cloud-first browser operation; Windows is development/homologation only.  
**Status:** architecture code partially present; cloud deployment NOT VERIFIED.

## Executive finding

The repository contains a cloud-oriented authenticated HTTP API, an OIDC verifier, PostgreSQL persistence selection and a browser Owner Workspace. This is meaningful implementation, but it is not evidence of a deployed cloud application.

The approved cloud-only contract explicitly states that no hosting provider has been provisioned or verified, no managed backup/restore drill has completed, and production deployment remains pending. Do not tell the owner that ICS is already live in the cloud.

## Evidence from current main

| Area | Evidence | Finding |
|---|---|---|
| Owner experience | README.md; docs/nuvem/CLOUD-ONLY-OWNER-CONTRACT-001.md | Browser-only operation is the approved owner contract. Local terminal/Streamlit/SQLite is not the owner workflow. |
| Cloud API | src/affiliate_automation/studio/cloud_server.py | Authenticated HTTP server and owner-scoped business routes exist, including static /app, /app-config, /health, and /api/*. |
| Identity | src/affiliate_automation/studio/cloud_auth.py | OIDC JWT verification is implemented; interactive identity provider configuration and production issuer/audience/JWKS are not proven live. |
| Runtime composition | pyproject.toml (`ics-cloud-api`), src/affiliate_automation/studio/cloud_server.py (`main`), composition.py | Authenticated cloud HTTP entrypoint is registered and composes OIDC + PostgreSQL runtime. Startup requires `ICS_RUNTIME_MODE=cloud`, explicit bind host, OIDC config and `ICS_CLOUD_OWNER_SUBJECT`. Runtime startup is implemented; provider deployment/configuration is not verified. |
| Persistence selection | src/affiliate_automation/studio/runtime_factory.py | Cloud mode requires DATABASE_URL PostgreSQL and fails closed; no SQLite fallback in cloud mode. |
| PostgreSQL | src/affiliate_automation/studio/postgres_store.py | Store adapter exists; local-file backup method intentionally raises NotImplementedError because cloud backup belongs to provider snapshots. |
| Browser UI | src/affiliate_automation/studio/web/owner.html and owner.js | Private owner browser interface and OIDC browser flow code exist. This does not prove the API/UI are hosted or reachable. |
| Packaging | Dockerfile; pyproject.toml | Dockerfile now installs the `[cloud]` extra, sets `ICS_RUNTIME_MODE=cloud` and `ICS_CLOUD_BIND=0.0.0.0`, runs non-root, exposes `/data` as a volume, and uses `ENTRYPOINT ["ics-cloud-api"]`. The prior CLI `--help` entrypoint finding is obsolete. Container build/CI is verified; real provider startup, ingress and persistence remain NOT_VERIFIED. |
| Deployment | Repository root inspection and docs/nuvem/CLOUD-ONLY-OWNER-CONTRACT-001.md | No verified provider deployment, service manifest, managed ingress, secret configuration, production URL or live deployment evidence was found in this audit. |
| Backup/restore | docs/nuvem/CLOUD-ONLY-OWNER-CONTRACT-001.md; postgres_store.py | Managed backup adapter and isolated cloud restore drill are explicitly pending. |
| Observability/recovery | Cloud-only contract | Monitoring, error reporting and recovery runbook are release requirements; live operational evidence was not found. |
| Commercial operations | Issue #51; PRs #105/#106; merged service modules | OpenPost v9.16.0 draft-only HTTP adapter and owner-scoped persisted draft workflow are integrated on main (PR #106 merge `bc79afaf34a67e3e62d7b16649e7b0583e0ba388`). Exact PR-head Cloud Container, PostgreSQL, Market Intelligence Linux/Windows and complete Linux/Windows baseline workflows passed. No OpenPost instance, token, social account, live draft or publication exists; sales/payout data remain unverified. |

## Important distinctions

- Implemented: code exists in current main.
- Tested: CI or test evidence exists for a specific commit.
- Deployable: packaging and hosting configuration are complete enough to run safely in the intended environment.
- Deployed: a provider is provisioned and the exact release is running.
- Operational: authenticated browser workflow, durable persistence, backups, restore, monitoring and end-to-end acceptance have been verified.

Do not collapse these states into a single "done" status.

## Workbook decision

The XLSX campaign workbook is a source/planning artifact, not the ICS application and not a required local runtime. Its six selected links and 17 schedule rows are historical campaign records. Keep identities, price and commission UNKNOWN until direct evidence is available.

Do not require import into local Windows/SQLite. Reuse canonical source records already available in the cloud data model where they exist. If a gap in cloud intake is demonstrated, choose one canonical cloud ingestion path after this audit; do not create duplicate import flows.

PR #86 is Draft / paused pending this architecture decision. It must not be merged merely to satisfy an obsolete local-import step.

## Priority sequence inside Issue #51

1. Keep the now-registered `ics-cloud-api` container entrypoint aligned with the deployment contract; verify its startup configuration, readiness probe, OIDC settings and PostgreSQL-only behavior in a disposable environment.
2. Determine the minimum zero-cost hosting path under the cloud-only contract, including actual account eligibility, region capacity, storage/egress and ancillary charges. Oracle Always Free is not assumed available; no paid fallback is permitted.
3. Resolve OpenPost v9.16.0 AGPL-3.0-only obligations for the intended self-hosted use before deploying or modifying the upstream service.
4. Complete provider-managed encrypted backup and isolated restore before moving operational data; include the OpenPost database and media store in the recovery design.
5. Deploy the private Owner Workspace/API and separate OpenPost service to a disposable hosted staging environment only after gates 2–4 pass; verify HTTPS, real OIDC callback, owner isolation, PostgreSQL restart durability, draft-only API round-trip and teardown.
6. Continue the remaining Issue #51 commercial deliverables in sequence: validate existing Product Intelligence records, complete audiovisual production, approval/distribution and affiliate results reconciliation.

The 15-day window and Issue #51 remain the governing plan. This audit is part of Days 1–3 foundation/reconciliation, not a new project or parallel workstream.

## Explicit non-actions

No cloud account/resource was provisioned. No billing or paid service was activated. No production data was migrated. No local database or token was accessed. No external account was changed. No content was published. Biblr integration remains deferred under Issue #84.


## Zero-cost hosting feasibility — 2026-12-17

This is a bounded assessment of two previously considered free-tier components, not a provider approval or deployment authorization.

| Candidate | Published free-tier constraints | Decision for ICS/OpenPost |
|---|---|---|
| Render Free Web Service | Sleeps after 15 minutes without inbound traffic; local filesystem is ephemeral; free web services cannot attach persistent disks; Render explicitly says not to use free instances for production. | REJECTED as the operational application host. |
| Render Free Postgres | 1 GB, expires after 30 days, no backups and no managed connection pooling. | REJECTED as the operational database. |
| Neon Free Postgres | 100 compute-hours per project/month, 1 GB storage and scale-to-zero after 5 minutes. | Possible disposable development database only; not sufficient evidence of production durability/recovery. |

OpenPost's current self-hosting documentation confirms that its default deployment stores PostgreSQL under `/data/postgres` and media under `/data/media`; it supports S3-compatible media storage as an alternative. Its backup guidance requires preserving database, media, deployment files and secrets as one recovery set; external PostgreSQL/S3 require separate backups. These requirements are not satisfied by an ephemeral application filesystem.

**Decision:** no zero-cost production deployment path has been proven. Do not deploy ICS or OpenPost on Render Free, do not treat a 30-day database as durable, and do not provision any resource or add a payment method to bypass these limits. Oracle Always Free is not assumed available or selected. Keep the integrated draft-only code and manual distribution fallback; resume hosting only when a genuinely durable, zero-cost option is verified or the owner separately changes the budget decision.

**External references (official):**
- Render free-tier limits: https://render.com/docs/free
- Render persistent disks: https://render.com/docs/disks
- Neon free plan limits: https://neon.com/docs/introduction/pro-plan#free-plan
- OpenPost self-hosting storage/configuration: https://openpo.st/docs/self-hosting/configuration
- OpenPost backup and restore: https://openpo.st/docs/self-hosting/maintenance
- OpenPost AGPL-3.0-only license: https://github.com/getopenpost/openpost/blob/main/LICENSE

This assessment is technical, not legal advice. The OpenPost AGPL-3.0-only obligations must be reviewed for the exact intended use and any modifications before deployment.
