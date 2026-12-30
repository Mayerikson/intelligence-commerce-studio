# EXECUTION STATUS ADDENDUM — 2026-12-17 BRT

**This addendum supersedes the original header status and the original immediate execution order below wherever they conflict with the current repository state.** The original scope and constraints remain the approved product definition; its initial planning estimates are historical and are not the active delivery schedule.

**Current state:** approved scope; substantial engineering modules already implemented on `main`; commercial and live-operations acceptance remain incomplete. Do not restart the 15-day plan or rebuild completed modules.

## Implementation and acceptance matrix

| Scope area | Current evidence-based state | Remaining acceptance |
|---|---|---|
| Product Intelligence | Implemented: evidence-backed candidate/scoring workflow, provenance, owner review, fail-closed nine-field gate and regression coverage. | New real candidates must pass the existing gate; no WhatsApp demo fixture is a commercial offer. |
| Market Intelligence | Implemented: bounded, allowlisted signal ingestion and owner-scoped cloud/panel contracts. | Verify useful current signals for the approved niche; do not equate offers/views with demand or sales. |
| Content Engine | Implemented: content package persistence, quality/claims/disclosure/rights evaluation and editorial review. | Produce and human-approve real pilot assets after product approval. |
| Voice Intelligence | Governance/registry and rights gates implemented. | Production voice/provider is not approved; commercial license, cost, provenance and human audition remain required. |
| Approval Gate | Implemented: immutable owner review and version-bound evidence/content controls. | Exercise on real approved product/content; publication remains a separate human decision. |
| OpenPost adapter | Draft-only client/workflow implemented. | No live OpenPost deployment or connected social account is proven; complete zero-cost deployment/security/backup and draft reconciliation or retain manual fallback. |
| Commerce & Measurement | Data contracts and reconciliation scope exist; real pilot results are not evidenced. | Import authorized platform exports and distinguish attributed, approved/cancelled orders and pending/approved/paid commissions. |
| Cloud foundation | OIDC/container/PostgreSQL contracts and staging blueprint exist. | Hosted OIDC, provider-managed persistence/backups, browser E2E and teardown remain unproven. No paid provisioning. |
| End-to-end MVP | Partial engineering coverage; commercial inputs and live operational gates remain outstanding. | Pass private end-to-end acceptance from real candidate through approved draft and reconciled import. Public posting is not required for software acceptance. |

## Current execution sequence — no restart

1. **Issue #6:** finish the owner decision on niche. Current evidence supports Home/Kitchen/Organization as a provisional low-friction first test; Beauty/Personal Care remains a close challenger. Do not assign a weighted numerical winner while actual SKU commissions, account eligibility and comparable native demand evidence are unknown. Owner approval is still required before fixing profile identity.
2. **Issue #7:** reconfirm one affiliate program and one eligible public channel in the authenticated owner dashboard. The public matrix is documented in `docs/integracoes/affiliate-program-eligibility-matrix-2026-12-17.md`; public policy is not proof of account approval or SKU commissionability.
3. **Issue #8:** create a fresh ten-product shortlist with current source evidence and at least three viable candidates. The six WhatsApp entries are historical test fixtures only and remain unchanged.
4. **Issue #9:** produce original, rights-cleared content for approved products; no false first-person testing claims.
5. **Issue #12:** validate OpenPost draft-only operation within R$ 0, or use manual native publishing as a human-operated fallback.
6. **Issue #10:** measure results from authorized platform reports. Start the 14-day clock only after the first approved publication.
7. **Issue #13 / #51:** complete private end-to-end technical acceptance and the 2027-01-02 readiness review.

## Guardrails retained

- Incremental cash budget R$ 0; no paid hosting, APIs, ads, tools, purchases or trial conversion.
- No autonomous scraping, publication, purchases, DMs, account changes or financial transactions.
- No inferred commission, eligibility, sales, voice rights or live deployment status.
- Human approval remains mandatory for niche, products, content and external publication.
- Preserve existing modules, fixtures, evidence history and provenance; do not rewrite them to fit a new plan.

