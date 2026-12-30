# Cloud-only owner operating contract 001

Status: owner-approved operating constraint; cloud deployment remains pending.
Decision date: 2026-12-17.

## Non-negotiable owner experience

The owner uses ICS through a browser. No local installation, terminal, Windows CMD/PowerShell, local database, local Streamlit server, or owner-run process is part of the operating procedure.

All application services, databases, background jobs, integrations, media storage and scheduled work must run on hosted infrastructure. GitHub-hosted Actions are acceptable for CI and repository automation; they are not a substitute for a deployed application.

Any local-only code, Streamlit smoke test, SQLite adapter, or developer command in this repository is development/test compatibility only. It must never be presented as a required owner action or as proof that the cloud application is deployed.

## Current verified boundary

- The private browser Owner Workspace is implemented in source and served by the cloud HTTP application at `/app`; its login configuration is exposed separately at `/app-config`.
- The Owner Workspace includes campaign source intake, human source verification and separate candidate creation. These are code-level capabilities, not proof of a live hosted session.
- The cloud API requires OIDC bearer validation, dedicated scopes and the configured owner subject.
- Cloud runtime selection requires PostgreSQL and fails closed rather than falling back to SQLite.
- `/readyz` verifies that the selected Store is PostgreSQL and responds to `ping()`. It does not verify interactive OIDC login, browser workflows, backup/restore or deployment availability.
- A provider-neutral `BackupPort` acceptance contract exists and requires a created snapshot, isolated restore and integrity checks for schema, revisions, audit events and LLM ledger.
- No hosting provider has been provisioned or verified for this deployment.
- No provider-specific backup adapter or real hosted isolated restore drill has been completed.
- No live browser E2E, production data migration or production deployment is proven.

## Hosting and cost policy

