> **Checkpoint 2026-12-15:** This approved plan remains the sole principal ICS delivery. PR #49 and PR #44 currently appear CLOSED/MERGED in GitHub, which conflicts with Issue #51's explicit no-merge-without-separate-approval instruction. This status discrepancy is not treated as owner acceptance; no merge/revert was performed in this checkpoint. PR #56 is merged and its hosted CI passed; the original workbook is still not imported into the operational runtime. Windows 10 native results exist for a divergent snapshot (0297fe90...), Windows 11 remains NOT_RUN. See the canonical AVP board and ICS HANDOFF for the reconciled evidence matrix.
# ICS-AFFILIATE-001 — Agentic Delivery Plan

Date: 2026-12-15
Owner decision: approved
Priority: P0 — sole principal ICS delivery
Execution window: 2026-12-16 through 2026-12-30
Operational readiness target: 2027-01-02
Canonical issue: #51
Operating model: [ICS Autonomous Operating Model](../governance/ICS-AUTONOMOUS-OPERATING-MODEL.md)

## 1. Outcome

Deliver a working, measurable affiliate-commerce operation in which ICS agents perform routine research, product evaluation, content preparation, campaign coordination, result analysis and optimization. The owner builds the software, sets objectives and policies, reviews outcomes, and handles exceptional/high-impact approvals. The owner is not the routine operator or analyst.

This is a delivery plan, not a claim that all target capabilities already exist. Each capability must be marked PASS/PARTIAL/BLOCKED/NOT_RUN with SHA, tests, evidence and limitations.

## 2. Preserve completed work

- Preserve the owner's existing selected products, checked listings and affiliate links. Do not reselect products.
- Preserve the existing 15-day WhatsApp experiment and reconcile its actual results when available; do not restart it.
- Preserve the campaign spreadsheet/PDF and their provenance. The simplified six-product schedule and source spreadsheet are not interchangeable; retain both and resolve differences from source records, not assumptions.
- Reuse existing ICS catalog, offers, SQLite store, history, scoring, Research Evidence/provenance, Opportunity Radar and modular monolith.
- Preserve PR #44 unchanged and independent.
- Keep PR #49 Draft; no merge without separate explicit owner approval.
- Keep PR #52 as the documentation PR for this delivery plan and operating model; no merge without review/approval.

## 3. Delivery sequence

### Workstream A — foundation and verified baseline (Dec 16–18)
- Confirm PR #49 published head, four authorized corrections, merge ancestry, exact Windows ACL policy and available native Windows evidence.
- Record Windows 10 evidence separately from hosted CI; Windows 11 remains NOT_RUN until actually tested.
- Map existing modules and identify only the gaps needed for the commercial vertical slice.
- Keep the current WhatsApp experiment running independently.
**Acceptance:** traceable baseline, no lost history, PR #44 untouched, explicit platform/provider NOT_RUN states.

### Workstream B — Product Intelligence (Dec 19–21)
- Import the already-selected product records and original affiliate links with source/provenance.
- Support individual, batch, CSV and spreadsheet intake where supported by validated formats.
- Preview and validate before commit; detect possible duplicates without destructive auto-merge or deletion.
- Preserve marketplace, listing, seller, price/time, commission/source, eligibility, shipping/returns, evidence, media rights and risk fields.
- Keep missing values UNKNOWN; do not infer product identity from shortened links without verification.
- Reuse deterministic scoring and expose evidence coverage and rationale.
**Acceptance:** real selected products imported once, field-level provenance, history preserved, duplicate review non-destructive, deterministic score tests.

### Workstream C — Content Engine (Dec 22–24)
- Produce sourced briefs, hooks, scripts, scene plans, voice-over text, captions, CTAs and affiliate disclosures.
- Link each material claim to evidence and each asset to provenance/rights status.
- Apply factuality, platform policy, media-rights and quality checks.
- Never claim personal testing, results or endorsements without evidence.
**Acceptance:** versioned content packages traceable to product and evidence records; automated checks and regression evidence.