---

# ICS MVP 001 — Affiliate Engine

**Status:** approved scope; implementation partially delivered; see the dated execution addendum above for the current source-of-truth status.  
**Decision date:** 2026-12-10.  
**Owner direction:** internal-first; browser-only access; cloud-hosted; incremental cash budget R$ 0; assisted autonomy with mandatory human approval.  
**Primary commercial experiment:** Affiliate Pilot 001.  
**Distribution dependency:** OpenPost, self-hosted as an independent service, subject to free-tier capacity and license/security checks.

## 1. Product outcome

Deliver one working, measurable workflow from a sourced product opportunity to an approved social post and reconciled affiliate outcome:

1. Research a product opportunity using permitted sources.
2. Score the product using explicit criteria and recorded evidence.
3. Create an original faceless content package (script, scenes, voice-over/subtitle instructions, caption and CTA).
4. Review factual claims, affiliate disclosure, asset rights and destination link.
5. Obtain explicit human approval.
6. Create a draft in OpenPost and publish/schedule only after a second explicit human approval.
7. Record social reach/clicks where available and import affiliate program results.
8. Report attributed orders, approved/cancelled orders and commissions separately.

The MVP is successful when this workflow works end-to-end for one niche, one approved affiliate program and one eligible social channel. It is not successful merely because dashboards or infrastructure exist.

## 2. Approved operating constraints

- Internal single-workspace operation; no public SaaS or multi-tenant billing.
- User accesses all systems through a browser; no software installation on the user's computer.
- Cloud-hosted ICS and OpenPost, with separate services, databases and secrets.
- Incremental cash budget: R$ 0. No paid hosting, APIs, ads, subscriptions, samples or contractors without a new explicit owner decision.
- Oracle Cloud Always Free is the preferred hosting candidate, not a guaranteed entitlement. Provision only resources explicitly marked Always Free; if capacity/eligibility is unavailable, stop and present free alternatives. Never upgrade or incur paid usage without approval.
- OpenPost remains an independent upstream dependency; do not copy its source into ICS. Pin a reviewed release and re-check license, deployment docs and platform integrations before deployment.
- Human approval required before external publication, messaging, purchases, account changes or spending.
- No scraping that violates terms, bypassing platform controls, fake reviews, fabricated testimonials, unsupported product claims or unlicensed media.
- No credentials, personal documents, affiliate tokens or social tokens in GitHub, prompts or logs.

## 3. P0 modules — minimum functional scope

### A. Product Intelligence (thin vertical slice)
- Candidate product record: marketplace, product/listing URL, seller, price/time observed, rating/review count/time, commission rate/source, eligibility, shipping/returns notes, media rights, risks and evidence references.
- Deterministic scorecard with weighted criteria and UNKNOWN for missing evidence.
- No unattended scraping or claim that offer volume/views prove buyer demand.
- Start with manually captured/authorized information and one marketplace/program; expand only after the first workflow is reliable.

### B. Content Engine (assisted)
- Input: approved product scorecard and target audience/problem.
- Output: content brief, 2–3 hooks, script, scene plan, voice-over text, captions, CTA, affiliate disclosure and sources for factual claims.
- Faceless, original content; no claim of personal testing unless true.
- AI generation bounded by configured call/time/cost limits. Use free/local/manual tools initially; paid generation is out of scope unless separately approved.
- Store content version and evidence/asset provenance.

### C. Approval Gate
- Review product, claims, links, disclosure, media rights, destination channel and final content version.
- Approval record: actor, timestamp, content version/hash, destination and decision.
- Any material content/destination edit invalidates the prior approval.
- No model or background job can approve on the owner's behalf.

