# Unified Agent-Operated Content Business — Architecture Reconciliation 001

**Status:** owner-authorized architecture reconciliation; implementation plan, not production capability.
**Date:** 2026-12-16
**Primary operational delivery:** ICS-AFFILIATE-001, Issue #51.
**Systems:** Intelligence Commerce Studio (ICS), Biblr, Voice Intelligence and a separate distribution boundary (OpenPost/adapters).
**Owner experience target:** exception-based management; routine research, production, QA, packaging, scheduling and authorized execution are performed by the system.

## 1. Executive decision

The target is one agent-operated digital content and commerce operation, not two manual applications and not a new third platform.

- **ICS is the business brain and control plane.** It discovers opportunities, evaluates products/offers, sets editorial/commercial priorities, maintains campaign context, measures outcomes and coordinates work.
- **Biblr is the audiovisual production engine.** It turns a production brief into a sourced, edited, quality-checked media package, including narration, voice selection, visual assets, render and channel-specific exports.
- **Voice Intelligence is the shared voice-governance capability.** It manages provider/model/voice identities, samples, auditions, rights, ratings, approval state and history. It must not assume that a voice is approved merely because a provider adapter exists.
- **Distribution is a separate execution boundary.** OpenPost or a verified platform adapter receives a versioned publication package, manages destination-specific drafts/jobs, and returns publication status and metrics. It does not share internal databases with ICS or Biblr.

The owner should not be expected to search for topics, compare products, write scripts, edit videos, listen to every routine sample, prepare metadata, or manually copy files between systems. Agents own those repeatable tasks. The owner sets goals and policy, monitors outcomes, and handles exceptions or actions that still require explicit authorization.

This is a target-state decision. It does not claim end-to-end autonomy is already implemented.

## 2. Precedence and delivery sequence

The current Issue #51 execution-control section is authoritative for the 15-day delivery window (2026-12-16 through 2026-12-30) and readiness target (2027-01-02).

### Phase 1 — finish the current ICS P0

- Continue the cloud-first ICS commercial vertical slice under Issue #51.
- Keep the owner workspace browser-accessible; Windows is development/homologation, not the production host.
- Complete the cloud runtime, Product/Offer authoring and evidence workflow, Content Engine integration, version-bound approval, campaign/manual distribution path, affiliate reconciliation, observability and backup/restore gates.
- Preserve the existing selected affiliate sources and 15-day WhatsApp experiment. Do not restart product selection.
- PR #87 remains Draft until its stated independent review, live HTTPS/OIDC staging, PostgreSQL persistence/restore and authenticated browser E2E gates are satisfied.
- No paid service, account creation, deployment, publication, DM, purchase, financial transaction or account/security change is implied by this document.

### Phase 2 — audiovisual integration after the Issue #51 milestone

- Biblr remains a separate production engine and its current roadmap/PRs remain intact.
- Biblr integration is deferred under the current Issue #51 / Issue #84 sequencing. Do not pull it into the 15-day ICS critical path or duplicate its modules in ICS.
- After Phase 1 readiness is reported honestly, implement the versioned ICS-to-Biblr production contract and a thin orchestration adapter. First prove a complete synthetic end-to-end run, then a bounded real-content run.
- Keep the distribution system separate from both engines.

### Phase 3 — bounded autonomous distribution and learning

- Enable scheduling/publication only when the specific platform, account, OAuth scopes, policy, rights and owner authorization are verified for that exact action.
- Until then, generate ready-to-publish packages and use the documented manual fallback.
- Import platform and affiliate reports; learn from observed retention, engagement, clicks, attributed orders and commission states without inventing attribution.

This sequence reconciles the long-term owner objective with the newer operational priority. It does not silently override Issue #51.

## 3. End-to-end operating loop

