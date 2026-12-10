# Handoff Protocol — Cross-Agent Continuity

## Mandatory rule

At every meaningful milestone, before ending a work session, or before transferring work to another AI/developer, update the root HANDOFF.md. Do not rely on chat summaries as the durable record.

## Required companion updates

When project scope, architecture, status, priority, budget, deployment state or acceptance criteria change, update the relevant source-of-truth files in the same PR:
- PROJECT-STATUS.md
- docs/MVP-001-SCOPE.md
- docs/ROADMAP.md
- backlog/BACKLOG.md
- relevant ADR/governance documents
- issue/PR references

## Handoff quality checklist

- [ ] Exact date and commit SHA.
- [ ] Current branch and PR/issue links.
- [ ] Owner-approved decisions and constraints.
- [ ] What is implemented vs merely planned.
- [ ] Environment/deployment verified vs assumed.
- [ ] Commands, tests, checks and actual results.
- [ ] Data/source provenance and limitations.
- [ ] Security/privacy/license risks.
- [ ] Budget and cost status.
- [ ] Blockers and dependencies.
- [ ] Next single recommended action.
- [ ] Explicitly list what was not done.
- [ ] No secrets or personal documents.

## Instructions for a receiving AI

1. Read README, PROJECT-STATUS, HANDOFF, MVP scope and governance/security docs first.
2. Fetch current GitHub main, open PRs and open issues; do not assume this handoff is newer than repository state.
3. Reconcile differences and report stale/conflicting information before editing.
4. Preserve owner decisions; do not broaden scope without explicit approval.
5. Work in a branch, make focused changes, run relevant checks and open a PR.
6. Update HANDOFF with the exact resulting commit/PR and verified status.
7. Never claim deployment, integration, tests, sales or profitability unless directly verified.

## Status vocabulary

Use PLANNED, IN PROGRESS, BLOCKED, IN REVIEW, DONE, or DEFERRED. A document or issue being created is not proof that implementation is complete.
