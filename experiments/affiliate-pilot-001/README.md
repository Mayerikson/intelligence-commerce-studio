## Engineering checkpoint — 2026-12-17 — PR #185 merged

PR #185 merged to `main` as `63f606eee6d88df1aec2e3acf6ab639d8cdda85d`. Its exact-head Linux/Windows Studio, full baseline/integration Linux/Windows and PostgreSQL checks passed (5/5). Results import now normalizes report/row identity, rejects duplicate identities atomically, preserves UNKNOWN metrics, requires bounded evidence for declared origin, and prevents conflicting overwrites. No live results, sales or commissions are implied by this code change.

The next P0 sequence remains Issue #6 niche decision → Issue #7 account/program/channel eligibility → Issue #8 fresh ten-product shortlist → Issue #9 approved content → Issue #12 draft-only distribution → Issue #10 results reconciliation → Issue #13 end-to-end vertical slice. No restart; R$ 0 incremental budget; no public publication or paid provisioning.

---

# ICS Affiliate Pilot 001

**Snapshot:** 2026-12-17  
**Repository:** Mayerikson/intelligence-commerce-studio  
**Status:** core engineering substantially implemented; commercial pilot pre-flight remains incomplete. Owner-reported Mercado Livre/Amazon approvals require dashboard reconfirmation; Shopee/TikTok attempts remain unverified. No publication, attributed sales or paid commissions independently verified.  
**Operating mode:** internal-first, assisted, manual approval.  
**Incremental budget:** R$ 0.

## 1. Owner-approved direction

**Current execution control:** the 15-day delivery is not restarting. PRs #179, #180 and #181 reconciled the audit, published the program eligibility matrix and aligned the top-level handoff. Mainline remains the source of truth; do not rebuild existing Product Intelligence, Market Intelligence, Content Engine, Voice Governance or OpenPost draft capabilities.

- Business model: affiliate marketing for third-party marketplace products.
- No own product, inventory, manufacturing, sample purchase or fulfillment in this pilot.
- Target marketplaces/programs: Shopee, TikTok Shop, Mercado Livre and Amazon.
- New social profile; faceless content with voice-over and editing.
- Niche selection delegated to research; no niche is treated as validated until the comparison and owner gate are complete.
- No paid ads, subscriptions, API spend or contractor expense.
- Human approval before publishing, messaging or any external action.

## 2. Preliminary niche recommendation

**Decision status as of 2026-12-24:** the owner confirmed Home, Kitchen and Organization. Candidates: [PRODUCT-SHORTLIST-2026-12-24.md](PRODUCT-SHORTLIST-2026-12-24.md). The paragraph below is the earlier analysis.

**Decision status as of 2026-12-17:** no niche has been approved. Home/Kitchen/Organization remains a provisional operational hypothesis; Beauty/Personal Care is a close challenger; simple Technology remains a viable but higher-friction alternative. No weighted numeric winner is assigned while SKU-level commissions, native demand and comparable competitor evidence remain unknown.

**Candidate:** practical home, kitchen and organization utilities.

Why it is the strongest first hypothesis for this format:
- Practical home/kitchen products can be explained with a visible problem → demonstration → benefit structure without requiring a presenter on camera.
- A recent 30-day affiliate-offer dataset showed Home & Decoration as the largest classified offer category (23.3%). This is supply of affiliate offers, not sales demand.
- Recent sampled affiliate videos/offers included kitchen and cleaning utilities with high view counts. These are content attention signals, not attributed orders.
- Product selection can cover a broad range of low/mid ticket items across marketplaces.

**Alternatives to compare:** beauty/personal care and simple tech accessories. Beauty has strong visual content potential but higher claim/trust risk; tech has comparison potential but more compatibility, warranty and obsolescence risk.

The final niche decision must use the scorecard in [NICHE-RESEARCH.md](NICHE-RESEARCH.md), native platform signals, current commission tables and the owner's approval. The preliminary recommendation may be overturned.

## 3. Commercial workflow

1. Research niche and demand signals.
2. Verify account/program eligibility and rules.
3. Select and score products using real affiliate-panel data.
4. Create original faceless content with voice-over and editing.
5. Review claims, disclosure, media rights and links.
6. Publish manually on approved channels.
7. Record clicks, attributed orders, approved commissions, cancellations and paid commissions.
8. Decide continue / adjust / switch based on evidence.