1. **Discover:** ICS agents research permitted sources, trends, audience needs, product opportunities and content demand. Every source is timestamped and traceable.
2. **Decide:** deterministic commercial/editorial policies rank opportunities; unknown or conflicting evidence remains UNKNOWN and can block a decision.
3. **Plan:** an orchestrator creates a durable work item with objective, audience, format, channel, deadline, budget, permissions, dependencies and acceptance criteria.
4. **Brief:** ICS creates a versioned brief and evidence package. Commercial claims, offer details and required disclosures are linked to their sources.
5. **Produce:** Biblr receives a versioned brief through a documented contract. Its specialist capabilities research/structure, script, storyboard, select assets, narrate, render and export.
6. **Voice:** Voice Intelligence recommends only eligible, approved profiles for the requested language, editorial role and channel. An unapproved or rights-incomplete voice is blocked from production.
7. **Quality gate:** deterministic checks and model-assisted evaluations inspect factual support, editorial fit, rights/provenance, audio, video, captions, aspect ratio, duration, metadata and platform constraints. Critical failures block release; uncertain cases are escalated with evidence.
8. **Package:** Biblr exports immutable artifacts and a manifest containing IDs, versions, hashes, source/evidence references, rights, voice profile, QA report and platform variants.
9. **Distribute:** the distribution boundary imports the package, validates compatibility and prepares destination-specific drafts/jobs. Execution requires the permission tier applicable to that action.
10. **Measure:** distribution and affiliate sources return observations with period, definition, source and timestamp. Missing metrics remain UNKNOWN, not zero.
11. **Learn:** ICS compares results with prior hypotheses and updates future priorities only through versioned, testable policy changes. It does not silently rewrite scoring rules based on one noisy result.
12. **Report:** the owner sees business outcomes, queue health, spend/quota, exceptions, approvals and recommended decisions—not a list of routine tasks to perform.

## 4. Responsibility boundaries

| Capability | System of record / owner | Responsibilities | Must not do |
|---|---|---|---|
| Business goals, product/offer catalog, commercial evidence, campaigns, affiliate reconciliation | ICS | Research, evaluate, prioritize, coordinate, measure and optimize | Render audiovisual assets or fabricate marketplace facts |
| Episode/content production, editorial evidence, assets, voice-over, render, QA and export | Biblr | Produce reproducible audiovisual packages and production evidence | Own affiliate catalog, commerce ledger or platform publication state |
| Voice profiles, providers, samples, auditions, rights, approvals and history | Voice Intelligence (shared capability) | Govern voice selection across content types | Treat provider availability as voice approval or bypass rights |
| Drafts, schedules, publication jobs, destination credentials and external results | OpenPost or a verified distribution adapter | Execute permitted destination operations and return receipts | Share internal DBs or alter ICS commercial truth/Biblr episode state |
| Cross-system task orchestration and exception console | ICS control plane initially; adapter contracts remain portable | Assign jobs, track durable state, enforce policy, correlate artifacts and surface exceptions | Become a duplicate generic multi-agent platform |

## 5. Integration contracts

Do not connect systems by sharing databases, copying internal tables, or coupling to private module internals. Use versioned, validated artifacts and APIs.

### 5.1 ICS → Biblr: Production Brief v1 (proposed)

Required fields:
- contract_version, job_id, idempotency_key, created_at, deadline
- editorial_profile, language, audience, objective, content_type
- topic_or_product_refs, offer_ref when applicable, channel_targets, format_targets
- brief, claims[], evidence_refs[], required_disclosures[]
- rights_constraints, brand_constraints, voice_constraints
- budget_limits, tool_permissions, quality_profile
- callback_or_result_location

The brief carries source references and constraints, not secrets or provider credentials. Biblr may reject incomplete, stale, unsupported or policy-incompatible briefs with structured blocker codes.

### 5.2 Biblr → ICS: Production Package v1 (proposed)

