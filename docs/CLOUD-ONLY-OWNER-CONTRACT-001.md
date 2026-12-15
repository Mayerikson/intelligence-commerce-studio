# Cloud-only owner operating contract 001

Status: owner-approved operating constraint; cloud deployment remains pending.
Decision date: 2026-12-15.

## Non-negotiable owner experience

The owner uses ICS through a browser. No local installation, terminal, Windows CMD/PowerShell, local database, local Streamlit server, or local test execution is part of the owner's operating procedure.

All application services, databases, background jobs, integrations, media storage, and scheduled work must run on hosted infrastructure. GitHub-hosted Actions are acceptable for CI and repository automation; they are not a substitute for a deployed application.

Any local-only code, Streamlit smoke test, SQLite adapter, or developer command in this repository is development/test compatibility only. It must never be presented as a required owner action or as proof that the cloud application is deployed.

## Current verified boundary

- PostgreSQL adapter and cloud runtime selection exist in the repository.
- Cloud runtime fails closed if PostgreSQL configuration or OIDC verification is missing.
- An authenticated cloud HTTP API and scoped business endpoints exist.
- The API is not a complete browser UI.
- No cloud hosting provider has been provisioned or verified for this deployment.
- No real managed backup provider adapter or live cloud restore drill has been completed.
- No production data migration or production deployment is authorized by this document.

## Hosting and cost policy

1. Target recurring cash spend: R$ 0.
2. First candidate: Oracle Cloud Always Free, subject to account eligibility and actual regional capacity; free capacity is not guaranteed.
3. Never create an upgrade, paid instance, paid database, paid egress commitment, paid API, or paid add-on automatically.
4. If a free resource is unavailable, stop before provisioning and report the blocker. Do not silently switch to a paid tier.
5. A contingency cloud option may be evaluated only with an explicit maximum BRL spend, billing alerts, hard usage limits where technically enforceable, and a clear stop condition. Evaluation is not authorization to incur the cost.
6. Do not claim a billing alert is a hard spending cap unless the provider technically enforces it.
7. Keep secrets in the hosting provider's secret manager or protected environment configuration; never commit secrets or put them in logs.

## Required deployment sequence

1. Verify account eligibility and exact Always Free resource classification.
2. Confirm region capacity, VM shape, RAM, storage, network ingress, outbound egress, and any ancillary charges.
3. Pin and review application/runtime releases and deployment manifests.
4. Provision only resources proven to be within the approved free allowance.
5. Configure HTTPS ingress, OIDC issuer/audience/JWKS, owner subject, least-privilege scopes, and server-side secrets.
6. Connect PostgreSQL using the cloud runtime; fail deployment if it attempts SQLite fallback.
7. Implement provider-managed backup with encryption, retention, and isolated restore.
8. Execute and record a real restore drill; verify schema, revisions, audit events, and LLM ledger.
9. Deploy the browser-accessible private owner interface.
10. Run authenticated end-to-end acceptance tests from hosted CI or a hosted staging environment.
11. Only then consider a controlled owner pilot. Social publishing remains disabled unless separately approved.

## Release gates

A green unit-test suite is not deployment evidence. A successful local SQLite backup is not cloud backup evidence. A running HTTP health endpoint is not proof of a usable browser application.

Production readiness requires all of the following:
- private browser access over HTTPS;
- verified OIDC and owner-only authorization;
- PostgreSQL persistence and restart durability;
- provider-managed backup and a successful isolated restore;
- monitoring, error reporting, and documented recovery;
- a tested zero-cost deployment plan or a separately approved bounded-cost contingency;
- an end-to-end browser workflow covering product evidence, content draft, human approval, OpenPost draft, and results import;
- no automatic publication, spend, or external account mutation.

## Explicitly prohibited shortcuts

- Asking the owner to run commands or host the application on their computer.
- Describing a local test harness as the production operating mode.
- Deploying on a paid plan because free capacity is unavailable.
- Treating a cost alert as a hard cap without provider enforcement.
- Moving production data before backup and restore are proven.
- Enabling public registration, multi-tenant access, or autonomous publishing in this internal single-owner MVP.

## Next action

Finish the hosted CI gates for the managed-backup acceptance contract. Then implement the provider adapter and real isolated restore in a cloud staging environment only after the provider and cost envelope are verified. In parallel, scope the browser owner UI; do not expose the current API as if it were a finished product.