## 4. First 14-day cycle

The 14-day clock starts only after:
- niche and account identity are approved;
- at least one affiliate program has approved the account;
- links and disclosure have been tested;
- the first content is approved and published.

Target deliverables: 10 product scorecards, up to 10 original videos, one new brand profile, daily measurement and a final decision memo. Do not promise a sales count before there is baseline data.

## 5. Platform sequence

**Important correction:** the six records in `PRODUCT-EVIDENCE-INTAKE-001.json` were WhatsApp demo/test fixtures, not commercial offers. Preserve them for regression/traceability only. Do not resolve them, ask the owner for evidence on them, or count them toward the real ten-product shortlist. The historical runbook is explicitly archival. The new commercial shortlist begins only after Issue #6 niche approval and uses fresh candidates under Issue #8.

- **Shopee:** apply and verify eligibility, public profile requirements, approved link generation and current rules.
- **Mercado Livre:** apply as affiliate; distinguish affiliate link program from creator/video campaign eligibility.
- **TikTok Shop:** verify creator permissions. Official policy currently describes minimum age and follower requirements, with a pilot path for new creators; verify the account's actual eligibility and limits in the Creator Center.
- **Amazon:** build public original content and verify site/social eligibility. The current Associates help page states three qualifying sales within 180 days for review; do not treat application as guaranteed approval.

See [PLATFORM-READINESS.md](PLATFORM-READINESS.md).

## 6. Operating guardrails

- Disclose affiliate/commercial relationship clearly near the link and as required by each program and applicable rules.
- Do not claim personal testing, ownership or experience if the product was not tested.
- Do not invent product benefits, ratings, sales volume, discounts, scarcity, price or commission.
- Use seller/platform media only when its program terms grant the required right; otherwise use original assets or properly licensed material.
- Do not download/repost creator content without permission.
- Do not scrape, bypass platform controls, buy engagement or spam comments/DMs.
- No health, safety or performance claims beyond reliable product evidence.
- Do not publish automatically; human approval is required.
- Keep affiliate credentials and personal identity documents out of GitHub, content briefs and logs.

## 7. GitHub execution queue

**Current P0 sequence:** complete Issue #6 niche approval → finish account-specific checks in Issue #7 → create fresh ten-product shortlist in Issue #8 → produce approved original content in Issue #9 → validate OpenPost draft readiness under Issue #12 → measure results under Issue #10 → demonstrate the vertical slice for Issue #13. The 14-day measurement clock starts only after the first approved publication.

- [#6 — Compare niches and approve the commercial hypothesis](https://github.com/Mayerikson/intelligence-commerce-studio/issues/6)
- [#7 — Verify eligibility and rules of the four affiliate programs](https://github.com/Mayerikson/intelligence-commerce-studio/issues/7)
- [#8 — Select and score the first 10 products](https://github.com/Mayerikson/intelligence-commerce-studio/issues/8)
- [#9 — Produce and test 10 original faceless videos](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9)
- [#10 — Measure funnel, commissions and decide the next cycle](https://github.com/Mayerikson/intelligence-commerce-studio/issues/10)

## 8. Unresolved portfolio decision

The 2027 commitments document currently contains conflicting December gross monthly target figures: R$ 5,000 in its Mission section and R$ 3,500 in its commercial scorecard. This pilot does not choose between them. The owner must confirm the portfolio target before it is used as an official operating KPI.

## 9. Definition of success

Success is not views alone. A valid report separates reach and views; clicks; attributed orders; approved orders; commission accrued; commission paid; cancellations/returns; incremental costs; net contribution after applicable costs/taxes.

If views are high but clicks are low, review the content/product fit and CTA. If clicks are high but orders are low, review price, listing, seller trust and delivery. If orders are attributed but commissions are cancelled, investigate the program rules and product quality. Do not scale based on unapproved commissions.


## MVP 001 integration

The approved implementation scope is [ICS MVP 001 — Affiliate Engine](../../docs/MVP-001-SCOPE.md). OpenPost is the separate distribution service. The initial real-world loop is limited to one eligible affiliate program and one eligible social channel. ICS creates a draft first; public publication requires explicit human approval. The 14-day measurement window starts only after the first approved publication.

Current cross-agent continuity record: [HANDOFF.md](../../HANDOFF.md).
