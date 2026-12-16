# Cloud Product Research Workflow — API and Owner Workspace

Status: implemented on the PR branch; CI and hosted staging verification pending.

## Purpose

Expose the existing versioned research engine through the authenticated cloud Owner Workspace. This is an integration layer, not a replacement research engine.

## Owner API

All routes require a valid OIDC bearer token, the configured owner subject, and `ics:research:run`.

| Method | Route | Operation |
|---|---|---|
| POST | `/api/research/requests` | Create an idempotent research brief and DRAFT run. |
| POST | `/api/research/{request_id}/run` | Execute bounded research under the existing provider authorization and quota policy. |
| POST | `/api/research/{request_id}/material` | Import explicitly authorized source material and structured extraction; never labelled online research. |
| GET | `/api/research/{request_id}` | Retrieve the run, source/evidence chain, candidate history and comparisons. |
| POST | `/api/research/{request_id}/review` | Record an owner review against a candidate version. |
| POST | `/api/research/{request_id}/reject` | Record an explicit owner rejection. |
| POST | `/api/research/{request_id}/promote` | Promote only after explicit owner approval and existing promotion invariants. |

## Owner Workspace

The Product Discovery panel creates a brief from the requested need, category, audience, segment, BRL price range and selected marketplaces. It runs the research request and renders the actual state, source references, evidence count and candidate comparison summary. It does not fabricate results when research is blocked.

## Guardrails retained

- External search and inference remain blocked unless the existing settings, authorization flags, credentials and quotas permit them.
- Search snippets are not confirmations of price, commission or availability.
- Extracted observations remain unverified until an owner checks source material.
- Evidence quotes must match the captured source text; source URL, observation time, validity, conflict and version/hash chain are preserved.
- UNKNOWN remains UNKNOWN. A missing field cannot be inferred from the briefing or a legacy commercial score.
- Promotion remains explicit and evidence-bound; no automatic product approval, affiliate-link creation, publication, message, purchase or financial action is performed.
- The research import endpoint accepts a maximum request body of 2.8 MB; source-level text and candidate limits remain enforced by the research contracts.

## Verification still required

- Run the Python cloud HTTP boundary and Owner Workspace contract suites.
- Run browser JavaScript syntax validation and the complete offline homologation workflows on the exact code SHA.
- Test the complete request/review/promotion UI against synthetic Store data.
- Hosted OIDC/HTTPS/PostgreSQL, restart persistence, backup/restore and independent human review remain separate release gates.
