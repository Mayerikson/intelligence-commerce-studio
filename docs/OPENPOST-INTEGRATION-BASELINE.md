# OpenPost integration baseline — ICS MVP 001

**Reviewed release:** OpenPost v9.16.0  
**Immutable commit:** `2a7826346741fa3a758ea70364e4bb29f88a0802`  
**Pinned OpenAPI file blob:** `apps/web/openapi.json` at `v9.16.0`, Git blob `3d742c12b0560c41b93d040368c54999425b9632`  
**License:** AGPL-3.0-only (review required before network-service deployment or distribution).  
**Review snapshot:** 2026-12-17.

## API contract verified at the pinned release

- Base path: `/api/v1`.
- Create a draft: `POST /publications`.
- Required body fields: `workspace_id`, `title`, `content_profile`, `source_text`.
- Optional destination selection: `social_account_ids`.
- Stable `Idempotency-Key` is supported on draft creation.
- Response includes publication ID and revision; retrieve the saved publication before any further mutation.
- Draft creation does not publish. Publishing and scheduling are separate operations and are deliberately not implemented in the ICS client.

## ICS adapter boundary

The initial client is deliberately narrow and text-only. It accepts configuration only from server-side environment variables; requires HTTPS and rejects OpenPost Hosted to preserve the R$ 0 self-hosted direction; never logs or returns the bearer token; sends one idempotent draft-create request; and does not implement update, validate, schedule, publish, cancel, retry-failed or account connection.

Timeout, 5xx and invalid response outcomes are marked ambiguous. Callers must inspect the existing publication and reuse the same idempotency key and identical request body before retrying.

A text-only draft is an integration proof, not a finished faceless video. Media upload, rendition/format validation and video readiness remain separate work.

## Deployment gates not satisfied

- Oracle Always Free account eligibility and actual capacity not verified.
- No VM, DNS, HTTPS, persistent storage or backup/restore evidence.
- No OpenPost instance deployed or health-checked.
- No owner token, workspace ID or social account ID configured.
- No social account connected or channel capability verified.
- No production draft request has been sent.

Do not claim deployment or live integration from this client or from CI. Keep the manual native-platform fallback.
