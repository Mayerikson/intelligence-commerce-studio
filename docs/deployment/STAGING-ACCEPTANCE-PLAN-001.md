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
- Real browser E2E against a live test OIDC client and hosted staging. The private Owner Workspace now implements product/offer authoring and owner approval, Product Intelligence assessment and approval, evidence-first Content Engine package generation/review/approval, campaign create/approve/manual ZIP export, manual publication registration, authorized CSV results import and commission reconciliation through owner-scoped APIs. These workflows have not yet been exercised end-to-end in a browser with a real identity provider.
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

The private cloud Owner Workspace is the single browser operating interface, implemented in HTML/CSS/JS and backed by the authenticated cloud API + PostgreSQL. It is desktop-first because the owner prefers full operation from a computer. The existing Streamlit app remains local-only; do not expose it as a second cloud dashboard.

Mobile is secondary/emergency access only. Basic responsive browser readability is sufficient; no dedicated card-based schedule layout, duplicated mobile workflows or mobile-specific editing controls are in scope unless a concrete usability blocker is identified. The schedule remains a semantic table inside the standard responsive overflow container.

Implemented in the cloud Owner Workspace:
- Login/logout shell and Authorization Code + PKCE callback; live identity-provider callback is not yet tested.
- Product and offer authoring, evidence capture, explicit owner approval, manual affiliate-link validation and Product Intelligence assessment/approval tied to current product/offer versions.
- Profitability scenarios explicitly marked as estimates, never payouts.
- Evidence-first Content Engine package generation/review/approval. Current package content is deterministic/template-based, not LLM-generated.
- Campaign creation from approved content/packages, human campaign approval and manual ZIP export.
- Manual publication registration tied to approved campaign/content/version, marked `HUMAN_REPORTED`; operator-supplied evidence only, no network publication or independent verification.
- Authorized affiliate result CSV import and evidence-backed commission reconciliation.
- Dashboard totals and marketplace breakdown, preserving UNKNOWN where reports are absent.
- Campaign workbook intake stores the original source, six selected link records and 17 schedule rows without promoting products to catalog. The schedule view renders the 17 planned rows; it does not imply a planned row proves an actual post, click or sale.
- No autonomous content publication, DMs, purchases or marketplace mutations.

The 15-day phase boundaries are planning guidance, not a minimum-duration lock. Move to the next phase as soon as the current phase's acceptance criteria and evidence are complete; do not wait for the nominal day. Do not waive security, review, zero-cost or deployment gates to accelerate.

**Important capability boundaries:** current `ContentEngine` is deterministic and does not call an LLM. AI-assisted editorial generation, TTS/voice selection (including Helena), media production and final video rendering remain in the planned audio/editorial phase. Do not begin voice work before that phase.

Hosted browser E2E with a real test identity and PostgreSQL remains NOT_RUN. It is required before the full Issue #51 vertical slice can be marked cloud-ready.

## 8. Release gates and decision owners

- Provider/cost eligibility: owner decision after documented zero-cost proof.
- Test identity tenant and staging secrets: create only after provider gate; use no production credentials.
- Staging deployment: blocked until provider and zero-cost gate pass.
- Production data: blocked until backup/restore and browser E2E pass.
- Merge PR #87: blocked until code review, current-head CI and the required non-provider-specific security tests pass; live staging evidence may be a separate release gate only if the owner explicitly chooses to merge infrastructure code before deployment. Do not represent merge as deployment.
- Production cutover, publication and external account connections: separate explicit approvals.

## 9. Current next actions

1. Current PR #87 head `c98b9a3a9f7fb6b2bffe424c3d034f7a9b5f4e8a` includes the mobile-first WhatsApp campaign schedule presentation. The schedule table changes into readable record cards at widths <=760px, with a narrower layout <=380px; desktop retains the table layout. Each cell receives a visible field label on mobile and the table retains its semantic headers and accessible name. This is a code change only: no real phone/browser E2E has been performed yet.
2. CI evidence must be reported by exact SHA. The previous complete offline baseline `6e5c861339908fb8281dc10c9cb83515beb35b99` had all four required PR workflows SUCCESS. The schedule feature's earlier code commit `e33a31e169505d69fa0d7932362d98d6301287fe` has three workflows SUCCESS; its MVP complete homologation workflow has Ubuntu SUCCESS while Windows remains IN_PROGRESS in run 49907863185. The newer mobile-layout commits through current HEAD `c98b9a3a9f7fb6b2bffe424c3d034f7a9b5f4e8a` have no confirmed workflow result yet. Do not transfer older green checks to the current HEAD.
3. Complete an independent human review of the current PR diff, including the mobile schedule CSS/DOM contract. Keep PR #87 Draft until the review is recorded and current-HEAD checks pass.
4. Complete a documented zero-cost eligibility check for the actual provider account/region before any staging signup or provisioning. No account, tenant, service, database, DNS, card or paid trial has been created or authorized.
5. After the cost gate passes, execute disposable synthetic-data staging: real HTTPS, Auth0 OIDC login/callback, exact audience/scopes, wrong-owner and expired-token rejection, PostgreSQL persistence across restart, encrypted backup, isolated restore, browser E2E and teardown.
6. Keep the current manual distribution path. OpenPost draft integration remains conditional on documented API/SDK capability, deployment readiness, provider/license availability and a separate security review. No public publishing or DMs.
7. Keep LLM-based editorial generation, TTS/voice evaluation and Biblr audiovisual production in the later Content Engine / integration phases. The current deterministic package builder is not a live AI content generator. Voice selection (including Helena) is deferred until the planned audio phase.
8. Report each gate as PASS / PARTIAL / BLOCKED / NOT_RUN with exact SHA, environment and evidence. Do not mark the 2027-01-02 readiness target as achieved without hosted evidence.

