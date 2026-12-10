# OpenPost Adoption — Evaluation Record

**Recorded:** 2026-12-09  
**Status:** candidate for evaluation; no implementation, deployment, account connection, or publishing authorization.  
**Strategic placement:** Distribution & Commerce (Phase 4), after the Market Intelligence → Product Intelligence → Content Engine workflow is validated.

## 1. Decision

Evaluate OpenPost before building a proprietary social publisher. Treat it as an external distribution system behind an adapter/contract, not as a new ICS core module and not as a replacement for the ICS offer, evidence, content, approval, and commercial measurement workflows.

The existing ICS discovery register already identifies OpenPost as a P1 feasibility candidate. This record makes the evaluation gates explicit; it does not promote the item to READY or IN PROGRESS.

Upstream reference: https://github.com/getopenpost/openpost

## 2. Upstream facts checked

Readme and license were inspected on 2026-12-09:
- OpenPost describes post composition, platform-specific variants, calendar/queues, media library, analytics, AI-assisted writing, and automation interfaces.
- Its README lists API, SDK, CLI, MCP, and n8n as integration surfaces.
- The README lists several social networks, while explicitly warning that posting formats, inbox capabilities, and analytics vary by platform.
- Some integrations may require provider app approval or publicly reachable media URLs.
- The repository's LICENSE file contains GNU Affero General Public License v3 (AGPL-3.0).
- The repository includes a Docker Compose example using the published container image, a configurable port, an environment file, and a persistent media volume.

These are upstream repository statements and files, not independent verification of current platform API eligibility, hosted-service terms, security posture, or compatibility with ICS accounts.

## 3. Responsibility boundaries

| Concern | System of responsibility |
|---|---|
| Market research, evidence, offer and margin | ICS |
| Content brief, claims, brand and editorial evaluation | ICS |
| Approved source media produced by Biblr, where applicable | Biblr |
| Calendar, channel-specific post composition and scheduling | OpenPost candidate |
| Final approval to publish | Human owner / authorized operator |
| Leads, sales, attribution and contribution margin | ICS, using authorized data |
| Cross-project policy, access boundaries and shared capability oversight | PIA / institutional governance |

OpenPost must not become the source of truth for offers, prices, customer records, claims, or commercial outcomes. ICS must not depend on OpenPost's internal database schema.

## 4. Evaluation sequence

### O0 — Requirements and feasibility (P1 discovery)
- Select one real offer, brand, channel, and account type.
- Verify official platform API support, required scopes, app review, rate limits, media constraints, and terms.
- Verify OpenPost's current release, deployment requirements, upgrade path, backup/restore, security controls, and supported integration interface.
- Review AGPL-3.0 implications for the intended self-hosting, modification, network operation, and distribution model with appropriate legal advice.
- Estimate infrastructure, storage, media egress, maintenance, and operator time.
- Document unsupported features and manual fallbacks.

### O1 — Isolated internal pilot (after approval)
- Use a non-production or low-risk workspace and one authorized account.
- Connect no customer or client account without explicit authorization.
- Test draft creation, media attachment, scheduling, approval, publish result, status reconciliation, cancellation, retry, and audit history.
- Verify that content edits invalidate prior approval where relevant.
- Test backup and restore before storing important assets.

### O2 — Controlled adapter (only after O1 passes)
- Integrate through a documented API/SDK/MCP surface that is verified for the selected use case.
- Use least-privilege credentials and a dedicated integration identity where supported.
- Exchange versioned content packages and stable IDs; do not share databases.
- Keep publishing approval outside the model and outside the scheduler.
- Reconcile outcomes before retrying an ambiguous publication to prevent duplicates.

### O3 — Measured expansion
Expand to another channel or brand only when the first pilot demonstrates reliability, acceptable cost, and measurable operational benefit. Review attribution quality before optimizing for reach or engagement.

## 5. Human approval and safety

No autonomous publication, external messaging, prospecting, purchase, paid-media spend, offer/price change, or account-permission change is authorized by this document.

Every publication approval must identify the content version/hash, destination account/channel, intended time window, and approving actor. A material change to content or destination requires a new approval.

Do not bypass CAPTCHA, access controls, provider limits, app review, or platform terms. Do not place credentials in prompts, content packages, logs, or Git.

## 6. Acceptance criteria

A future adoption decision requires:
- documented compatibility for the exact target account and channel;
- license review completed for the intended operating model;
- threat model and data-flow review;
- least-privilege credentials and revocation procedure;
- tested backup/restore and upgrade/rollback plan;
- idempotent publication and reliable status reconciliation;
- auditable human approval;
- measured cost and time saved;
- a documented manual fallback.

## 7. Relationship to existing ICS planning

This record supplements:
- `docs/ROADMAP.md` — Phase 4, Distribution & Commerce;
- `docs/COMMERCE-CONTENT-DISTRIBUTION-OPPORTUNITIES-2027.md` — OpenPost feasibility candidate;
- `docs/ICS-AGENTIC-CONTENT-ROADMAP.md` — approval, observability, bounded efficiency, and evaluation gates.

It does not change the ICS-first commercial priority, the 12-hour weekly planning allocation, or the rule that validated customer and revenue evidence takes precedence over infrastructure work.
