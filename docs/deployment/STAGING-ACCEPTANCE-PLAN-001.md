# ICS cloud staging acceptance plan 001

Status: PREPARATION ONLY — no provider selected, no cloud resource provisioned, no secrets or production data configured.
Owner constraint: browser-only operation; production runtime must not depend on the owner's computer.
Cost ceiling: R$ 0 incremental spend. Any provider that requires payment, paid verification, paid ingress, paid database, paid backup, paid egress commitment or paid add-on is rejected unless the owner separately approves a bounded budget.

## 1. Current implementation boundary

Implemented in the reviewed branch:
- Docker image starts `ics-cloud-api`, installs the cloud extra and runs as UID 10001.
- Cloud runtime requires PostgreSQL and OIDC; it does not fall back to SQLite.
- OIDC access tokens are verified for RS256 signature, issuer, audience, expiry, issue time and subject.
- Business routes enforce a configured single-owner subject and endpoint-specific scopes.
- Private browser Owner Workspace is served at `/app`; browser login uses Authorization Code + PKCE.
- `/health` reports process liveness only.
- `/readyz` reports readiness only when the runtime backend is PostgreSQL and `SELECT 1` succeeds.
- External publishing remains disabled; distribution must remain draft/manual until separately accepted.

Not implemented or not proven:
- Live provider deployment, public HTTPS ingress and DNS.
- Live OIDC tenant/client configuration and end-to-end browser callback.
- Provider-managed encrypted backup, retention and isolated restore.
- Production monitoring, alerting, resource sizing and recovery runbook.
- Real browser E2E against a live test OIDC client and hosted staging. The private Owner Workspace now implements content draft/edit/review, campaign create/approve/manual ZIP export, CSV results import and commission reconciliation through owner-scoped APIs, but these flows have not yet been exercised end-to-end in a browser with a real identity provider.
- Any live marketplace connector or autonomous publishing.

## 2. Provider eligibility gate — no provisioning

A candidate may proceed to staging only after all answers below are evidenced from current official provider terms and console screens:

1. Is the account a conventional account permitted for business use (not a time-limited educational tenancy)?
2. Are compute, persistent disk, PostgreSQL, HTTPS ingress, DNS, backup and required network traffic all within a genuine zero-cost allowance?
3. Is the free allocation available in a usable region and guaranteed for the expected test period, or subject to reclamation/idle suspension?
4. Are there card, identity, support, bandwidth, IP, logging, snapshot, storage or egress charges?
5. Can the owner access the private app by browser without keeping a PC online?
6. Can all resources be deleted without residual charges?
7. Is there a written stop condition if a free quota/capacity is unavailable?

**Hard stop:** if any required component is paid, unclear, or unavailable, do not create the resource and do not silently switch to a trial or paid tier. Record the blocker and evaluate another provider only under the same R$ 0 rule. The educational Oracle offer is explicitly excluded.

## 2A. Initial public-provider screening (16 Dec 2026)

This is a documentary screening only. It does not authorize signup, account linking, provisioning or entering payment details.

| Candidate | Verified public free allowance / limitation | Preliminary decision |
|---|---|---|
| Render Free Web Service | Docker-capable, managed TLS and no card advertised; 512 MB RAM, spins down after 15 idle minutes, local filesystem is ephemeral, and free services may restart. Render explicitly says not to use Free instances for production. | Possible short-lived staging only, not production. |
| Render Free Postgres | 1 GB, expires 30 days after creation, no backups. | Reject as durable ICS database; do not store irreplaceable data. |
| Neon Free Postgres | Official FAQ currently reports 1 GB storage/project, 100 CU-hours/project/month, 5 GB egress and scale-to-zero; free plan includes a six-hour instant-restore window. | Possible disposable staging database, not yet accepted as the only recovery strategy. |
| Google Cloud Compute Engine Free Tier | One e2-micro VM, 30 GB standard disk and 1 GB outbound transfer/month, restricted to three US regions. | Technically possible for a constrained test, but region/egress/VM limits and billing-account exposure make it a weak fit; no selection. |
| Oracle educational offer | The owner's supplied ONE/Alura terms prohibit business use and close the tenancy after 30 days. Oracle's public FAQ also says Cloud Free Trials are unavailable to individual customer accounts in Brazil. | Excluded. Do not use this educational account for ICS. A separate conventional OCI eligibility review is not assumed. |

