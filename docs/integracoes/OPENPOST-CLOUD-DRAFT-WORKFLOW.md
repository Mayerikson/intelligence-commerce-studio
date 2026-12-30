# OpenPost cloud draft workflow — ICS MVP 001

## Implemented boundary

The cloud API exposes an owner-scoped, persisted draft workflow:

- `POST /api/openpost/drafts` accepts only `campaign_id` and `content_package_id`.
- It revalidates the current campaign approval snapshot and the Content Engine package approval, source versions, destination, Product Intelligence approval and offer/link evidence through the existing domain checks.
- It derives the title and source text from the approved package; the caller cannot override script, caption, disclosure, destination or affiliate URL.
- `GET /api/openpost/drafts` lists private draft attempts and outcomes.
- `POST /api/openpost/drafts/{id}/retry` requires the current expected record version and is only permitted for `SUBMITTING` or `OUTCOME_UNKNOWN` records.
- The cloud API uses existing owner OIDC enforcement and `ics:publications:write/read` scopes.

## Idempotency and failure behavior

The ICS record is persisted before the outbound request. Its deterministic ID, request hash, immutable request body and OpenPost idempotency key are persisted without credentials. Repeated create requests are read-only. Ambiguous requests are not automatically replayed. An explicit owner retry reuses the exact persisted body and the same upstream idempotency key. A successful response is persisted as `DRAFT_CREATED` with the OpenPost publication ID/revision. The workflow never schedules or publishes.

A process crash after recording `SUBMITTING` may leave an in-flight record. The owner can explicitly retry it; OpenPost's idempotency key prevents creating a second publication for the same operation. If OpenPost does not honor the idempotency contract for a given deployment, do not enable retries until reconciled.

## Configuration required before any live call

- `ICS_OPENPOST_BASE_URL`: self-hosted HTTPS origin; OpenPost Hosted is rejected.
- `ICS_OPENPOST_TOKEN`: server-side bearer token; never commit or log it.
- `ICS_OPENPOST_WORKSPACE_ID`: exact OpenPost workspace ID.
- `ICS_OPENPOST_SOCIAL_ACCOUNT_IDS`: JSON array containing the exact destination account ID(s).
- `ICS_OPENPOST_CHANNEL`: exact ICS destination label that the configured accounts represent.

All fields are mandatory for draft creation. No live request is sent when any field is absent or inconsistent. The first integration remains text-only; no media upload, video render, schedule or publication is performed.

## Operational gates

The API implementation and CI tests do not prove that OpenPost is deployed. The OpenPost instance, license obligations, free-tier eligibility, HTTPS, persistent database/media, backup/restore, token/account configuration and a real owner-approved draft proof remain separate acceptance gates. No cloud resources or external accounts are provisioned by this change.
