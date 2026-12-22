# Marketplace OIDC acceptance

2026-12-22 — PR #202. Static audit, not live deployment.

Existing owner.js requests ics:profitability:read and ics:research:run. New marketplace routes require ics:marketplaces:read and ics:marketplaces:write, not currently requested by the client. Do not silently add scopes to the global login until the selected identity provider defines and grants them; an unsupported scope may break existing login.

## Release checklist
- Select and approve zero-cost hosted compute, PostgreSQL and OIDC under CLOUD-ONLY-OWNER-CONTRACT-001.
- Define the two marketplace scopes on the API audience and grant only the configured owner.
- Update client scope request after provisioning; verify existing login still works.
- Verify issuer, audience, signature, expiry, PKCE redirect and exact owner subject.
- Confirm missing scope and non-owner denial, candidate registration, listing, conditional comparison and evidence picker in hosted browser.
- Confirm no commercial activation, publication, spending or production migration.
- Record actual browser and restore evidence separately from CI.

Status: BLOCKED_HOSTED_PROVIDER_NOT_PROVISIONED. No provider selected or account changed in this audit. Existing authentication behavior retained.
