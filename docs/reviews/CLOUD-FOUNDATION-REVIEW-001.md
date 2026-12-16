# Cloud foundation review 001 — PR #87

Review date: 2026-12-16
Scope: PR #87, cloud container startup, owner browser authentication boundary, CI evidence and deployment readiness.
Decision: **KEEP DRAFT — DO NOT MERGE OR DEPLOY YET.**

## 1. Pull request state and scope

- PR: https://github.com/Mayerikson/intelligence-commerce-studio/pull/87
- Branch: `fix/cloud-container-entrypoint-001`
- Base: `main`
- Current exact HEAD is maintained by the PR metadata; always validate the latest head SHA before merge.
- The PR changes the Docker entrypoint to `ics-cloud-api`, installs the `[cloud]` optional dependencies, selects cloud runtime mode, adds an OCI feasibility note, updates the composition-root docstring, adds OIDC verifier unit tests, and adds cloud/browser validation to GitHub Actions.

## 2. Confirmed CI evidence on the previous verified HEAD

Commit `c8f60ce8de387c0971f5527f6b7090b02a84fd06` had all five workflow runs complete successfully:

- Cloud container workflow: run 49819362415 — SUCCESS.
- Cloud container PR workflow: run 49819376875 — SUCCESS.
- PostgreSQL Store contract: run 49819376887 — SUCCESS.
- Market Intelligence Pilot offline: run 49819376943 — SUCCESS (Ubuntu and Windows).
- MVP complete offline homologation: run 49819376879 — SUCCESS (Ubuntu and Windows).

The cloud workflow executed the dedicated OIDC verifier suite (8 tests), built the Docker image, and passed both fail-closed startup checks. These results apply to `c8f60ce...`, **not** automatically to later commits.

## 3. Static review findings

### Fixed during this review

**Owner Workspace JavaScript issuer normalization**

The browser login code contained an invalid JavaScript regular-expression literal in the OIDC discovery issuer comparison. Python tests and Docker build did not parse the browser JavaScript, so this defect was not caught by the existing CI. The expression was corrected to strip one trailing slash safely.

A Node.js 22 `node --check` step was added to the cloud workflow, and the workflow path filter now includes `src/affiliate_automation/studio/web/owner.js`.

Commits:
- `b888216bfadc8ba1c32b3143a03254c4aad6c1fc` — issuer normalization fix.
- `2786b0ba24b992abc04b3889acfc1266ec23babe` — browser syntax CI gate.
- `0d729d9fe7b238fca6c9519e86f9148b9b71588e` — this review record.
- OCI evaluation was explicitly deferred after the owner confirmed the available educational offer is not eligible for business hosting.

The invalid regular-expression syntax was corrected first. A later OIDC review tightened this further: issuer identifiers are now preserved and compared **exactly** rather than normalizing a trailing slash, because OIDC issuer identifiers are exact strings. Discovery and token-endpoint fetches reject redirects. The app-config endpoint preserves the exact issuer and requires an HTTPS `/app` redirect URI without credentials, query or fragment.

The syntax fix and Node gate are committed. Fresh CI must complete on the latest PR head SHA; do not reuse prior green status as evidence for a later commit.

### Confirmed in static source review, but not production-tested

- Docker image installs the cloud extra and runs as UID 10001.
- Cloud runtime requires a PostgreSQL DSN and does not fall back to SQLite.
- API data routes validate bearer JWTs, require endpoint-specific scopes and enforce the configured owner subject.
- Owner browser workspace uses Authorization Code + PKCE and stores the short-lived access token in memory; PKCE transaction values use sessionStorage.
- HTTP service expects TLS termination at a trusted HTTPS ingress. The container port must not be publicly exposed directly.
- `/health` is a process check only, not a readiness or data-durability proof.

## 4. Remaining risks and acceptance gates

1. Execute CI against exact current HEAD `2786b0ba...`, including the new Node syntax gate and all baseline workflows.
2. Add/verify browser E2E for discovery metadata, authorization redirect, state/PKCE callback, token exchange, session expiry and sign-out.
3. Validate the real OIDC provider's discovery document and HTTPS authorization/token endpoints; test issuer/audience, owner subject and each required scope.
4. Validate ingress HTTPS, host allow-list/network restrictions, and that PostgreSQL is not publicly reachable.
5. Verify PostgreSQL persistence across restart and migration behavior on a disposable database.
6. Execute encrypted backup and isolated restore, then document retention and recovery.
7. Select a hosting provider only after checking current free-tier terms, regional eligibility, resource limits, suspension behavior, egress, persistent disk and actual cost.
8. Do not connect production data, enable publishing or connect external marketplace accounts before all gates are accepted.

