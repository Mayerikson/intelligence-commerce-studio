# ICS × Biblr — reuse and integration audit

**Date:** 2026-12-16  
**Purpose:** close Day 1 foundation without extending the approved ICS-AFFILIATE-001 delivery window.  
**Scope:** read-only comparison of GitHub main trees, relevant PRs, branch inventory and technical handoffs. No Biblr code was copied or changed in this audit.

## Executive decision

Reuse Biblr's stable audiovisual runtime through a versioned handoff contract. Keep ICS as the commercial system of record and Biblr as the media-production engine. Do not duplicate TTS, media rendering, audio validation, media manifests or renderer infrastructure inside ICS.

This is a foundation/reconciliation task within Day 1, not a new workstream and not a reason to move the delivery target.

## 1. Repository boundaries

### ICS owns

- Product, offer, marketplace and affiliate source identity.
- Commercial research, evidence, eligibility and profitability.
- Product Intelligence and commercial scoring.
- Evidence-first commercial ContentPackage: claims, source references, script, scenes, CTA, disclosures and content hash.
- Commercial approval: claims, media rights, disclosure, destination and current product/offer/assessment revisions.
- Campaign orchestration, manual export, distribution authorization and affiliate result reconciliation.

### Biblr owns

- Media-production orchestration and per-episode workspace.
- Voice Lab profiles, voice selection/audit and TTS provider adapters.
- Scene audio generation and audio identity/cache.
- Image/media assets, licensing manifest and file lifecycle.
- Renderer registry and FFmpeg video rendering.
- Subtitle/audio/video packaging, media validation and technical quality evidence.
- Media execution observability and bounded media-generation budget.

Neither repository should import the other's private database or duplicate its domain rules.

## 2. Verified Biblr capabilities and PR state

Relevant stable-main evidence inspected:

- `video-biblico-pipeline/vbp/pipeline.py`: staged orchestration, idempotent stage cache, human approval gate, narration, rendering and publication boundary.
- `video-biblico-pipeline/vbp/renderers/base.py`: renderer API v1 contract (`validate`, `estimate`, `render`, `probe`).
- `video-biblico-pipeline/vbp/renderers/__init__.py`: renderer registry exports.
- `video-biblico-pipeline/vbp/assets.py`: media manifest, input/output SHA-256, stale-artifact archival and external asset license checks.
- `video-biblico-pipeline/vbp/voices.py`: voice profile library, bounded TTS generation and voice audit/selection mechanisms.
- `video-biblico-pipeline/docs/VOICE-LAB.md`: ten PT-BR profiles, Gemini/Fish/ElevenLabs catalog, rights/consent controls, cost gates and documented ElevenLabs production path.
- `video-biblico-pipeline/docs/ARCHITECTURE.md`: episode artifact contract, including per-scene audio, MP4, SRT, thumbnail and publish plan.

Relevant PRs checked directly against GitHub:

| Repository / PR | State on 2026-12-16 | Audit disposition |
|---|---|---|
| Biblr #47 — hybrid documentary storyboard | Merged | Existing Biblr editorial capability; do not copy into ICS |
| Biblr #50 — Gemini TTS and documentary mastering | Merged | Reuse through Biblr runtime; verify actual provider/runtime before deployment |
| Biblr #68 — consent vs voice usage rights | Merged | Preserve its separation of data-processing consent and voice-use rights |
| Biblr #72 — reference audio integrity | Merged | Preserve reference hash and audit linkage |
| Biblr #78 — Charon configuration/inspection | Merged | Preserve Charon-specific identity/integrity controls |
| Biblr #79 — multi-provider Voice Lab | Open, not merged; mergeable reported true | Do not consume as stable-main dependency; separate candidate pending independent review, exact candidate CI, Windows native and real-provider validation |
| ICS #73 — persisted evidence-first ContentEngine | Merged | Canonical ICS content package and approval foundation |
| ICS #79 — Kaggle voice benchmark | Merged | Benchmark preparation only; not evidence that a benchmark was executed or a production voice approved |

Important numbering rule: Biblr PR #79 and ICS PR #79 are different pull requests in different repositories. Biblr #79 is OPEN; ICS #79 is MERGED.

Biblr #79 head observed: `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. Its comment records a separate frozen offline candidate `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`, 586 offline tests and an offline approval. The same record explicitly says independent review, exact-candidate CI, backend-real validation and native Windows are NOT_RUN. Combined status queried for the PR head returned no status entries. This is not production approval.

## 3. What ICS already has — do not rebuild

- Product/offer catalog and imports.
- Campaign source intake and workbook parser.
- Research & Evidence and Opportunity Radar.
- Existing `commercial-v1` score and Product Intelligence contracts.
- Affiliate profitability.
- Evidence-first ContentEngine integrated into persisted Studio workflow by PR #73.
- Hash-bound human content approval and manual campaign export.
- Results import, reconciliation and reporting contracts.

The ICS ContentPackage is the source for commercial facts and approved script/scene plan. Biblr must not invent product claims, commission rates, prices, availability or marketplace eligibility.

## 4. Reuse matrix

