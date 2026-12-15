# Automatic Opportunity Selection — Policy v1

## Purpose

Turn the existing Opportunity Radar from a read-only filter into a deterministic, evidence-gated shortlist for owner review. The shortlist is a curation aid, not a sales forecast, market-demand proof, product approval, or publishing authorization.

## Inputs

The selector consumes only persisted Product and Offer records plus the existing `commercial-v1` score. It does not search the web, call marketplace APIs, invoke an LLM, or mutate records.

## Inclusion gates

An offer is eligible for the ranked review list only when all conditions are true:

- Product status is `candidate` or `approved`; `rejected` is excluded.
- Product and offer each have at least one evidence record with a timezone-aware observation timestamp.
- All six existing commercial criteria are present, complete, and have a source, rationale, and observation timestamp.
- Existing score classification is `oportunidade prioritária` or `oportunidade para teste`.
- Offer availability is explicitly `true`; UNKNOWN and unavailable are excluded.
- Price is known and greater than zero.
- Commission percentage is known, greater than zero, and no greater than 100.
- Every evidence and criterion timestamp is no older than the operator-selected freshness window and is not in the future.

No unknown value is coerced to zero. The selector returns explicit blocker codes for excluded records.

## Ranking

Eligible records are ordered deterministically by:

1. `oportunidade prioritária` before `oportunidade para teste`.
2. Existing commercial score, descending.
3. Estimated gross commission per approved sale, descending. Calculation: recorded offer price × recorded commission percentage.
4. Oldest supporting observation timestamp, ascending (more recent complete evidence first).
5. Stable product and offer IDs as tie-breakers.

The estimated commission is gross, not net margin, and does not account for tax, fees, returns, cancellation, shipping, or conversion. It is not a forecast of actual earnings.

## Human control

Every ranked item carries `requires_owner_approval=true`. Ranking does not change product status, create affiliate links, generate/publish content, or authorize spending. Product and offer data remain versioned in the existing Studio store.

## Operational limits

- Read-only selection; no database writes.
- Operator chooses evidence freshness window (1–365 days).
- Maximum result limit: 50; UI defaults to 10.
- No paid services, network calls, scheduler, or external provider activation.
- Empty shortlist is a valid result. Missing data must be corrected at the source rather than relaxed in code.