## 4A. Final CI result for reviewed commit

Exact PR HEAD: `57c955df68dcd9d5e7ceaa9f417ea57278f4194f`.

All four required PR workflows completed successfully:

| Workflow | Run ID | Result |
|---|---:|---|
| ICS cloud container (PR) | 49823157232 | SUCCESS |
| PostgreSQL Store contract | 49823157209 | SUCCESS |
| Market Intelligence Pilot offline | 49823157097 | SUCCESS |
| MVP complete offline homologation | 49823157836 | SUCCESS |

The matching push run for the cloud container also passed: 49823138183.

Additional log evidence:
- Cloud workflow: Node.js 22 syntax validation passed; OIDC verifier tests passed; Docker image built; missing OIDC configuration failed closed as expected; cloud mode without PostgreSQL failed closed as expected.
- PostgreSQL contract and concurrency suite passed.
- Offline pilot ran on Windows and Ubuntu; the Windows log reports 324 tests, 0 failures, 0 errors, 0 skips and 0 resource warnings.
- Full MVP baseline: Ubuntu log reports 321 tests, 0 failures, 0 errors, 0 skips and 0 resource warnings; Windows log reports 324 tests, 0 failures, 0 errors, 0 skips and 0 resource warnings.
- Windows full baseline also completed cross-process runtime restart, backup/restore, research discovery restart/restore and Streamlit loopback smoke; backup integrity and restored integrity were reported OK.

These results establish CI and offline homologation for this exact SHA. They do **not** establish live OIDC-provider compatibility, public HTTPS ingress, cloud-host durability, production backup policy, restore in an isolated provider environment, or end-to-end browser login against a real identity tenant.

## 5. Hosting decision

No hosting provider is selected. No OCI account or resource was created. The educational Oracle offer described by the owner is explicitly unsuitable for ICS hosting because its terms prohibit business use and state that the account is closed after 30 days without Always Free conversion. OCI is therefore **deferred**, not an active deployment dependency.

No paid plan, upgrade, cloud resource, domain, DNS record, external identity tenant or production database has been created or modified.

## 6. Merge recommendation

**Do not merge PR #87 yet.** First obtain fresh CI on the current HEAD, then complete a disposable staging acceptance run with HTTPS, real test OIDC and PostgreSQL plus a successful isolated restore. Until those tests exist, keep the PR Draft and continue only provider-neutral development and CI work.

## 7. Additional OIDC hardening — 2026-12-16

A second static review of the browser authorization flow and server verifier found two defense-in-depth gaps. The following changes are now committed to the PR branch:

- `06547aa5945e233a72255bbdb17308bd1a3afc00`: request the standard `openid` scope; reject token responses without a non-empty access token, Bearer token type, and positive finite `expires_in`.
- `ffbf7104d922db979167c339d7bec2fc145ed0e1`: regression assertions for the requested scope and token response validation.
- `fac5a0d7ace278cf08919d954c0054b0506b5b71`: server-side OIDC verifier now validates issuer and JWKS URLs as HTTPS URLs with hostnames, and rejects URL credentials/fragments (plus issuer query strings).
- `5d696113c3c063ed713fdd5cc34c4ed12ba95389`: regression tests for unsafe issuer/JWKS URLs.

The browser still uses Authorization Code + PKCE and does not persist access tokens in localStorage. These static checks do not replace a real identity-provider callback test or validation of the provider's CORS behavior.

### CI status for this new HEAD

Exact current HEAD: `5d696113c3c063ed713fdd5cc34c4ed12ba95389`.

At the time of this checkpoint, the GitHub connector did not yet return workflow runs for this exact SHA. The changes are therefore **NOT_VERIFIED by CI** until the new cloud, PostgreSQL, offline pilot and baseline workflows finish successfully. Previous green runs on earlier SHAs remain historical evidence only.

## 8. Re-review and exact-head validation — 2026-12-16

