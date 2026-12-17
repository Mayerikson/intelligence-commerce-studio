# ADR-008 — Immutable Human Review of Product Evidence

- **Status:** Proposed
- **Date:** 2026-12-17
- **Scope:** ICS Affiliate 001 / Product Evidence Intake 001
- **Decision owner:** repository owner

## Context

ADR-007 introduced an append-only evidence observation ledger. Submission is not verification: an owner may record a source pointer and a factual observation, but the system must not treat that act as independent confirmation. The next control is an explicit review action that binds a human decision to the exact evidence bytes and does not itself approve a product or promote a catalog record.

## Decision

Add a dedicated owner-only review route:

`POST /api/product-evidence-intake/{source_id}/evidence/{evidence_id}/review`

The route requires:
1. Valid OIDC token.
2. Exact configured owner subject.
3. Dedicated `ics:product-intelligence:approve` scope.
4. Explicit confirmation in the request body.
5. An evidence SHA-256 equal to the immutable submitted observation's `payload_sha256`.
6. A non-empty reviewer note and a decision of `VERIFIED` or `REJECTED`.

The route must not fetch the source URL or modify the original observation.

## Review contract

Required JSON fields:
- `decision`: `VERIFIED` or `REJECTED`.
- `evidence_sha256`: exact hash of the immutable observation.
- `reviewer_note`: bounded explanation of the manual check.
- `confirm`: literal boolean `true`.

The review record contains a server-generated immutable ID, source ID, evidence ID and hash, decision, privacy-preserving reviewer reference, timestamp, note, and `catalog_promotion: false`.

A review ID is deterministic for the evidence ID and evidence hash. Retrying the same review returns the original record. Reusing the review identity to change the decision or note fails with a conflict. A corrected observation must be submitted as a new evidence record and reviewed separately.

## Fail-closed conditions

Reject review when:
- the evidence ID is not in the specified source;
- the submitted evidence hash does not match;
- evidence validity has expired;
- conflicting facts exist for the same evidence field;
- the owner, scope, confirmation or schema is invalid.

The read model exposes the review record and effective verification status. Unreviewed observations remain `SUBMITTED_UNVERIFIED`. Rejected observations remain rejected and cannot be used as verified evidence.

## Promotion boundary

A `VERIFIED` evidence observation is not product approval. It does not establish other evidence dimensions, affiliate-program eligibility, channel eligibility, media rights, profitability, or readiness. It does not create or mutate products/offers, approve a candidate, enable content generation, or publish anything. Catalog promotion requires a separate policy and an explicit product-level owner approval after all critical dimensions are current, attributable, verified and non-conflicting.

## Audit and privacy

- Store reviews as a separate immutable record kind.
- Bind each review to the exact evidence hash.
- Store only a privacy-preserving reviewer reference; do not persist bearer tokens or raw identity claims.
- Keep review reads owner-scoped through the existing evidence read endpoint.
- Treat reviewer notes and source content as untrusted text in the UI.

## Acceptance criteria

1. Correct owner and dedicated approval scope are required.
2. Wrong owner, missing scope, malformed payload and absent confirmation are rejected.
3. A hash mismatch, stale evidence or conflicting field blocks verification.
4. Same review retry is idempotent.
5. Decision or note mutation for the same evidence revision is rejected.
6. Readback exposes review status while keeping catalog promotion disabled.
7. Tests cover successful verification, rejection, idempotency, stale/conflict guards, hash mismatch and authorization boundaries.
8. Linux, Windows and PostgreSQL CI pass before merge.

## Consequences

The system now distinguishes submission from verification without conflating verification with commercial approval. Review history is immutable and attributable while keeping the original observation intact. Additional UI work is required to let the owner review evidence conveniently; no operational approval or catalog promotion is implied by this ADR.
