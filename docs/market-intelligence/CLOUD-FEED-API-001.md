# Market Intelligence Cloud Feed API 001

**Status:** implementation candidate; exact-HEAD CI required before merge.  
**Budget:** R$ 0 incremental.  
**Collection mode:** owner-supplied bytes only; no network fetcher or scheduler.

## Endpoints

### POST /api/market-feeds/import

Requires the authenticated configured owner subject and scope `ics:market-intelligence:import`.

Request JSON fields are exact:
- `feeds`: 1–50 request-scoped feed allowlist entries. Each entry includes `feed_url`, `provider`, `source_id`, optional `geo`/`locale`, and `enabled: true`.
- `feed_url`: must exactly match one enabled entry in `feeds`.
- `content_base64`: bytes supplied by the owner/import client, base64 encoded.
- `observed_at`: timezone-aware observation timestamp.
- `confirm`: must be boolean true.

Limits and guarantees:
- JSON body maximum: 1,400,000 bytes; decoded feed maximum: 1,000,000 bytes.
- RSS 2.0 and Atom only, bounded to 200 entries by the parser.
- No DNS lookup, HTTP request, redirect, network collection, background task or scheduled fetch.
- Import is persisted atomically and idempotently by payload/source identity.
- Every signal remains `UNVERIFIED`; no commercial approval, product creation, promotion or publication occurs.
- Invalid/disabled/unlisted feed URLs, malformed base64, unsupported XML, DTD/entity declarations and oversize payloads are rejected.

### GET /api/market-signals

Requires the authenticated configured owner subject and scope `ics:market-intelligence:read`.

Optional query fields:
- `signal_kind=trend|alert`
- `limit=1..500` (default 100)

The response identifies the canonical versioned Store as its source of truth and explicitly reports that collection and commercial approval were not performed.

## Scope and limitations

This API exposes the existing Store-native signal contract and offline RSS/Atom parser/ingester. It does not integrate Google Trends, Google Alerts email, search APIs, automated URL fetching, market scoring, product selection, or product promotion. Provider-side OIDC scope grants and hosted API validation remain unproven until a zero-cost staging environment is approved and configured.

## Acceptance evidence

- Cloud HTTP tests: owner/scope isolation, explicit owner confirmation, request contract, raw-byte handoff, read filters and no-collection flags.
- Feed unit tests: bounded parsing, source provenance, idempotency, atomic rollback, allowlist enforcement and no network access.
- Required exact-HEAD checks: Market Intelligence Linux/Windows, full baseline Linux/Windows, PostgreSQL Store contract.