1. Target recurring cash spend: R$ 0.
2. Oracle Cloud trial/Always Free was evaluated and declined by the owner. It is not an active candidate and must not be provisioned.
3. Render Free is rejected for production use. Render states that Free instances are not for production applications; Free web services spin down after 15 minutes idle and use an ephemeral filesystem. Render Free Postgres expires after 30 days and does not support backups. References: [Render Free services](https://render.com/docs/free), [Render FAQ](https://render.com/docs/faq).
4. Neon Free is a possible synthetic-staging database candidate, not an approved production database under the current recovery requirements. Current official limits include 1 GB storage per project, 100 CU-hours/project/month, 5 GB public transfer/project/month, a six-hour instant-restore history window capped at 1 GB of changes, one manual snapshot, and no scheduled backup schedules on Free. Manual snapshot storage is listed at $0.09/GB-month, so it is treated as potentially billable and is not approved under the R$ 0 rule without explicit confirmation. References: [Neon plans](https://neon.com/docs/introduction/plans).
5. Auth0 Free is an OIDC candidate only, not selected or configured. Its published Free tier includes up to 25,000 monthly active users; custom domains require card verification. Use of a default tenant domain may avoid the custom-domain requirement, but actual account eligibility and the app integration remain unverified. Reference: [Auth0 pricing](https://auth0.com/pricing).
6. No complete zero-cost combination of compute, PostgreSQL, OIDC and recoverability has been approved. A database free tier alone does not solve the compute-host requirement.
7. Never create an upgrade, paid instance, paid database, paid egress commitment, paid API, paid add-on, or payment method automatically.
8. If a free resource is unavailable or its terms do not satisfy the acceptance criteria, stop before provisioning and report the blocker. Do not silently switch to a paid tier.
9. A contingency cloud option may be evaluated only with an explicit maximum BRL spend, billing alerts, hard usage limits where technically enforceable, and a clear stop condition. Evaluation is not authorization to incur cost.
10. Keep secrets in the hosting provider's secret manager or protected environment configuration; never commit secrets or put them in logs.

## Provider feasibility update — 2026-12-17

No complete production combination of compute, PostgreSQL, OIDC and recoverability currently satisfies the R$ 0/no-card requirement. See [CLOUD-PROVIDER-FEASIBILITY-001](CLOUD-PROVIDER-FEASIBILITY-001.md) for the current comparison and official sources.

- Railway Free is a possible disposable synthetic-staging candidate only: $5 monthly usage credit, no card, but services and PostgreSQL sleep after 5–10 minutes, only one 0.5 GB volume is available, and scheduled backup schedules are not included on Free. Manual backup storage is billable. No staging resource may be provisioned without separate explicit owner approval.
- Koyeb Free has no persistent volume on its free web service and scales to zero; its free PostgreSQL is limited to five active hours.
- Cloudflare Python Workers run on Pyodide; threading is non-functional and the filesystem is ephemeral, so the current threaded Python cloud container is not a drop-in deployment.
- Cloud Run's no-cost usage quota still requires an active Cloud Billing account and usage above quota is chargeable.
- These options do not change the existing decision: keep production undeployed until the complete browser, persistence, recovery and cost gates pass.

## Required deployment sequence

1. Select a compute host that supports the existing Python cloud application, a browser-accessible HTTPS endpoint, stable service operation and the R$ 0 constraint.
2. Select a PostgreSQL service whose free-tier limits, retention, snapshots, restore and egress meet the accepted recovery objective.
3. Select an OIDC provider whose issuer, audience, JWKS, redirect and owner-scope model are compatible with the existing verifier.
4. Verify region, account eligibility, quotas, data processing terms, idle behavior, storage persistence, egress, billing/overage behavior and teardown for every provider.
5. Pin and review application/runtime releases and deployment manifests.
6. Provision only disposable synthetic staging resources after all provider and cost gates are documented and the owner has explicitly approved provisioning.
7. Configure HTTPS ingress, OIDC issuer/audience/JWKS, client ID, redirect URI, owner subject, least-privilege scopes and server-side secrets.
8. Connect PostgreSQL using cloud runtime; fail deployment if SQLite fallback is attempted.
9. Implement the selected provider's managed backup/restore adapter, then execute a real isolated restore drill. Verify schema, revisions, audit events and LLM ledger.
10. Run authenticated browser E2E for login, source verification, product candidate, content draft, human approval, OpenPost draft and results import.
11. Record teardown and confirm that all disposable resources are deleted and no billable resource remains.
12. Only then consider a controlled owner pilot. Social publishing remains disabled unless separately approved.

## Release gates

A green unit-test suite is not deployment evidence. A successful local SQLite backup is not cloud backup evidence. A passing PostgreSQL contract test is not a provider restore drill. A running HTTP health endpoint is not proof of a usable browser application.

Production readiness requires all of the following:
- private browser access over HTTPS;
- verified OIDC login and owner-only authorization;
- PostgreSQL persistence across restart;
- provider-managed backup and a successful isolated restore;
- monitoring, error reporting and documented recovery;
- a tested zero-cost deployment plan or a separately approved bounded-cost contingency;
- an end-to-end browser workflow covering product evidence, content draft, human approval, OpenPost draft and results import;
- no automatic publication, spend or external account mutation.

## Explicitly prohibited shortcuts

- Asking the owner to run commands or host the application on their computer.
- Describing a local test harness as the production operating mode.
- Deploying on a paid plan because free capacity is unavailable.
- Treating a cost alert as a hard cap without provider enforcement.
- Moving production data before backup and restore are proven.
- Enabling public registration, multi-tenant access or autonomous publishing in this internal single-owner MVP.

## Next action

Keep the system undeployed while evaluating a fully zero-cost compute/PostgreSQL/OIDC combination. Render Free is not a production option; Neon Free can support bounded synthetic staging but does not provide scheduled backups or more than six hours of restore history. Do not provision Oracle. If no provider combination satisfies the owner's cost and recovery requirements, report that blocker rather than shipping an unreliable production deployment.
