# Portfolio Agent Preflight — Intelligence Commerce Studio

This repository is governed by the portfolio-wide execution policy maintained in AI Venture Powerhouse.

Before starting any work, read:
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/EXECUTION_BOARD.md
- https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md
- This repository's README.md, canonical roadmap and HANDOFF.md.
- docs/governance/ICS-AUTONOMOUS-OPERATING-MODEL.md
- docs/planning/ICS-AFFILIATE-001-AGENTIC-DELIVERY-PLAN.md

## Current portfolio constraint

Portfolio WIP limit is one principal delivery. Historical ICS plan (not current portfolio authorization): The current ICS delivery is ICS-AFFILIATE-001, tracked in Issue #51, with operational readiness targeted for 2027-01-02. This statement records the former plan only. Resolve current ICS status and permitted actions from the AVP canonical YAML; a paused delivery cannot be reactivated by this historical record. Opportunity Radar homologation is a technical component/dependency, not a separate principal WIP item.

The owner-approved operating model is agent-operated affiliate commerce. The owner builds/evolves the software and sets objectives, policies and risk limits; agents perform routine research, evaluation, content preparation, campaign coordination, performance analysis and permitted optimization. Do not require the owner to perform routine analysis or operational work. Escalate only policy exceptions, insufficient/contradictory evidence and high-impact or irreversible actions.

## Binding constraints

- Preserve the owner's already selected products, affiliate links, completed checks, campaign artifacts and running 15-day WhatsApp experiment. Do not reselect or restart them.
- Reuse existing ICS backend, catalog, scoring, Research Evidence/provenance and Opportunity Radar; do not create duplicate business logic. PostgreSQL is the authoritative production/cloud database. SQLite is restricted to development fixtures, tests and controlled import/export; never use SQLite or the owner's computer as a production runtime, database, worker, scheduler or availability dependency.
- Incremental cash budget remains R$ 0 recurring. Apply the approved Zero Cost First + Paid Contingency policy: normal operation stays free; temporary paid cloud execution is OFF unless the owner explicitly approves a hard total BRL cap, duration, providers, per-run limits and expiry. Continuous paid infrastructure requires verified realized net revenue and separate approval. No auto-renewal, top-up, overage or paid fallback.
- Production is cloud-only and accessed through HTTPS in a browser. Never ask the owner to run commands, install dependencies, host services, open ports, expose localhost, manage SQLite or perform imports on their PC. Execute code changes and tests through GitHub-hosted CI and authorized cloud tooling.
- No production deployment, cloud account registration, resource provisioning, DNS/domain changes, payment-method attachment or paid spend until the free-tier comparison and required authorization gates are met.
- No unauthorized scraping, fabricated claims, unlicensed media or credentials in GitHub.
- No autonomous publication, DMs, purchases, financial transactions or account/security changes under current Issue #51 authorization.
- PR #49 and PR #44 currently appear CLOSED/MERGED in GitHub, despite Issue #51's explicit requirement that they remain unmerged without separate approval. Treat this as a governance discrepancy; do not perform further merges, reverts or modifications without an explicit Founder decision. Preserve #44 as a distinct dependency.
- AVP active-delivery YAML and execution board are the portfolio source of truth. This repository's plan is the detailed ICS execution record, not a competing portfolio board.

## Required preflight and handoff

At task start, report active delivery ID/status, classify the request as IN-SCOPE, CAPTURE-ONLY, URGENT-EXCEPTION or OWNER-REPRIORITIZATION, and name exactly one next action.

Do not create unrelated issues, branches or PRs. Capture future ideas centrally without implementation. Only the owner can reprioritize.

At session end, update HANDOFF.md with changes, commits, tests, evidence, limitations, approvals and exactly one next action. Update PROJECT-STATUS.md at meaningful checkpoints. Update the central AVP YAML/board only when portfolio state actually changes and regenerate its board. Follow branch protection and explicit owner approvals.

This file is agent guidance, not a security boundary.

## GEL V1.0 — Entry and exceptions
Before any mutation, including direct repository entry, apply the current [AVP Focus Lock](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md) entry and exception rules. Resolve canonical SHA, current authorization, WIP, scope, target checkpoint, classification and exactly one next action. Read-only inspection remains permitted within access and confidentiality limits. If authority is unavailable or contradictory, stop mutations and escalate. Direct entry with successful preflight needs no exception. Genuine exceptions require mandatory justification/comment, evidence, risk, alternatives, scope, resource ceiling, explicit Founder approval reference, expiry, result and reconciliation in existing records. No automatic spend, merge or priority change. Use [COMECE POR AQUI](https://github.com/Mayerikson/ai-venture-powerhouse#readme) and [Session Continuity](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/SESSION-CONTINUITY-PROTOCOL.md) for exact portable next prompts; if persistence is not authorized or available, report NOT_PERSISTED. A prompt is not authority. This is procedural guidance, not technical enforcement.
