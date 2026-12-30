# ADR-002 — Isolated Data Intelligence Pilot 001

- **Status:** Accepted by owner — 2026-12-10
- **Decision owner:** Mayerikson
- **Scope:** ICS Affiliate Pilot 001; analytics capability only
- **Implementation status:** Planned; no service, connector or deployment exists
- **Budget:** R$ 0 incremental

## Context

ICS MVP 001 is an internal-first TypeScript application with an approved affiliate workflow. The first commercial experiment needs better analysis of authorized product, content and affiliate performance data, without introducing Python dependencies into the ICS application or expanding the MVP into an unbounded agent platform.

The upstream `business-science/ai-data-science-team` repository provides a Python library of data-science agents and a Streamlit application. Its README identifies the project as Beta; the inspected source version is `0.0.0.9017`. Its license is MIT. The project uses LangChain/LangGraph and includes code-generating agents whose output is executed in a subprocess. This is a useful experimental reference, not a production security boundary.

The `awesome-generative-ai-data-scientist` repository is a curated resource list, not an application or dependency.

## Decision

1. Run a **bounded pilot**, initially focused only on ICS Affiliate Pilot 001.
2. Keep the data-intelligence capability in a **separate Python service and repository**, provisionally named `Mayerikson/ics-data-intelligence-service`. This repository is proposed, not yet created.
3. Keep the ICS application as the system of record for product scorecards, content assets, approvals and commercial outcomes. Integrate only through a versioned, authenticated API adapter.
4. Use AI Data Science Team selectively for experimental data loading/inspection, exploratory analysis, data-wrangling suggestions and visualization. Evaluate the exact upstream commit before pinning it; do not depend on an unpinned moving branch.
5. Keep deterministic Pandas calculations as the source of truth for all financial and funnel metrics. Agent output may explain or suggest; it may not invent, overwrite or approve metrics.
6. Do not deploy the Streamlit AI Pipeline Studio as the ICS user interface. Do not adopt H2O/MLflow, model training, the SQL execution agent, broad marketplace connectors or the full upstream application in this pilot.
7. Treat the Awesome list as a research index only. Do not install or copy resources from it without separate license, security, maintenance and value review.
8. Start with synthetic fixtures, then manually imported CSV exports from an authorized affiliate/platform dashboard. No scraping or platform-control bypass.
9. Keep LLM analysis optional and disabled by default. If a compliant zero-incremental-cost inference option is unavailable, continue deterministic analysis and mark the agent stage BLOCKED; do not incur paid API, hosting or subscription charges.
10. Preserve human approval for product selection, external publication, messaging, account changes, purchases and spending. The service has no external-action tools.

## Target boundary

- ICS ↔ Data Intelligence Service: HTTPS, versioned JSON API, service authentication and explicit request/response schemas.
- The service has its own repository, container, process, environment, database/storage and release lifecycle.
- The service receives only an explicitly uploaded, schema-validated dataset or approved aggregate payload. It never connects directly to the ICS or OpenPost database.
- PIA may receive only owner-approved, sanitized portfolio summaries after its own authentication/authorization gate is implemented. No raw ICS affiliate exports are shared.
- Biblr is not in scope.

## Security and data constraints

- The upstream subprocess sandbox is not accepted as the sole isolation control. It uses restricted builtins/import checks and a network shim; resource limits are best-effort and POSIX-only. The pilot worker must run in an ephemeral, non-root container with network egress disabled, read-only filesystem, bounded CPU/memory/time, temporary storage and no secrets or production database mounts.
- Do not expose path-based file loading, arbitrary SQL, pickle, generated-code execution or arbitrary tools through the API.
- Initial ingestion is CSV only, with file-size/row limits and strict schema validation. Reject unsupported formats.
- Exclude customer names, email addresses, addresses, buyer IDs, private messages, identity documents, credentials and tokens.
- Keep affiliate tracking credentials/secret tokens outside analytics payloads. Use opaque local product/content references.
- Delete raw upload data after processing. Retain only run metadata, source hash, validation results and approved aggregates for the pilot retention window.
- Any uncertainty about source rights, platform terms, privacy or data classification blocks ingestion.

## Consequences

- The ICS TypeScript workspace and OpenPost boundary remain unchanged.
- Python/LangChain dependency risk is contained in a separate service.
- The pilot can be stopped or replaced without destabilizing ICS.
- A separate service introduces API, deployment and operational work; it is justified only if the pilot demonstrates measurable decision value.
- No production adoption, additional budget or cross-venture data access is implied by this ADR.

## Sources

- [AI Data Science Team](https://github.com/business-science/ai-data-science-team) — MIT; Beta; inspected source version `0.0.0.9017`.
- [Awesome Generative AI Data Scientist](https://github.com/business-science/awesome-generative-ai-data-scientist) — curated reference list only.
- [ICS MVP 001 scope](../MVP-001-SCOPE.md)
- [ICS AI governance](../padroes/AI-GOVERNANCE.md)
- [ICS security standard](../padroes/SECURITY-STANDARD.md)
- [ICS evaluation standard](../padroes/EVALUATION-STANDARD.md)
