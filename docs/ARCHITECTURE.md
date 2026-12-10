# Architecture — ICS MVP 001

**Status:** approved target architecture; not implemented.

## Direction

Start with an internal single-workspace modular monolith for ICS. Avoid premature microservices. OpenPost is a separate upstream application. No public SaaS or multi-tenant billing in MVP 001.

## System boundaries

### ICS — source of truth for commercial workflow
1. Product Intelligence: product candidates, scorecards, evidence and eligibility.
2. Content Engine: content briefs, scripts, scene plans, captions, disclosures and asset provenance.
3. Approval & Policy: version-bound human approval and audit history.
4. Commerce: affiliate link metadata and authorized result imports.
5. Analytics: social and commerce metrics with provenance and limitations.

### OpenPost — external distribution service
- Media library, channel variants, calendar and supported publishing workflows.
- Separate database, media storage, secrets and upgrade lifecycle.
- ICS communicates through documented API/SDK only.
- No shared database and no direct dependency on internal OpenPost schema.

## MVP data flow

Product candidate → evidence-backed scorecard → approved product → content brief/package → factual/rights evaluation → human approval → OpenPost draft → explicit publish approval → platform result → affiliate report import → contribution report.

## Core contracts

- Evidence: source, URL/ref, type, collected_at, locator, terms/license known, quality and limitations.
- ProductCandidate: marketplace, listing, seller, price/time, ratings/time, commission/source, eligibility, shipping/returns and risk.
- ProductScore: rubric version, criterion scores, weights, missing evidence, total and confidence.
- ContentPackage: product ID, audience/problem, hooks, script, scene plan, voice-over, caption, CTA, disclosure, claims/evidence, asset rights, channel variants and version hash.
- Approval: actor, timestamp, version hash, destination, decision and reason.
- DistributionJob: OpenPost ID, destination, status, idempotency key, timestamps and provider result.
- AffiliateOutcome: program, product/link/content IDs, reporting window, clicks, attributed orders, approved/cancelled orders, pending/approved/paid commission and source.

## Hosting

- Browser-only access for owner.
- Cloud-hosted ICS and OpenPost, separate services and data stores.
- Oracle Cloud Always Free is preferred only if capacity is available and usage remains within free eligibility.
- If no free capacity, stop; no paid fallback without approval.
- HTTPS, least privilege, persistent storage, backup/restore, secret management and audit logs required before production use.

## AI orchestration

Adapters to model providers. Each workflow declares cost/call/time/retry limits and stop conditions. Keep calculations deterministic. External content and tool outputs are untrusted data. No agent can approve or publish on behalf of the owner.

## Non-goals

Public SaaS, multi-tenant isolation, billing, proprietary scheduler/editor, full marketplace APIs, autonomous scraping, autonomous publishing, paid media, autonomous purchase or unrestricted agent teams.
