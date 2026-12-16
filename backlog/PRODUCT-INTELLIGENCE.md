# Backlog — Product Intelligence

Updated: 2026-12-16  
Scope: Days 4–6 of Issue #51. Statuses distinguish implemented code from hosted/operational proof.

| ID | Capability | Status | Evidence / boundary |
|---|---|---|---|
| PI-001 | Candidate and attribute registry | IMPLEMENTED | Existing versioned product/offer catalog and evidence records. Research candidates are promoted only after source-chain and identity checks. |
| PI-002 | Evidence-bound scorecard for utility, benefit, price, reviews, availability and demonstrability | IMPLEMENTED — OWNER-INPUT | Versioned assessment, explicit rubric, evidence links, UNKNOWN handling and stale detection. Scores are not inferred from legacy commercial-v1. |
| PI-003 | Product, niche, audience and channel fit | PARTIAL | Research workflow compares candidate to brief; owner review records need/identity/delivery checks. Full reusable niche/audience compatibility model remains open. |
| PI-004 | Total cost, commission, fees, shipping and margin | IMPLEMENTED — OWNER-SCENARIO V2 | Versioned BRL-cent model now separates production, promotion, marketplace fees, payment processing, shipping, return reserve, tax estimate and other operating costs. Requires explicit operator input; does not claim verified net payout or tax treatment. |
| PI-005 | Logistics, seller, returns and quality risk | BACKLOG | No verified source-backed risk model yet. Do not infer seller reliability or return rates. |
| PI-006 | Data-gap detection and manual validation | IMPLEMENTED — INITIAL | Per-offer readiness matrix checks product/offer evidence, eligibility, commission, media rights, price/review evidence, stale assessments, approval and link validation. No scores or approvals are invented. |
| PI-007 | Comparable offers across marketplaces | IMPLEMENTED — BASIC | Same canonical product_id only; explicit price and commission ranks; UNKNOWN values remain unranked. Not a net-profit ranking. |
| PI-008 | Affiliate vs private label vs marketplace vs dropshipping comparison | BACKLOG | Requires explicit cost, control, fulfillment, rights and risk inputs; no generic ranking is emitted. |

## Days 4–6 current implementation

- Owner-scoped GET /api/product-intelligence/readiness.
- Owner-scoped GET /api/product-intelligence/comparison.
- Reads existing versioned products, offers and Product Intelligence assessments from the canonical Store.
- Readiness returns one row per product/offer, claim-specific evidence gaps, latest observed evidence timestamp, assessment count/decision and stale/approval state.
- Assessment selection is scoped to the exact offer, not merely the product.
- Comparison groups offers only when they share the same canonical product_id. It reports known price/commission ranks, price delta versus the lowest known price, availability, seller, rating and affiliate-link validation.
- Unknown price/commission values are not ranked. Comparison explicitly excludes freight, marketplace fees, returns and operating costs from any profit inference.
- Both matrices are exposed in the desktop-first Owner Workspace.
- Backend, HTTP authorization and UI contract tests cover the new workflows.

## Non-goals and controls

- No new catalog or parallel database.
- No automatic product selection from the running WhatsApp campaign.
- No inference of price, commission, eligibility, ratings, rights or logistics when evidence is absent.
- No automatic shortlist, product approval, publication, purchase or external marketplace mutation.
- Online source collection remains BLOCKED until an authorized provider is configured. Manual evidence import remains a documented contingency, not a claim of live web research.

## Remaining work in Days 4–6

1. Validate readiness and comparison against real, already selected source records (synthetic fixtures do not count as business validation).
2. Define evidence validity/age policy with explicit thresholds before labeling evidence stale.
3. Extend source-backed logistics, seller, shipping, fees and return-risk inputs.
4. Extend comparable-offer analysis to verified total contribution only when every required cost input is present.
5. Run exact-HEAD CI and the broader offline regression matrix.
6. Keep independent review and hosted staging gates separate from code completion.
