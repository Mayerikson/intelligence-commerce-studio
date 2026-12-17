# Zero-Cost Disposable Staging — 001

**Status:** candidate approved for a disposable staging experiment; not provisioned  
**Reviewed:** 2026-12-16  
**Purpose:** validate the cloud API, PostgreSQL persistence, OIDC owner boundary and browser workflow without a paid commitment.  
**Data policy:** synthetic test data only. Never import real affiliate credentials, customer data or production records.

## Decision

Use a temporary three-provider stack:

| Layer | Provider / plan | Public plan cost | Use |
|---|---|---:|---|
| Container API | Render Hobby / Free Web Service | $0 | Run the existing Docker image and terminate inbound TLS |
| PostgreSQL | Neon Free | $0 | Durable test database; use the pooled connection string with TLS |
| OIDC | Auth0 Free | $0 | Single test tenant, SPA client and API audience |

This combination is suitable for **disposable staging only**. It is not a production hosting recommendation.

No provider account, project, tenant, database, service, DNS record or billing method has been created by this change. The owner must create/authorize the provider accounts and enter the resulting secrets in the Render Blueprint form. Do not add a payment card or select a paid resource.

## Evidence and constraints

### Render Free — API container

Official references:
- https://render.com/docs/free
- https://render.com/hosting/docker

The Docker hosting page advertises a free containerized web service, managed TLS and no credit card. The Free web service has 512 MB RAM and a shared 750 instance-hour monthly allowance. It spins down after 15 minutes without inbound traffic and may take about one minute to wake. Its filesystem is ephemeral; free services cannot attach persistent disks. Render explicitly says Free instances are not for production applications.

The app must therefore keep **all authoritative state in PostgreSQL**. The local `/data` volume and audit file must not be treated as durable evidence. Use Render only for a short staging run. Do not create a Render Free Postgres database: it expires after 30 days and has no backups.

If free usage is exhausted and no payment method is present, Render documents suspension rather than automatic overage billing. Keep the account without a payment method and monitor included usage. The 750 instance-hours are shared by the workspace, not granted separately to each service.

**External-database risk:** Render may also suspend a Free web service that initiates an uncommonly high volume of public internet traffic; its examples explicitly include requests to an external database. Neon is outside Render's private network, so the staging API will connect to it over the public internet. Keep the synthetic workload deliberately small. If Render suspends the service for outbound traffic, stop the experiment; do not upgrade to a paid plan.

### Neon Free — PostgreSQL

Official references:
- https://neon.com/pricing
- https://neon.com/faqs
- https://neon.com/blog/category/changelog

The currently advertised Free plan includes 100 projects, 10 branches per project, 100 CU-hours per project per month, 1 GB storage per project and 5 GB egress. Neon documents scale-to-zero after five minutes of inactivity and a limited instant-restore window of up to six hours **or 1 GB of data changes**, with one snapshot on Free. Its Free plan is advertised without a credit card. The restore limit and snapshot allowance are not a production backup policy.

Use a dedicated disposable staging project/branch, no production data, and the pooled connection string. Include `sslmode=require`; the ICS PostgreSQL adapters now default remote DSNs to TLS and reject plaintext/downgrade modes. Keep usage below the free quota. The 6-hour restore window is not a substitute for a production backup policy.

### Auth0 Free — OIDC

Official references:
- https://auth0.com/pt/pricing
- https://auth0.com/faq

The Free plan advertises $0/month, up to 25,000 monthly active users and no credit card required to sign up. Custom domains require card verification, so use the provider's default tenant domain. The Free plan includes one tenant; it does not provide a separate production environment. This is acceptable for one temporary test tenant, not for a production identity lifecycle.

Configure:
1. One **Single Page Application** using Authorization Code + PKCE.
2. One API/resource server with identifier `https://ics-cloud-staging-api`.
3. Define every `ics:*` scope requested by the Owner Workspace and ensure the access-token `scope` claim contains the granted values:
   - `ics:campaigns:read`, `ics:campaigns:verify`, `ics:campaigns:write`, `ics:campaigns:approve`, `ics:campaigns:export`
   - `ics:products:read`, `ics:products:write`, `ics:products:approve`
   - `ics:offers:read`, `ics:offers:write`
   - `ics:profitability:read`, `ics:profitability:write`
   - `ics:product-intelligence:read`, `ics:product-intelligence:write`, `ics:product-intelligence:approve`
   - `ics:content:read`, `ics:content:write`, `ics:content:generate`, `ics:content:approve`
   - `ics:results:read`, `ics:results:import`
   - `ics:reconciliation:read`, `ics:reconciliation:write`
   - `ics:publications:read`, `ics:publications:write`
   - `ics:dashboard:read`, `ics:audit:read`
