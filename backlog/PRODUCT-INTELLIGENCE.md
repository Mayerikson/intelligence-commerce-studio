# Backlog — Product Intelligence

Updated: 2026-12-16  
Scope: Days 4–6 of Issue #51. Statuses distinguish implemented code from hosted/operational proof.

| ID | Capability | Status | Evidence / boundary |
|---|---|---|---|
| PI-001 | Candidate and attribute registry | IMPLEMENTED | Existing versioned product/offer catalog and evidence records. Research candidates are promoted only after source-chain and identity checks. |
| PI-002 | Evidence-bound scorecard for utility, benefit, price, reviews, availability and demonstrability | IMPLEMENTED — OWNER-INPUT | Versioned assessment, explicit rubric, evidence links, UNKNOWN handling and stale detection. Scores are not inferred from legacy commercial-v1. |
| PI-003 | Product, niche, audience and channel fit | PARTIAL | Research workflow compares candidate to brief; owner review records need/identity/delivery checks. Full reusable niche/audience compatibility model remains open. |
| PI-004 | Total cost, commission, fees, shipping and margin | PARTIAL | Existing profitability scenario calculates owner-entered costs and commission contribution. Marketplace fees, shipping, returns and verified net margin need attributable inputs and a fuller model. |
| PI-005 | Logistics, seller, returns and quality risk | BACKLOG | No verified source-backed risk model yet. Do not infer seller reliability or return rates. |
| PI-006 | Data-gap detection and manual validation | IMPLEMENTED — INITIAL | Readiness report cross-checks product, offer, evidence, assessment freshness, approval and link-validation gaps. It does not invent scores or auto-approve. |
| PI-007 | Affiliate vs private label vs marketplace vs dropshipping comparison | BACKLOG | Requires explicit cost, control, fulfillment, rights and risk inputs; no generic ranking is emitted. |

## Days 4–6 current implementation

- Owner-scoped GET /api/product-intelligence/readiness.
- Reads existing versioned products, offers and Product Intelligence assessments from the canonical Store.
- Returns one readiness row per product/offer, evidence counts, current assessment decision and explicit gap codes.
- Marks stale assessments after product/offer version changes.
- Exposes the readiness matrix in the desktop-first Owner Workspace.
- Adds backend, HTTP authorization and UI contract tests.

## Non-goals and controls

- No new catalog or parallel database.
- No automatic product selection from the running WhatsApp campaign.
- No inference of price, commission, eligibility, ratings, rights or logistics when evidence is absent.
- No automatic shortlist, product approval, publication, purchase or external marketplace mutation.
- Online source collection remains BLOCKED until an authorized provider is configured. Manual evidence import remains a documented contingency, not a claim of live web research.

## Remaining work in Days 4–6

1. Validate the readiness report on real, already selected source records (synthetic fixtures do not count as business validation).
2. Extend evidence-linked checks for eligibility, commission, media rights, price and availability, including age/validity warnings.
3. Add comparable-offer comparison only where products share verified identity and comparable evidence.
4. Run exact-HEAD CI and the broader offline regression matrix.
5. Keep independent review and hosted staging gates separate from this phase's code completion.
