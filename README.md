# Intelligence Commerce Studio

**Status:** MVP 001 scope approved; implementation not started  
**Document version:** 0.3.0  
**Operating model:** internal-first, single workspace, cloud/browser-only  
**Budget:** R$ 0 incremental cash spend; paid resources require explicit approval  
**Repository:** independent from Biblr

## Purpose

Operate a measurable affiliate-commerce workflow: research product opportunities, score offers, create sourced faceless content, review and approve it, distribute through OpenPost, and reconcile attributed affiliate outcomes.

## Approved MVP

The official first release is [ICS MVP 001 — Affiliate Engine](docs/MVP-001-SCOPE.md). It is a narrow end-to-end workflow, not a broad SaaS build.

- ICS owns market/product intelligence, content briefs, approvals, affiliate links and business analytics.
- OpenPost runs independently as the distribution/content-operations layer.
- Access is through a browser; no local software installation is required.
- Oracle Cloud Always Free is the preferred hosting candidate only if free capacity is actually available.
- Human approval remains mandatory before external publication and other material actions.
- First pilot starts with one affiliate program and one eligible social channel.

## Current status

No ICS application code, Oracle VM, OpenPost deployment, social connection, public post, attributed order or commission has been verified yet. See [PROJECT-STATUS.md](PROJECT-STATUS.md) and [HANDOFF.md](HANDOFF.md).

## Documents

- [MVP 001 scope, schedule and profitability gates](docs/MVP-001-SCOPE.md)
- [Current cross-agent handoff](HANDOFF.md)
- [Mandatory handoff protocol](docs/HANDOFF-PROTOCOL.md)
- [Project status](PROJECT-STATUS.md)
- [Product vision](docs/PRODUCT-VISION.md)
- [Product requirements](docs/PRODUCT-REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Master backlog](backlog/BACKLOG.md)
- [AI governance](docs/AI-GOVERNANCE.md)
- [Security standard](docs/SECURITY-STANDARD.md)
- [Observability standard](docs/OBSERVABILITY-STANDARD.md)
- [OpenPost adoption decision](docs/OPENPOST-ADOPTION-DECISION.md)
- [Affiliate Pilot 001](experiments/affiliate-pilot-001/README.md)
- [Niche research](experiments/affiliate-pilot-001/NICHE-RESEARCH.md)
- [14-day execution plan](experiments/affiliate-pilot-001/EXECUTION-PLAN.md)
- [Product scorecard](experiments/affiliate-pilot-001/PRODUCT-SCORECARD.md)
- [Faceless content playbook](experiments/affiliate-pilot-001/CONTENT-PLAYBOOK.md)
- [Affiliate platform readiness](experiments/affiliate-pilot-001/PLATFORM-READINESS.md)
- [ADR-001](docs/architecture-decisions/ADR-001-internal-first-saas-ready.md)

## Core decisions

- Build internal-first; defer public SaaS, multi-tenancy and billing.
- Use a modular monolith for ICS; keep OpenPost as a separate service with its own database and media.
- Integrate through documented APIs/SDKs, never by sharing internal databases.
- Preserve evidence provenance, explainability, bounded efficiency and observability.
- No scraping that violates terms, fake claims, unlicensed assets or autonomous external actions.
- No paid hosting, API, ads, tools, subscriptions or contractor costs without explicit owner approval.

## Affiliate Pilot 001

The initial commercial experiment is marketplace affiliate marketing for third-party products, faceless content with voice-over/editing, a new profile and R$ 0 incremental budget. Home/kitchen/organization remains a provisional niche candidate until issues #6 and #7 are resolved. See the pilot documents for rules and gates.

## Handoff rule

Every meaningful milestone and every transfer to another AI/developer MUST update [HANDOFF.md](HANDOFF.md) following [HANDOFF-PROTOCOL.md](docs/HANDOFF-PROTOCOL.md). The repository, not chat history, is the source of truth.