Required fields:
- contract_version, job_id, production_id, status, created_at
- artifacts[]: role, format, dimensions/duration, URI or controlled storage reference, SHA-256, version
- editorial_manifest: script/storyboard versions, claim-to-evidence mapping, source manifest
- asset_manifest[]: origin, license/rights status, attribution and restrictions
- voice_manifest: provider/model/voice profile/version, approval and rights references
- qa_report: checks, rubric versions, scores, critical failures, warnings and reviewer/evaluator
- platform_variants[]: title, caption, description, CTA, disclosure, tags and technical profile
- approval_state: editorial approval is distinct from authorization to publish
- limitations[], warnings[], provenance

Artifacts are immutable once packaged. A material edit produces a new version and invalidates downstream approvals tied to the old hash.

### 5.3 Distribution receipts → ICS

Return:
- package/version/hash and destination/account reference (non-secret);
- job ID, idempotency key, requested action and timestamp;
- state such as DRAFT_CREATED, SCHEDULED, PUBLISHED, FAILED, UNKNOWN or RECONCILIATION_REQUIRED;
- provider receipt/reference, sanitized error and retry eligibility;
- publication URL when available;
- metric observations with source, period, definition and observed timestamp.

An ambiguous external result must be reconciled before retry. Never blindly resend a possibly completed publication.

## 6. Autonomy, permissions and escalation

Autonomy is the default for routine, reversible, internal work. Permissions are action-specific and enforced in code, not inferred from an agent's text.

- **Tier A — autonomous internal operations:** authorized research, normalization, deterministic scoring, drafting, editing, rendering, QA, reporting, reconciliation and reversible internal updates.
- **Tier B — bounded execution:** only pre-authorized actions with configured provider, account, destination, budget, rate, idempotency and stop limits. Record receipts and support pause/revocation.
- **Tier C — explicit authorization:** spending, purchases, paid services, financial transactions, account/security/ownership changes, public publication, unsolicited messages, legal commitments and destructive operations unless a later, explicit owner policy authorizes a narrowly defined action.

The owner's desired low-touch experience is not permission to bypass provider rules, platform review, rights, security, or the current Issue #51 restrictions. When a platform permits a safe, explicitly authorized autopublish mode in the future, the system may execute within that bounded policy; otherwise it prepares the complete package and escalates only the required approval.

Escalate only for material risk, missing/conflicting evidence, rights concerns, policy conflict, provider failure, budget/quota boundary, irreversible action or low-confidence critical QA. Do not ask the owner to approve routine research or every script iteration.

## 7. Voice Intelligence reconciliation

Voice Intelligence is a governed capability, not a one-time choice of a TTS vendor.

Canonical voice record should include:
- stable profile ID and version;
- intended role/editorial profile, language/accent and delivery characteristics;
- provider, model, voice ID and adapter version;
- prompt/settings and test text;
- reference sample and generated audition artifacts with hashes;
- human listening evaluation (naturalness, pronunciation, pacing, emotional fit, cleanliness);
- rights/license/consent evidence and commercial-use constraints;
- status: CANDIDATE, IN_TEST, APPROVED, ACTIVE, SUPERSEDED, REVOKED or ARCHIVED;
- approver, timestamp, decision rationale and campaign/production usage history.

Current evidence to preserve:
- ICS Kokoro/Misaki/eSpeak NG experiment exposed a Portuguese generation defect; the Dora voice was not approved because its accent did not meet the desired neutral, journalist-like commercial profile.
- The next ICS evaluation recorded in PR #82 is to inspect/reuse the existing Biblr Gemini TTS provider where appropriate, verify current voices/pricing and audition female candidates through an isolated ICS client.
- Qwen3-TTS and VoxCPM2 remain roadmap candidates, not approved production providers.
- Earlier Zephyr (8/10) and Kore (6/10) impressions are preliminary and do not constitute final approval or role assignment.
- Biblr's Voice Lab documents Gemini, Fish Audio and ElevenLabs adapters and a profile-based audition/selection workflow. PR #79 is still open; its 586 passing tests are offline/synthetic evidence. The PR explicitly states that real remote TTS transport and the production authority adapter remain blocked. Do not claim live synthesis or production readiness from those tests.

