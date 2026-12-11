# Data Intelligence Pilot 001 — Technical Plan

**Status:** PLANNED — owner-approved pilot; implementation not started  
**Beneficiary:** Intelligence Commerce Studio (ICS)  
**Integration:** isolated service via versioned API  
**Budget:** R$ 0 incremental  
**Commercial context:** ICS Affiliate Pilot 001

## 1. Objective

Determine whether a separate data-analysis service, using selected AI Data Science Team capabilities, improves the quality and speed of product/content/affiliate decisions using authorized data.

The pilot is not a new commercial product, a SaaS expansion, a replacement for the ICS Analytics Engine, or authorization to automate publishing or marketplace activity.

## 2. Repository and deployment boundary

Proposed service repository: `Mayerikson/ics-data-intelligence-service` (not created yet).

- ICS remains the TypeScript modular monolith and source of truth for business records, product scorecards, content assets, approvals and affiliate outcomes.
- The new service is a separate Python application, with its own dependencies, container, environment, API credentials, metadata store and release lifecycle.
- ICS calls it through an adapter; no shared database and no direct access to OpenPost.
- The service is private/internal. It is not exposed as a public product API.
- Browser-only owner workflow remains unchanged; no local installation is required for the owner.
- Oracle Cloud Always Free may be considered only if the account and capacity are actually eligible. If no suitable free capacity exists, stop deployment and present options. No paid fallback without a new explicit decision.

## 3. Selected upstream capabilities

