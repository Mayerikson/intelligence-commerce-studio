# ICS — Commerce & Content Distribution Opportunities 2027

**Status:** discovery register; no implementation authorization.  
**Strategic baseline:** Commerce First, Media Second, Intelligence Always.  
**Portfolio constraint:** ICS remains the primary revenue engine; preserve the 12-hour weekly planning allocation unless the owner approves a trade-off.

## 1. Purpose

Consolidate new product, agent and distribution references into the existing Market Intelligence → Product Intelligence → Content Engine → Distribution & Commerce sequence. Avoid building a separate social-media tool before validating the commercial workflow and customer demand.

## 2. Commercial operating workflow

1. **Market Intelligence:** identify a defined audience, problem, alternatives and demand signals with dated sources.
2. **Product Intelligence:** evaluate offer, differentiation, pricing, cost, margin, delivery, support and risks.
3. **Offer design:** document promise, mechanism, proof, limitations, objections and terms. Never fabricate testimonials, scarcity or results.
4. **Content Engine:** generate channel-specific assets from approved evidence; apply GPEC and factuality/rights checks.
5. **Distribution:** schedule and publish through authorized official integrations, with approval and a reliable audit trail.
6. **Measurement:** connect content and campaign data to qualified leads, sales, contribution margin and customer outcomes.

## 3. Social publishing and distribution opportunity

References:
- OpenPost — candidate open-source publishing/scheduling project.
- Postproxy — candidate interface for issuing publishing instructions through an AI assistant.
- Orca — agent orchestration/development environment, not itself a social-media scheduler.
- FFmpeg — candidate local media processing component.
- Official platform APIs — required path for compliant publishing where supported.

Potential capabilities:
- Multiple brands and authorized social accounts.
- Bulk image/video/carousel upload.
- Editorial calendar and scheduled publishing.
- Channel-specific captions, descriptions and formats.
- Reuse/adaptation of approved assets.
- Timezone-aware scheduling (default portfolio timezone: America/Sao_Paulo).
- Publication history, failure states, retry policy and audit logs.
- Human approval before external publication.
- Analytics connected to leads and sales, not only reach or likes.

### Feasibility and constraints
Do not assume that every platform supports free, unlimited or identical publishing. For each target network, verify current official API access, account type, scopes, app review, rate limits, media requirements and terms. A self-hosted open-source tool does not remove platform restrictions or infrastructure costs.

Evaluate OpenPost before building a publisher from scratch. Evaluate Postproxy for usability and supported integrations, not as a substitute for permission controls. Keep Orca in the engineering/orchestration layer. Avoid scraping, credential sharing with untrusted agents or automation that violates platform terms.

## 4. Agentic product and customer workflows

Use MyCo as a product reference for:
- Lead capture and triage.
- Draft quote/proposal preparation.
- Follow-up reminders and suggested next actions.
- Calendar coordination.
- Customer context and conversation history.
- Competitor research with source traceability.

All external messages, price commitments, schedule changes, purchases and other consequential actions require explicit approval until a separately approved policy defines safe automation.

Use an Agent Card for each embedded agent: purpose, data access, tools, prohibited actions, limits, evaluation, audit events and human escalation.

## 5. Offer and agent readiness

Extend the existing Agent-readiness concept to the ICS offer catalogue:
- Unambiguous product/service identity and description.
- Total price, currency, taxes/fees and payment terms.
- Availability, coverage, delivery and limitations.
- Refund, cancellation, warranty and support policies.
- Timestamp, source of truth and data freshness.
- Structured fields and consistent content across channels.

The output should be a report of missing or inconsistent information, not a claim that the offer is automatically ready for agent-mediated purchase.

## 6. Cost and performance controls

Every workflow should have budgets for model calls, tokens, latency, retries, media generation and storage. Prefer deterministic transformations, caching, deduplication and selective retrieval where appropriate. Measure:
- Cost per approved content asset.
- Cost per qualified lead.
- Conversion and contribution margin by channel/offer.
- Time from research to validated offer.
- Human revision/rejection rate.
- Publication success and failure rate.
- Incremental commercial outcome where attribution is defensible.

Do not scale paid media or paid APIs from vanity metrics or unverified attribution.

## 7. Prioritized discovery backlog

| Priority | Item | Next evidence required |
|---|---|---|
| P0 | Validate one offer and repeatable sales workflow | Customer conversations, offer economics and first sales evidence |
| P1 | OpenPost feasibility assessment | API/platform support, deployment, license and operating cost |
| P1 | Content distribution requirements | Exact channels, account types, permissions and scheduling needs |
| P1 | Agent-assisted lead and quote workflow | Sample process, data boundaries, approval gates and measured time saved |
| P2 | Postproxy evaluation | Supported platforms, authorization model, cost and auditability |
| P2 | Advanced video automation | Rights, quality, cost and measurable commercial use |

## 8. Non-goals and guardrails

- No public SaaS launch or multi-tenant billing before internal validation.
- No autonomous ad spend, purchases, checkout, pricing changes or external messages.
- No fabricated social proof, scarcity or product claims.
- No unofficial scraping or bypassing platform controls.
- No duplicate audiovisual production pipeline; Biblr remains the production asset for its own editorial scope.
- No new development branch or implementation solely because a tool is trending.

**Current decision:** keep this as a discovery and prioritization document. The next commercial proof remains more important than building a broad publisher or adding agents.


## 9. Affiliate Pilot 001 — first commercial test

Owner direction (2026-12-10): marketplace affiliate model, products from third-party sellers, no owned inventory/product creation in this pilot; new faceless profile with voice-over and editing; Shopee, TikTok Shop, Mercado Livre and Amazon as target programs; incremental budget BRL 0.

Candidate niche: practical home, kitchen and organization utilities. Compare with beauty/personal care and tech accessories before final approval. Do not confuse affiliate-offer volume or video views with sales demand.

Pilot design: 10 scored product candidates, up to 10 original vertical videos, manual/human-approved posting, 14-day measurement from first approved publication. Track clicks, attributed orders, approved commissions, cancellations and paid commissions separately.

No paid media, paid subscriptions, sample purchases, autonomous posting, scraping, fake reviews or unlicensed seller/creator footage. See [Affiliate Pilot 001](../../experiments/affiliate-pilot-001/README.md) and issues #6–#10.