Current validated code head: `624f1b6aa1a7bf07261d0b5de28f8f6e63f3762b`.

### Changes reviewed

- Owner-scoped collection reads for content, campaigns, imported results and commission settlements.
- Version-aware content editing; the API reports whether an existing approval was actually invalidated.
- Private Owner Workspace workflows for content draft/edit/review, campaign create/approve/manual ZIP export, authorized CSV report import and evidence-backed commission reconciliation.
- Stale content/campaign approvals are surfaced in the UI and cannot be selected/exported as current.
- Real HTTP handler + Studio service + temporary SQLite Store integration test covers the commercial vertical slice. SQLite is test-only; cloud runtime still requires PostgreSQL.
- OIDC issuer is preserved exactly from configuration through discovery and JWT verification. Browser discovery/token fetches reject redirects; app-config enforces HTTPS and an exact `/app` redirect URI.
- Dashboard metrics preserve missing values as UNKNOWN/null, expose unknown-row counts, and distinguish `NO_REPORTS` from reported zero. Commission statuses without observations remain UNKNOWN/null rather than being rendered as zero.

### Exact-head CI evidence

All four PR workflows passed on `624f1b6aa1a7bf07261d0b5de28f8f6e63f3762b`:

| Workflow | Run ID | Result |
|---|---:|---|
| ICS cloud container | 49890535322 | PASS |
| PostgreSQL Store contract | 49890535361 | PASS |
| Market Intelligence Pilot offline | 49890535330 | PASS |
| MVP complete offline homologation | 49890535354 | PASS |

The matching push cloud-container run also passed: 49890519058.

Test summaries:
- Complete Linux baseline: 335 tests, 0 failures, 0 errors, 0 skips, 0 resource warnings.
- Complete Windows baseline: 338 tests, 0 failures, 0 errors, 0 skips, 0 resource warnings.
- Market Intelligence Pilot: Linux and Windows both passed (148 tests each).
- Cloud workflow: JavaScript syntax, OIDC verifier, authenticated HTTP boundary, real Store integration, Studio regression tests, Docker image build and fail-closed OIDC/PostgreSQL checks all passed.
- PostgreSQL Store contract and concurrency tests passed.
- Cross-process restart, backup/restore, research recovery and Streamlit loopback smoke passed on both baseline platforms.

### Remaining blockers — not waived by green CI

1. Independent human code review is still required.
2. Live browser E2E with a real test OIDC client remains NOT_RUN.
3. Hosted staging with disposable PostgreSQL and HTTPS ingress remains NOT_RUN.
4. Provider-managed encrypted backup and isolated provider restore remain NOT_RUN.
5. R$ 0 hosting eligibility is not proven; no provider account, resource, database, DNS, identity tenant or paid trial has been created.
6. The evidence-first Content Engine package path is not yet unified with the campaign workflow; the current Owner Workspace content editor operates on the existing versioned Studio content entity.
7. Product/offer authoring and approval surfaces are still incomplete in the browser workspace.

**Decision remains KEEP DRAFT — DO NOT MERGE OR DEPLOY.** The code and offline CI foundation are materially stronger, but there is not yet live identity, browser, hosted persistence or recovery evidence.



## 9. Latest re-review — 2026-12-16 (supersedes older status statements)

Exact PR head observed at this checkpoint: `5002687f3417345f027ebbda617e61c8777f895d`. The PR remains Draft. Historical results above remain attached to their original SHAs; they must not be reused as exact-head evidence.

### Additional defects found and corrected

1. **Owner Workspace runtime selection**
   - Corrected an undefined `previous` variable in the Content Engine product selector to `previousProduct`.
   - Product eligibility in the Content Engine selector now derives from each offer's latest current Product Intelligence approval, not any historical shortlist. A later `hold` decision can no longer leave an old shortlist selectable.
   - Regression coverage verifies the correct selection variable and latest-assessment gate.

2. **Product Intelligence integration**
   - The real HTTP + Studio + temporary Store integration now creates Product Intelligence assessments through `POST /api/product-intelligence`, then approves them through the owner endpoint. It no longer seeds the assessment directly in the database.
   - The same integration test covers the content package, campaign approval/manual export, authorized result import and commission reconciliation.

