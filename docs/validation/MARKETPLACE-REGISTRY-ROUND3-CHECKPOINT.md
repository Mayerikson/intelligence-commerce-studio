# Marketplace registry round 3 checkpoint

2026-12-22. PR #202. Scope: fail-closed candidate registration and hypothetical conditional commission comparison.

## Implemented
Candidate registry, canonical Store persistence, owner API, owner panel, explicit research marketplace mapping, conditional rule matching, immutable evidence linkage, offer-version-bound comparison, evidence picker, targeted SQLite/HTTP/PostgreSQL/static UI tests.

## Remaining legacy dependencies
- providers.py: active marketplace and host allowlists; preserve as authorization boundary.
- service.py: existing affiliate link and destination validation.
- research/contracts.py and workflow.py: explicit Amazon/Mercado Livre research policy; no fallback to arbitrary host.
- product_evidence_ledger.py: hardcoded official source host allowlists; retain for current pilot, future adapters require separate verified policy.
- ui.py and web/owner.html: legacy research checkboxes and channel rules; candidate registration does not grant research capability.
- product_evidence_gate.py and xlsx_import.py: no literal marketplace matches in inspected files; this is not proof of absence of indirect coupling.

## Acceptance status
593c72b six CI checks passed; afeaff7 five passed at last recorded inspection. a31fb21 six running at inspection. New PostgreSQL candidate test and static UI tests require exact-head results. Live browser/OIDC and hosted restore are not proven; see MARKETPLACE-OIDC-ACCEPTANCE.md and cloud-only contract.

## Scope boundaries
No activation of SHEIN or any new marketplace, no live API, no verified rates, no ranking mutation, no paid resource, no merge. Conditional scenarios remain ranking-ineligible. Existing same-product contribution comparison is reused. Future adapter activation, verified cross-product financial ranking, pagination and hosted deployment are separate gates, not silently included in this foundation.

## Next
Review exact-head CI and failures, inspect final diff, reconcile PR description and acceptance checklist. Do not label production ready.
