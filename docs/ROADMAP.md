# Roadmap

**Status:** MVP 001 scope approved; implementation not started. Gates are acceptance criteria, not promised dates.

| Phase | Objective | Deliverables | Exit gate |
|---|---|---|---|
| 0. Cloud foundation | Browser-only, secure and persistent hosting | Oracle Always Free VM if available; HTTPS; backups; OpenPost separate deployment | Free resources verified, restore tested, no secrets in Git |
| 1. Product Intelligence | Find and evaluate affiliate products | Evidence-backed product records and deterministic scorecard | One niche, one program, enough evidence for a product decision |
| 2. Content Engine | Produce faceless content packages | Brief, hooks, script, scene plan, voice-over, captions, disclosure and provenance | Claims supported, assets licensed, human review passed |
| 3. Approval & Distribution | Safely prepare and publish content | Version-bound approval, OpenPost draft adapter, status reconciliation | One verified draft and one approved test post; duplicate-safe |
| 4. Commerce & Measurement | Reconcile commercial results | Affiliate links, authorized report import, funnel and commission dashboard | Clicks/orders/approved commissions/cancellations separated |
| 5. Repeatability & Expansion | Prove economics before expansion | Additional products/channels, experiments and contribution analysis | Repeatable contribution-positive outcomes justify expansion |

## MVP execution sequence

1. Complete niche/program evidence gates (#6 and #7).
2. Deploy OpenPost independently on free cloud resources if available (#12).
3. Implement the ICS thin vertical slice (#13).
4. Integrate ICS → OpenPost draft only; retain manual publishing fallback.
5. Verify one eligible program and one social channel.
6. Run a 14-day measurement window from the first approved post.
7. Expand only after reliability and commercial evidence.

## Promotion of backlog

IDEA → BACKLOG: problem and alignment clear.  
BACKLOG → READY: scope, dependencies, risks, evidence and acceptance defined.  
READY → IN PROGRESS: capacity and priority approved.  
REVIEW → DONE: tests/evals, security, observability and owner acceptance completed.

## Explicitly deferred

Public SaaS, multi-tenant billing, four complete marketplace APIs, autonomous publishing, autonomous purchases, paid media, autonomous DMs, proprietary video editor, unbounded multi-agent runtime, scraping that violates terms, and predictive revenue claims.

## Portfolio execution

The existing planning baseline is approximately 12 hours/week. Protect commercial work—customer/product research, offer preparation, content, distribution, sales and analysis—rather than allowing infrastructure/programming to consume the entire allocation. Record actual time and evidence in the portfolio control workflow.

## OpenPost

OpenPost adoption is approved only as a bounded, separate distribution service for MVP 001, conditional on free hosting, security, license and target-platform capability checks. See [OPENPOST-ADOPTION-DECISION.md](OPENPOST-ADOPTION-DECISION.md) and issue #12.

## Handoff

Every meaningful milestone and every cross-agent transfer must update root [HANDOFF.md](../HANDOFF.md) according to [HANDOFF-PROTOCOL.md](HANDOFF-PROTOCOL.md).
