# ADR-011 — Biblr/ICS component reuse boundaries

- Status: Proposed
- Date: 2026-12-17
- Owners: ICS owner
- Scope: Intelligence Commerce Studio
- Related repositories:
  - https://github.com/Mayerikson/intelligence-commerce-studio
  - https://github.com/Mayerikson/Biblr

## Context

Biblr and ICS are separate products with different domain models, persistence boundaries, release gates and operational constraints. Biblr contains mature research, trend, alert, localization, asset-provenance, editorial-evaluation and voice-governance components. ICS already contains commercial Research & Evidence, Product Intelligence, Market Intelligence, Content Engine, Voice Intelligence and distribution workflows.

The objective is to reuse proven contracts and algorithms where they solve an ICS requirement, without importing Biblr's episode model, SQLite workspace, editorial profiles, CLI assumptions or runtime dependencies into the ICS Store.

This ADR records a compatibility decision, not an authorization to merge unrelated code or activate external services.

## Repository evidence inspected

### Biblr

- `vbp/trend_intelligence.py`: Google Trends RSS snapshots and historical CSV analysis; network collection is explicit and bounded.
- `vbp/alert_intelligence.py`: curated RSS/Atom feeds, append-only collection history, deduplication and explicit network confirmation.
- `vbp/global_topic_intelligence.py`: deterministic fusion of Trends, profile-scoped alerts and Research Store coverage; read-only triage, no automatic source approval.
- `vbp/localization.py`: versioned translation planning and hash-bound segment packages; translation provider and release remain disabled.
- PR #99 / `vbp/translation_memory.py`: proposed governed exact-match translation memory, SQLite-backed and scoped by editorial profile and locale; PR remains Draft/open and must not be treated as merged or independently reviewed.
- `vbp/asset_registry.py`: file-level SHA-256 and rights/provenance manifest scoped to an episode directory.
- `vbp/editorial_evaluation.py`: diagnostic editorial scoring and explicit factual, ethics and rights gates; never grants release approval.
- PR #123: external Charon authority integration remains open; TTS is disabled and external deployment is not established.

### ICS

- `src/affiliate_automation/product_intelligence.py`: commercial product/offer model, evidence fields, eligibility and deterministic calculations.
- `src/affiliate_automation/studio/research/contracts.py`: commercial research contracts explicitly adapted from Biblr patterns; uses ICS Store digest and commercial marketplace validation.
- `src/affiliate_automation/studio/research/evidence.py`: immutable source/evidence revisions in the ICS Store, fixed-revision references and hash-chain validation.
- `src/affiliate_automation/studio/radar_alerts.py`: durable commercial data-quality alerts with atomic synchronization.
- Content Engine already has versioned structural evaluation, editorial approval and narration preflight work. The current narration preflight is tracked in PR #112.

## Decisions

### 1. Research and evidence: retain ICS-native implementation

**Decision: reuse patterns, do not transplant Biblr modules.**

ICS already adapted the useful Biblr research patterns into its own Store and commercial schema. Continue using:
- immutable source/evidence revisions;
- explicit observed-at timestamps and limitations;
- fixed revision + hash references;
- human review distinct from ingestion;
- stale approval invalidation;
- evidence-linked product observations.

Do not add a second Research Store or copy Biblr's SQLite schema into ICS.

### 2. Trends, Alerts and topic fusion: evaluate as a bounded Market Intelligence increment

**Decision: candidate for selective adaptation, not direct copy.**

Biblr's Trends/Alerts/Global Topic Intelligence can inform the next ICS Market Intelligence evolution. Before implementation, map existing ICS Market Intelligence, Opportunity Radar and provider contracts to avoid duplicate collectors or ranking systems.

Potential target flow:
1. collect permitted marketplace and public trend signals;
2. ingest curated alert signals only when the owner explicitly enables network collection;
3. normalize and deduplicate candidates;
4. correlate candidates with existing product/offer records and evidence;
5. produce explainable triage with source freshness and limitations;
6. keep product approval, profitability decisions and campaign creation under existing ICS human gates.

Do not treat Google Trends interest or alert-title overlap as purchase intent, product verification, sales forecasts or proof of product claims. Do not add scraping or undocumented/private APIs. Respect source terms, provider quotas, privacy and the zero-incremental-cost constraint.

### 3. Localization: adopt package and provenance contracts later

**Decision: preserve Biblr's locale-package concepts; do not import its memory database.**

The Biblr package pattern is useful: ordered segment IDs, source-text hash, locale, provider/model provenance, review state and release blockers. However, Biblr's translation memory is bound to active editorial profiles and a separate SQLite database. ICS requires campaign, destination, brand voice, product claims and commercial disclosure scopes.