### D. OpenPost Distribution Adapter
- OpenPost runs independently, self-hosted if free infrastructure is available.
- ICS adapter creates/updates a draft only in the first integration milestone.
- Schedule/publish action requires explicit human confirmation and idempotency/reconciliation to prevent duplicates.
- Keep a manual native-platform publishing fallback.
- Verify channel capabilities on the exact account. Do not assume TikTok Direct Post approval, TikTok Shop product tagging, Instagram Shopping tags or YouTube public upload eligibility.

### E. Commerce & Measurement
- Store affiliate link ID, marketplace, product, campaign/content ID and date.
- Capture clicks/orders/commission only from an authorized platform dashboard or official export/API.
- Initially support manual CSV/data entry if no free/approved API exists.
- Separate views, clicks, attributed orders, approved orders, cancellations, pending commission, approved commission and paid commission.
- Do not treat OpenPost social analytics as marketplace sales attribution.

### F. Minimal Dashboard
- Pipeline: candidate → scored → approved → content draft → approved → published → results imported.
- Product score and evidence quality.
- Content status and approval history.
- Funnel/commission summary with source and reporting period.
- Clear unavailable/unknown states; no fabricated metrics.

## 4. First pilot limits

- Niche: provisional home/kitchen/organization candidate; final niche selection remains governed by issues #6 and #7.
- Products: score up to 10; make content for the best 3–5 only after eligibility and rights are verified.
- Content: up to 10 original faceless videos in the first cycle.
- Channel: start with one eligible social channel and one approved affiliate program. Expand to additional channels/marketplaces only after a verified post and measurement loop.
- Measurement window: 14 days from first approved publication, followed by a decision to continue/adjust/switch. A 14-day pilot is an early signal, not proof of durable profitability.

### Separate commercial validation from product validation

Affiliate Pilot 001 evaluates the niche, offer and publishing approach; it does not, by itself, prove that ICS provides product value. MVP technical acceptance evaluates whether the approved workflow operates end to end; it does not, by itself, prove commercial viability.

When making a claim that ICS improves the operator's work, record a comparable manual baseline and the assisted result separately. At minimum, capture time spent per workflow, evidence completeness, rework/revisions and operational failures or retries, with task counts and limitations. Define any numerical acceptance threshold with the owner before collecting the comparison; none is approved by this scope. Keep these workflow measures separate from views, clicks, attributed orders, approved commissions and paid commissions.

## 5. Explicitly out of scope

- Public SaaS, multi-tenant isolation, billing and customer onboarding.
- Four complete marketplace integrations in the first release.
- Autonomous product scraping, autonomous niche selection or autonomous publication.
- TikTok Shop product tagging assumed to work through OpenPost.
- Proprietary social scheduler, video editor or media-generation model.
- Paid ads, automated purchases, automated DMs, customer support bots or financial transactions.
- Predictive sales claims or profitability guarantees.
- Large multi-agent runtime; add agents only if evaluations demonstrate a measurable benefit.

## 6. Architecture decision

- ICS: modular monolith for its internal business workflow; one database owned by ICS.
- OpenPost: separate self-hosted application, own database and media storage.
- Integration: documented HTTP API/SDK adapter with scoped token stored only in server-side secret configuration.
- Initial data exchange: approved content package → OpenPost draft → publication status returned to ICS.
- Do not couple ICS to OpenPost's internal database schema.
- Keep affiliate outcomes sourced from affiliate platforms; OpenPost is not the commerce system of record.
- Use HTTPS, least privilege, backups, restore tests, audit events, bounded AI execution and observability.

## 7. Delivery estimate — planning range, not a commitment

Assumption: one owner/operator working about 12 hours per week, with AI-assisted development and no paid contractor.

