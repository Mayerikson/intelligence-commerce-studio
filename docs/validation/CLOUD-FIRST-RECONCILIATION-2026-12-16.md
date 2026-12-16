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
| Owner experience | README.md; docs/CLOUD-ONLY-OWNER-CONTRACT-001.md | Browser-only operation is the approved owner contract. Local terminal/Streamlit/SQLite is not the owner workflow. |
| Cloud API | src/affiliate_automation/studio/cloud_server.py | Authenticated HTTP server and owner-scoped business routes exist, including static /app, /app-config, /health, and /api/*. |
| Identity | src/affiliate_automation/studio/cloud_auth.py | OIDC JWT verification is implemented; interactive identity provider configuration and production issuer/audience/JWKS are not proven live. |
| Runtime composition | src/affiliate_automation/studio/composition.py | Explicit cloud composition exists, but module comments say it is available for a future authenticated server entrypoint. |
| Persistence selection | src/affiliate_automation/studio/runtime_factory.py | Cloud mode requires DATABASE_URL PostgreSQL and fails closed; no SQLite fallback in cloud mode. |
| PostgreSQL | src/affiliate_automation/studio/postgres_store.py | Store adapter exists; local-file backup method intentionally raises NotImplementedError because cloud backup belongs to provider snapshots. |
| Browser UI | src/affiliate_automation/studio/web/owner.html and owner.js | Private owner browser interface and OIDC browser flow code exist. This does not prove the API/UI are hosted or reachable. |
| Packaging | Dockerfile; pyproject.toml | Docker image exists, but its default ENTRYPOINT is the CLI and CMD is --help. It is not a ready cloud web-service deployment command. |
| Deployment | Repository root inspection and docs/CLOUD-ONLY-OWNER-CONTRACT-001.md | No verified provider deployment, service manifest, managed ingress, secret configuration, production URL or live deployment evidence was found in this audit. |
| Backup/restore | docs/CLOUD-ONLY-OWNER-CONTRACT-001.md; postgres_store.py | Managed backup adapter and isolated cloud restore drill are explicitly pending. |
| Observability/recovery | Cloud-only contract | Monitoring, error reporting and recovery runbook are release requirements; live operational evidence was not found. |
| Commercial operations | Issue #51 and merged service modules | Product/content/approval/reconciliation capabilities are partly implemented and CI-tested. Live provider activation, OpenPost deployment and sales/payout data remain unverified. |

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

1. Complete a current-main deployment audit: exact application entrypoint, container command, hosting target, network/HTTPS ingress, OIDC configuration, secrets, PostgreSQL, media/artifact storage, backups, monitoring and recovery.
2. Determine the minimum zero-cost hosting path under the existing cloud-only contract. Oracle Always Free remains conditional on eligibility and regional capacity. Do not provision paid resources or incur spend.
3. Complete provider-managed backup and isolated restore before moving operational data.
4. Deploy the private Owner Workspace/API to a hosted staging environment and verify the exact release with authenticated browser acceptance tests.
5. Only after the cloud foundation is proven, continue the next unmet 15-day commercial deliverable: Product Intelligence, evidence-first Content Engine, approval/distribution draft/manual fallback, and affiliate results reconciliation.

The 15-day window and Issue #51 remain the governing plan. This audit is part of Days 1–3 foundation/reconciliation, not a new project or parallel workstream.

## Explicit non-actions

No cloud account/resource was provisioned. No billing or paid service was activated. No production data was migrated. No local database or token was accessed. No external account was changed. No content was published. Biblr integration remains deferred under Issue #84.