3. **OIDC API audience**
   - `/app-config` now requires and returns `ICS_OIDC_AUDIENCE`.
   - The browser sends `audience` in the Authorization Code + PKCE request. This is required for Auth0 custom API access tokens to carry the audience validated by the server.
   - Missing audience fails closed; no audience validation was weakened.

4. **PostgreSQL transport**
   - Added a shared `postgres_connect_options` policy used by both the Studio PostgreSQL Store and the LLM PostgreSQL ledger.
   - Remote PostgreSQL DSNs default to `sslmode=require`; explicit plaintext/downgrade modes are rejected. Verified TLS modes are preserved. Loopback-only disposable CI PostgreSQL remains compatible.
   - Unit tests cover remote defaults, rejected modes, verified modes, duplicate parameters and local CI behavior.

5. **Public API approval boundary**
   - The cloud API rejects direct product creation with `status=approved` (403 `explicit_product_approval_required`). Approval must use the explicit evidence-bound owner endpoint.
   - The product approval dialog displays source URL, fact and limitation before the owner checks the evidence.
   - Blank owner approval rationale now returns the domain-specific `Justificativa do proprietário é obrigatória` error before generic text validation.

6. **Registry reliability**
   - PostgreSQL service image and Python Docker base now use the Amazon ECR Public mirror rather than anonymous Docker Hub pulls, after a Docker Hub HTTP 429 prevented a PostgreSQL CI service from initializing.
   - The ECR-backed PostgreSQL container initialized successfully in the subsequent contract run.

### Staging readiness candidate

- Added root `render.yaml` for one Render Free Docker service with manual deploy only and `/readyz` health check. Secrets are not committed; the callback URI is deliberately entered after Render assigns the service URL.
- Added `docs/deployment/ZERO-COST-STAGING-001.md` for a disposable Render Free + Neon Free + Auth0 Free staging stack.
- Render Free is **not production-grade**: it sleeps after 15 minutes, loses local filesystem changes, has shared 750 workspace hours, and may suspend a Free service that initiates uncommonly high public-internet traffic, including external database requests. Use synthetic low-volume traffic only.
- Neon Free provides a dedicated Postgres staging project/branch, scale-to-zero, 1 GB storage and a six-hour restore window. Auth0 Free uses its default tenant domain; custom-domain card verification is avoided.
- This is a public-plan $0 candidate within quotas, not proof of the owner's account eligibility. No account, tenant, database, service, DNS record, payment method or provider resource has been created.

### Latest CI state

On exact head `9cca8e8346d4b34ce5b85a82a9096d8f218e4c26`:
- OIDC verifier tests passed.
- Authenticated cloud HTTP boundary tests passed.
- Real Store cloud HTTP integration passed.
- The Studio regression suite exposed a blank-owner-note error-message mismatch: the generic text validator ran before the domain-specific validation.

Fixed in `5002687f3417345f027ebbda617e61c8777f895d` by checking blank/non-string owner notes before applying the text length validator. The exact-head workflows for `5002687...` were running at the time of this checkpoint. **Do not mark the latest head PASS until all four workflows complete on the same SHA.**

### Updated decision

- Product/offer authoring and explicit approval surfaces now exist in the browser workspace.
- The evidence-first Content Engine package is now connected to campaign approval/manual export in the real Store integration test.
- Real-provider browser E2E, hosted staging, real OIDC login, PostgreSQL restart persistence in a hosted service, provider-managed restore and teardown remain NOT_RUN.
- Independent human review remains outstanding.

**Decision: KEEP DRAFT — DO NOT MERGE OR DEPLOY.** Continue provider-neutral development and exact-head CI. Only proceed to the disposable staging experiment after the CI gate is green and the owner confirms the free accounts can be used without a card or paid commitment.


## 10. Final exact-head CI checkpoint — 2026-12-16

Exact PR HEAD: `07f4444c57f86b4bf48874b515879404dd4d1869`.

All four required PR workflows completed successfully on this exact SHA:

| Workflow | Run ID | Result |
|---|---:|---|
| ICS cloud container | 49898068283 | SUCCESS |
| PostgreSQL Store contract | 49898067918 | SUCCESS |
| Market Intelligence Pilot offline | 49898067921 | SUCCESS |
| MVP complete offline homologation | 49898068064 | SUCCESS |

