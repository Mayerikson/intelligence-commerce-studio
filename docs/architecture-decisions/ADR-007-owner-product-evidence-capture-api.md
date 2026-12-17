# ADR-007 — Owner Product Evidence Capture API

- **Status:** Proposed
- **Date:** 2026-12-17
- **Scope:** ICS Affiliate 001 / Product Evidence Intake 001
- **Decision owner:** repository owner

## Context

The six-offer Product Evidence Intake is currently a canonical, unresolved JSON snapshot exposed to the authenticated Owner Workspace through a read-only endpoint. PR #165 improves visibility of missing critical evidence, and the owner runbook in PR #166 documents manual evidence collection.

The next operational gap is persistence: the owner needs a controlled way to submit attributable observations without editing the source workbook snapshot, writing directly to the product catalog, or converting unknown values into approved facts.

Existing Research evidence records already provide useful patterns: immutable source/evidence revisions, content hashes, explicit observation timestamps, source validity, conflict propagation and fail-closed promotion. The intake API must not bypass those controls or imply that intake evidence alone approves an offer.

## Decision proposed

Introduce an append-only, owner-only evidence observation resource for each canonical intake source ID. The resource is separate from products, offers, research candidates and catalog promotion.

Proposed routes:

- GET /api/product-evidence-intake — retain the existing owner-scoped read-only snapshot.
- GET /api/product-evidence-intake/{source_id}/evidence — list persisted observations for one of the six canonical source IDs.
- POST /api/product-evidence-intake/{source_id}/evidence — append one observation after strict validation.

The write route must require all of:
1. Valid OIDC access token.
2. Exact owner subject match.
3. Dedicated ics:product-intelligence:write scope (not merely read scope).
4. A source ID present in the immutable six-record intake.
5. An explicit expected intake version or equivalent concurrency precondition.

## Observation contract

Required fields:

| Field | Contract |
|---|---|
| evidence_id | Server-generated opaque identifier; clients cannot choose another record's ID |
| field_name | Allowlisted field, e.g. product identity, variant, direct listing URL, price, seller, commission, program eligibility, channel eligibility or media rights |
| source_type | One of the canonical intake's allowed source types |
| source_url | Absolute HTTPS URL; reject credentials, fragments where inappropriate, localhost/private IPs and unapproved hosts |
| observed_at | ISO-8601 timestamp with explicit UTC offset |
| fact | Narrow factual observation, bounded length; no secrets or unnecessary personal data |
| limitation | Required explanation of what the source does not establish |

Additional rules:

- The server derives source_id, actor, creation timestamp, evidence ID, record version and content hash.
- The server must not follow short links, fetch source URLs, scrape pages, or infer facts.
- A source URL is a provenance pointer supplied by the owner, not proof that the source was independently authenticated.
- One observation supports only its declared field. A listing does not establish commission, program eligibility, channel eligibility or media rights.
- Conflicting observations are preserved; never overwrite or silently resolve a conflict.
- Expiry/freshness metadata is explicit and cannot be extended by a later extraction or UI edit.
- Duplicate submissions should be idempotent only when the client supplies a bounded idempotency key and the payload hash matches. Reuse with a different payload must fail.
- Enforce request body size, field length, rate limits and strict JSON schema before persistence.
- Error responses must be generic and must not echo tokens, secrets, raw provider errors or submitted sensitive data.

## Storage and audit

Persist each observation as a versioned immutable record in the existing Store (or an explicitly approved equivalent) using a dedicated kind such as product_evidence_observation. Do not modify the original intake JSON or its workbook SHA-256.

Every write must be atomic with its audit event. The audit record should bind:
- canonical intake source ID;
- evidence record ID and version;
- actor subject (or privacy-preserving stable actor reference);
- timestamp;
- payload hash;
- operation result.

The Store's current generic actor label may be insufficient for attribution; resolve that gap without logging access tokens, raw claims or unnecessary personal data.

## Read model

The Owner Workspace should show observations grouped by source ID and field, with:
- source type and URL;
- observed timestamp and validity;
- limitation;
- conflict / stale / unverified state;
- immutable evidence reference and version.

Unknown remains unknown when no evidence exists. The UI must distinguish “evidence submitted” from “fact verified” and “offer approved”.

## Promotion boundary

Submitting evidence must never:
- create or update a catalog product or marketplace offer;
- mark identity verified automatically;
- mark an observation human-verified merely because the owner submitted it;
- set affiliate eligibility, channel eligibility or media rights to true by inference;
- approve a candidate or trigger catalog promotion;
- enable content generation or publication.

A separate human review action must bind to the exact evidence revision and record which fields were checked. Promotion remains blocked until all critical facts are current, attributable, non-conflicting and explicitly approved under the existing promotion contract.

## Security and privacy requirements

- Authenticate and authorize before parsing or persisting user-supplied evidence.
- Require exact owner identity and least-privilege write scope.
- Reject malformed timestamps, naive timestamps, non-HTTPS URLs, oversized payloads and unknown fields.
- Do not perform outbound network requests based on submitted URLs (SSRF prevention).
- Never store affiliate credentials, cookies, authorization headers, payment data or identity documents.
- Apply HTML-safe rendering; treat all evidence text as untrusted data.
- Avoid exposing evidence to non-owner users or broad collection endpoints.
- Keep publication, DMs, purchases, provider provisioning and billing outside this feature.

## Acceptance criteria for implementation

1. Unauthenticated, non-owner, read-only-scope and unknown-source writes are rejected.
2. Valid owner evidence is stored as an immutable revision with server-generated ID/hash and an audit event.
3. Invalid URL, timestamp, field, source type, body size and malformed JSON are rejected before mutation.
4. Duplicate idempotency key + same payload returns the original result; same key + changed payload conflicts.
5. Concurrent writes cannot overwrite or silently discard an observation.
6. Conflicting observations remain visible and block dependent decisions.
7. The read model is owner-scoped and exposes stale/unverified/conflict state.
8. No write path mutates the canonical six-record intake, products, offers, approvals or publications.
9. Tests cover backup/restore and tamper detection.
10. CI passes on Linux and Windows; no external services or spend are required.

## Consequences

This introduces a controlled evidence ledger rather than allowing ad hoc edits to the canonical JSON. It increases implementation scope, but preserves provenance and creates a safe bridge from manual owner research to later commercial review.

This ADR is a proposal, not an authorization to change production data or provision infrastructure. The implementation must follow the acceptance criteria above.
