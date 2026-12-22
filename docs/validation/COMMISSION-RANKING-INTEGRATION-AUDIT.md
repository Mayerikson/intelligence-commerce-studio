# Commission and opportunity ranking integration audit

Date: 2026-12-22. PR #202.

## Verified code findings
- PR #99 closed without merge; its proposed same-product contribution comparison is already present in Studio.product_intelligence_comparison on the current branch. Do not reimplement or assume #99 was merged.
- Current comparison uses profitability_analysis records tied to current offer revisions; incomplete group coverage suppresses contribution ranks.
- opportunity_selection.py orders eligible offers by classification, Product Intelligence, commercial score and gross commission. Consumer Fit in research/ranking.py remains independent of commission.
- Conditional profitability is hypothetical and explicitly ranking_eligible=False. A linked immutable source does not prove the rate, applicability, or realized payout.

## Integration decision
Preserve existing ordering and same-product contribution ranks. Do not inject hypothetical conditional rates into commercial scoring. Reuse the canonical profitability calculator and existing offer comparison. Any future cross-product contribution ordering requires explicit acceptance criteria, offer-bound verified rate and cost evidence, comparable coverage, freshness, and an agreed treatment of negative or unknown contribution. No second scoring engine.

## Acceptance gates
1. Audit existing opportunity selection call sites and comparison tests before changing ordering.
2. Test evidence picker owner/scope boundaries, reference integrity and empty results.
3. Verify exact-head CI, PostgreSQL candidate persistence and browser behavior.
4. Separate hypothetical estimates, verified commercial inputs and actual payout.
5. No live marketplace activation, paid services or changes to ranking until gates are met.

## Status
Static audit only; prior head afeaff7 six checks in progress at inspection. No merge or external activation.