4. Allow only the exact Render callback URL `https://<render-service>.onrender.com/app` and the matching web origin.
5. Create one test owner account. Read its exact `sub` claim and set `ICS_CLOUD_OWNER_SUBJECT` to that value.

The browser now sends `audience` in the authorization request. The API validates the access-token issuer, audience, signature, expiry and scopes. Do not use an ID token as the API bearer token.

## Render Blueprint

The root `render.yaml` describes one Free Docker Web Service, points at the canonical `main` branch, disables **subsequent automatic deploys**, and checks `/readyz`. The prior manifest pointed to `fix/cloud-container-entrypoint-001` at `ad1611b`, a pre-merge feature branch that omitted later mainline integrations; this was corrected in the staging-blueprint maintenance branch. `autoDeployTrigger: 'off'` does not suppress the initial deployment when the service is first created; it prevents later branch pushes from redeploying automatically. No service was created or deployed by this change. All credentials and provider-specific identifiers are `sync: false`; they are not committed to Git.

The Render URL is assigned only after the owner creates the service. The callback URI is intentionally omitted from the Blueprint secret prompts because its final host is not known yet. After Render assigns the URL, add `ICS_OIDC_REDIRECT_URI` manually in the service environment and redeploy. Until then, `/app-config` must remain unavailable and browser login must not be tested. Set the same exact URL in:
- Auth0 Allowed Callback URLs and Allowed Web Origins;
- Render `ICS_OIDC_REDIRECT_URI`.

Set the remaining environment variables in Render:
- `DATABASE_URL`: Neon pooled connection URI with `sslmode=require`;
- `ICS_OIDC_ISSUER`: exact issuer value from Auth0 discovery metadata, preserving its trailing slash;
- `ICS_OIDC_AUDIENCE`: `https://ics-cloud-staging-api`;
- `ICS_OIDC_JWKS_URL`: exact `jwks_uri` from discovery metadata;
- `ICS_OIDC_CLIENT_ID`: SPA client ID;
- `ICS_OIDC_REDIRECT_URI`: exact Render `/app` callback;
- `ICS_CLOUD_OWNER_SUBJECT`: exact test owner's `sub`.

Render supplies `PORT`. The Blueprint fixes `ICS_RUNTIME_MODE=cloud` and `ICS_CLOUD_BIND=0.0.0.0`. The application must never be exposed directly except behind Render's managed HTTPS ingress.

## Staging acceptance sequence

1. Create the three free accounts using default domains only. Confirm that each provider dashboard shows the Free plan and no payment method.
2. Create a Neon staging project in a region close to the Render service. Copy the pooled PostgreSQL URI and verify it contains `sslmode=require`.
3. Create the Auth0 SPA and API as specified above. Define the exact ICS scopes; create a test owner; record the exact `sub`.
4. Create the Render service from `render.yaml`; provide all `sync: false` values. Do not upgrade the service or add a persistent disk.
5. Verify `GET /health`, `GET /readyz` and `GET /app-config`. The app must report PostgreSQL readiness and the configured API audience.
6. Complete a real Auth0 Authorization Code + PKCE login in a browser. Verify a wrong subject receives `403 owner_access_required`, a missing scope receives `403 insufficient_scope`, and an expired/incorrect-audience token is rejected.
7. Run the full synthetic commercial workflow: product candidate and owner approval, offer/link validation, Product Intelligence assessment and approval, Content Engine draft/edit/approval, campaign approval/manual ZIP export, CSV results import and commission reconciliation.
8. Restart/redeploy the Render service and verify that all authoritative records remain in Neon. Exercise an isolated Neon restore/branch drill and record the restored database integrity.
9. Capture exact commit SHA, Render deploy ID, Neon project/branch identifiers (not credentials), test results, restore evidence, usage and teardown confirmation in Issue #51.
10. Delete the staging Render service, Neon project/branch and Auth0 test tenant after acceptance unless the owner explicitly authorizes retaining them.

## Hard stop conditions

- Any provider requests a payment method, paid trial, paid resource, credit card verification, custom domain or charge: stop. Do not continue or select an upgrade.
- Any quota/usage uncertainty that could create a bill: stop and verify before continuing.
- Any real production/customer/affiliate credentials or data appear in the staging environment: stop and purge the test dataset.
- Any provider limitation prevents the acceptance tests: record the blocker. Do not silently substitute SQLite, disable TLS, weaken OIDC validation, expose the API without HTTPS, or promote the Free tier to production.
- This plan does not authorize merge, production deployment, publication, messaging, purchases or financial transactions.

## Current state

The blueprint and this plan are committed to the PR branch. No provider has been provisioned. The exact-SHA CI, real browser login, provider restore drill and teardown evidence remain pending.
