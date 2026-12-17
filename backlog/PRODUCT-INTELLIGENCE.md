# Backlog — Product Intelligence

Updated: 2026-12-17  
Scope: Days 4–6 of Issue #51. Statuses distinguish implemented code from hosted/operational proof.

| ID | Capability | Status | Evidence / boundary |
|---|---|---|---|
| PI-001 | Candidate and attribute registry | IMPLEMENTED | Existing versioned product/offer catalog and evidence records. Research candidates are promoted only after source-chain and identity checks. |
| PI-002 | Evidence-bound scorecard for utility, benefit, price, reviews, availability and demonstrability | IMPLEMENTED — OWNER-INPUT | Versioned assessment, explicit rubric, evidence links, UNKNOWN handling and stale detection. Scores are not inferred from legacy commercial-v1. |
| PI-003 | Product, niche, audience and channel fit | PARTIAL — EVIDENCE BRIEF | Owner-entered target segment, customer problem, purchase context, demo concept and differentiation with linked evidence; missing inputs remain UNKNOWN. No inferred persona, demand, conversion or audience score. Full reusable niche/channel compatibility and real-source validation remain open. |
| PI-004 | Total cost, commission, fees, shipping and margin | IMPLEMENTED — OWNER-SCENARIO V2 | Versioned BRL-cent model now separates production, promotion, marketplace fees, payment processing, shipping, return reserve, tax estimate and other operating costs. Requires explicit operator input; does not claim verified net payout or tax treatment. |
| PI-005 | Logistics, seller, returns and quality risk | PARTIAL — EVIDENCE REGISTER | Owner-entered evidence coverage for seller identity, fulfillment/shipping, returns, product quality and marketplace fees; UNKNOWN remains visible. No numeric risk score, seller reliability estimate or return-rate inference. Thresholds and source-backed risk scoring remain unconfigured. |
| PI-006 | Data-gap detection and manual validation | IMPLEMENTED — INITIAL | Per-offer readiness matrix checks product/offer evidence, eligibility, commission, media rights, price/review evidence, stale assessments, approval and link validation. No scores or approvals are invented. |
| PI-007 | Comparable offers across marketplaces | IMPLEMENTED — SCENARIO V1 | Same canonical product_id only; explicit price/commission ranks plus owner-supplied contribution scenarios. Contribution ranks appear only when every offer in the group has a current, complete scenario bound to its current offer version. Scenario estimate is not realized payout. |
| PI-008 | Affiliate vs private label vs marketplace vs dropshipping comparison | BACKLOG | Requires explicit cost, control, fulfillment, rights and risk inputs; no generic ranking is emitted. |

## Days 4–6 current implementation

- Owner-scoped GET /api/product-intelligence/readiness.
- Owner-scoped GET /api/product-intelligence/comparison.
- Reads existing versioned products, offers and Product Intelligence assessments from the canonical Store.
- Readiness returns one row per product/offer, claim-specific evidence gaps, latest observed evidence timestamp, assessment count/decision and stale/approval state.
- Assessment selection is scoped to the exact offer, not merely the product.
- Comparison groups offers only when they share the same canonical product_id. It reports known price/commission ranks, price delta versus the lowest known price, availability, seller, rating and affiliate-link validation. It also compares estimated net contribution from explicit owner-entered cost scenarios only when every offer in the product group has a complete current scenario; stale or missing scenarios suppress all contribution ranks for that group. Scenarios use one stable versioned record per offer, so editing the cost assumptions supersedes the prior scenario without relying on random record ordering. The Owner Workspace displays the estimate, rank and group coverage state.
- Unknown price/commission values are not ranked. Raw price/commission comparison does not infer freight, marketplace fees, returns or operating costs; the separate contribution view uses only explicit cost inputs from current owner scenarios.
- Both matrices are exposed in the desktop-first Owner Workspace.
- Product Intelligence assessments now include a versioned audience-fit brief (target segment, customer problem, purchase context, demo concept and differentiation) that requires linked evidence for documented claims; missing inputs remain UNKNOWN.
- Assessments also include a versioned evidence-coverage register for seller identity, fulfillment/shipping, return policy, product quality and marketplace fees. Each factor is either documented with linked source evidence, explicitly not applicable with a rationale, or UNKNOWN.
- The register is not a risk score and does not infer seller reliability, delivery performance, quality, return rates or fee amounts. Missing factors appear as readiness gaps; owner approval still requires explicit acknowledgment.
- Backend validation, legacy-payload defaults, readiness reporting and Owner Workspace contract tests cover the register.

## Non-goals and controls

- No new catalog or parallel database.
- No automatic product selection from the running WhatsApp campaign.
- No inference of price, commission, eligibility, ratings, rights or logistics when evidence is absent.
- No automatic shortlist, product approval, publication, purchase or external marketplace mutation.
- Online source collection remains BLOCKED until an authorized provider is configured. Manual evidence import remains a documented contingency, not a claim of live web research.

## Remaining work in Days 4–6

1. Validate readiness and comparison against real, already selected source records (synthetic fixtures do not count as business validation).
2. Define evidence validity/age policy with explicit thresholds before labeling evidence stale.
3. Validate audience-fit and logistics/seller evidence registers against already selected real source records; do not reselect products or infer identity from short links. No risk scoring or evidence-age thresholds until the owner-approved policy and real sources exist.
4. Validate the new owner-scenario contribution comparison with current real offers and explicitly entered costs; it remains a scenario estimate, not verified net payout.
5. Run exact-HEAD CI and the broader offline regression matrix.
6. Keep independent review and hosted staging gates separate from code completion.
