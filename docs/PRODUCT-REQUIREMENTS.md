# Product Requirements — ICS MVP 001

## MI / PI — Product and Market Intelligence
- Compare niches and audience problems using dated, permitted sources.
- Store candidate product/listing, seller, price/time, rating/review count/time, commission/source, eligibility, shipping/returns, rights and risk.
- Use a deterministic, versioned weighted scorecard.
- Mark unavailable information UNKNOWN; never infer commission or margin.
- Keep supply of affiliate offers, views, search interest and sales as distinct evidence types.

## CE — Content Engine
- Generate a content brief, hooks, script, scene plan, voice-over text, captions, CTA and disclosure.
- Link factual claims to evidence and record media provenance/rights.
- Support faceless original content.
- Never claim personal testing or experience unless verified.
- Apply bounded model calls/time/cost and evaluate output before review.

## Approval & Policy
- Human approval required before any external publication, message, purchase, account change or spending.
- Approval binds to content version/hash, destination and time window.
- Material edits invalidate approval.
- Keep an audit record of actor, time, decision and reason.

## Distribution
- OpenPost is a separate external distribution service.
- ICS creates drafts through documented API/SDK after integration validation.
- Scheduling/publication requires a second explicit approval.
- Idempotency and status reconciliation prevent duplicate posts.
- Manual native publishing is the fallback where provider API permissions are unavailable.

## Commerce
- Store affiliate link metadata and associate it with product/content IDs.
- Import metrics only from authorized affiliate dashboards, exports or APIs.
- Initially allow manual CSV/data entry.
- Separate clicks, attributed orders, approved orders, cancellations, pending commission, approved commission and paid commission.

## Analytics
- Minimal dashboard: product pipeline, content/approval status, publication state and affiliate outcomes.
- Every metric has source and reporting window.
- Distinguish observed values, estimates and unknowns.
- OpenPost social analytics is not the source of truth for marketplace sales.

## Non-functional requirements
- Private single workspace; browser-only access.
- Secrets outside Git, prompts and logs.
- Least privilege, HTTPS, backup/restore and auditability.
- Versioned evidence, rubrics, prompts and content.
- Tests for score calculations, approval invalidation, idempotency, permissions and import reconciliation.
- Exportability and provider adapters.

## Deferred
Public SaaS, multi-tenant billing, four complete marketplace integrations, autonomous posting, autonomous purchases/DMs, paid media, proprietary editor, scraping that violates terms and unbounded multi-agent runtime.
