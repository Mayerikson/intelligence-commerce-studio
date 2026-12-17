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

## Real campaign-source validation gate — 2026-12-16

The canonical owner workbook `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx` is present in the Library and preserves six selected short links (ML01–ML04 and AMZ01–AMZ02) plus 17 planned schedule rows. Its product-name, confirmed-price, commission and seller fields are blank for all six links; the category is only `Beleza (confirmar)` and each item remains `Pendente identificar anúncio`. The workbook itself explicitly says automatic identification did not work and requires checking the listing before filling these fields.

Consequences:
- Do not treat the six short links or 17 planned rows as six identified products, approved offers, published posts or commerce results.
- Do not auto-resolve, scrape, infer or promote these links into the product catalog. Real PI acceptance requires an operator-confirmed product/listing identity and source evidence for price, seller, commission, availability, eligibility and media rights.
- The separate simplified WhatsApp plan is a distinct planning artifact and must not be merged into the 17-row schedule.
- The code-side acceptance matrix is implemented; real-record business validation is BLOCKED until the original campaign records are populated/confirmed and imported through the authenticated cloud route after the R$ 0 staging gate is met.
- No evidence-age threshold or numeric logistics risk score may be invented. Keep unknown fields as UNKNOWN and continue with synthetic regression only where clearly labeled.

## Owner dashboard evidence intake — Mercado Livre (2026-12-17)

The owner supplied screenshots from the authenticated Mercado Livre affiliate dashboard. A provenance-labelled transcription is maintained in [the niche research record](../experiments/affiliate-pilot-001/NICHE-RESEARCH.md), merged through PR #195.

### What this evidence can support

- Product discovery leads and a first-pass manual review queue.
- Observed per-card price, displayed commission/gain percentage, rating and cumulative sales indicator where legible.
- Confirmation that the affiliate interface exposed a “share to earn” flow and completed a link-copy action for the currently displayed item.
- Exploratory detection of adjacent categories (pet hygiene and creatine/supplements) without automatically expanding the approved niche.

### What it cannot support

- Canonical product/offer creation or identity resolution: listing URLs/IDs and seller identities were not visible in the supplied captures.
- Current price, stock, shipping, returns, commission base, attribution, payout or channel eligibility beyond the exact visible card fields.
- Recent search demand, conversion, incremental sales or expected revenue from cumulative “sold” counters.
- A permanent commission rate from a sponsored “extra gains” campaign label.
- Product approval, niche selection or the ten-product shortlist in Issue #8.

### Operational state

- Evidence class: OWNER_OBSERVED_DASHBOARD_SCREENSHOT.
- Verification state: OBSERVED / NOT_INDEPENDENTLY_REVALIDATED.
- Confidence: moderate for legible displayed fields; UNKNOWN for hidden or unreadable fields.
- Product Intelligence status: discovery input only; no canonical product or offer was created from these screenshots.
- Next gate: owner-approved niche, then capture exact listing URL/ID, seller, fresh price, final commission terms, attribution/payout, shipping/returns, channel eligibility and authorized media evidence for each candidate. Only then may the existing versioned Product Intelligence workflow assess and compare offers.

The source record preserves the distinction between marketplace discovery, affiliate monetization evidence and the canonical catalog. No scraping, automatic link creation, product promotion, publication or spending is authorized by these screenshots.
