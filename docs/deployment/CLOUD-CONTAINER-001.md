# Cloud container contract 001

Status: container entrypoint integrated on main; image build and fail-closed checks are CI-verified. No provider deployment or live staging startup has been performed.

## Purpose

The repository Docker image starts the authenticated ICS cloud HTTP service through the registered `ics-cloud-api` script. This image is for hosted staging/production only. Local Streamlit and SQLite remain development/test adapters.

## Container behavior

- Base image: Python 3.12 slim.
- Install the project cloud extra (.[cloud]), which provides the PostgreSQL driver and PyJWT cryptographic support.
- Run as the unprivileged appuser (UID 10001).
- Default runtime mode: ICS_RUNTIME_MODE=cloud.
- Default bind: ICS_CLOUD_BIND=0.0.0.0.
- Entrypoint: ics-cloud-api, the console script declared in pyproject.toml.
- Listen port: PORT, default 8080 in the application.
- TLS must terminate at a managed HTTPS ingress/reverse proxy. Do not expose the container's plain HTTP port directly to the public internet.
- Cloud mode requires PostgreSQL and OIDC configuration. Missing configuration must fail closed; no SQLite fallback is permitted.
- Remote PostgreSQL connections require encrypted transport (`sslmode=require` by default, or `verify-ca` / `verify-full`); plaintext modes are rejected. Loopback-only disposable CI databases remain permitted for local contract tests.

## Required runtime configuration

Inject values through the hosting provider's protected environment/secret manager. Never commit them to Git or include them in logs.

| Variable | Required | Purpose |
|---|---|---|
| ICS_RUNTIME_MODE | Yes; image defaults to cloud | Select cloud-only composition. |
| ICS_CLOUD_BIND | Yes; image defaults to 0.0.0.0 | Bind address inside the container. |
| PORT | Provider-dependent | HTTP listener port; defaults to 8080. |
| DATABASE_URL | Yes, secret | PostgreSQL connection URL. |
| ICS_OIDC_ISSUER | Yes | Exact trusted OIDC issuer. |
| ICS_OIDC_AUDIENCE | Yes | Expected access-token audience. |
| ICS_OIDC_JWKS_URL | Yes | HTTPS JWKS endpoint for RS256 verification. |
| ICS_CLOUD_OWNER_SUBJECT | Yes | Exact single-owner OIDC subject allowed to access business routes. |
| ICS_OIDC_CLIENT_ID | Yes for browser login | OIDC public client identifier returned by /app-config. |
| ICS_OIDC_REDIRECT_URI | Yes for browser login | HTTPS callback URI; application requires path /app and no query/fragment. |

The identity provider must issue access tokens with the configured issuer/audience, required standard claims and the least-privilege scope values expected by the UI/API. Configure the exact production callback URI at the identity provider. The client ID is public configuration; database credentials and any provider credentials are secrets.

## Readiness and limitations

- GET /health is a process liveness endpoint only. It does not prove database connectivity, authenticated owner access, durability, backups, or business workflow readiness.
- GET /readyz is a readiness endpoint: it returns 200 only when the configured runtime uses PostgreSQL and a lightweight `SELECT 1` succeeds; otherwise it returns a generic 503 without exposing connection details. It does not prove backup/restore or full business workflow readiness.
- GET /app serves the browser workspace. The browser flow must be tested against the real identity provider and exact production callback.
- PostgreSQL startup applies the existing additive schema migration. Do not connect production data until provider-managed backup and isolated restore have been proven.
- Provider-managed encrypted backups, retention policy, restore drill, monitoring, error reporting, recovery runbook, network policy, resource sizing and cost controls are external deployment gates; this Dockerfile does not implement them.
- No cloud provider is selected or provisioned by this change. Oracle Always Free remains conditional on eligibility and regional capacity. No paid fallback is authorized.

## Validation required before deployment

1. Build the image in hosted CI from the exact reviewed main commit.
2. Verify the image contains the `ics-cloud-api` entrypoint and cloud dependencies (CI build already passes).
3. Start in a disposable staging environment with test-only PostgreSQL and OIDC configuration; verify missing configuration fails closed.
4. Verify /health (liveness), /readyz (PostgreSQL readiness), /app, /app-config, unauthenticated rejection, wrong-owner rejection and least-privilege scope enforcement.
5. Verify data survives process restart and a provider-managed isolated restore.
6. Verify the browser workflow end-to-end through HTTPS using the real configured identity provider.
7. Record exact image digest, source SHA, provider resource class, backup evidence and acceptance results.

Passing a Docker build or /health check alone is not production readiness.