| Milestone | Planning range | Exit condition |
|---|---:|---|
| Cloud account/VM readiness | 1–5 working days, sometimes longer | Free VM provisioned; network and SSH secured |
| OpenPost online | 1–3 working days after VM readiness | HTTPS, persistent media/database, backup/restore verified |
| ICS vertical slice | 2–3 weeks | Product scorecard, content package, approval gate and minimal dashboard work |
| OpenPost draft integration + reconciliation | 1–2 weeks | ICS creates draft; duplicate-safe status sync works |
| End-to-end QA and first controlled post | 3–5 working days | One approved post and result import verified |

**Expected planning range:** approximately 4–6 calendar weeks from a usable cloud VM to a controlled MVP, assuming 12h/week and no major provider/account blockers. With Oracle capacity, account verification, social API approvals or first-time infrastructure learning delays, plan for 6–10 weeks or longer. OpenPost can be online before the ICS workflow is complete.

The 14-day commercial measurement period starts only after the first approved publication. Do not promise a launch date until the Oracle VM and target social account are actually available.

## 8. Commercial viability and profitability test

Affiliate revenue is not guaranteed. A low-cash-cost operation can still be unprofitable after operator time, taxes, cancellations, returns, content production and future infrastructure costs.

Net contribution = approved commissions received - cancellations/returns - direct operating costs - taxes/fees.

For full economic profitability, also subtract the value of operator time.

Illustrative gross commission scenarios only (not forecasts; assume the stated average commission is actually approved and paid):

| Approved orders/month | R$ 5 per order | R$ 10 per order | R$ 20 per order |
|---:|---:|---:|---:|
| 25 | R$ 125 | R$ 250 | R$ 500 |
| 50 | R$ 250 | R$ 500 | R$ 1,000 |
| 100 | R$ 500 | R$ 1,000 | R$ 2,000 |
| 200 | R$ 1,000 | R$ 2,000 | R$ 4,000 |

Actual commission per approved order must come from each program/product panel. These scenarios exclude tax, refunds/cancellations, operating cost and labor.

### Profitability gates
1. **Signal:** first attributed clicks and orders; validate tracking, not profitability.
2. **Contribution-positive:** approved commissions received exceed direct cash costs for at least two consecutive reporting periods.
3. **Repeatability:** more than one product/content angle generates approved commission without relying on one viral post.
4. **Economic viability:** contribution remains positive after valuing owner time and accounting for taxes, cancellations and ongoing maintenance.
5. **Scale:** only after repeatability and positive economics; no paid spend without a separate approved business case.

## 9. Acceptance criteria

- A browser-accessible private ICS workspace is available.
- OpenPost runs separately with persistent data/media, HTTPS and tested backup/restore.
- Product scorecards preserve evidence, source date and unknown values.
- Content packages include claims, evidence, disclosure and media provenance.
- Approval is bound to a specific version and destination.
- ICS can create an OpenPost draft without publishing.
- Publication requires a human confirmation and cannot silently duplicate on retries.
- Affiliate metrics can be imported and reconciled with platform reports.
- Dashboard distinguishes observed facts, estimates and missing data.
- Secrets are absent from Git and logs.
- Tests cover score calculations, approval invalidation, idempotency, permissions and import reconciliation.
- A HANDOFF.md documents the exact commit, status, commands, tests, blockers and next action.

## 10. Immediate execution order

1. Finish niche/program gates (#6 and #7) with evidence.
2. Provision Oracle Always Free VM only if the account and capacity allow it; no paid fallback without owner approval.
3. Deploy OpenPost as an independent service and verify backup/restore.
4. Build the thinnest ICS vertical slice: product scorecard → content brief → approval → OpenPost draft.
5. Verify one eligible social channel and publish one manually approved test.
6. Import affiliate results and report contribution.
7. Expand to the next product/channel only when the first loop works.

## 11. Source-of-truth documents

- README.md
- PROJECT-STATUS.md
- HANDOFF.md
- docs/padroes/HANDOFF-PROTOCOL.md
- Architecture
- AI governance
- Security standard
- OpenPost adoption decision
- Affiliate Pilot 001
- GitHub issue #12 — OpenPost deployment/adoption
