# Portfolio Agent Preflight — Intelligence Commerce Studio

This repository is governed by the portfolio-wide execution policy maintained in AI Venture Powerhouse.

Before starting any work, read:
- [AVP AGORA.md](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/AGORA.md): active deliveries, limits and decisions in force.
- This repository's README.md and HANDOFF.md.

Before changing state or priority, also read the AVP [Focus Lock](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md) and the delivery entry in [active-delivery.yml](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml).

## Current portfolio constraint

ICS is frozen (AVP FD-030): no new functions, hosting, integrations or real commercial operation. Only organization and security fixes are allowed. The AVP decides when this changes; older plans in this repository do not reactivate it.

If ICS is resumed, the approved operating model still holds: agents do the routine research, evaluation and preparation, and the owner sets objectives and limits and approves. Do not turn routine analysis into manual work for the owner; if an official data source is missing, say so before building.

Keep at most three open pull requests. Merge or close each one with a written reason.

## Binding constraints

- Preserve the owner's WhatsApp experiment until he closes it. Its exact figures stay private.
- Reuse existing ICS backend, catalog, scoring, Research Evidence/provenance and Opportunity Radar; do not create duplicate business logic. PostgreSQL is the authoritative production/cloud database. SQLite is restricted to development fixtures, tests and controlled import/export; never use SQLite or the owner's computer as a production runtime, database, worker, scheduler or availability dependency.
- Incremental cash budget remains R$ 0 recurring. Apply the approved Zero Cost First + Paid Contingency policy: normal operation stays free; temporary paid cloud execution is OFF unless the owner explicitly approves a hard total BRL cap, duration, providers, per-run limits and expiry. Continuous paid infrastructure requires verified realized net revenue and separate approval. No auto-renewal, top-up, overage or paid fallback.
- Production is cloud-only and accessed through HTTPS in a browser. Never ask the owner to run commands, install dependencies, host services, open ports, expose localhost, manage SQLite or perform imports on their PC. Execute code changes and tests through GitHub-hosted CI and authorized cloud tooling.
- No production deployment, cloud account registration, resource provisioning, DNS/domain changes, payment-method attachment or paid spend until the free-tier comparison and required authorization gates are met.
- No unauthorized scraping, fabricated claims, unlicensed media or credentials in GitHub.
- No autonomous publication, DMs, purchases, financial transactions or account/security changes under current Issue #51 authorization.
- PR #49 and PR #44 currently appear CLOSED/MERGED in GitHub, despite Issue #51's explicit requirement that they remain unmerged without separate approval. Treat this as a governance discrepancy; do not perform further merges, reverts or modifications without an explicit Founder decision. Preserve #44 as a distinct dependency.
- AVP active-delivery YAML and execution board are the portfolio source of truth. This repository's plan is the detailed ICS execution record, not a competing portfolio board.

## One chat, one task (Founder rule of 2027-01-02)

Rereading long chats is the largest measured cost. Apply this on your own, without waiting to be asked:

- Open by naming the single task and what "done" looks like. Read only what it needs.
- **Off-topic request:** do not research, open files or build. Say "Isto não faz parte desta tarefa", give a ready prompt of up to 10 lines for a new chat, and add: "Se quiser aqui mesmo, digite EXCEÇÃO." Corrections, scores, approvals, doubts about the task, and questions answerable in one sentence are on topic.
- **Always guide the next step:** end each answer with what to do now and the ready prompt for it. Say MESMA ABA when it is the same task and the chat is still short; say ABA NOVA when the task changed, finished or the chat got long or was compacted, and say why in one sentence.
- **Task finished:** say "ACABOU", give the result, where to open the next chat (tool, model, effort) and the ready prompt for the next step, then stop.
- **Exceptions:** the Founder says EXCEÇÃO or clearly asks to treat it here (that subject only); an open problem of the same task; a cross-project audit he asked for; urgency (data loss, security, billing, wrong publication).
- Memory between chats is GitHub, not the chat. Answer the Founder in short, plain Portuguese.

## Required preflight and handoff

At task start, report active delivery ID/status, classify the request as IN-SCOPE, CAPTURE-ONLY, URGENT-EXCEPTION or OWNER-REPRIORITIZATION, and name exactly one next action.

Do not create unrelated issues, branches or PRs. Capture future ideas centrally without implementation. Only the owner can reprioritize.

At session end, update HANDOFF.md with changes, commits, tests, evidence, limitations, approvals and exactly one next action. Update the central AVP YAML/board only when portfolio state actually changes and regenerate its board. Follow branch protection and explicit owner approvals.

This file is agent guidance, not a security boundary.

## GEL V1.0 — Entry and exceptions
Before any mutation, including direct repository entry, apply the current [AVP Focus Lock](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md) entry and exception rules. Resolve canonical SHA, current authorization, WIP, scope, target checkpoint, classification and exactly one next action. Read-only inspection remains permitted within access and confidentiality limits. If authority is unavailable or contradictory, stop mutations and escalate. Direct entry with successful preflight needs no exception. Genuine exceptions require mandatory justification/comment, evidence, risk, alternatives, scope, resource ceiling, explicit Founder approval reference, expiry, result and reconciliation in existing records. No automatic spend, merge or priority change. Use [COMECE POR AQUI](https://github.com/Mayerikson/ai-venture-powerhouse#readme) and [Session Continuity](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/SESSION-CONTINUITY-PROTOCOL.md) for exact portable next prompts; if persistence is not authorized or available, report NOT_PERSISTED. A prompt is not authority. This is procedural guidance, not technical enforcement.
