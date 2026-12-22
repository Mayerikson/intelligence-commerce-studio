# Marketplace Extensibility 001 — 2026-12-22

Status: proposed implementation plan; no runtime changes. Owner requested SHEIN and ability to add other commerce programs. Issue #51; preserve existing pilot scope and R$0 incremental budget.

## Observed baseline
`studio/providers.py` defines static MARKETPLACES (Amazon, Mercado Livre, Shopee, TikTok Shop) and rejects unknown programs/hosts. `research/contracts.py` uses marketplace_url. Existing eligibility matrix dated 2026-12-17 covers four programs; SHEIN absent from main registry and roadmap inspected. PR search for SHEIN returned no matches, not proof of absence from all history. Reuse existing provider authorization, versioned voice registry patterns, research/evidence, Product Intelligence, scoring, profitability and shortlist. PR #188 Trends is discovery-only; #194 SIRO remains future; #200 Mercado Livre opportunity capture is not activation.

## Proposed design
One canonical versioned marketplace registry, stable program ID separate from display name, region and program type. Preserve existing names/URLs and historical records. Owner-scoped configuration with audit history; explicit capabilities manual intake, discovery, catalog, affiliate links, results import; default deny for network and commercial approval. Separate platform configuration from account eligibility and source grants. SHEIN candidate initially UNVERIFIED, no assumed domains, rates, API or approval. New entries can be recorded without a new connector; actual network adapters require separate reviewed code. Do not permit arbitrary URL fetching or bypass existing host allowlists. No secrets in registry. Manual evidence and rights gates remain mandatory.

## Sequence and acceptance
1. Inventory all hardcoded marketplace dependencies across UI, persistence, import, research, evidence, results and tests; identify migration and compatibility requirements before runtime patch.
2. Implement versioned registry with four legacy entries, candidate onboarding, owner isolation and default deny. Tests: legacy URL behavior unchanged; unknown hosts rejected; duplicate IDs and cross-owner mutation rejected; unverified candidate cannot activate network or approve offers; historical evidence remains readable.
3. Expose owner UI/API for candidate registration, validation state and capabilities; no credentials in responses/logs; explicit approval for changes; rollback/version history.
4. Research official SHEIN Brazil affiliate terms, eligibility, attribution, commissions, rights and access/cost; unknowns explicit. Do not activate or claim eligibility without account evidence.
5. Verify integration with existing profitability and shortlist; no duplicate scoring engine; test negative/unknown net contribution and product/offer deduplication before deciding ranking changes.
6. Run exact-head regression CI, document results and update handoff. No live API, publishing or paid resources in this plan.

## Checkpoint
Static initial registry/PR audit complete; full dependency inventory, official SHEIN diligence, implementation and tests pending. This plan does not modify AVP governance or expand the first commercial pilot beyond one eligible program/channel.
