# Data Intelligence Pilot 001 — Validation Plan

**Status:** planned; tests and datasets not yet implemented  
**Gate owner:** Mayerikson  
**Budget ceiling:** R$ 0 incremental

## 1. Validation layers

### A. Upstream and supply-chain review
- Confirm MIT license and preserve its copyright/license notice when distributing.
- Pin the exact upstream commit; do not install from a moving branch.
- Lock Python and all transitive dependencies.
- Generate an SBOM and scan direct/transitive dependencies.
- Record package versions, model/provider, prompt/config version and upstream commit.
- Review the Beta API for breaking changes before each update.
- Do not accept the Awesome list as an implementation dependency.

### B. Data contract and ingestion
Use synthetic fixtures first. Test:
- valid CSV with each supported dataset schema;
- missing optional and required fields;
- malformed headers, encodings, delimiters and timestamps;
- duplicate rows and duplicate report identifiers;
- negative counts, invalid prices, commission rates outside range and invalid currency;
- null/zero denominators;
- inconsistent product/content references;
- oversize files and row-limit violations;
- CSV formula-like cells and prompt-injection strings;
- unsupported formats including pickle and archives.

Acceptance:
- 100% of required-field and boundary fixtures produce the expected accept/reject result.
- No silent coercion of unknown values into plausible business values.
- Invalid rows are rejected or explicitly quarantined with reasons.
- Every accepted dataset carries source reference, capture timestamp, schema version and SHA-256 source hash.

### C. Deterministic metric correctness
Create golden fixtures with manually calculated expected values. Test CTR, click-to-order rate, order approval rate, approved commission per click, and pending/approved/paid commission separation.

Acceptance:
- 100% of golden numeric assertions pass.
- BRL calculations use decimal arithmetic and explicit rounding.
- Missing values/zero denominators remain null/UNKNOWN with a reason.
- No view, like or reach metric is presented as a sale.
- No profitability claim is produced without all required cost inputs.

### D. Agent quality
Compare AI Data Science Team output with deterministic baseline and human-reviewed expected findings.

Evaluate:
- factual support by source/metric;
- schema adherence;
- correct handling of missing data;
- no fabricated price, commission, order or conversion value;
- useful EDA and visualizations;
- clear distinction between observation, inference and hypothesis;
- no unsupported causal or profitability claim;
- prompt-injection resistance.

Acceptance:
- Every numeric claim in a report maps to a computed metric and source reference.
- Zero fabricated financial or funnel values in the golden/adversarial suite.
- At least five insight cards reviewed by the owner; mean usefulness/actionability score >= 4/5 before the agent stage is considered useful.
- If this threshold is not reached, retain deterministic analytics only or stop the agent stage.

### E. Security and isolation
- Invalid/missing API token is rejected.
- Oversize and unsupported files are rejected.
- Worker cannot reach public internet or internal ICS/OpenPost services.
- Worker runs non-root with read-only filesystem and enforced CPU/memory/time/process limits.
- Worker receives no secrets or production credentials.
- Malicious CSV values cannot change system instructions, invoke tools or access files.
- Raw upload and temporary files are removed after processing.
- No PII, credentials or raw affiliate report content appears in logs or returned error messages.
- No endpoint permits arbitrary SQL, paths, shell commands or external actions.

Acceptance: zero unresolved critical/high security findings for the pilot threat model. Any data leakage, unauthorized access or external side effect is an immediate NO-GO.

### F. API and integration
- OpenAPI contract is versioned.
- Contract tests cover success, validation errors, authentication failures, timeouts and duplicate idempotency keys.
- ICS adapter uses the API only; no direct database/file sharing.
- Retries do not create duplicate analysis runs.
- ICS remains usable when the analytics service is unavailable; show an explicit unavailable state and preserve the source report for later manual retry.
- No write-back to product scores, approvals or publication state without owner review.

### G. Cost and operations
- Incremental cash spend remains R$ 0.
- No paid model/API/hosting is used.
- Deterministic analysis of a 10 MB / 5,000-row fixture should complete within 30 seconds on the selected free environment; record actual runtime.
- Agent runs have a hard timeout and bounded retries; initial target <= 120 seconds per fixture.
- If free compute/inference is unavailable, disable agent mode and record BLOCKED rather than incurring charges.

## 2. Commercial validation

The commercial measurement window remains governed by Affiliate Pilot 001 and starts only after the first approved publication. Do not reset or change its 14-day clock through this technical pilot.

Use authorized platform exports. Reconcile:
- content views/reach and clicks;
- attributed orders;
- approved and cancelled orders;
- pending, approved and paid commissions;
- source report and capture date.

No minimum number of sales is promised. Zero sales is a valid observed result. Do not infer product failure from low reach or infer conversion from views. Do not claim the analytics service caused a sales uplift from a small observational sample.

## 3. Pilot exit decision

**GO** only when:
1. upstream license/dependency review is complete;
2. deterministic metrics and data-contract tests pass;
3. isolation/security acceptance passes;
4. zero-cost operation is demonstrated;
5. one authorized data cycle is reconciled with provenance;
6. owner has reviewed at least five insight cards if agent mode is being considered.

**REVISE** when technical controls pass but insight quality, source completeness or usability is insufficient.

**STOP** on any unresolved critical/high security issue, unauthorized external action, unapproved cost, license uncertainty, cross-venture data leak or repeated fabricated metric.

The final decision is made by the owner. Passing technical tests alone does not prove commercial value or profitability.