### Evidence sources

- Render free service limitations: https://render.com/docs/free
- Render Docker free hosting: https://render.com/hosting/docker
- Neon free plan limits and restore window: https://neon.com/faqs
- Google Cloud Free Tier Compute Engine regions and quotas: https://docs.cloud.google.com/free/docs/free-cloud-features
- Oracle Cloud Free Tier FAQ: https://www.oracle.com/cloud/free/faq/

### Screening conclusion

Render Free + Neon Free may be evaluated as a **temporary synthetic-data staging combination only**, subject to account eligibility, terms, region selection, outbound-traffic behavior and confirmation that no payment method or paid feature is required. Render's sleep/restart behavior makes it unsuitable as a production availability target, and its own free Postgres must not be used because it expires after 30 days without backups.

No provider is selected. No account was created or connected. No billing method, secret, domain, database or deployment was configured. The staging test must be disposable and teardown must be proven. A separate durable zero-cost production architecture remains unresolved.

## 3. Disposable staging topology

- One private application container from a pinned image digest/source SHA.
- One isolated PostgreSQL database with a disposable staging-only account.
- One HTTPS ingress/reverse proxy; no direct public exposure of the container's HTTP port.
- One test-only OIDC client/tenant; no production client, personal production account token or marketplace credentials.
- Secret values injected through provider secret management; no secrets in GitHub, Docker build args, image layers, logs or issue comments.
- Restrict ingress to the minimum required paths and administrative access. PostgreSQL must not be publicly reachable.
- Synthetic test records only. Do not import the owner's real campaign workbook or real affiliate data during initial staging.

## 4. Configuration contract

Required environment values:
- `ICS_RUNTIME_MODE=cloud`
- `ICS_CLOUD_BIND=0.0.0.0`
- `PORT=<provider-assigned-port>`
- `DATABASE_URL=<secret PostgreSQL DSN>`
- `ICS_OIDC_ISSUER=<exact HTTPS issuer>`
- `ICS_OIDC_AUDIENCE=<staging API audience>`
- `ICS_OIDC_JWKS_URL=<HTTPS JWKS URL>`
- `ICS_CLOUD_OWNER_SUBJECT=<exact test-owner sub>`
- `ICS_OIDC_CLIENT_ID=<public staging client id>`
- `ICS_OIDC_REDIRECT_URI=https://<staging-host>/app`

The identity provider must issue access tokens with only the scopes required by the tested workflow. Start with a test owner and the minimum scopes for read-only validation; add write scopes only for the specific test case. Never use a production identity subject in staging.

## 5. Acceptance matrix

| ID | Test | Pass condition | Evidence |
|---|---|---|---|
| STG-01 | Exact artifact | Image digest maps to reviewed source SHA | CI artifact + SHA |
| STG-02 | Liveness | `/health` returns 200 while process is alive | HTTP response |
| STG-03 | Readiness | `/readyz` returns 200 with PostgreSQL; 503 when DB unavailable | HTTP response + DB fault test |
| STG-04 | TLS | Browser and API use HTTPS; no public plain-HTTP origin | TLS inspection |
| STG-05 | OIDC discovery/login | Issuer, client, redirect and PKCE callback work end-to-end | Browser trace without tokens |
| STG-06 | Authentication rejection | Missing, expired, wrong issuer/audience/signature token rejected | HTTP status evidence |
| STG-07 | Authorization | Wrong subject and missing scope rejected on every route class | HTTP status evidence |
| STG-08 | Persistence | Synthetic records and audit history survive container restart | Before/after record hashes |
| STG-09 | Migration | Schema version is known; migration is additive and repeatable | Migration record |
| STG-10 | Backup | Backup encrypted, retention configured, credentials separated | Provider config + backup ID |
| STG-11 | Restore | Restore into a separate empty database succeeds and record counts/hashes match | Restore report |
| STG-12 | Browser UI | Owner can login, inspect catalog/evidence, edit a content version and observe approval invalidation, review/approve content, create/approve a campaign, export a manual ZIP, import a synthetic report CSV, reconcile a commission record and sign out | Redacted browser E2E |
| STG-13 | Safety | No external publishing, messaging, purchases or paid API invocation occurs | Egress/action audit |
| STG-14 | Cost | Usage remains inside documented R$ 0 allowances; no upgrade required | Provider billing/usage evidence |
| STG-15 | Teardown | Disposable resources and test credentials can be revoked/deleted | Teardown checklist |