| Capability | Canonical owner | Action |
|---|---|---|
| Product/offer research and scoring | ICS | Keep; no Biblr replacement |
| Evidence-first commercial script and CTA | ICS | Keep ContentEngine; no duplicate Biblr generator |
| Commercial claim/disclosure approval | ICS | Keep; independent from editorial/media approval |
| Voice profile catalogue and TTS | Biblr | Reuse stable-main mechanisms; do not copy implementation into ICS |
| Multi-provider Fish/Chirp extensions | Biblr PR #79 | Wait for gates; do not assume merged or validated |
| Scene-level audio cache/identity | Biblr | Reuse behind contract |
| Image assets and rights manifest | Biblr | Reuse behind contract; ICS still approves campaign-level rights |
| FFmpeg renderer API and registry | Biblr | Reuse; no second renderer in ICS |
| MP4/SRT/thumbnail generation and media probe | Biblr | Reuse |
| Commercial campaign packaging/export | ICS | Keep |
| External publishing/account mutation | Explicitly gated | No activation in this plan |

## 5. Proposed integration contract (design first)

Use a versioned, provider-neutral handoff document; do not share SQLite databases.

### ICS → Biblr request

- `schema_version`, `request_id`, `idempotency_key`.
- ICS `content_package_id`, revision and SHA-256.
- Exact approved script and ordered scene list; each scene has stable ID, narration text and bounded duration target.
- Locale (initially `pt-BR`), requested aspect ratio, resolution/FPS profile and output profile.
- Requested voice profile ID/revision; no credentials or raw provider API keys.
- Asset references and license/provenance metadata.
- Approval record reference and destination intent; Biblr does not infer commercial approval from request receipt.

### Biblr → ICS result

- Request ID and consumed content hash.
- Biblr job/run ID and pipeline version.
- Audio/video artifact private storage references and SHA-256.
- MP4, SRT, thumbnail and per-scene audio metadata as available.
- Codec, dimensions, FPS, sample rate, channels, duration, byte size and media-probe results.
- Voice profile/model revision, provider, license/provenance references and generation status.
- Technical quality gate result, warnings, failure reason and timestamps.
- No public URL and no publish action by default.

### Required invariants

- Reject stale or mismatched content hashes.
- Same idempotency key + same request returns existing job/artifacts; conflicting payload under same key is rejected.
- No credentials in request, logs, repository or returned artifacts.
- No silent voice/provider fallback.
- Keep commercial approval (ICS) and media/editorial approval (Biblr) distinct.
- Human review of final audiovisual artifact before export/distribution.
- Publication remains disabled; manual ICS export remains the fallback.
- No new paid service, GPU, hosted runtime or external account activation; R$ 0 incremental budget.

## 6. Day 1–3 schedule alignment

This audit is part of the already approved 15-day plan, not an additional phase.

| Date | Day | Official focus | Audit/integration contribution |
|---|---:|---|---|
| 16/12 | 1 | Reconciliation and foundation | Reconcile both repos, PRs, branches and reusable components; record no-duplicate decisions |
| 17/12 | 2 | Continue foundation | Define/validate request-result contract and identify exact reusable Biblr entry points; no cross-repo code copy |
| 18/12 | 3 | Close foundation | Complete base handoff, local workbook/operator gates and integration acceptance checklist |
| 19–21/12 | 4–6 | Product Intelligence | Continue ICS commercial PI; do not block it on media integration |
| 22–24/12 | 7–9 | Content Engine | Keep ICS ContentEngine canonical; prepare approved package shape for media handoff |
| 25–27/12 | 10–12 | Approval and distribution | Validate separate commercial/media approvals and manual distribution fallback |
| 28–30/12 | 13–15 | Commerce Intelligence | Reconcile results and readiness; media pipeline remains a reusable downstream capability |
| 02/01 | — | Operational readiness | Readiness gate; no publication without separate authorization |

## 7. Branch/PR policy

The two repositories returned 89 Biblr branches and 75 ICS branches in the branch inventory query. A branch name alone is not proof of merge, completeness or safe reuse.

- Never cherry-pick an old feature branch solely because its name looks relevant.
- Prefer stable code already merged into Biblr main.
- For Biblr PR #79, use only after its independent review, exact candidate CI, native Windows and provider/license gates are satisfied.
- Before any cherry-pick, compare exact merge-base, file list, dependency changes, tests and current target-main implementation.
- Do not merge ICS historical Draft PRs #52/#54 blindly; the main inventory already records them as superseded/historical.
- No branch cleanup or deletion is authorized by this audit.

## 8. Audit limitations and outstanding evidence

- This was a targeted technical audit of the relevant runtime files and PRs, not a line-by-line review of all 164 branches.
- The Biblr PR #79 candidate has offline test evidence reported in its PR comment, but independent review and exact candidate CI are not established by the head status query.
- No Biblr native Windows run or live TTS provider call was performed in this audit.
- No end-to-end ICS → Biblr job was executed.
- No local ICS database/workbook import or real campaign was modified.
- Runtime storage, process boundary and packaging for a cross-repository invocation still require a design decision and tests.

## 9. Day 1 exit decision

**PASS for repository reconciliation and reuse decisions.**  
**NOT_RUN for cross-repository integration.**  
**BLOCKED for treating Biblr PR #79 as stable production code.**

Next technical action within Day 2: write and test the versioned handoff contract against the actual ICS ContentPackage and Biblr pipeline input/output, without copying provider code or enabling external services.
