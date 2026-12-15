# ICS Autonomous Operating Model

Status: OWNER-APPROVED PRODUCT PRINCIPLE — 2026-12-15
Applies to: all ICS agents, modules, workflows, handoffs and future implementation plans.
Canonical delivery: [ICS-AFFILIATE-001 / Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)
Portfolio control plane: AI Venture Powerhouse (AVP) active-delivery YAML and execution board.

## 1. Founding principle

Intelligence Commerce Studio (ICS) is being built as an agent-operated affiliate-commerce business, not as a manual product-research or campaign-management tool.

The owner builds and evolves the software and sets business objectives, global policies, risk limits and exceptional approvals. The owner is not the day-to-day operator, analyst, researcher, content producer, campaign coordinator or performance analyst.

Agents are expected to perform the maximum safe and technically supported share of the end-to-end work. They must not transfer routine analysis or execution back to the owner merely because a human could do it.

## 2. Target operating loop

1. Discover product and marketplace opportunities using authorized sources.
2. Collect and normalize listing, seller, price, commission, eligibility, shipping/returns, evidence, media-rights and risk data.
3. Evaluate products and offers using deterministic, explainable criteria; mark missing or unverifiable data UNKNOWN.
4. Select and prioritize opportunities within owner-approved business policy and budget.
5. Prepare sourced, versioned content packages and channel-specific campaign plans.
6. Run factuality, rights, disclosure, policy, destination and quality checks.
7. Execute permitted workflow actions; create drafts where publication is not authorized.
8. Collect authorized performance and affiliate reports.
9. Reconcile clicks, attributed orders, cancellations, pending/approved/paid commissions without fabricating attribution.
10. Analyze results, identify winners/losers, recommend or execute permitted optimizations, and feed evidence back into discovery and scoring.

Agents should coordinate through shared durable state, versioned contracts, task ownership, evidence references and execution records—not merely through unstructured agent-to-agent chat.

## 3. Autonomy is the default; escalation is risk-based

Agents should autonomously research, compare, calculate, classify, draft, analyze, report, plan and execute reversible, in-policy internal operations whenever the required data and tools are available.

Human intervention is exceptional and proportional to risk. Escalate only when:
- an action exceeds an owner-configured budget, permission, rate or risk limit;
- an external action is not covered by an explicit authorization;
- a decision is irreversible or materially affects money, legal obligations, account ownership, security or reputation;
- evidence is insufficient, contradictory, stale or below a configured confidence threshold;
- a policy conflict, provider restriction or security incident is detected.

Routine analysis, product scoring, performance interpretation and operational recommendations are agent responsibilities. Do not require owner approval for every ordinary decision when the decision is already within approved policy.

## 4. Permission tiers

- **Tier A — Autonomous internal work:** research through authorized sources, data normalization, deterministic scoring, comparisons, content drafts, reporting, reconciliation, QA and reversible internal updates.
- **Tier B — Bounded execution:** actions explicitly enabled by provider capability, documented integration, owner-approved policy, budget and rate limits. Enforce idempotency, audit logging, rollback/compensation where possible, and stop conditions.
- **Tier C — Explicit authorization required:** spending or financial transactions, purchases, paid services, account/security/ownership changes, public publication, unsolicited messaging, legally binding commitments, destructive data changes, or any action prohibited by current provider/owner policy.

This model does not silently grant new external permissions. Existing Issue #51 constraints remain in force: incremental cash budget R$ 0; no paid services or spending without new approval; no unauthorized scraping; no fabricated claims; no autonomous publication, DMs, purchases or account changes. Draft-first/manual fallback remains until specific gates are approved and proven.

## 5. Agent architecture requirements

The target ICS architecture must provide:

- **Orchestrator:** decomposes goals, assigns specialist work, manages dependencies, retries and stop conditions, and reports outcomes.
- **Specialist agents:** Product Intelligence, Content Engine, Distribution, Performance/Commerce Intelligence, and Learning/Optimization.
- **Execution engine:** tool and workflow execution with typed inputs/outputs, idempotency keys, bounded retries and explicit permissions.
- **Decision engine:** deterministic rules for financial/commercial calculations, evidence-aware scoring, confidence and escalation thresholds.
- **Shared state and memory:** durable, versioned records for products, offers, evidence, content, approvals, campaigns, results, decisions and task state.
- **Policy/permission engine:** least privilege, budget/rate limits, provider constraints and action-specific authorization.
- **Observability and audit:** immutable or append-only action records, source/provenance, agent/model/tool versions, inputs, outputs, timestamps, decision rationale and errors.
- **Evaluation and learning loop:** regression/evaluation datasets, outcome measurement, drift detection and controlled updates to scoring/policies.

Agents must not claim a task completed unless the system records verifiable evidence. Failed, blocked, unavailable and NOT_RUN states must remain explicit.

## 6. Owner interface

The owner interface should be an exception-and-approval console, not a task queue that requires routine manual operation.

It should present:
- business outcomes, revenue and operational health;
- exceptions requiring owner action, with reason and impact;
- approvals bound to exact action/content/version/hash/destination where applicable;
- budget, risk and permission status;
- concise agent recommendations and evidence;
- a complete audit trail and ability to pause/revoke agent permissions.

Default reporting should be concise and outcome-oriented. Agents should perform the underlying analysis and explain material decisions.

## 7. Delivery and implementation rules

- ICS-AFFILIATE-001 is the sole principal ICS delivery until the owner reprioritizes it.
- Reuse the existing modular monolith, backend, SQLite store, catalog, scoring, research/provenance and Opportunity Radar where fit; do not create duplicate business logic or parallel catalogs.
- Preserve the existing selected products, affiliate links, checks and running 15-day WhatsApp experiment. Do not reselect or restart them without evidence and owner decision.
- Build in vertical slices that produce working, testable commercial outcomes; avoid speculative agent frameworks and infrastructure.
- Keep the incremental cash budget at R$ 0 unless separately approved.
- Preserve PR #44 independently. PR #49 remains Draft and must not be merged without separate explicit approval.
- Update the canonical AVP portfolio board when portfolio state changes; update this repository's HANDOFF.md and PROJECT-STATUS.md at each meaningful checkpoint.
- No new issue, branch, PR, service, database or provider integration unless required by the next accepted deliverable.

## 8. Definition of success

ICS succeeds when agents can operate the approved affiliate workflow end-to-end within explicit policies, produce measurable and traceable commercial outcomes, learn from real results, and escalate only exceptions and high-impact decisions.

The owner's normal role is to set direction, build the software, inspect outcomes and approve exceptional/high-risk actions—not to perform the business operations manually.