Matching cloud push run: 49898058124 — SUCCESS.

The code-bearing SHA immediately before the final documentation-only scope-list update was `90581a44c3e1f54f5d75c7e9e2024f07a181c7e9`. GitHub comparison confirms that the only subsequent change to reach `07f4444...` is `docs/deployment/ZERO-COST-STAGING-001.md`; no runtime or test code changed.

### Test summaries

- Cloud container: Node.js Owner Workspace syntax check; 9 OIDC verifier tests; 66 authenticated HTTP boundary tests; real Store cloud HTTP integration; 30 Studio service regressions; Docker image build; mandatory OIDC and PostgreSQL fail-closed startup checks — all PASS.
- PostgreSQL Store contract and concurrency suite — PASS, including remote TLS policy coverage.
- Market Intelligence Pilot: Ubuntu 347 tests, Windows 154 tests — zero failures/errors/skips.
- Full MVP baseline: Ubuntu 347 tests, Windows 350 tests — zero failures/errors/skips/resource warnings.
- Windows baseline also passed cross-process commercial runtime restart, backup/restore, research discovery restart/restore and Streamlit loopback smoke.

### Final interpretation

The PR has a green exact-head CI and offline homologation foundation. This is a material engineering milestone, not a deployment-readiness claim.

Still NOT_RUN:
1. Independent human code review.
2. Real Auth0 browser login and live token/scope/owner checks.
3. Disposable Render/Neon hosted staging with HTTPS ingress.
4. Persistence verification after a hosted service restart.
5. Isolated provider-managed restore drill and teardown evidence.

No provider account, tenant, database, service, DNS record, paid trial, payment method or production resource has been provisioned. The PR remains Draft and must not be merged or deployed until the live staging and independent review gates are satisfied.

**Decision: KEEP DRAFT — DO NOT MERGE OR DEPLOY.**

## 11. Current exact state reconciliation — 2026-12-16

- Current PR #87 branch HEAD: `0bc2e8f48fb9405f88725dbabc0a3886eea93dd3`.
- Current application-code SHA: `6e5c861339908fb8281dc10c9cb83515beb35b99`. The only commit after this code SHA changes `docs/deployment/STAGING-ACCEPTANCE-PLAN-001.md`; no application code or tests changed.
- All four required PR workflows are COMPLETED / SUCCESS on the exact application-code SHA: Cloud Container 49904836334; PostgreSQL Store Contract 49904836308; MVP Complete Offline Homologation 49904836310; Market Intelligence Pilot Offline 49904836596.
- Current diff has 28 changed files (cloud entrypoint/auth/server, PostgreSQL TLS/store, Owner Workspace, tests and deployment/review documentation). PR remains OPEN / Draft and GitHub reports mergeable.
- The Owner Workspace now includes product/offer creation and evidence-bound approval, Product Intelligence assessment/approval, deterministic evidence-first Content Engine package generation/review/approval, campaign approval/manual ZIP export, manual publication registration, affiliate result import and commission reconciliation. The current Content Engine does not call an LLM; AI-assisted editorial generation, TTS and audiovisual production remain later phases.
- Independent human review is still NOT_RUN: the PR currently has no submitted review approvals and no inline review threads. Static inspection by the implementation agent is not a substitute for an independent human reviewer.
- Real OIDC browser callback, hosted HTTPS/PostgreSQL staging, restart persistence, provider-managed encrypted backup, isolated restore, hosted browser E2E and teardown remain NOT_RUN. R$ 0 eligibility is not proven for the actual account/region. No provider resource has been provisioned.
- Decision remains **KEEP DRAFT — DO NOT MERGE OR DEPLOY**. The four green workflows validate the application-code SHA; they do not validate hosted operation or the documentation-only PR HEAD as a fresh workflow run.

### Static inspection notes

The cloud server applies bearer verification, endpoint scopes, exact owner-subject checks and bounded request-body sizes on the inspected business routes; browser API calls use bearer headers, in-memory access-token storage and PKCE transaction state in session storage. These are source observations, not live-provider tests. Hosted ingress must supply HTTPS and network restrictions; production readiness also requires an independently reviewed request-timeout/rate-limit posture, backup/restore evidence and the complete browser E2E matrix. No finding in this limited source inspection is being represented as a completed independent security review.
