# ICS — Main Technical Inventory & Continuity Baseline

**Snapshot:** 2026-12-15 (UTC)  
**Repository:** `Mayerikson/intelligence-commerce-studio`  
**Default branch:** `main`  
**Exact baseline commit:** `bf3683aa346667d4b292d2722e0343d509daab84`  
**Canonical execution issue:** [#51 — ICS-AFFILIATE-001](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)  
**Approved delivery window:** 2026-12-16 through 2026-12-30  
**Operational readiness target:** 2027-01-02  
**Budget/guardrails:** incremental R$ 0; no paid services, cloud activation, external publication, DMs, purchases or account/security changes without separate authorization.

This file is the single technical continuity checkpoint for future ICS development. It supersedes older status statements where they conflict with the current GitHub state below. Historical reports remain historical evidence and must not be interpreted as the current state.

## 1. Exact repository baseline

`main` points to `bf3683aa346667d4b292d2722e0343d509daab84`, merge commit for PR #69 (Content page in the local Streamlit app).

The current main tree contains the modular Python Studio, SQLite Store, PostgreSQL adapter and contracts, local Streamlit interface, owner cloud workspace/server, campaign and product imports, Research & Evidence workflow, Opportunity Radar, profitability services, Product Intelligence domain contracts, Content Engine domain package, results/reconciliation APIs and offline test suites.

No changes from PR #70 are present on main.

## 2. Reconciled pull-request history

| PR | GitHub state | What is on main / disposition |
|---|---|---|
| #44 | CLOSED / MERGED | Gate Hardening authorization policy; preserve its fail-closed controls. |
| #49 | CLOSED / MERGED | Opportunity Radar local/offline MVP; its backend, UI, research/evidence, CSV/XLSX and campaign intake are on main. |
| #56 | CLOSED / MERGED | Campaign source intake on current main. |
| #60 | CLOSED / MERGED | Owner-scoped cloud campaign import, source verification and candidate creation APIs. |
| #61 | CLOSED / MERGED | Private owner cloud browser workspace. |
| #63 | CLOSED / MERGED | Owner commercial opportunity ranking, read-only, using existing commercial score. |
| #64 | CLOSED / MERGED | Affiliate profitability contribution scenarios and owner-scoped API. |
| #67 | CLOSED / MERGED | Deterministic evidence-gated opportunity selection. |
| #68 | CLOSED / MERGED | Product Intelligence typed domain contracts and standalone scorer. |
| #69 | CLOSED / MERGED | Local Streamlit Content page for template-generated drafts, editing and human approval. |
| #70 | CLOSED, NOT MERGED | Redundant/incomplete Product Intelligence display PR. Closed after discovering #68 already supplies the domain foundation; do not resurrect or merge. |
| #54 | OPEN / DRAFT | Superseded campaign-source branch. Do not merge; its relevant parser and UI already exist on main. |
| #52 | OPEN / DRAFT | Historical documentation branch; approved operating plan is already in main and Issue #51. Do not merge blindly. |
| #62 | CLOSED, NOT MERGED | Superseded by #63. |
| #39, #38, #37, #36, #34, #33, #32, #31, #30, #28, #27, #25, #24, #23, #22, #21 | OPEN historical branches/PRs | Not the current delivery path. Do not merge or stack without a file-level audit and a demonstrated missing requirement. |

The earlier PROJECT-STATUS text that described #44/#49 as awaiting merge and the older Windows evidence document that said they must remain Draft are stale historical records. GitHub currently confirms both are merged. The merge state is not inferred from those older documents.

## 3. Main inventory by capability

### 3.1 Catalog, product intake and campaign source

**Implemented on main**
- Product and offer CRUD/revision history through `Studio` and the Store.
- Manual product creation and candidate approval/rejection in local Streamlit.
- CSV/XLSX product intake using `ics-products-v1`, with preview and explicit confirmation.
- Original campaign workbook parser/import. The contract preserves six source links and 17 schedule rows; import is idempotent and does not promote unresolved links to products.
- Cloud owner-scoped endpoints for workbook import, source listing, identity verification and guarded candidate creation.

**Not verified / pending**
- The original workbook has not been confirmed imported into the operator's actual local operational SQLite database.
- The six original affiliate source links remain unresolved until each product identity and marketplace destination is directly verified.
- No candidate may be promoted from a shortened/unverified link.

### 3.2 Commercial score and Opportunity Radar

**Implemented on main**
- Existing `commercial-v1` scorecard and persisted product/offer evidence.
- Radar filters, evidence review, source provenance and owner workflow.
- PR #67's deterministic, read-only opportunity shortlist. It checks product status, availability, positive price/commission, complete six-criterion commercial score, evidence provenance and freshness. It returns explicit blockers/exclusions and requires owner review.
- PR #63's owner opportunity ranking is read-only and reuses the existing commercial score.

**Boundary**
- The shortlist is not a sales forecast, product approval or publication authorization.
- `commercial-v1` remains the active catalog/Radar score. Do not replace it with a parallel scoring rubric.

### 3.3 Product Intelligence (PR #68)

**Implemented on main**
- `src/affiliate_automation/product_intelligence.py`: typed `ProductCandidate`, `ProductEvidence`, `ScoreCriterion`, `CriterionObservation`, `ProductAssessment`, `ProductScorer`, eligibility/decision states and deterministic gross commission estimate.
- Evidence URL/timestamp/value validation, evidence-linked criterion observations, explicit coverage/missing criteria and HOLD/SHORTLIST/REJECT outcomes.
- Contract tests in `tests/python/test_product_intelligence.py`.

**Gap — integration, not foundation**
- The PI scorer is not wired into `Studio`, the persisted Store schema, local UI or cloud API.
- The Opportunity Radar currently consumes persisted `commercial-v1` fields, not `ProductScorer` assessments.
- No approved production PI criteria/weights/threshold adapter has been adopted.
- Therefore PI is a domain foundation, not a complete operational Product Intelligence workflow. PR #70 did not solve this and was closed unmerged.

**Rule**
- Preserve `commercial-v1` as canonical until a deliberate, tested adapter is specified. Do not create a second UI-only score or silently copy/derive scores.

### 3.4 Affiliate profitability

**Implemented on main**
- PR #64's deterministic contribution estimate using integer BRL cents/Decimal rounding and explicit cost inputs.
- Owner scenario persistence linked to offer ID/version; stale offer revisions are rejected.
- Owner-scoped read/write permissions and profitability API.
- Outputs are estimates, not realized payouts; exclusions such as refunds, chargebacks, platform adjustments, taxes not entered and settlement timing remain explicit.

**Not verified**
- No live marketplace payout or financial outcome is independently verified merely by an estimate.
- No paid provider or cloud runtime is active by this inventory.

### 3.5 Content Engine

**Implemented on main**
- `content_engine.py` contains a deterministic evidence-first domain package builder with briefs, claim evidence, hooks, script, scenes, captions, CTA, disclosure and quality gates.
- PR #69 adds the local Streamlit **Conteúdo** page.
- The current page supports template/manual draft generation, per-channel edits and human approval. Approval is bound to product/offer/content versions and material edits invalidate it.
- Generation from this page explicitly uses `use_ai=False`; no external publishing occurs.

**Gap — critical distinction**
- `Studio.generate`, used by the current page, still calls the legacy `TemplateContentGenerator`.
- The separate `ContentEngine` package is not yet integrated into `Studio.generate`, persisted content records or the local page.
- Current UI drafts are therefore not proof that the full evidence-first Content Engine pipeline (brief → claim/evidence mapping → scenes → quality evaluation → versioned package) is operational.
- Automated editorial/factuality/rights evaluations and evidence-level claim linkage remain to be integrated and tested end-to-end.

### 3.6 Approval, campaigns and distribution

**Implemented on main**
- Content approval with required human checks, product/offer version checks and approval hash.
- Campaign creation/approval and ZIP export with SHA-256 manifest.
- Owner-scoped cloud routes for campaign/content approval and export.
- OpenPost adapter/preview contract exists.

**Not live / constrained**
- Export is a manual package; API response explicitly states `NOT_PUBLISHED`.
- No autonomous publication, DMs, purchases or external account mutation is authorized.
- OpenPost deployment/live account integration is not proven by repository code or hosted offline CI. Use manual platform workflow as fallback.

### 3.7 Commerce Intelligence and reporting

**Implemented on main**
- Affiliate result import with source/evidence and reported-only attribution.
- Commission reconciliation records with external settlement reference and operator evidence.
- Owner-scoped dashboard API that separates clicks, attributed/approved/cancelled orders and pending/approved/paid commission amounts.
- Audit API with bounded cursor pagination.

**Not verified**
- No real affiliate report import or settlement has been confirmed in the operator's live runtime.
- Dashboard values are operator/import reported and explicitly not independently verified.
- Live marketplace attribution, payout or sales are not established by code/tests alone.

### 3.8 Runtime, storage and security

**Implemented on main**
- Local Streamlit app with owner token gate and private SQLite storage.
- Cloud HTTP server, OIDC verifier/owner-subject checks and scoped endpoints.
- SQLite and PostgreSQL persistence implementations/contracts.
- Gate Hardening policy, bounded request bodies, audit events, backup/restore utilities and offline integration scripts.

**Not verified / not authorized**
- No live cloud deployment, production OIDC configuration, persistent hosted database, public URL or paid fallback is proven here.
- PostgreSQL contract CI is a code contract; it does not mean the operational database has been migrated or is in use.
- Local operator's database, token and original workbook are not accessible through this GitHub audit.

## 4. Validation and evidence

- PR #64, #67, #68 and #69 were merged after their recorded hosted checks passed. PR #69's four pre-merge checks passed: Studio Linux, Studio Windows, complete baseline Linux and complete baseline Windows.
- PR #68's Linux/Windows Studio and complete baseline checks passed before merge.
- PostgreSQL contract checks passed for the PR #64 integration.
- These are hosted PR-head results. The current main merge commit has no check-run attached, and the current workflow configuration primarily triggers on pull_request (the PostgreSQL workflow also supports workflow_dispatch). Do not label this as a fresh post-merge main CI run.
- Windows 10 native evidence dated 2026-12-15 tested SHA `0297fe90d6db7682b9e4837a34c5231662b10c4f`, not current main. It is useful historical evidence but is NOT proof of native Windows 10 behavior on current main.
- Windows 11 native validation remains NOT_RUN.
- No live external-provider, publication or sales test was performed.

## 5. Canonical execution state

The only principal delivery remains Issue #51, **ICS-AFFILIATE-001**, for the approved 2026-12-16 to 2026-12-30 window and 2027-01-02 readiness target.

| Workstream | Accurate state at this baseline |
|---|---|
| A — foundation and reconciliation | Code/PR inventory reconciled. Operator-local workbook import and current-main native Windows evidence remain outstanding. |
| B — Product Intelligence | PR #68 domain foundation exists. Persisted adapter/selected-product import and field-level evidence integration remain to be completed; do not reselect products. |
| C — Content Engine | PR #69 template/manual UI exists. Evidence-first ContentEngine integration and complete quality/claim checks remain outstanding. |
| D — approval and distribution | Human approval and manual ZIP export exist. Live OpenPost draft path is not verified; manual fallback remains the safe path. |
| E — Commerce Intelligence/readiness | Result/reconciliation/dashboard APIs exist. Real report import, source-backed metrics, full E2E and readiness evidence remain outstanding. |

### Immediate sequence

1. **Operator-dependent gate:** import the original campaign workbook in the actual local ICS runtime, inspect the preview, confirm six source records and 17 schedule rows, and verify persisted records/audit history. Keep product identity unresolved until each source is verified.
2. **Next code workstream:** integrate PR #68 Product Intelligence contracts with the existing product/offer Store using an explicit versioned adapter and source-linked fields. Do not introduce a second commercial score; preserve `commercial-v1` and the PR #67 selection policy until the adapter is deliberately validated.
3. **Then:** wire the existing `ContentEngine` package builder into `Studio` and the current Content page; persist claim/evidence references, scenes and quality-gate outcomes; test version invalidation and approval.
4. **Then:** verify campaign approval/export and manual distribution fallback, followed by authorized results/reconciliation import and a complete readiness runbook.
5. **Before any external activation:** require separate owner authorization and real provider evidence.

## 6. Continuity rules

- Read this file and Issue #51 before continuing any ICS work.
- Start every session by checking current `main` SHA and PR state; this snapshot is a baseline, not permission to assume the branch has not moved.
- Never recreate an existing module, page, parser, API or scorecard before checking its implementation and tests.
- A merged PR is not equivalent to live deployment or operational data import.
- A UI is not evidence that a domain engine is integrated.
- A passing PR-head CI is not a post-merge/native-platform/live-provider test.
- Keep unknowns explicit; never fabricate product identity, commission, eligibility, demand, sales or publication status.
- Keep Issue #51 as the single execution tracker. Do not open another PR/issue for routine subtasks; use the owner's established direct-merge authorization only after the exact head has passed all applicable gates.


## Superseding execution update — 2026-12-16 (PR #73)

The dated 2026-12-15 inventory snapshot above remains historical. Current `main` is now `1d8a0ab24219d503e40346ad2bd8d694192b49bd`, merge commit for PR #73.

PR #73 is merged. It connects the already existing deterministic `ContentEngine` to the persisted Studio workflow and Streamlit UI. The generation gate requires an approved product, exact current product/offer revisions, an available offer, manually validated affiliate URL, channel authorized by the validated link, persisted product and offer evidence, and a current Product Intelligence `shortlist` assessment. The package stores source facts, URLs, observed timestamps, limitations, deterministic version, SHA-256 hash, and references to the product, offer and Product Intelligence versions. Human approval requires explicit claim, media-rights, disclosure and destination checks and binds the exact package hash and destination. Stale product, offer or Product Intelligence revisions block approval.

All five required PR #73 checks passed: PostgreSQL contract; Studio Linux; Studio Windows; complete baseline/integration Linux; complete baseline/integration Windows. The complete baseline includes full suite, cross-process restart/backup/restore, research discovery/review/promotion/restart/restore, and Streamlit loopback smoke.

**Scope boundary:** PR #73 creates a deterministic script/scene package and approval record for manual export. It does not generate audio, render video, create an OpenPost draft, schedule, publish, deploy cloud resources, activate providers, or verify real affiliate outcomes.

**Next:** design the narration adapter as a separate, hash-bound downstream artifact. Evaluate offline capability, platform/runtime availability, Portuguese voice quality, licensing, output format, reproducibility and zero-cost operation before selecting an engine. No paid or hosted TTS API without a new explicit owner decision.


## Superseding execution update — 2026-12-16 (PR #76)

Current `main` is `3b046239f7fdd281ad9e605c439149dbb4d57d38`, merge commit for PR #76. The historical inventory snapshot above is retained unchanged; current continuity is governed by the top-level `HANDOFF.md`.

PR #76 corrected ADR-009 after checking the official Piper commercial-use list. It identifies `pt_BR-cadu-medium` as CC0 in the rdh group and `pt_BR-faber-medium` as CC0 in the hifi_tts_92 group, with attribution to the CC BY 4.0 base required for the latter. Exact downloaded model cards and immutable revisions must be checked because old same-named model files may use a different training chain. Piper engine is GPL-3.0-or-later. Piper 1.9.2 has a Windows x64 abi3 wheel.

Added `docs/narration/PIPER-PTBR-POC-PLAN.md` with an isolated Windows CMD test plan: Python 3.13 venv outside ICS, Piper pinned to 1.9.2, exact voice model revision and MODEL_CARD verification, SHA-256 capture, WAV validation, CPU timing, offline/network check and mandatory human listening assessment. This is a local feasibility test only; it does not validate Streamlit Community Cloud.

No Piper dependency, model file, generated audio, provider adapter, cloud resource, OpenPost draft, video renderer or publication capability was added or activated. Production narration remains blocked pending successful local evidence, GPL deployment/distribution review, durable artifact design and cloud runtime validation.


**Final continuity pointer — 2026-12-16:** the verified current `main` SHA after PR #77 is `c63492d3c9a56d7a0d7e1d6635e8e32dd00735e9`. See the top-level `HANDOFF.md` for the current narration POC milestone and authoritative status. The 2026-12-15 inventory body remains a historical snapshot.