Reference: [business-science/ai-data-science-team](https://github.com/business-science/ai-data-science-team).

Use only after a dependency and security review:

- data loading/inspection patterns;
- exploratory data analysis;
- Pandas data analyst workflow;
- data-wrangling and visualization experiments.

Do not adopt in this pilot:

- the Streamlit AI Pipeline Studio as the ICS UI;
- the full upstream application;
- H2O/MLflow/model training;
- SQLDatabaseAgent or arbitrary SQL execution;
- arbitrary user-supplied Python or filesystem paths;
- unattended agent-generated changes to ICS records.

Upstream snapshot inspected on 2026-12-10: version `0.0.0.9017`, README status Beta, MIT license, and unpinned requirements for several LangChain/LangGraph packages. Pin a reviewed commit and lock all transitive dependencies. Do not install from a moving `master` branch in a deployed environment.

The Awesome list is a discovery index only. It adds no runtime dependency.

## 4. Proposed service stack

- Python 3.11 baseline (confirm against the pinned upstream commit and lockfile).
- FastAPI + Pydantic for the HTTP contract.
- Pandas for deterministic ingestion, validation and metrics.
- AI Data Science Team as an optional analysis adapter, not a mandatory runtime dependency until proven compatible.
- SQLite for pilot run metadata/results only, if persistence is needed; never share ICS/OpenPost databases.
- `uv` with a committed lockfile; Docker image pinned by digest for deployment.
- Automated tests in CI; no secrets in repository or build logs.

The owner must not be required to install Python or run a local server. Local developer commands may exist for maintainers, but the target user experience remains browser-only.

## 5. Data flow

1. An authorized affiliate/platform report is exported manually by the owner or an authorized operator.
2. ICS identifies the report type, source, capture time and the specific pilot purpose.
3. ICS sends a CSV file and metadata to the private service API.
4. The service validates file type, size, row count, schema, currency, dates and numeric ranges.
5. Deterministic Pandas calculations produce metrics and data-quality findings.
6. Optional AI Data Science Team analysis runs only after the isolated-worker gate passes; it receives a minimized dataset and cannot access external systems.
7. The service returns a structured report with metric definitions, provenance, missing data and limitations.
8. ICS stores the approved observations/recommendations and links them to the original source/evidence.
9. The owner reviews the result and decides whether to change a product shortlist, content angle or experiment.
10. Only sanitized, owner-approved portfolio indicators may later be shared with PIA.

## 6. Initial dataset contracts

CSV only for the first iteration. Do not assume every marketplace exports every field; missing values must remain UNKNOWN, not be inferred.

### A. Product snapshot

Required/optional columns:

- `product_ref`: opaque ICS-local identifier; required.
- `marketplace`: Shopee, TikTok Shop, Mercado Livre, Amazon or OTHER; required.
- `category`: optional category.
- `public_listing_url`: public product URL only; no private tracking credentials.
- `observed_price_brl`: decimal BRL price; nullable.
- `commission_rate`: decimal fraction (for example 0.08 for 8%); nullable.
- `commission_source`: source/panel reference; nullable.
- `eligibility_status`: eligible, ineligible, pending or unknown.
- `observed_at`: timestamp with timezone.
- `source_ref`: report or evidence reference.

### B. Content performance

- `content_ref`: opaque ICS-local identifier; required.
- `platform`: channel identifier; required.
- `product_ref`: optional link to the product snapshot.
- `published_at`: timestamp with timezone; nullable.
- `views`, `reach`, `clicks`: non-negative integers; nullable when unavailable.
- `avg_watch_seconds`, `completion_rate`: optional platform metrics; nullable.
- `captured_at`, `source_ref`: required provenance.

### C. Affiliate outcomes

- `report_ref`, `marketplace`, `captured_at`, `source_ref`: required.
- `product_ref`, `content_ref`: optional opaque references; only join when the source supports the mapping.
- `clicks`, `attributed_orders`, `approved_orders`, `cancelled_orders`: non-negative integers; nullable if not supplied.
- `commission_pending_brl`, `commission_approved_brl`, `commission_paid_brl`: decimal BRL amounts; nullable.
- Never collapse pending, approved and paid commissions into one revenue field.

No buyer-level data, personal identifiers, private messages, passwords, access tokens, identity documents or social account secrets may enter these datasets.

## 7. Metric definitions

All financial calculations use decimal arithmetic and explicit BRL rounding.

- CTR = clicks / views, only when both values are available and views > 0.
- Click-to-order rate = attributed orders / clicks, only when clicks > 0 and attribution definitions are known.
- Order approval rate = approved orders / attributed orders, only when attributed orders > 0.
- Approved commission per click = approved commission / clicks, only when clicks > 0.
- Pending, approved and paid commissions are separate measures.
- Missing or zero denominators produce null/UNKNOWN with a reason, never a fabricated zero rate.
- Do not compare platforms unless time windows, metric definitions and attribution rules are comparable.
- Views and likes are attention indicators, not sales.
- Profit/margin is not reported until actual fees, refunds, taxes, direct costs and owner time are available.

The existing ICS Product Scorecard remains authoritative for product selection. The pilot may identify missing evidence and summarize trade-offs; it must not invent weights or automatically select products.

## 8. API contract — proposed v1

- `GET /health`: liveness only; no sensitive configuration.
- `POST /v1/analysis-runs`: authenticated multipart CSV upload plus dataset type, schema version, source reference and capture timestamp. Enforce idempotency key, size and row limits.
- `GET /v1/analysis-runs/{run_id}`: return status, validated metrics, data-quality findings and traceable insights.
- No arbitrary file-path endpoint, SQL endpoint, shell endpoint, external marketplace connector or write-back endpoint.
- Response schema must include `run_id`, `schema_version`, `source_ref`, `source_hash`, `captured_at`, `metric_definitions`, `metrics`, `data_quality`, `insights`, `unknowns`, `limitations` and `engine_versions`.
- Authenticate service-to-service calls; TLS in deployed environments; keep service token in the host secret store, not in ICS source code.

## 9. Isolation and security

The upstream `run_code_sandboxed_subprocess` executes generated Python code in a subprocess with restricted builtins/import checks and a network-blocking shim. Its memory cap is best-effort and POSIX-only; this is not a robust security boundary.

Any agent-generated code must run only in a separate ephemeral worker container with:

- non-root user;
- no network egress;
- read-only root filesystem and a bounded temporary directory;
- CPU, memory, process-count and wall-clock limits enforced by the container runtime;
- no environment secrets, API keys, cloud credentials or production database mounts;
- no access to ICS, OpenPost or other venture networks;
- strict input/output size limits;
- destroyed container and temporary files after each run.

Additional controls:

- CSV only; reject pickle, executable formats, archives and unsupported MIME types.
- Never pass user-controlled file paths to upstream tools.
- Do not expose SQLDatabaseAgent in v1.
- Treat all cell values, descriptions, comments and source text as untrusted data; test prompt injection.
- Sanitize logs; never log raw reports or tokens.
- Keep raw uploads ephemeral and delete them after processing. Retain only run metadata, source hash, validation findings and owner-approved aggregates for a short, documented pilot window.
- Enforce request authentication, rate/size limits, CORS allowlist and schema validation.
- No cross-venture access. PIA receives only approved sanitized summaries after its own security gate.

## 10. Cost and model policy

- Incremental cash budget is R$ 0.
- No paid LLM API, paid data provider, paid hosting, ads or subscription.
- Deterministic analytics must work without an LLM.
- Agent mode remains disabled unless a genuinely zero-incremental-cost inference option is available and approved. Do not treat a trial, promotional credit or free tier as permanent.
- Set explicit timeouts, retries, concurrency and model-call limits; stop at the limit.
- If the agent stage cannot run at zero cost, report it BLOCKED and continue deterministic analysis. Do not substitute an unapproved paid provider.

## 11. Delivery phases

| Phase | Work | Exit artifact |
|---|---|---|
| P0 — due diligence | Pin upstream commit; review license/dependencies; document threat model | Dependency and security decision |
| P1 — contract | Define CSV schemas, fixtures and OpenAPI contract | Versioned API/data contract |
| P2 — deterministic service | Build CSV validation, metrics, provenance and report schema | Passing deterministic tests |
| P3 — agent experiment | Run selected upstream agents on synthetic fixtures in isolated worker | Agent-vs-baseline evaluation |
| P4 — ICS adapter | Implement ICS API adapter after service contract is stable | End-to-end contract test; no direct DB |
| P5 — controlled data | Import one authorized report from one approved affiliate program | Reconciled report with provenance |
| P6 — commercial review | Observe Affiliate Pilot 001 and review insights with owner | Continue / revise / stop decision |

Do not start P4 before P1–P3 gates pass. Do not deploy before free capacity and security are verified.

## 12. Non-goals

- No public SaaS or multi-tenant service.
- No autonomous product selection or pricing.
- No automated publishing, messaging, purchasing or advertising.
- No scraping or bypassing marketplace/platform controls.
- No raw data sharing with PIA/Biblr.
- No model training, fine-tuning or predictive sales claims in this pilot.
- No changes to the approved ICS MVP 001 acceptance scope without a separate owner decision.