### Workstream D — bounded approval and distribution (Dec 25–27)
- Bind approval to exact content version/hash, channel and destination; invalidate approval after material edits.
- Integrate OpenPost draft creation only if API/SDK, license, security, deployment and zero-cost gates are met.
- Otherwise provide a reliable manual publishing package and checklist.
- Do not enable autonomous publication, DMs, purchases or account changes under current Issue #51 constraints.
**Acceptance:** auditable approvals, draft or manual fallback, permission checks and negative tests for prohibited actions.

### Workstream E — Commerce Intelligence and readiness (Dec 28–30)
- Import authorized affiliate reports via supported CSV/manual records.
- Reconcile clicks, attributed orders, cancelled/pending/approved orders and pending/approved/paid commissions as distinct states.
- Build sourced dashboard and reporting-period definitions.
- Run backup/restore, regression and end-to-end workflow.
- Produce readiness report with blockers and unavailable integrations explicit.
**Acceptance:** no fabricated attribution; metrics trace to source reports; backup/restore and end-to-end evidence recorded.

Dec 31 and Jan 1 are contingency only, not assumed development capacity.

## 4. Agentic implementation priorities

1. Orchestrator and durable task state.
2. Product Intelligence specialist and evidence-aware deterministic decisioning.
3. Content Engine specialist with provenance and quality gates.
4. Distribution specialist with bounded permissions and draft-first behavior.
5. Performance/Commerce Intelligence specialist for report reconciliation and analysis.
6. Learning/Optimization loop using measured outcomes.
7. Exception-focused owner console, audit and permission controls.

Do not build a generic multi-agent framework ahead of the vertical slice. Implement only the orchestration, shared state, tools, policies and observability required by the next working outcome. Routine analysis belongs to agents; owner approval is reserved for configured high-impact exceptions.

## 5. Guardrails

- Incremental cash budget: R$ 0. No paid services, APIs, ads, hosting or contractors without new explicit approval.
- No unauthorized scraping, fabricated demand/claims/reviews, unlicensed media or credentials in GitHub.
- No autonomous publication, DMs, purchases, financial transactions or account/security changes under current authorization.
- Preserve SQLite and the modular monolith. PostgreSQL requires adapter, migration, transaction, concurrency, rollback and restore validation.
- Use least privilege, explicit action permissions, budget/rate limits, idempotency, audit trails and stop conditions.
- Do not mark external integrations LIVE without real provider evidence.
- Do not create new issues/branches/PRs for routine subtasks; use the canonical Issue #51 and current execution branch where authorized.

## 6. Execution board

| ID | Deliverable | Status at plan creation | Next verifiable result |
|---|---|---|---|
| A | Foundation/reconciliation | PARTIAL — PR #49 history reconciled and pushed; remaining evidence gates must be checked | Evidence matrix and exact PR head |
| B | Product Intelligence | NOT_STARTED | Existing selected records imported with provenance |
| C | Content Engine | NOT_STARTED | First sourced, versioned content package |
| D | Approval/Distribution | NOT_STARTED | Version-bound approval and draft/manual fallback |
| E | Commerce Intelligence | NOT_STARTED | First authorized result reconciliation and dashboard |
| F | Agent orchestration/policies | PARTIAL — target model documented; implementation not yet audited | Smallest orchestration slice proven in workflow |

## 7. Reporting contract

Every checkpoint updates HANDOFF.md, PROJECT-STATUS.md and Issue #51 with:
- active delivery and one next action;
- status PASS/PARTIAL/BLOCKED/NOT_RUN;
- commit SHA, tests, evidence links and environment;
- completed outcomes versus planned capabilities;
- blockers, scope changes and approvals required.

The AVP portfolio YAML/board remains the portfolio source of truth. This repository plan is the detailed ICS delivery record; it must not become a competing portfolio board.

## 8. Definition of ready for 2027-01-02

A readiness decision requires evidence for the approved end-to-end scope, secure local operation, preserved product provenance, sourced content, auditable approval, usable distribution path, authorized commerce reconciliation, backup/restore, regression tests and an operator runbook. If a provider or capability is unavailable, report the limitation and a tested manual fallback. Readiness must not be declared solely because code exists or a workflow is documented.