If localization is implemented in ICS, it must be scoped at minimum by:
- campaign/package ID and immutable version;
- source and target locale;
- destination/channel;
- exact source segment IDs and SHA-256;
- product/offer evidence references;
- affiliate disclosure and destination-specific constraints;
- translator/provider/model provenance;
- native-language and commercial review decisions.

No automatic publication or release authorization may result from a translation-memory hit. PR #99 must first receive exact-HEAD CI and an independent review before being considered a stable reference.

### 4. Asset rights and provenance: adapt the manifest to ICS storage

**Decision: reuse validation principles, not Biblr's episode-directory implementation.**

ICS should keep assets attached to campaign/content package records and the existing durable storage abstraction. A future asset manifest should bind:
- asset ID and immutable version;
- content hash;
- source/creator/provider/model;
- license or rights basis and evidence reference;
- campaign/package scope;
- usage restrictions and destination;
- review status and reviewer;
- revocation/staleness behavior.

An asset with unconfirmed rights must block export where rights clearance is required. Do not assume a generated asset is automatically cleared for every commercial use.

### 5. Editorial evaluation: preserve separate domain rubrics

**Decision: reuse gate semantics, not Biblr's score rubric.**

Biblr's documentary criteria (opening, progression, rhythm, audience fit, etc.) are not a suitable replacement for ICS commercial evaluation. ICS should retain its commercial rubric and ensure it covers:
- factual support and source freshness;
- proportional claims and no invented demonstrations;
- affiliate disclosure;
- destination eligibility and policy;
- product/offer/commission revision consistency;
- rights and asset provenance;
- storyboard/voice-over structural integrity.

Diagnostic scores must not override a blocking gate or substitute for owner approval.

### 6. Voice governance and Charon: no infrastructure transplant

**Decision: keep ICS Voice Intelligence independent.**

Biblr's voice cards, benchmark and hash-bound approval concepts may inform ICS metadata. The Charon authority backend is not a prerequisite for ICS and must not be imported while PR #123 is open and its external deployment, voice rights and operational gates remain unresolved.

ICS narration remains blocked from synthesis until a provider/model/voice is explicitly approved, rights and privacy are verified, runtime and cost controls are defined, exact approved text is bound to the request, audio is validated and a separate human listening approval is recorded.

## Compatibility matrix

| Capability | Biblr source | ICS status | Decision |
|---|---|---|---|
| Research/evidence | Research Intelligence | Native adapted implementation exists | Keep ICS-native |
| Trends | Trend Intelligence | Market Intelligence exists | Map gaps before adapting |
| RSS/Atom alerts | Alert Intelligence | Radar alerts exist; feed ingestion needs gap analysis | Selective future adaptation |
| Topic fusion | Global Topic Intelligence | Opportunity Radar/Market Intelligence overlap | Candidate after overlap audit |
| Localization package | Localization Core | No confirmed complete equivalent | Future contract adaptation |
| Translation memory | PR #99, Draft | Not confirmed | Wait for CI/review; redesign scope |
| Asset provenance | Asset Registry | Campaign asset model/storage | Adapt metadata contract |
| Editorial evaluation | Editorial Evaluation | Content Engine evaluation exists | Preserve ICS rubric |
| Voice authority | Voice Lab / PR #123 | Voice Intelligence separate | No backend transplant |

## Delivery sequence

1. Complete PR #112 exact-HEAD acceptance and retain it as a separate change.
2. Map ICS Market Intelligence and Opportunity Radar against Biblr Trends/Alerts/Global Topic Intelligence.
3. Produce a narrow gap report with existing interfaces, duplicated responsibilities and zero-cost data sources.
4. If a real gap exists, implement one ICS-native adapter behind current provider/Store contracts, with offline fixtures and no default network activity.
5. Add localization and asset-provenance contracts only after the Market Intelligence integration boundary is stable.
6. Keep all migrations additive, versioned, reversible and covered by Linux, Windows and PostgreSQL acceptance where applicable.

## Non-goals and safety constraints

- No cross-repository runtime dependency.
- No shared database or direct access to the other project's workspace.
- No bulk copy of Biblr modules into ICS.
- No paid provider, paid hosting, cloud deployment, TTS synthesis or publication in this ADR.
- No network collection by default.
- No automatic approval of sources, claims, translations, rights or campaigns.
- No merge to `main` without the repository's required exact-HEAD checks.

## Acceptance criteria

- The ADR accurately describes existing ICS-native functionality and Biblr candidate capabilities.
- Each reuse candidate has an explicit decision and a reason.
- The next implementation starts with a gap analysis, not duplicated infrastructure.
- Existing ICS tests and workflows remain unchanged by this documentation-only decision.