A pass in CI does not substitute for any hosted staging row. A 200 from `/health` does not substitute for `/readyz`, browser login, backup or restore.

## 6. Backup and recovery protocol

1. Use a provider-supported encrypted backup or a separately encrypted export stored outside the database instance.
2. Keep backup encryption keys outside the backup and outside the application container.
3. Record backup time, database/schema version, source image SHA and retention.
4. Restore to a separate disposable database, never over the source database.
5. Verify schema migrations, revision history, audit events, campaign sources, content approvals and LLM ledger records.
6. Record row counts and deterministic hashes for the synthetic acceptance dataset.
7. Revoke temporary restore credentials and delete the disposable restore database after evidence capture.
8. Do not move production data until the complete restore drill passes and the owner approves the cutover separately.

## 7. Browser workflow scope for first staging

The private browser Owner Workspace now contains these implementation-level workflows:
- Login/logout shell and Authorization Code + PKCE callback; live identity-provider callback is not yet tested.
- Catalog/ranking, imported campaign-source inspection, human identity verification and candidate creation.
- Product Intelligence evidence assessment and profitability scenario marked as estimate, never payout.
- Content draft generation, versioned per-channel edit, approval review and invalidation on edit.
- Campaign creation from approved content, human approval and manual ZIP export.
- CSV import of authorized affiliate result rows and evidence-backed commission reconciliation.
- Read-only audit/history surfaces already implemented by the API.
- No autonomous content publication, DMs, purchases or marketplace mutations.

The new local HTTP + real temporary Store integration test covers the content/campaign/results/reconciliation path. The current browser editor uses the existing versioned Studio content entity; the evidence-first Content Engine package path is not yet unified with campaigns. Product/offer authoring and approval surfaces are also incomplete. Hosted browser E2E with a real test identity and PostgreSQL remains NOT_RUN and is required before the full Issue #51 vertical slice can be marked ready.

## 8. Release gates and decision owners

- Provider/cost eligibility: owner decision after documented zero-cost proof.
- Test identity tenant and staging secrets: create only after provider gate; use no production credentials.
- Staging deployment: blocked until provider and zero-cost gate pass.
- Production data: blocked until backup/restore and browser E2E pass.
- Merge PR #87: blocked until code review, current-head CI and the required non-provider-specific security tests pass; live staging evidence may be a separate release gate only if the owner explicitly chooses to merge infrastructure code before deployment. Do not represent merge as deployment.
- Production cutover, publication and external account connections: separate explicit approvals.

## 9. Current next actions

1. Validated code head `624f1b6aa1a7bf07261d0b5de28f8f6e63f3762b` passed all four PR workflows: Cloud Container, PostgreSQL Store Contract, MVP Complete Offline Homologation and Market Intelligence Pilot. Linux baseline: 335 tests, 0 failures/errors/skips; Windows baseline: 338 tests, 0 failures/errors/skips; Market Intelligence Pilot: 148 tests per platform. The real-Store HTTP integration test and dashboard unknown-value regressions are included.
2. Current branch head `09dbc5af412c103518e119b5b3cc6187d6f61787` adds only review documentation. Complete independent human code review and preserve the Draft gate; do not merge or deploy based on CI alone.
3. Implement/execute browser E2E with a disposable test identity and PostgreSQL after a documented R$ 0 eligibility check.
4. Keep provider selection open; no account signup, provisioning, paid trial or external credential setup until the cost gate is evidenced.
5. Complete the Content Engine package-to-campaign integration and remaining product/offer authoring and approval UI; do not start Biblr integration.