No voice becomes ACTIVE until a human listening evaluation and rights evidence exist. Automated audio metrics may support but cannot replace listening evaluation. Do not clone or imitate an identifiable real person's voice without documented consent and applicable rights.

## 8. Existing implementation map — evidence-based, not a completion claim

### ICS
- Existing main includes product/offer foundations, Opportunity Radar, evidence-gated selection, Content Engine foundation/local workflow, campaign intake, profitability intelligence and a private owner browser workspace.
- PR #87 is Draft and proposes the authenticated cloud API, OIDC, PostgreSQL composition and assisted owner workspace. Its own description says staging and production deployment are not complete.
- The current Issue #51 explicitly says Biblr integration is deferred until after the 15-day ICS delivery.
- PR #52 records the agent-operated business principle and owner exception-based role, but is documentation-only and must not be mistaken for runtime orchestration.

### Biblr
- video-biblico-pipeline/ is the canonical active application directory.
- Existing modules/docs cover research/evidence, editorial planning, storyboard, media/assets, voices, render/pipeline, QA/compliance, action authorization, observability and distribution-package boundaries.
- Biblr's own agentic architecture is supervised and separates deterministic orchestration/state from model proposals.
- The distribution boundary ADR proposes separate production and distribution systems with versioned package exchange; do not embed OpenPost or share its DB.
- PR #79 is open and its stated operational blockers remain active.

### Distribution
- ICS's OpenPost adoption decision approves bounded adoption as a target, not a deployment.
- First integration milestone is draft creation. Scheduling/publication requires explicit approval tied to exact content version, destination and time, plus tested permissions and provider capability.
- Affiliate outcome truth comes from authorized marketplace reports, not social-platform analytics.

## 9. Delivery backlog and acceptance gates

| Sequence | Deliverable | Acceptance evidence | Timing |
|---|---|---|---|
| D0 | Complete ICS Issue #51 cloud-first vertical slice | Exact-head CI, independent review, real disposable HTTPS/OIDC staging, PostgreSQL persistence/restart, isolated restore, browser E2E, runbook | Current 15-day P0 |
| D1 | Voice Intelligence inventory and candidate audition | Unified voice registry; current provider terms/prices; audition set; human listening sheets; rights evidence; no unapproved voice used | After/alongside P0 only if it does not divert the critical path |
| D2 | ICS↔Biblr contracts and adapter | Schema validation, version compatibility, idempotency, durable job state, synthetic integration tests, no shared DB | After Issue #51 milestone |
| D3 | First real audiovisual vertical slice | One real brief → production → narration → render → QA → package, with exact artifact hashes and cost/rights provenance | After D2 |
| D4 | Distribution draft integration | Verified deployment, documented API, authenticated draft creation, status reconciliation, manual fallback | After D3 and provider gates |
| D5 | Bounded scheduling/publication | Per-platform permission review, explicit action authorization, OAuth/account test, idempotency, failure reconciliation, audit receipts | Only after separate authorization and successful homologation |
| D6 | Performance and learning loop | Authorized report ingestion, metric provenance, UNKNOWN handling, experiment comparisons and versioned optimization | After measurable distribution data exists |

No phase is PASS because a document, branch or test double exists. Use PASS/PARTIAL/BLOCKED/NOT_RUN and identify exact commit, environment, test run, evidence and limitation.

## 10. Non-goals and prohibitions

- Do not rewrite ICS or Biblr as a new generic agent framework.
- Do not merge Biblr into the ICS repository or copy its internals into ICS.
- Do not make Biblr integration a blocker for the current Issue #51 milestone.
- Do not replace the existing ICS catalog, commercial scorecard, evidence store or selected campaign records.
- Do not deploy paid services, create external accounts, spend money or activate billing.
- Do not claim that public publishing, real TTS, cloud deployment, platform APIs or affiliate attribution are live without receipts.
- Do not auto-approve factual claims, media rights, voice rights or public distribution.
- Do not turn unknown metrics into zero or estimated commissions into actual payouts.

