# HANDOFF — Data Intelligence Pilot 001

**Owner:** Mayerikson  
**Beneficiary:** Intelligence Commerce Studio (ICS)  
**Status:** PLANNED — decision approved; implementation NOT STARTED  
**Integration model:** isolated Python service via versioned API  
**Budget:** R$ 0 incremental  
**Proposed service repository:** `Mayerikson/ics-data-intelligence-service` (not created)  
**Current documentation branch:** `docs/ics-data-intelligence-pilot-001`

## 1. Mission for the receiving AI

Evaluate selected AI Data Science Team capabilities for ICS Affiliate Pilot 001 without changing the approved MVP 001 scope, introducing Python dependencies into the TypeScript workspace or creating unapproved costs.

The source of truth is this repository. Do not rely on chat history.

## 2. Read first

1. `README.md`
2. `PROJECT-STATUS.md`
3. `HANDOFF.md`
4. `docs/MVP-001-SCOPE.md`
5. `docs/architecture-decisions/ADR-001-internal-first-saas-ready.md`
6. `docs/architecture-decisions/ADR-002-data-intelligence-pilot-001.md`
7. `experiments/data-intelligence-pilot-001/TECHNICAL-PLAN.md`
8. `experiments/data-intelligence-pilot-001/VALIDATION-PLAN.md`
9. `docs/padroes/AI-GOVERNANCE.md`
10. `docs/padroes/SECURITY-STANDARD.md`
11. `docs/padroes/EVALUATION-STANDARD.md`
12. `experiments/affiliate-pilot-001/README.md`
13. `experiments/affiliate-pilot-001/PRODUCT-SCORECARD.md`
14. `experiments/affiliate-pilot-001/EXECUTION-PLAN.md`

Fetch current main, open PRs and issues before work. Reconcile any stale handoff data.

## 3. Approved decisions and constraints

- Pilot only; ICS is the first and only beneficiary.
- Isolated service, separate repository and API integration.
- Proposed repository: `Mayerikson/ics-data-intelligence-service`; do not assume it exists.
- Python 3.11 baseline, FastAPI, Pandas, Pydantic, `uv` lockfile and Docker are the proposed stack; confirm compatibility before implementation.
- AI Data Science Team is MIT but Beta (inspected source version `0.0.0.9017`); pin a reviewed commit and dependencies.
- The Awesome repository is a reference catalog only.
- R$ 0 incremental; no paid model, API, hosting, tool, subscription, advertising or sample purchase.
- Owner remains browser-only; no required local installation.
- Manual CSV import from authorized sources first; no scraping.
- Deterministic metrics are authoritative. AI-generated insights are advisory.
- Human approval remains mandatory for external actions.
- No raw ICS data to PIA or Biblr. PIA receives only owner-approved sanitized summaries after its own S1 security/authorization gate.
- Do not modify OpenPost, access its database, or combine its deployment with this service.
- No change to ICS MVP 001 acceptance scope without a separate owner decision.

## 4. Work allocation

### Service implementation AI — new repository only
1. Create the isolated service repository after this documentation PR is accepted.
2. Pin the upstream AI Data Science Team commit and record the MIT notice.
3. Build synthetic CSV fixtures and schema validation first.
4. Implement deterministic Pandas metrics and versioned FastAPI contract.
5. Add AI Data Science Team as an optional, feature-flagged experiment.
6. Execute agent-generated code only in an ephemeral, network-disabled container. Do not rely on the upstream subprocess sandbox alone.
7. Add tests, SBOM/dependency scan, OpenAPI and deployment notes.
8. Do not connect to ICS/OpenPost databases or add platform credentials.

### ICS integration AI — this repository
1. Do not add Python, LangChain or AI Data Science Team dependencies to the ICS Node/TypeScript workspace.
2. Wait for the service API contract and security gate.
3. Define a narrow adapter and contract tests.
4. Import only owner-authorized CSV reports.
5. Store evidence/provenance and observations; keep product scorecard and approvals under ICS control.
6. Keep ICS functional if the service is offline.
7. Do not auto-select products, publish content or change commercial records.

### PIA oversight AI — PIA repository
1. Read the oversight handoff in `docs/portfolio/ICS-DATA-INTELLIGENCE-PILOT-OVERSIGHT.md`.
2. Track status, budget, blockers and owner-approved aggregate outcomes only.
3. Do not connect to ICS, receive raw exports or implement a connector before PIA S1 identity/authorization gates.
4. Do not change ICS priorities or close its issues.

### AVC coordination AI — AI Venture Powerhouse
1. Record the institutional decision and source provenance.
2. Coordinate milestones and exceptions.
3. Do not grant new service permissions or enable cross-venture access.
4. Require explicit owner approval for paid resources, public deployment, external actions or scope changes.

### Biblr
No work is assigned to Biblr in this pilot.

## 5. Required artifacts before implementation is accepted

- Independent service repository with README, threat model, API contract, dependency lock and license notices.
- Synthetic fixtures and golden metric tests.
- Container isolation tests and security report.
- API contract tests and ICS adapter contract tests.
- Cost statement proving R$ 0 incremental spend.
- Demo report that identifies source, capture time, unknowns and limitations.
- Owner's GO / REVISE / STOP decision.

## 6. Current verified state

- Documentation plan and validation criteria are being prepared in this branch.
- No service repository has been created.
- No Python service or API exists for this pilot.
- No data has been imported.
- No marketplace, social account or affiliate API is connected.
- No deployment or agent execution has occurred.
- No revenue uplift or profitability has been demonstrated.

## 7. Next single action

After this documentation PR is reviewed/merged, create the isolated service repository and implement P1: synthetic fixtures, CSV schemas and deterministic metric contract. Do not start the ICS adapter before the service contract and security gates pass.

Every receiving AI must update this handoff with exact commit SHA, PR, tests, deployment status, blockers and explicit work not done. Never include secrets.
