# Biblr → ICS compatibility audit: Market Intelligence

Date: 2026-12-17  
Status: Analysis complete; implementation not yet authorized by this report  
Related: [ADR-011 — Biblr/ICS reuse boundaries](../architecture-decisions/ADR-011-biblr-ics-reuse-boundaries.md)

## Executive result

The repository comparison confirms that ICS already has native commercial research and evidence infrastructure. The largest real gap is not evidence storage or product scoring. It is **repeatable discovery-signal intake and explainable correlation** across market trends, curated alerts and existing product/offer records.

Biblr's Trend Intelligence, Alert Intelligence and Global Topic Intelligence provide useful reference implementations, but must be adapted behind ICS contracts. Direct imports would create an unwanted second persistence model and would confuse editorial topic ranking with commercial demand.

## Current ICS baseline

Inspected on the current `main` tree:

- `backlog/MARKET-INTELLIGENCE.md`: MI-001 through MI-007 remain BACKLOG; it explicitly requires separating interest, purchase intent and observed sales.
- `backlog/PRODUCT-INTELLIGENCE.md`: PI-001, PI-002, PI-004, PI-006 and PI-007 are implemented; PI-003 and PI-005 are partial; real-source validation and freshness policy remain open.
- `docs/opportunity-radar-001/IMPLEMENTATION-DECISION.md`: the local/offline Opportunity Radar already exists and deliberately has no live scraping, APIs, scheduler or external mutation.
- `docs/opportunity-radar-001/DATA-SOURCE-MATRIX.md`: no marketplace live source is homologated; Brave/OpenRouter are blocked pending current zero-cost proof and explicit gates. Manual owner-authorized imports remain a contingency.
- `src/affiliate_automation/studio/radar_alerts.py`: current alerts are durable data-quality prompts for incomplete product/offer records, not RSS news alerts or commercial opportunities.
- `src/affiliate_automation/studio/research/contracts.py` and `research/evidence.py`: ICS already uses Store-native immutable evidence/source revisions, hash references, freshness/conflict metadata and quote validation.
- `src/affiliate_automation/product_intelligence.py` and `product_intelligence_workflow.py`: product/offer models, evidence-backed assessments, explicit UNKNOWN values and owner-entered economics already exist.

## Biblr comparison

| Biblr component | What it actually does | ICS gap / overlap | Recommendation |
|---|---|---|---|
| `trend_intelligence.py` | bounded Google Trends Trending Now RSS snapshots by ISO geo; imports official operator-exported historical CSV; persists snapshots/history | no confirmed equivalent in ICS; MI-001/MI-002/MI-003 require trend signals | Adapt a small collector contract, not its SQLite schema |
| `alert_intelligence.py` | curated RSS/Atom intake, deduplication, append-only runs, explicit network confirmation and source import | ICS radar_alerts are data-gap alerts only; no equivalent feed intake identified | Add only after feed policy, SSRF-safe transport and owner-controlled enablement are mapped |
| `global_topic_intelligence.py` | read-only deterministic fusion of Trends + profile-scoped alert entries + existing research evidence | ICS has no confirmed equivalent fusion report; Product Intelligence is product/offer assessment, not discovery-signal fusion | Implement ICS-native triage service after contracts are defined |
| `research_store.py` / Biblr profile namespace | editorial Research Store with separate SQLite schema | ICS has native Store and commercial source/evidence chain | Do not copy |
| `translation_memory.py` in open PR #99 | exact reviewed translations in a separate SQLite DB, scoped to active editorial profiles | no direct current Market Intelligence requirement | Defer; later redesign for campaign, product claims and destination scope |

## Important semantic differences

1. **Trend is not demand.** Google Trends RSS reports trending search topics, not validated product purchase intent, marketplace sales, conversion or audience size.
2. **Alert overlap is not independent corroboration.** Matching a trend phrase to an RSS title is only a discovery heuristic. It does not prove source independence or claim truth.
3. **Search snippets are leads.** They cannot promote a product, establish price/commission/stock, or verify rights.
4. **Product Intelligence remains authoritative for commercial assessment.** A discovery candidate must link to a canonical ICS product/offer and its evidence chain before commercial scoring or approval.
5. **No live marketplace source is currently homologated.** Do not build a connector that assumes affiliate APIs, partner eligibility or free quotas.

## Proposed ICS-native bounded design

### A. Signal contracts

Create a versioned signal record with:
- `signal_id`, `schema_version`, `signal_kind` (`trend` or `alert`);
- provider/source identity and canonical source URL;
- geo/locale and collection timestamp;
- title/query text and bounded summary;
- observed traffic label or published timestamp only when explicitly present;
- payload SHA-256 and deduplication key;
- `verification_status=UNVERIFIED` at ingestion;
- limitations and collection policy reference.

Never store credentials, private account content or unrestricted raw feed bodies in list responses.

### B. Intake boundary

- Reuse the ICS Research transport/security boundary where it supports the exact feed use case; do not import Biblr's SafeWebFetcher.
- Explicit owner action must be required for every network collection until a separate approved scheduler/worker exists.
- Enforce HTTPS where required by policy, DNS/IP and redirect protections, response MIME, byte/entry/time limits and URL redaction.
- Parse RSS 2.0/Atom with DTD/entity rejection.
- Deduplicate by stable feed identity plus entry identity/content hash.
- Persist append-only collection runs and entries through the ICS Store, with atomicity and PostgreSQL parity.
- Default all providers OFF. No hidden request from UI reruns.

### C. Triage boundary

A read-only report may correlate:
- trend terms;
- curated alert titles;
- existing ICS research sources/evidence;
- canonical product/offer IDs where an owner or verified mapping exists.

Report separate coverage counts and a transparent disposition such as:
- `trend_signal_only`;
- `alert_signal_only`;
- `research_coverage_available`;
- `prioritize_for_human_review`.

Include a clear note that these are triage states, not purchase-intent or product-approval states. Keep signal matching deterministic and explainable. No LLM required for initial version.

### D. Explicit non-effects

The first version must not:
- create or approve a product automatically;
- change Product Intelligence scores or profitability scenarios;
- approve source/claim reviews;
- generate a campaign or content package;
- reserve LLM budget;
- trigger voice, media, publication or distribution;
- send notifications or schedule background collection.

## Proposed delivery slices

| Slice | Scope | Exit criteria |
|---|---|---|
| MI-008A | signal schema, policy and Store contract | schema/version tests, append-only and deduplication tests, no network |
| MI-008B | offline RSS/Atom parser and fixture ingestion | DTD/entity rejection, URL safety, byte/entry limits, deterministic IDs |
| MI-008C | explicit operator collection command | confirmation required, provider OFF by default, SSRF-safe transport, no UI rerun side effect |
| MI-008D | read-only signal fusion report | profile-free commercial scope, evidence references fixed by version/hash, no auto-approval |
| MI-008E | UI and operational acceptance | visible limitations, Linux/Windows/PostgreSQL exact-HEAD tests, no paid services |

Do not start MI-008C before the transport and policy review. Do not add a scheduler in this scope.

## Current next step

The next code increment should be **MI-008A only**: define the commercial signal contract and persistence boundary in ICS-native terms. It should reuse existing Store digest/version semantics and should not make network requests. A subsequent implementation PR can then add parser and collection behavior with fixtures and security tests.

## Validation limits

This is a source-level compatibility audit based on repository files and documented CI snapshots. It is not a real marketplace data validation, live Google Trends availability check, API eligibility check, independent security review or proof of production readiness.
