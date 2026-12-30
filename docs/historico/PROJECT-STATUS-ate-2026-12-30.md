# CHECKPOINT — 2026-12-29 BRT — FD-020, integridade histórica

ICS-AFFILIATE-001 temporariamente autorizada pela [AVP #142](https://github.com/Mayerikson/ai-venture-powerhouse/pull/142) até 30/12 00:00 BRT exclusivo, R$0. Correção de vínculo histórico publicação→versão de conteúdo→oferta/link preparada nesta PR; 316 testes focados PASS, CI/merge/aceite ainda pendentes. Não confundir demonstração sintética com operação. Nicho aprovado em 24/12, dez candidatos HOLD, nenhum produto ou canal homologado, nenhuma receita positiva comprovada. O acesso público não confirmou os três ASINs; nenhuma nova coleta foi ativada. Detalhes, evidências, limites e stop em [HANDOFF.md](../../HANDOFF.md).

---

# CHECKPOINT — 2026-12-24 BRT — C1: resultados comerciais confiáveis

ICS-AFFILIATE-001 retomada pela [AVP #75](https://github.com/Mayerikson/ai-venture-powerhouse/pull/75). Detalhes, limites e próxima ação em [HANDOFF.md](../../HANDOFF.md). Resultado real importado: nenhum. Receita comprovada: R$ 0. Nicho, produto e canal: não aprovados.

---

# EXECUTION CHECKPOINT — 2026-12-17 BRT — PR #188 MERGED

**Current main:** `892f5b7b712d028b889ea31a1309fda18b38f2f6`. The existing 15-day ICS-AFFILIATE-001 delivery continues; no restart or scope expansion. Incremental budget remains R$ 0. Readiness review remains 2027-01-02.

## Verified engineering update
- PR #188, `feat(market-intelligence): add gated Mercado Livre Trends connector`, was squash-merged as `892f5b7b712d028b889ea31a1309fda18b38f2f6`.
- Exact source HEAD `0b0b53b5d4834fbdf2499096735cdf206a880974`: Market Intelligence Pilot workflow SUCCESS (Linux and Windows); complete MVP offline homologation SUCCESS (Linux and Windows).
- Full Linux and Windows jobs passed the complete suite without platform exclusions, cross-process commercial runtime restart/backup/restore, research discovery/review/promotion/restart/restore, and Streamlit loopback smoke without operator token.
- The Windows SQLite test cleanup fix is included: Store closes in `finally` before TemporaryDirectory cleanup.
- Connector is read-only discovery only. It converts official Mercado Livre Trends keywords into existing `market_signal.v1` records marked UNVERIFIED. It does not fetch product prices, stock, sellers, commission or sales.
- Fail-closed activation requires explicit external research authorization, account authorization, zero-cost confirmation, a valid owner-authorized OAuth token and Business Metrics permission. No live API call, OAuth registration, credential, paid request or account connection occurred. Source state remains BLOCKED_NOT_ACTIVATED.
- PR #190 was closed to avoid duplicate implementation; its test fix was applied directly to PR #188's feature branch before successful exact-head CI.

## Current commercial gates — unchanged
1. Issue #6: finish weighted niche comparison using comparable platform-native demand, SKU-level commissions and competitor evidence; owner approval remains required.
2. Issue #7: reconfirm current account/program status, payout and one eligible channel in authenticated dashboards; public terms alone are insufficient.
3. Issue #8: only after #6/#7, create a fresh ten-product shortlist with SKU-specific evidence and at least three viable candidates.
4. Reuse existing Content Engine for original content after product approval and commercial voice/media-rights clearance.
5. Keep OpenPost draft-only until zero-cost hosting, security, persistence, recovery and integration are proven; manual publishing remains fallback.
6. Use hardened results import and distinguish clicks, attributed orders, approved/cancelled orders and pending/approved/paid commissions.

The six WhatsApp entries remain historical test fixtures and are not commercial candidates. Existing Product Intelligence, Market Intelligence, Content Engine, Voice Governance and draft integration must not be rebuilt.

## Next single action
Continue closing Issues #6 and #7 with owner-authorized account-native evidence. Do not invent missing commission, eligibility, product demand or account status. Then proceed to Issue #8.

## Guardrails
R$ 0 incremental budget. No paid services, scraping, purchases, financial transactions, account changes, autonomous publication or deployment. SIRO remains FUTURE / POST-MVP / P2 in Issue #189.

---

# EXECUTION CHECKPOINT — 2026-12-17 BRT — PR #185 MERGED

**Current main:** `63f606eee6d88df1aec2e3acf6ab639d8cdda85d`. The approved 15-day delivery is continuing from its existing advanced state; it is not restarting. Incremental budget remains R$ 0 and operational readiness review remains 2027-01-02.

## Verified engineering update
- PR #185, `fix(commerce): harden affiliate results import integrity`, was squash-merged as `63f606eee6d88df1aec2e3acf6ab639d8cdda85d`.
- Exact-head validation on `cc9b083cf91d660caac39a775031f582b136f003`: Studio Linux/Windows, complete baseline/integration Linux/Windows, and PostgreSQL contract — 5/5 SUCCESS.
- Results import now canonicalizes report/row identifiers before hashing and persistence, rejects duplicate source-row identities within a batch before writing, preserves nullable metrics as UNKNOWN, requires bounded native-origin evidence when origin is asserted, and preserves conflict/idempotency behavior.
- Scope was limited to import integrity. No deployment, publication, connected account, credential, billing, purchase, or financial action occurred.

## Current commercial gates — unchanged
1. Issue #6: finalize niche comparison only after the missing account-native commission examples and comparable platform-native evidence are available; obtain owner niche approval.
2. Issue #7: reconfirm one actually usable affiliate program and one eligible public social channel in the authenticated dashboards.
3. Issue #8: create a fresh ten-product shortlist only after the niche/program gate; require SKU-specific evidence and at least three viable candidates.
4. Reuse the implemented Content Engine for the first approved original package; resolve commercial voice/asset rights before commercial generation.
5. Keep OpenPost draft-only until zero-cost hosting, security, persistence, recovery and integration gates are proven; manual publishing remains the fallback.
6. Use the hardened results import for authorized reports and keep attribution as reported_only unless independently evidenced.

The six WhatsApp entries remain historical demo/test fixtures and are not commercial candidates. Existing Product Intelligence, Market Intelligence, Content Engine, Voice Governance and draft integration must not be rebuilt.

---

# EXECUTION CORRECTION — 2026-12-17 BRT — PR #182 MERGED

**This checkpoint supersedes every earlier statement below that describes ML01–ML04 and AMZ01–AMZ02 as six active commercial offers awaiting owner evidence.** The owner clarified that these six entries were WhatsApp demo/test fixtures, not the real commercial shortlist. PR #182 merged as `86efa0773d17a2369cba509de7a2e7d0b245162b` and corrected the affiliate-pilot README, evidence intake and runbook.

## Current commercial truth
- The six historical WhatsApp fixture records and their JSON, original URLs, workbook hash and source-row provenance are preserved unchanged for regression/traceability. They are not active offers, are not awaiting commercial validation, and do not count toward Issue #8's ten-product shortlist.
- Fresh commercial work starts at Issue #6 (niche comparison and owner approval), then Issue #7 (account/program/channel eligibility), then Issue #8 (new real-product shortlist using the existing Product Scorecard).
- Public research baseline: home/kitchen/organization remains a provisional operational hypothesis; beauty/personal care is a close challenger; simple technology has higher compatibility/warranty/obsolescence friction. No weighted winner is defensible while actual SKU-level commission, authenticated account eligibility, platform-native demand and comparable competitor evidence are unknown.
- The four-program public eligibility matrix is documented in `docs/integracoes/affiliate-program-eligibility-matrix-2026-12-17.md`. Public terms do not prove the operator's account approval or a specific SKU's commissionability. Owner-reported Mercado Livre/Amazon approval must be reconfirmed in their dashboards; Shopee/TikTok remain unverified.
- Existing Product Intelligence, Market Intelligence, Content Engine, Voice Governance and OpenPost draft-only integration are implemented to their documented boundaries. Do not rebuild them. No live OpenPost deployment, connected social account, public publication, paid commission or production voice generation is proven.

## Current P0 path
1. Complete the comparable niche decision and owner approval in Issue #6.
2. Reconfirm one usable affiliate program and one eligible public social channel in Issue #7.
3. Create a fresh ten-product shortlist in Issue #8; require current SKU-specific evidence and at least three viable candidates.
4. Produce original, rights-cleared content in Issue #9 after product approval.
5. Validate OpenPost only as a draft-only layer under Issue #12; retain manual publishing as fallback.
6. Reconcile marketplace results and commissions under Issue #10; start the 14-day measurement clock only after the first approved publication.
7. Complete the private end-to-end MVP vertical slice and 2027-01-02 readiness review under Issues #13 and #51.

## Operating invariants
- Incremental budget remains R$ 0. No paid hosting, tools, APIs, ads, purchases, account changes or financial transactions.
- No scraping, guessed redirects, inferred commission, assumed eligibility, unlicensed media, fabricated product claims or autonomous public posting.
- Human approval remains mandatory for niche, product, content and any external publication.
- Do not claim sales, earnings, account approvals, hosted readiness or live integration without source evidence.

---

# EXECUTION CHECKPOINT — 2026-12-17 BRT — PR #179 and #180 merged

**Canonical P0:** [Issue #51 — ICS-AFFILIATE-001](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). No restart of the 15-day plan. Budget remains R$ 0; readiness review remains 2027-01-02.

## Verified mainline updates
- PR #179 merged as `f178fb6f45ac3f9ebdb764284c3fdb99a6770bdf`. It reconciles the root status/handoff with the 2026-12-17 audit and confirms the previously implemented modules and actual P0 path.
- PR #180 merged as `3ca510e1ba789ffe8c9ce69327f02c66daf209ff`. It adds `docs/integracoes/affiliate-program-eligibility-matrix-2026-12-17.md`, a source-linked public-policy matrix for Mercado Livre, Amazon, Shopee and TikTok Shop.
- PR #180 is documentation-only under `docs/`; no runtime code, credentials, accounts, provider, billing, hosting or publication changed.
- The matrix distinguishes Mercado Livre affiliate links from its separate Creator campaigns; records Amazon's published 13% Beauty/Personal Care and 8% Home/Kitchen/common Technology rates, subject to qualified purchases; records Shopee onboarding and terms; and records TikTok Shop Brazil's 1,000-follower creator threshold and identity-verification requirement.
- Account states are not independently verified: prior owner-reported approval for Mercado Livre and Amazon must be reconfirmed in the authenticated dashboards. Shopee and TikTok attempts remain unresolved. No credentials or account access were used.

## Issue #6 — niche comparison
- PR #175's public evidence refresh remains the current research baseline.
- Home/Kitchen/Organization remains a provisional operational hypothesis; Beauty/Personal Care is a close challenger; simple Technology has higher compatibility/warranty/obsolescence friction.
- No weighted numeric winner is assigned: actual SKU commissions, account/channel eligibility, platform-native demand and a comparable competitor sample remain missing. Do not manufacture scores.
- Next evidence needed: current commission and eligible-product examples from the owner's approved Mercado Livre/Amazon dashboards, plus dated candidate SKU and competitor observations.

## Issue #7 — program eligibility
- Public-policy research matrix is merged in PR #180.
- Issue #7 is **partially evidenced, not complete** until current account approval, payout setup, declared/public channel eligibility and actual program dashboard conditions are reconfirmed.
- Pilot should choose one program and one social channel only after comparing real SKU-level rates. "Up to 16%" for Mercado Livre is not a guaranteed rate. Amazon category rates are not proof that a specific ASIN qualifies. Shopee/TikTok remain expansion candidates until account approval is evidenced.

## Next P0 action
1. Reconfirm the owner's Mercado Livre and Amazon account status and current commission examples in their dashboards (no credentials or sensitive documents in GitHub).
2. Use those actual data to finish the niche scorecard and obtain owner niche approval under Issue #6.
3. Then create a fresh, real shortlist under Issue #8; do not reuse the six WhatsApp demo fixtures as commercial products.

## Guardrails
No paid provider, trial conversion, billing change, hosting provisioning, purchases, financial transactions, account changes or publication. No scraping, guessed commission, assumed account eligibility or automatic catalog promotion. Preserve the existing Content Engine, Product Intelligence, Market Intelligence, voice governance and OpenPost draft integration; do not rebuild them.

---

# AUDIT CHECKPOINT — 2026-12-17 BRT — current mainline and 15-day delivery

**This checkpoint supersedes earlier status summaries below.** Canonical P0 remains [Issue #51 — ICS-AFFILIATE-001](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Delivery window: 2026-12-16 through 2026-12-30. Readiness review: 2027-01-02. Incremental budget: R$ 0.

## Verified repository state
- Default branch: `main`.
- Current `main` SHA: `af8839213de4c4e35e2cf602b1ae08c9cfbfefb0`; comparison `main...af883921` is identical (0 ahead / 0 behind).
- Latest merge: PR #177, documentation-only multi-account proposal. PR #176 and #175 also merged as documentation/research checkpoints. PR #174 reconciled status after PR #173.
- PR #173 is merged. It integrates the fail-closed nine-field evidence gate and the owner review UI/test coverage previously developed in PR #172. PR #172 was superseded/closed, not separately merged.
- PR #173 exact source-head CI passed on Cloud Container, PostgreSQL Store contract, Market Intelligence offline, and full Linux/Windows baseline/integration. The latest main commit is docs-only PR #177; GitHub returned no separate push workflow for that SHA.
- The six WhatsApp entries were demo/test fixtures, not a real commercial product shortlist. Preserve them for traceability/regression; do not ask the owner to validate them as commercial offers or silently convert them into the pilot shortlist.

## Work already implemented on main — do not repeat
- Product Intelligence: evidence-backed scoring and risk/contribution analysis, source/workbook provenance, Owner Workspace, append-only evidence intake, immutable owner review, field-level evidence gaps, fail-closed commercial gate and cross-source isolation tests (PRs #85, #96, #99, #102, #141, #143, #147–#173).
- Market Intelligence: Store-native signal contract, bounded RSS/Atom parsing, allowlisted ingestion, owner-scoped cloud API/panel, manual import controls and HTTPS source validation (PRs #114–#125).
- Content Engine: content package persistence, quality evaluation, claims/disclosure/rights gates, storyboard integrity, editorial review and narration preflight (PRs #100, #103, #109, #110, #117).
- Voice governance: versioned registry, rights/provenance gates, role assignments, owner cloud API/workspace and side-by-side candidate comparison (PRs #118, #129, #132–#137). This is governance, not production TTS approval or proof of generated audio.
- Distribution: immutable campaign approval snapshot, pinned OpenPost draft client and persisted draft workflow (PRs #104–#106). This is draft-only integration; no live OpenPost deployment, connected social account, public post or autonomous publication is proven.
- Cloud foundation: authenticated container startup, zero-price provider registry, staging blueprint and complete OIDC preflight before database startup (PRs #87, #89, #92, #151). Cloud CI and PostgreSQL contract pass do not prove hosted deployment, live OIDC, provider-managed backups or browser E2E.
- Evidence review: PR #173 is the integrated source of truth; do not rebuild PR #172 independently.

## Current pull-request and branch audit
- Branch inventory returned 172 branches across two pages; many are historical implementation, stacked or documentation branches, not 172 active work items.
- 19 open PRs were found. The only substantial current implementation PR is #140 (P1 deterministic account-scoped task router), still Draft. Its exact HEAD `aae7461db7c950562d8b3616d4a0bced7605bd9a` has four successful workflow runs (PostgreSQL, full Linux/Windows baseline, Cloud Container and Market Intelligence). However, comparison with current main shows 68 commits ahead and 33 behind; its earlier “0 behind” body statement is stale. Do not merge without deliberate rebase/reconciliation and fresh exact-HEAD CI. It is supporting P1 and must not delay Issue #51.
- PR #138 is a one-file ADR-012 proposal, 1 commit ahead / 38 behind current main; documentation-only and deferred.
- PR #80 is a three-file Free Compute Orchestrator proposal, 3 ahead / 108 behind and currently not mergeable; no provisioning is authorized.
- PRs #36–#39 are fully behind current main (0 commits ahead in compare); treat as historical/superseded candidates for later housekeeping, not active work.
- Other old open PRs (#21–#34, #25, #27–#32) are stacked or diverged from current main. Do not merge blindly or spend current P0 time rebasing them; inspect/close as superseded only in a dedicated cleanup pass.

## Actual completion assessment
- Engineering implementation of the 15-day scope: approximately 75–80% (planning estimate, not an acceptance score). Most core modules and safety gates already exist.
- Commercial/operational readiness: approximately 55–65% (planning estimate). Real niche approval, actual program eligibility, real product selection/evidence, production-cleared voice/audio, zero-cost hosted deployment, live draft/publication approval and results/commission reconciliation remain unproven or incomplete.
- The project is not starting over. Existing implementation is the baseline; remaining work is integration, owner evidence/decisions, real workflow acceptance and operational proof.

## Correct remaining P0 sequence
1. Finish niche comparison and owner approval under Issue #6. PR #175 refreshed public evidence, but the weighted scorecard and final niche decision are still pending.
2. Complete actual program eligibility and terms matrix under Issue #7. Do not assume Shopee/TikTok access; start with one program that is actually approved.
3. Build a fresh, owner-approved real product shortlist under Issue #8. The WhatsApp demo fixtures are not the commercial shortlist.
4. Complete the first real ContentPackage under Issue #9 using the existing Content Engine; resolve voice/model rights and human audition before commercial TTS/audio use.
5. Finish OpenPost deployment/security feasibility and the existing draft-only integration under Issue #12. If zero-cost hosted conditions cannot be proven, keep manual publishing as fallback.
6. Complete the first authorized results/commission import and measurement under Issue #10. Separate clicks, attributed orders, approvals/cancellations and pending/approved/paid commissions.
7. Close Issue #13 only after the one-niche, one-program, one-channel vertical slice is demonstrated end-to-end and Issue #51 readiness gates are met.

## Deferred scope
- Hybrid Multi-Account Affiliate Operations is documented in PR #177 and deferred to post-MVP issue #178. No participant profiles, multi-account runtime, 10% fee ledger, family account connections or public SaaS work belongs in the current 15-day critical path.
- Free Compute Orchestrator, ICS↔Biblr integration and broader provider routing remain supporting/future work.

## Guardrails
R$ 0 incremental spend. No paid provider, trial conversion, billing change, hosting provisioning, purchase, financial transaction, credential collection, autonomous publication or production deployment without separate explicit approval. Never weaken evidence, authorization, idempotency, rights or quota controls to pass CI.

---

# Current execution checkpoint — 2026-12-17 BRT — PR #175 merged

**Canonical P0:** [Issue #51 — ICS-AFFILIATE-001](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Incremental budget: R$ 0. Readiness target: 2027-01-02.

## Mainline and research
- Current `main`: `6b43cd51ae2d41aa32ef57ec6bc0b356bc3ed25e`; verified identical to the PR #175 squash merge commit (0 ahead / 0 behind).
- PR #175 merged: refreshed `experiments/affiliate-pilot-001/NICHE-RESEARCH.md` and `docs/padroes/SOURCES-REGISTER.md` with public evidence from TikTok Newsroom, CNDL/SPC Brasil, NIQ Ebit/E-Commerce Brasil and JoomPulse.
- Updated research keeps Home/Kitchen/Organization as a provisional first test; Beauty/Personal Care is a close challenger; simple Technology remains viable but carries greater compatibility/warranty/obsolescence verification.
- No weighted profitability score or validated niche is declared. Affiliate commissions, account eligibility, competitor sample and SKU-level demand remain unverified and require owner dashboards/manual evidence.
- PR #175 was documentation/research only; no runtime code, product records, account settings or operational state changed. No separate post-merge push workflow was returned for the docs-only merge SHA.

## Remaining P0 gates
1. Owner-supplied evidence for the six affiliate offers and actual commission/eligibility data.
2. Owner approval of niche after comparable evidence and SKU-level screening.
3. Zero-cost hosted architecture decision and hosted OIDC/PostgreSQL/backup-restore/browser E2E/teardown proof.
4. Commercial voice/model rights and human audition.
5. OpenPost remains draft-only; results import/reconciliation and readiness report remain pending.

## Guardrails
R$ 0 incremental budget. No paid provider, trial conversion, provisioning, purchase, billing change, financial transaction, autonomous/public publishing, scraping, guessed commissions or automatic catalog promotion. CI/offline evidence does not establish hosted production or commercial readiness.

---

# Current execution checkpoint — 2026-12-17 BRT — PR #173 integrated

**Canonical P0:** [Issue #51 — ICS-AFFILIATE-001](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Incremental budget: R$ 0. Operational readiness target: 2027-01-02.

## Mainline truth
- Current `main` is exactly `395d8aaad0cd4542cfcd5f2d24a53e9e0cf6b9d8`; verified by comparing `main` with the merge commit (identical, 0 ahead / 0 behind).
- PR #173 is CLOSED / MERGED by squash. Merge commit: `395d8aaad0cd4542cfcd5f2d24a53e9e0cf6b9d8`. Source head: `7f97bb5a75115a0790036e864ef0f53f97904acc`.
- PR #172 is CLOSED as superseded, not merged independently. Its owner evidence-review UI capability and regression coverage are included in the PR #173 source head.
- Exact source-head CI for PR #173: Cloud Container, PostgreSQL Store contract, Market Intelligence Pilot offline, and complete MVP offline homologation — all SUCCESS. Linux and Windows full baseline suites passed, including restart/backup/restore, research workflow and Streamlit smoke.
- A separate post-merge `push` workflow run for the squash merge SHA was not returned by GitHub at checkpoint time. Do not describe that as a post-merge CI pass; the validated result is the exact PR source-head matrix.
- GPT is the project's implementation/review maintainer. A second AI/Codex review is not a project prerequisite. CI plus the maintainer's code review and owner authorization are the accepted solo-developer workflow.

## Commercial evidence state
- Canonical intake: `experiments/affiliate-pilot-001/PRODUCT-EVIDENCE-INTAKE-001.json`.
- Six offers remain `UNRESOLVED`: ML01–ML04 and AMZ01–AMZ02. Evidence arrays are empty; identity, variant, resolved listing, price, seller, commission, affiliate eligibility, channel eligibility and media rights remain unknown.
- Preserve the six original affiliate URLs, source rows and workbook SHA-256. Do not resolve short links, scrape, infer product facts or fabricate evidence.
- The nine-field evidence gate is deterministic and fail-closed. VERIFIED evidence is not product approval; candidate creation is not catalog promotion. Promotion remains disabled until explicit owner approval and all applicable evidence conditions pass.
- Real listing and affiliate dashboard evidence requires the owner's authenticated marketplace sessions or official documents/screenshots. Do not request passwords, cookies, tokens or other credentials.

## Remaining P0 gates
1. Capture owner-supplied official evidence for all six offers, recording source URL, observation timestamp, fact and limitation for each field.
2. Complete zero-cost hosting architecture decision: compute, PostgreSQL, OIDC, persistence, backups and recovery. No provider resource provisioning without separately confirmed R$ 0 eligibility and explicit approval.
3. Prove hosted OIDC, PostgreSQL persistence, backup/restore, browser E2E and teardown in an approved no-cost environment.
4. Resolve commercial voice/model rights and human audition; experimental voices remain disabled for commercial use.
5. Keep OpenPost draft-only; complete results import/reconciliation and final operational readiness report.
6. Continue only P0 work under Issue #51; avoid unrelated infrastructure expansion.

## Guardrails
- No paid providers, trial conversion, paid hosting, billing changes, purchases, financial transactions, autonomous publication or production deployment.
- No fabricated commercial facts, unapproved scraping, affiliate DMs or automatic catalog promotion.
- Offline CI success does not establish hosted production readiness, real commercial eligibility or sales.

---

# Current execution checkpoint — 2026-12-17 BRT (Day 2 of 15) — after PR #154

**Canonical delivery:** ICS-AFFILIATE-001, sole P0 delivery tracked by [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Execution window: 2026-12-16 through 2026-12-30; operational readiness target: 2027-01-02; incremental budget: R$ 0.

## Current mainline
- Current `main`: `ea2f971d7562e7a7e9ebe78e7aa20614db843dbd`.
- PR #147 merged: source register and source-level provenance (`ced84e5c943383a167d7daa787dd081c6fb5b441`).
- PR #148 merged: physical XLSX sheet/row provenance (`0147d7078f938d5602f7e62f752a7318264317e0`).
- PR #149 merged: source verification/candidate-reconciliation regression tests (`f30872b8d6a163e43d319fac2911496f2a1de2ff`).
- PR #150 merged: cloud-only and zero-cost hosting documentation (`393db997f3474c3efa358d579366897d0c2b8f23`).
- PR #151 merged: complete OIDC browser-client preflight before PostgreSQL initialization (`6f6c9b9f6ce969bbe445e8780b841abdeb8aef5e`).
- PR #152 merged: current zero-cost provider feasibility and Railway staging-only boundary (`e8314ada9d7cf563d8fc90a98f16013085c35702`). Exact-HEAD four CI lanes passed: Studio Linux/Windows 554/236; full baseline Linux/Windows 554/557; all baseline integration/restart/restore/Streamlit smoke steps passed.
- PR #153 merged: Piper Helena commercial-rights evidence gate (`3430190f07a2511e92ebdaa447011ae68c33d50f`). Exact-HEAD CI: Studio Linux/Windows and complete baseline Linux/Windows, 4/4 PASS. Helena remains experimental-only; no download, synthesis, activation or commercial use.
- PR #154 merged: canonical execution checkpoint reconciled after PR #153 (`ea2f971d7562e7a7e9ebe78e7aa20614db843dbd`). Exact-HEAD Studio Linux/Windows and complete baseline Linux/Windows: 4/4 PASS.
- PR #151 exact-HEAD six checks passed: Studio Linux/Windows 554/236; full baseline Linux/Windows 554/557; PostgreSQL Store contract and cloud container fail-closed smoke passed.
- PR #146 remains closed as superseded by #149. PR #140 remains supporting P1/Draft and must not displace P0.

## Latest engineering and infrastructure state
- Complete browser OIDC client configuration is validated by the same typed contract in `/app-config` and process startup before PostgreSQL runtime construction.
- No production-ready compute + PostgreSQL + OIDC + recovery combination has been accepted at R$ 0.
- Railway Free is the strongest disposable synthetic-staging candidate only: $5 monthly usage credit, no card, up to three services and one 0.5 GB volume, but services/DB sleep after 5–10 minutes and Free has no scheduled backup schedules; backup storage is billable. Staging provisioning requires separate explicit approval.
- Koyeb Free, Cloudflare Python Workers and Cloud Run were assessed and rejected for the current production constraints. Oracle remains declined; Render Free is not production-approved; Neon Free remains a synthetic database candidate only.
- No provider resources have been provisioned; no OIDC account configured; no live hosted deployment or browser E2E proven.

## Voice and commercial-rights status
- Piper Helena remains the initial experimental candidate, not an approved or active voice.
- Its Hugging Face repository declares MIT metadata, but the visible README does not disclose training dataset, dataset license, fine-tuning lineage, speaker consent or commercial voice rights.
- The official Piper commercial-use list does not list Helena; it does list other pt-BR models. The Piper engine's GPL-3.0-or-later license is separate from the voice/model rights.
- Helena remains ineligible until dataset/lineage evidence, author/speaker rights confirmation, exact model/config hashes and human audition are completed. No download or synthesis occurred.

## Source reconciliation
- Six affiliate source references and 17 canonical schedule rows remain unchanged.
- Short URLs are not verified listings. Verification requires direct official marketplace listing evidence recorded by the owner.
- Verification does not create a catalog product. Candidate creation is separate and leaves the candidate unapproved.
- Product identity, price, seller, commission, eligibility and media rights remain UNKNOWN until supported by authorized evidence.

## Remaining P0 gates
1. Owner verification of six real listings and commercial evidence.
2. Decide whether to approve a disposable Railway Free synthetic staging experiment; do not provision without that approval.
3. Select a production-capable zero-cost compute/PostgreSQL/OIDC/recovery combination or keep the application undeployed.
4. Prove hosted OIDC, PostgreSQL persistence, backup/restore, browser E2E and teardown.
5. Obtain commercial voice/model rights and complete human audition; otherwise select a different evidence-cleared voice.
6. Keep OpenPost draft-only; complete results import/reconciliation and final operational readiness report.

## Current planning estimate
- Engineering completion of P0: 80–85% (planning estimate).
- Operational readiness: 60–65% (planning estimate; not a formal acceptance score).
- Day 2 of 15; 13 days remain in the 16–30 December execution window. Readiness target remains 02/01/2027.
- Passing offline tests does not prove production deployment or commercial product validation.

No scraping, guessed commercial facts, publication, DMs, purchases or financial transactions. Incremental spend remains R$ 0.


---

## Mainline updates since the previous checkpoint
- PR #147 merged: Owner Workspace now exposes the campaign source register and source-level provenance. Merge commit: `ced84e5c943383a167d7daa787dd081c6fb5b441`.
- PR #148 merged: physical workbook sheet/row provenance is preserved through import, Store persistence and Owner Workspace. Merge commit / current main: `0147d7078f938d5602f7e62f752a7318264317e0`.
- PR #148 exact-HEAD validation passed all six lanes: Studio Linux 545 tests; Studio Windows 234; complete baseline Linux 545; complete baseline Windows 548; Cloud Container; PostgreSQL Store contract.
- The six selected affiliate URLs and 17 canonical schedule rows remain unchanged. The original `PESQUISA` row remains a reference, not a product offer. The separate simplified six-post plan remains separate.
- Existing owner-facing manual verification and candidate actions are already implemented in the Owner Workspace and backed by owner-scoped API routes. No duplicate UI or service path is being added.

## Current source-reconciliation work
- PR #146 was based on a mainline revision two commits behind current main. Its synthetic tests passed on its tested revision, but its branch is not the current merge candidate.
- A fresh branch based on current main carries those source-verification/candidate-reconciliation tests forward, with no change to real campaign data.
- Tests prove that a short affiliate URL is not a verified listing, verification requires a direct official marketplace URL plus owner-entered observation/fact/limitation, identity verification does not create a product or offer, and candidate creation is a separate unapproved step.
- Re-import after candidate creation must preserve six source records and 17 schedule rows.

## Remaining delivery blockers
- Real Product Intelligence acceptance remains BLOCKED: the six real short links have no verified destination/product evidence yet. Product identity, price, seller, commission, eligibility and media rights remain UNKNOWN.
- Hosted OIDC, actual provider PostgreSQL, provider-managed backup/restore, browser E2E and teardown remain NOT_RUN/NOT_PROVEN. No hosting resources have been provisioned.
- No production-approved TTS provider/voice, audio artifact storage or generated audio. Kokoro Dora and Piper Helena remain NOT APPROVED.
- OpenPost remains draft-only; live deployment, connected social account and publication are not proven.
- No scraping, short-link resolution, unapproved API calls, paid provider, billing, production deployment, publication, DMs, purchases or financial transactions. Incremental spend remains R$ 0.

## Next sequence
1. Finish exact-HEAD CI for the current-main source-reconciliation tests.
2. Integrate them only after Linux/Windows baseline checks pass.
3. Move to a zero-cost hosted OIDC/PostgreSQL feasibility and backup/restore preflight without provisioning resources.
4. Keep synthetic fixtures for Content Engine acceptance until real source records have authorized evidence.
5. Keep Issue #51 as the single P0 execution control. PR #140 remains supporting P1 and must not delay the affiliate pilot.

---
**This section supersedes older status statements below.** Canonical tracker: [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Approved execution window: 2026-12-16 through 2026-12-30; operational readiness target: 2027-01-02; incremental budget: R$ 0.

## Mainline reconciliation
- Functional mainline baseline before the docs-only checkpoint PR #142: `b687884e075c25f8cc4c2e541d8c7ed72204fc1f` (PR #141 squash merge). PR #142 then reconciled these status documents without changing runtime code.
- PR #137 merged as `54059ee254198a48029fb9c4b82a0880858504c3` after exact-head checks passed: Cloud Container, PostgreSQL Store contract, Market Intelligence Linux/Windows and complete Linux/Windows baselines.
- PR #141 merged as `b687884e075c25f8cc4c2e541d8c7ed72204fc1f`; exact tested head `f8bceb8d1bdee0a409dfb68efb6ee9111c0675ea`. Market Intelligence Linux/Windows and complete Linux/Windows baselines passed.
- PR #141 removes fabricated scoring provenance; missing criteria remain UNKNOWN, partial coverage is explicit, incomplete scores cannot be prioritized, and evidence timestamps require timezone-aware ISO-8601.
- The merge commit itself has no separate push workflow/status entries surfaced in the current check query; report validation against the exact PR head, not as a new post-merge run.

## Current delivery truth
- Product Intelligence scoring hardening is integrated, but real-record acceptance remains BLOCKED: six original short links and 17 schedule rows must remain unchanged. Product identity, price, seller, commission, eligibility and media rights remain UNKNOWN until supported by authorized source evidence.
- Content Engine structural evaluation and CE-012 owner-attested editorial gate are implemented. The existing provider-neutral narration preflight is already on main; states remain `PREPARED_PROVIDER_UNSELECTED` and `NOT_GENERATED`.
- Voice Intelligence comparison/governance is integrated via PR #137, but no voice or TTS provider is production-approved. Kokoro Dora and Piper Helena remain NOT APPROVED based on prior owner evaluation. License, provenance, commercial rights, cost and storage gates remain mandatory.
- OpenPost is a separate draft-only distribution layer. No deployment, connected social account, live draft, public publication or automated publishing is proven.
- Hosted OIDC, actual provider PostgreSQL, provider-managed backup/restore, browser E2E and teardown remain NOT_RUN/NOT_PROVEN. No hosting resources have been provisioned.
- No scraping, unapproved API calls, paid provider, billing, production deployment, publication, DMs, purchases or financial transactions. Incremental spend remains R$ 0.

## Next sequence — single P0 path
1. Reconcile the original six campaign source records without resolving shortened URLs by guesswork or altering the 17-row schedule.
2. Continue Content Engine acceptance with synthetic fixtures until real product evidence is legitimately available.
3. Keep narration preflight disabled for provider dispatch until voice/model license, zero-cost eligibility, data processing and durable artifact storage are proven.
4. Advance OpenPost only through documented draft-only integration and a verified zero-cost deployment/security gate; otherwise retain manual publishing as a human-operated fallback.
5. Keep Issue #51 as the sole principal P0 tracker. Supporting P1 work must not delay affiliate pilot readiness.

---

# Current execution status — reconciled 2026-12-16 BRT

**Canonical tracker:** [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51). Calendar position remains **Day 1 of 15** in Brazil local time.

- Current main SHA: `bdca741e389823afb9789e6bc5f565cc7a8246f3`.
- PR #108 merged as `bdca741e389823afb9789e6bc5f565cc7a8246f3`; all four required exact-head workflows passed on `c2282e505c805997abf7a996a5543eedeb6559`.
- PR #109 is OPEN / Draft: [CE-012 editorial review gate](https://github.com/Mayerikson/intelligence-commerce-studio/pull/109), branch `feat/content-engine-editorial-review-ce012-001`, exact HEAD `eeeaa8a87758398e20568f21ffe52d0af6197ac0`. It adds owner-attested editorial criteria, a demonstration/limitations basis, eight required attestations, approval-hash binding, cloud and Streamlit forms, and legacy approval compatibility. Exact-head CI is pending.
- Product Intelligence code is implemented; real selected-record validation remains BLOCKED by six unresolved affiliate short links and UNKNOWN product/commercial facts. Do not infer, scrape, or promote.
- Content Engine structural evaluation is implemented; CE-012 human review is under PR #109. Full end-to-end acceptance remains open pending exact Linux/Windows/PostgreSQL validation and authorized real records.
- Cloud deployment, hosted OIDC, persistent provider PostgreSQL, provider backup/restore, browser E2E and teardown remain NOT_VERIFIED. Render/Neon/Auth0 are disposable synthetic staging candidates only; nothing has been provisioned.
- Incremental budget remains R$ 0. No paid fallback, billing, production deployment, publication, DMs, purchases or financial transactions.

**Next sequence:** finish PR #109 exact-head CI; continue Content Engine acceptance and audiovisual production; retain the PI/cloud blockers until the original campaign records and provider gates are legitimately satisfied. Biblr remains outside Issue #51.

---

# Current execution status — reconciled 2026-12-16

**Calendar:** Day 1 of 15. Days 1–3 cloud foundation implementation/CI have been closed early; Product Intelligence work has advanced ahead of its nominal Days 4–6 window. Calendar day count is not advanced by early completion.

- Canonical tracker: [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51).
- Current `main` HEAD at checkpoint: `732302d21d4b1bd43a2440d14a5f997c55178957`.
- PR #87 merged (`f214514b075f04e78d4456f46af8c49de2e353eb`); PR #105 merged (`bdd8f9a52f54219da03a2b0af2c2df23f820c752`); PR #106 merged (`bc79afaf34a67e3e62d7b16649e7b0583e0ba388`).
- PR #106 exact-head Linux/Windows baselines and required Cloud Container/PostgreSQL workflows passed. It provides draft-only OpenPost distribution; no live OpenPost host, credentials, social account, draft or publication exists.
- Product Intelligence backend/UI readiness, marketplace comparison, evidence coverage and owner-entered profitability scenarios are implemented. Validation against the already-selected real campaign/source records remains incomplete; preserve UNKNOWN rather than infer product identity, price, commission, eligibility or rights.
- PR #103 superseded PR #101 and merged the Content Engine quality evaluation into the cloud Owner Workspace, with integrity-hashed evaluation persisted and rechecked for approval/export. PR #101 was closed without merge to avoid duplicating/regressing the newer implementation. Its branch-only test fix was not ported.
- PR #97 was also closed without merge: its hardened campaign URL validation and regression cases are already present on `main` via the later campaign-import reconciliation (PR #98).
- Cloud deployment remains NOT_VERIFIED. No durable zero-cost production host has been proven. Render/Neon is only a possible disposable synthetic staging option. OCI educational tenancy remains excluded; conventional OCI is not selected.
- OpenPost v9.16.0 remains separate, unmodified and AGPL-3.0-only; the engineering boundary is documented, not a legal opinion.

**Next sequence:** finish PI validation against existing records; complete Content Engine quality gates and audiovisual production; prove distribution round-trip only if hosting/security/backup/restore/account gates pass, otherwise retain manual fallback; then integrate affiliate measurement/reconciliation and finalize MVP recovery/readiness.

**Hard constraints:** incremental spend R$ 0; no paid fallback, billing method, external account, production deployment, publication, DMs, purchases or financial transactions without separate explicit authorization. Biblr remains out of scope for Issue #51.

---

# ICS-AFFILIATE-001 — canonical checkpoint (2026-12-15)

**Authoritative technical inventory:** [docs/validation/MAIN-INVENTORY-2026-12-15.md](../validation/MAIN-INVENTORY-2026-12-15.md)  
**Canonical execution tracker:** [Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)  
**Current main baseline at inventory:** `bf3683aa346667d4b292d2722e0343d509daab84`  
**Approved execution window:** 2026-12-16 to 2026-12-30 · **Readiness target:** 2027-01-02 · **Incremental budget:** R$ 0.

GitHub reconciliation confirms PRs #44, #49, #56, #60, #61, #63, #64, #67, #68 and #69 are CLOSED/MERGED. PR #70 is CLOSED without merge. PR #54 and #52 remain Draft; do not merge them blindly. Older status statements below are retained as historical records and are superseded by the technical inventory wherever they conflict with current GitHub state.

**Current delivery truth**
- Product catalog, campaign source import, Research/Radar, `commercial-v1`, deterministic opportunity shortlist, profitability scenarios, human content approval and manual campaign export exist on main.
- PR #68 Product Intelligence is a typed domain foundation, not yet connected to persisted Store records, UI or Radar.
- PR #69 adds a template/manual Content page; the separate evidence-first `ContentEngine` package is not yet wired into `Studio.generate` or that page.
- The original workbook has not been confirmed imported into the operator's actual local database; six source links remain unresolved until verified.
- No live cloud deployment, OpenPost publication, external account activation or verified sales/payout data is claimed.
- Windows 10 native evidence is from a divergent SHA, not current main; Windows 11 is NOT_RUN. Hosted PR-head checks passed for the merged #64/#67/#68/#69 work, but the current main merge commit has no fresh check-run attached.

**Next sequence:** (1) operator-authenticated local workbook import and persistence check; (2) connect the existing PI contracts to the current Store with a versioned adapter while retaining `commercial-v1`; (3) wire the existing evidence-first ContentEngine into the current content workflow; (4) verify approval/export/manual distribution and results reconciliation. No duplicate modules or new parallel scorecards.

# Project Status

## GATE-HARDENING-001 — checkpoint em 14/12/2026

Branch própria fix/gate-hardening-001 sobre main ad230e6, em worktree exclusivo. Gates centralizados para busca/inferência/cache/manual, 142 testes preservados +19 novos (161), ensaios integrados/browsers offline locais PASS. PR #44 Draft; código be9d8c7. CI Ubuntu/Windows Python 3.12 SUCCESS (homologação completa 49199857856:161/161 em cada plataforma; Studio 49199857905). Sem merge, credenciais ou ativação real; revisão independente pendente. Estado atual: [relatório](../validation/GATE-HARDENING-001.md). LIVE01 e revisão independente NOT_RUN. Os registros anteriores abaixo são históricos.


## Research & Evidence 001 — PR #40 Draft, IN REVIEW

Implementação autorizada sobre #39 4a1b0ef; código validado d663362. Fluxo offline estruturado até aprovação/catálogo, indicadores independentes, evidências/manifestações e regressões preservados. 122/122 testes (94 anteriores +28 novos) em Linux, Windows CI e Windows 10 real; ensaios HTTP novo/anterior, restart/restore e browser novo passaram, com evidências do operador separadas da CI. Ver [matriz](../validation/RESEARCH-EVIDENCE-001.md). LIVE01 NÃO EXECUTADO, fontes/contas reais fechadas. Parecer técnico offline PASS, aceite/merge humanos pendentes; sem resultado comercial verificado.


## Homologação integrada em 13/12/2026 — PARTIAL / Windows proprietário BLOCKED

PR [#38](https://github.com/Mayerikson/intelligence-commerce-studio/pull/38), Draft, branch audit/mvp-homologacao-2026-12-13, base #37 `43d62bfdea2467b821eeef23fdcacecf7f96f27c`. Código dos ensaios `1b141c36a02028427f29d4415ccd1d9899200ac7`. #35/#36/#37 reconciliadas, abertas e Draft; main preservada. Linux: 85/85 testes sem skips, fluxo HTTP comercial com duas ofertas, runtime simulado em processo separado, reinício/cache/quota, backup/restauração e Chromium passaram. Nova CI cobre também todos os 22 testes legados no Windows, sem exclusões.

O proprietário confirmou ausência de acesso ao Windows 10; instalação, diretório original, NTFS e fluxo nativo não foram verificados. Homologação nativa 0% executada; percentual global de implementação não aferível sem baseline ponderada. [Relatório, matriz, comandos CMD e evidências](../validation/MVP-HOMOLOGATION-2026-12-13.md). Artefatos sanitizados com manifesto SHA-256. Mantidos seis módulos, administrador único, parceiras externas, defaults desativados e R$ 0. Correção P1 isolada reutiliza o writer JSONL privado da #27 cdd5441 para os dois erros os.fchmod reproduzidos no Windows CI, com nove testes de segurança adicionais; Linux 94/94 passou, sem skips. Código corrigido 3bfa08e; ensaios finais 3e50d7c2f572a026432267c89949973de7914462. CI integral 49137544049 SUCCESS: 94/94 Ubuntu e 94/94 Windows hospedado, sem skips/ResourceWarnings, integração em ambos PASS. Inspeção independente de DACL usa .NET Framework para evitar falha de autoload de módulo PowerShell. Nenhuma mudança em PR anterior, conta real, publicação ou merge. Próxima ação única: executar o roteiro no Windows 10 do proprietário e registrar o aceite/bloqueios.


## Implementação autorizada em 13/12/2026 — IN REVIEW

Base main 40f149e0e71c4e31e3a121b1d8a1e91f8721109f. Branch `feat/market-intelligence-pilot-001`, refs #6–#10/#12/#13. Painel local, SQLite separado, catálogo/evidências, score comercial com cobertura, revisão de links, conteúdos, campanhas, exportação e resultados reportados implementados. Reuso do núcleo e adaptador OpenPost. Manual-first funcional, sem novas dependências de runtime. Pesquisa e geração externas são contratos configuráveis não homologados ao vivo. Não há três ofertas reais aprovadas nem links reais validados. Homologação Windows do proprietário e aceite pendentes. [Evidências e matriz](../validation/STUDIO-2026-12-13.md).

O novo pedido define operação local privada, substituindo a exigência anterior de implantação remota para este recorte. Preservam-se os registros de cloud/OpenPost como histórico e backlog. A conta local do sistema operacional é a fronteira do administrador único. Parceiras não recebem credenciais. MVP comercial continua NOT_READY e nenhuma PR anterior foi integrada.


- Project: Intelligence Commerce Studio
- Document version: 0.3.0
- Status: MVP 001 scope APPROVED; Python automation core IN REVIEW; end-to-end MVP NOT DONE
- Documentation PR #14: merged
- Last updated: 2026-12-11
- Data Intelligence Pilot 001: owner-approved plan; implementation NOT STARTED
- Proposed service repo: Mayerikson/ics-data-intelligence-service (not created)
- Integration: isolated Python service via versioned API; no connector or deployment exists
- Pilot budget: R$ 0 incremental; no paid inference or hosting authorized
- Upstream AI Data Science Team: MIT, Beta, inspected version 0.0.0.9017; dependency pinning and security review required
- Commercial direction: internal-first affiliate operation
- Access model: browser-only; no local installation for owner
- Incremental cash budget: R$ 0
- Preferred hosting candidate: Oracle Cloud Always Free, conditional on account/region capacity; no paid upgrade authorized
- Distribution layer: OpenPost, separate self-hosted service; deployment not started
- MVP: product scorecard → sourced faceless content → human approval → OpenPost draft → approved publication → affiliate result reconciliation
- Niche: home/kitchen/organization provisional; not validated
- Affiliate programs: Shopee, TikTok Shop, Mercado Livre and Amazon targeted; eligibility not confirmed
- Application code: Python core package in feature branch; browser application and persistent workflow not started
- Oracle VM: not provisioned/verified
- OpenPost deployment: not deployed
- Social accounts: not connected
- Sales/commissions: none verified

## Python automation core — implementation status

- Package: `src/affiliate_automation/`; finite CLI, standard-library runtime, and non-root Docker image are present in `feat/affiliate-automation-mvp`.
- Implemented: local import of authorized JSON observations, bounded deterministic signal scoring with coverage/UNKNOWN, traceable content drafts, safe structured logs, owner-only JSONL audit, and an OpenPost adapter that creates drafts only after content-hash/destination approval.
- Verification: 22 offline unit/integration tests pass; syntax compilation, CLI help, and temporary JSON-to-audit smoke test pass. OpenPost behavior is mocked; no marketplace/OpenPost account was connected.
- Not implemented: live marketplace/trends connectors, database/API/UI integration, approval persistence, production deployment, scheduling, sentiment analysis, A/B allocation/evaluation, publication, or sales measurement.
- Overall MVP status remains NOT DONE; no commercial data or outcome has been verified.

## Priority order

1. Resolve niche and program eligibility evidence (#6 and #7).
2. Provision only Oracle Always Free resources if actually available; stop if paid capacity is required.
3. Deploy OpenPost independently with HTTPS, persistent storage and tested backup/restore (#12).
4. Build ICS MVP vertical slice: product scorecard, content package, approval gate and minimal dashboard (#13).
5. Integrate ICS to create OpenPost drafts; verify one eligible social channel.
6. Publish one human-approved test and import affiliate results.
7. Run the 14-day measurement cycle after first approved publication.

## Delivery estimate

Planning estimate at approximately 12 hours/week with AI-assisted development:
- Oracle VM readiness: 1–5 working days or longer if verification/capacity blocks.
- OpenPost deployment after VM readiness: 1–3 working days.
- ICS vertical slice: 2–3 weeks.
- Draft adapter/reconciliation: 1–2 weeks.
- QA/first controlled post: 3–5 working days.
- Overall: 4–6 calendar weeks after a usable VM; 6–10+ weeks if account, cloud capacity, OAuth or learning blockers occur. Not a commitment.

## Commercial status

No profitability has been demonstrated. Use actual paid/approved commissions, cancellations, taxes, direct costs and owner time. The project is not to be described as profitable until the economic viability gates in [MVP-001-SCOPE.md](../MVP-001-SCOPE.md) are met.

The official December 2027 gross monthly revenue target remains pending owner confirmation: the portfolio documents contain R$ 3,500 and R$ 5,000. Neither amount should be used as the official KPI until the conflict is resolved.

## Governance

- Human approval required before external publication, messaging, purchases, account changes or spending.
- No paid resources without explicit owner approval.
- No credentials, tokens, personal documents or secrets in GitHub.
- OpenPost is separate; do not embed/copy its source.
- No autonomous scraping or unsupported claims.
- Update HANDOFF.md at every milestone and transfer.


## Data Intelligence Pilot 001 — status

The bounded pilot is documented in `experiments/data-intelligence-pilot-001/`. It is separate from the approved MVP 001 critical path. No source data has been imported, no service has been implemented, and no commercial result is verified. Start with synthetic fixtures and deterministic analytics; agent analysis remains optional and disabled until isolation and zero-cost gates pass.

### Atualização posterior ao aceite da #40 — 13/12/2026

A auditoria adversarial reprovou o aceite integral; correções autorizadas em andamento na mesma branch Draft. 142 testes locais (122 preservados +20), integrações e Chromium offline PASS. CI e Windows 10 nativo do novo SHA precisam ser registrados no checkpoint corretivo. Consulte docs/validation/RESEARCH-EVIDENCE-001-CORRECTIONS.md. Revisão independente e LIVE01 NOT_RUN; não há lançamento comercial homologado.


## Priority correction — 2026-12-16

**The sole principal workstream is ICS-AFFILIATE-001, Issue #51, for the approved 15-day window (2026-12-16 to 2026-12-30), with readiness targeted for 2027-01-02.** Issue #51 is OPEN again and is the canonical execution tracker. Resume its existing plan; do not create a parallel 15-day plan or restart completed work.

**ICS ↔ Biblr audiovisual integration is FUTURE / DEFERRED.** It is recorded only in [Issue #84](https://github.com/Mayerikson/intelligence-commerce-studio/issues/84), to be considered after 2027-01-02 readiness and a separate audit. Do not implement, merge, cherry-pick or spend time on it during the 15-day delivery. Park these experimental branches unchanged: `feat/ics-biblr-handoff-contract-v1` (ICS) and `feat/ics-approved-package-ingest-v1` (Biblr). Their contents are exploratory, not production integration.

**Immediate execution priority:** return to the Day 1–3 foundation/reconciliation gate in Issue #51: confirm the operator-authenticated workbook import and persistence evidence, reconcile current main against the acceptance criteria, then proceed only to the next unmet P0 deliverable. Do not divert to integration or unrelated voice benchmarking. Record each actual test state as PASS / FAIL / NOT_RUN; do not infer completion from documentation or commits.


## Execution checkpoint — 2026-12-17 — PR #107 merged

- Calendar: Day 2 of the approved 15-day ICS-AFFILIATE-001 window (16–30 Dec 2026); readiness target remains 2027-01-02.
- PR #107 merged to main as `e20cbdbd2b4db52751081980adacd69c61bc4da8`.
- Exact PR HEAD `dc204c9cba6e27263c3472036b65415c755c09f4`: Cloud Container PASS; PostgreSQL Store contract PASS; Market Intelligence PASS on Ubuntu + Windows; complete MVP baseline PASS on Ubuntu + Windows.
- Change: one canonical authenticated campaign workbook intake in Owner Workspace; explicit owner confirmation; 2 MB client-side size gate; regression coverage for one form/handler. No parser or persistence duplication.
- Post-merge workflow runs on the merge SHA were not present at the last check; the PASS results above are exact-PR-HEAD CI, not post-merge runs.
- No actual workbook upload/import, hosted OIDC, cloud provisioning, persistent hosted DB, backup/restore, external account connection, publication or spend occurred.
- Six original affiliate URLs remain unresolved. Product identity, price, seller, commission, eligibility and media rights remain UNKNOWN. Real-record Product Intelligence validation is BLOCKED until attributable source evidence and an authorized hosted import path exist.
- Evidence freshness thresholds remain undefined by the owner; do not invent stale-age limits.
- Next single action: close the durable R$ 0 hosting/staging feasibility gate; keep hosted operations NOT_RUN until a qualifying provider and persistence/backup controls are proven.
- Biblr integration remains deferred under Issue #84; no new commercial workstream was opened.