## 11. Owner-facing operating experience

The final owner console should be a low-touch control tower with:
- daily/weekly outcome summary and production/distribution pipeline health;
- content calendar and completed package links;
- only exceptions requiring owner intervention, with impact, evidence and recommended resolution;
- approval inbox only for high-impact or currently restricted actions;
- budget/quota and provider status;
- pause, revoke and emergency-stop controls;
- complete audit and history.

Routine work should proceed without asking the owner to select every topic, product, voice, scene, edit or posting detail. The system should make those choices within policy, explain material decisions, and escalate only when a gate genuinely requires human judgment or authorization.

## 12. Source-of-truth references

- ICS Issue #51 — current 15-day cloud-first P0 and readiness controls: https://github.com/Mayerikson/intelligence-commerce-studio/issues/51
- ICS PR #52 — agent-operated business principle and owner role: https://github.com/Mayerikson/intelligence-commerce-studio/pull/52
- ICS PR #82 — latest local TTS checkpoint: https://github.com/Mayerikson/intelligence-commerce-studio/pull/82
- ICS PR #87 — cloud runtime and owner workspace, Draft: https://github.com/Mayerikson/intelligence-commerce-studio/pull/87
- ICS PR #86 — workbook import UI, Draft; do not expand before cloud architecture audit: https://github.com/Mayerikson/intelligence-commerce-studio/pull/86
- Biblr PR #79 — Voice Lab multiprovider, open with production blockers: https://github.com/Mayerikson/Biblr/pull/79
- Biblr agentic architecture: https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/AGENTIC-ARCHITECTURE.md
- Biblr distribution boundary: https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/ADR-023-DISTRIBUTION-BOUNDARY.md
- Biblr Voice Lab: https://github.com/Mayerikson/Biblr/blob/main/video-biblico-pipeline/docs/VOICE-LAB.md
- ICS autonomous operating model (owner-approved): https://github.com/Mayerikson/intelligence-commerce-studio/blob/docs/ics-affiliate-001-jan-readiness/docs/governance/ICS-AUTONOMOUS-OPERATING-MODEL.md


## 13. PR #52 reconciliation and precedence note

PR #52 contains the more detailed original owner-approved agentic operating model and 15-day delivery plan. It is valuable as the conceptual/governance source, but its branch is still Draft/unmerged and is materially behind current main: comparison at this checkpoint shows 9 commits ahead and 48 behind, with a divergent history. Its HANDOFF/PROJECT-STATUS snapshot includes earlier repository states (for example, PR #49 and PR #44 described as still Draft) that conflict with the newer Issue #51 execution-control section, which records PR #44, #49, #67 and #68 as merged. Therefore:

- Preserve and selectively reconcile the durable principles and requirements from PR #52; do not discard its richer operating model.
- Do not merge PR #52 as-is or use its old HANDOFF/PROJECT-STATUS checkpoint as current operational truth.
- Issue #51's latest execution-control section remains authoritative for immediate priority, current code/CI evidence, cloud-first constraints and sequencing.
- This PR #88 architecture document consolidates the target-state architecture across ICS and Biblr; it does not replace the detailed Issue #51 execution plan or authorize a second workstream.
- Before any future merge of PR #52, rebase/reconcile its five changed files against current main, remove stale status claims, preserve any unique governance content, and rerun exact-head checks. No such merge is performed by this document.

---
**Decision summary:** Build one low-touch, agent-operated business using ICS as the commercial brain, Biblr as the audiovisual factory, Voice Intelligence as the governed voice capability, and a separate distribution layer. Finish the current cloud-first ICS P0 first; integrate Biblr immediately afterward through versioned contracts; enable autonomous external publishing only after explicit permission and real platform homologation.
