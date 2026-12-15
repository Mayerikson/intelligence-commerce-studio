# Campaign Source Intake 001 — current checkpoint (2026-12-15)

**PR:** [#54 — preserve original affiliate campaign source workbook](https://github.com/Mayerikson/intelligence-commerce-studio/pull/54)  
**Branch:** `feat/campaign-source-intake-001`  
**Current PR head:** `66ed51c56e8457689f50b27726d88098455306e1`  
**State:** OPEN · DRAFT · NOT MERGED. PR #49 remains OPEN · DRAFT; PR #44 remains OPEN · DRAFT and unchanged.

### Current verification

- `Market Intelligence Pilot offline`: PASS, Linux and Windows hosted — run [49642036768](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49642036768).
- `MVP complete offline homologation`: PASS, Linux and Windows hosted — run [49642036752](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49642036752).
- These are hosted CI results. They are not evidence that the user's local ICS database has been modified or that the original workbook has been imported.

### Runtime boundary and next operator action

The available runtime evidence identifies a **local Windows Streamlit app**, previously running at `http://127.0.0.1:55737`, with its local SQLite database at `%LOCALAPPDATA%\ICS-Studio\studio.sqlite3`. The app requires `ICS_LOCAL_OPERATOR_TOKEN` (minimum 24 characters), which is intentionally not displayed or stored in GitHub. The local database is not synchronized to cloud and no remote deployment URL, hosting service ID, remote database, or remote credentials are available. This assistant's connected GitHub access cannot reach the user's loopback service or Windows filesystem.

Therefore the original campaign workbook has **not** been imported into the local runtime database. Do not state that it has. The safe next operation is to open the local app on the user's Windows machine, authenticate locally, use Produtos → “Importar workbook original da campanha ICS”, inspect the preview (six product links and 17 schedule rows), then explicitly confirm persistence. The app should report zero catalog promotions. Do not send the operator token or database file in chat.

### Scope and guardrails

Implementation remains offline/local only. No LIVE01, external marketplace APIs, Telegram/OpenPost, auto-publication, operational data changes, spending, PR merge, main changes, PR #44 changes, or scope expansion. Windows 11 native validation remains NOT_RUN. Content Engine remains sequenced after Product Intelligence and is not activated by this runtime checkpoint.

---

# Campaign Source Intake 001 — execution checkpoint (2026-12-15)

**Delivery:** ICS-AFFILIATE-001 / Issue #51  
**PR:** [#54 — preserve original affiliate campaign source workbook](https://github.com/Mayerikson/intelligence-commerce-studio/pull/54)  
**Branch:** `feat/campaign-source-intake-001`, stacked on PR #49 feature head `01f02c3c1c190d408a7294b155374f2f427fb2f7`  
**PR #54 head:** `72cfd526021d2caf651f765c0c3e8b59db3680cc`  
**Status:** source intake, identity verification and gated candidate creation implemented; hosted Studio tests PASS on Linux and Windows. Full baseline/integration Ubuntu PASS; Windows full baseline still running at checkpoint. PR #54 remains Draft. No merge.

### Implemented

- Strict parser for the original six-tab campaign workbook; rejects malformed sheets, formulas, duplicate IDs, unsupported link hosts and product/calendar ID mismatches.
- Preserves six affiliate source records, the non-product ranking reference, all 17 workbook schedule rows, eight scripts, three partner messages, 17 result-template rows, instructions and source SHA-256.
- Idempotent persistence into the existing SQLite revision/event store; detects tampered/conflicting immutable source data and preserves later verification revisions on re-import.
- Product identities remain `UNRESOLVED` until a manually confirmed direct listing URL, product name/variant, category, observation timestamp and evidence are recorded.
- Original source fields remain immutable; verified identity fields are stored separately. A verified source still does not create a product automatically.
- Separate explicit candidate-creation action exists only after identity verification. It creates a catalog product with status `candidate`, evidence and a required audience; it does not approve the product or create an offer.
- Streamlit Products page supports source workbook validation preview, separate persistence confirmation, per-link identity verification and gated candidate creation. Campaign records appear in audit history.
- Regression coverage includes source parsing, six-link and 17-row preservation, idempotency, tamper checks, identity verification, marketplace URL checks, immutable source fields and candidate approval/offer gates.

### Source reconciliation

Original Library workbook: `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx`, SHA-256 `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`. Actual workbook inspection confirmed six tabs, six affiliate links (four Mercado Livre, two Amazon), one non-product reference, 17 schedule rows, eight scripts, three partner messages and 17 blank result-template rows. All six product names, prices and commission fields are blank; category is provisional (“Beleza (confirmar)”).

All six short URLs were attempted through the available web access path and were inaccessible. No redirect destination or product identity was established. The original PDF simplified schedule is a separate source and conflicts with the 17-day workbook schedule; both remain preserved separately.

The source workbook has not yet been imported into an ICS database. CI uses synthetic workbook fixtures. No marketplace API, scraping, external provider, account access or network automation was performed.

### Verification

- Current code head Studio offline workflow: PASS on Ubuntu and Windows hosted (run [49641683703](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49641683703)).
- Current code head full baseline/integration workflow: Ubuntu PASS; Windows was still running at checkpoint (run [49641683785](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49641683785)).
- Earlier transient CI failure in idempotent re-import was fixed by comparing immutable source fields separately from mutable verification state; the corrected current code head passed the Studio suite on both hosted OSes.
- Actual source workbook schema/row-count/host/ID checks were independently run against the original Library file; CI tests use synthetic fixtures, not the private source workbook.
- PR #49 remains Draft; PR #44 remains unchanged and independent.

### Guardrails

No PR merge, no modification of PR #44, no paid services/spending (R$ 0 incremental), no marketplace account access, live providers, cloud deployment, publication, DMs, purchases or account changes. Existing WhatsApp experiment is not interrupted.

**Next action:** validate the original workbook import in the actual ICS runtime through preview/confirmation, then verify each destination only from direct listing evidence; create catalog candidates separately and leave approval/offers untouched.

---

# Campaign Source Intake 001 — execution checkpoint (2026-12-15)

**Delivery:** ICS-AFFILIATE-001 / Issue #51  
**PR:** [#54 — preserve original affiliate campaign source workbook](https://github.com/Mayerikson/intelligence-commerce-studio/pull/54)  
**Branch:** `feat/campaign-source-intake-001`, stacked on PR #49 feature head `01f02c3c1c190d408a7294b155374f2f427fb2f7`  
**PR #54 head:** `f20ff32b7aec2d8265efa218d4ef70ad32a404cc`  
**Code snapshot tested:** `d888cc4bc7b81d852b99b1d0e5a564ffc8720920`  
**Status:** implementation and code snapshot CI PASS on Linux/Windows hosted; latest docs-only commit has Linux PASS and Windows job still running. PR #54 remains Draft. No merge.

### Implemented

- Strict parser for the original six-tab campaign workbook.
- Preserves six affiliate source records, the non-product ranking reference, all 17 workbook schedule rows, eight scripts, three partner messages, 17 result-template rows, instructions and source SHA-256.
- Idempotent persistence into the existing SQLite revision/event store using campaign-import, product-source and schedule-source record types.
- Detects tampered/conflicting source revisions; no destructive deduplication.
- Product identities remain `UNRESOLVED`; catalog product IDs remain null; promotion is blocked. No product or offer is created/approved.
- Streamlit Products page supports source workbook validation preview and separate confirmation before persistence; source records appear in audit history.
- Regression coverage is present in `test_campaign_import.py` and in existing `test_xlsx_import.py` so Windows CI includes the new tests.

### Source reconciliation

Original Library workbook: `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx`, SHA-256 `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`. Actual workbook inspection confirmed six tabs, six affiliate links (four Mercado Livre, two Amazon), one non-product reference, 17 schedule rows, eight scripts, three partner messages and 17 blank result-template rows. All six product names, prices and commission fields are blank; category is provisional (“Beleza (confirmar)”).

All six short URLs were attempted through the available web access path and were inaccessible. No redirect destination or product identity was established. The original PDF simplified schedule is a separate source and conflicts with the 17-day workbook schedule; both remain preserved separately, and neither is silently overwritten.

The source workbook has not yet been imported into an ICS database. CI uses synthetic workbook fixtures. No marketplace API, scraping, external provider, account access or network automation was performed.

### Verification

- Code snapshot Studio offline workflow: PASS on Ubuntu and Windows hosted (run [49640231501](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49640231501)).
- Code snapshot full baseline/integration workflow: PASS on Ubuntu and Windows hosted (run [49640231623](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49640231623)).
- Latest docs-only head `f20ff32...`: Ubuntu jobs PASS; Windows jobs were still running at checkpoint. No application code changed after tested code snapshot `d888cc4...`.
- Actual source workbook schema/row-count/host/ID checks were independently run against the original Library file; tests use synthetic fixtures, not the private source workbook.
- PR #49 remains Draft; PR #44 remains unchanged and independent.

### Guardrails

No PR merge, no modification of PR #44, no paid services/spending (R$ 0 incremental), no marketplace account access, live providers, cloud deployment, publication, DMs, purchases or account changes. Existing WhatsApp experiment is not interrupted.

**Next action:** keep unresolved destinations UNKNOWN; proceed with a controlled evidence-backed identity-verification workflow that accepts a manually confirmed destination and provenance, then separately gates any catalog candidate creation.

---

# Campaign Source Intake 001 — execution checkpoint (2026-12-15)

**Delivery:** ICS-AFFILIATE-001 / Issue #51  
**PR:** [#54 — preserve original affiliate campaign source workbook](https://github.com/Mayerikson/intelligence-commerce-studio/pull/54)  
**Branch:** `feat/campaign-source-intake-001`, stacked on PR #49 feature head `01f02c3c1c190d408a7294b155374f2f427fb2f7`  
**Current code head at test checkpoint:** `d888cc4bc7b81d852b99b1d0e5a564ffc8720920`  
**Status:** implementation present; Linux CI PASS; Windows CI pending at checkpoint. PR #54 remains Draft. No merge.

### Implemented

- Strict parser for the original six-tab campaign workbook.
- Preserves six affiliate source records, the non-product ranking reference, all 17 workbook schedule rows, eight scripts, three partner messages, 17 result-template rows, instructions and source SHA-256.
- Idempotent persistence into the existing SQLite revision/event store using campaign-import, product-source and schedule-source record types.
- Detects tampered/conflicting source revisions; no destructive deduplication.
- Product identities remain `UNRESOLVED`; catalog product IDs remain null; promotion is blocked. No product or offer is created/approved.
- Streamlit Products page supports source workbook validation preview and separate confirmation before persistence; source records appear in audit history.
- Regression coverage is present in `test_campaign_import.py` and in existing `test_xlsx_import.py` so Windows CI includes the new tests.

### Source reconciliation

Original Library workbook: `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx`, SHA-256 `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`. Actual workbook inspection confirmed six tabs, six affiliate links (four Mercado Livre, two Amazon), one non-product reference, 17 schedule rows, eight scripts, three partner messages and 17 blank result-template rows. All six product names, prices and commission fields are blank; category is provisional (“Beleza (confirmar)”). Short links have not been resolved. The original PDF simplified schedule is a separate source and conflicts with the 17-day workbook schedule; both remain preserved separately, and neither is silently overwritten.

The source workbook has not yet been imported into an ICS database. CI uses synthetic workbook fixtures. No live destination lookup, marketplace API, scraping, external provider or network call was performed.

### Verification

- Linux current-head Studio workflow: PASS (run [49640231501](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49640231501)).
- Linux full baseline/integration workflow: PASS (run [49640231623](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49640231623)).
- Windows jobs for both workflows were still running at this checkpoint; do not claim Windows PASS until completed.
- Actual source workbook schema/row-count/host/ID checks were independently run against the original Library file; tests use synthetic fixtures, not the private source workbook.
- PR #49 remains Draft; PR #44 remains unchanged and independent.

### Guardrails

No PR merge, no modification of PR #44, no paid services/spending (R$ 0 incremental), no marketplace account access, live providers, cloud deployment, publication, DMs, purchases or account changes. Existing WhatsApp experiment is not interrupted.

**Next action:** obtain Windows CI results for the latest PR #54 head, correct any regression, then complete a code review of the source-intake contract before any local database import.

---

# Project Status

## Research & Evidence 001 — PR #40 Draft, IN REVIEW

Implementação autorizada sobre #39 4a1b0ef; código validado d663362. Fluxo offline estruturado até aprovação/catálogo, indicadores independentes, evidências/manifestações e regressões preservados. 122/122 testes (94 anteriores +28 novos) em Linux, Windows CI e Windows 10 real; ensaios HTTP novo/anterior, restart/restore e browser novo passaram, com evidências do operador separadas da CI. Ver [matriz](docs/validation/RESEARCH-EVIDENCE-001.md). LIVE01 NÃO EXECUTADO, fontes/contas reais fechadas. Parecer técnico offline PASS, aceite/merge humanos pendentes; sem resultado comercial verificado.


## Homologação integrada em 13/12/2026 — PARTIAL / Windows proprietário BLOCKED

PR [#38](https://github.com/Mayerikson/intelligence-commerce-studio/pull/38), Draft, branch audit/mvp-homologacao-2026-12-13, base #37 `43d62bfdea2467b821eeef23fdcacecf7f96f27c`. Código dos ensaios `1b141c36a02028427f29d4415ccd1d9899200ac7`. #35/#36/#37 reconciliadas, abertas e Draft; main preservada. Linux: 85/85 testes sem skips, fluxo HTTP comercial com duas ofertas, runtime simulado em processo separado, reinício/cache/quota, backup/restauração e Chromium passaram. Nova CI cobre também todos os 22 testes legados no Windows, sem exclusões.

O proprietário confirmou ausência de acesso ao Windows 10; instalação, diretório original, NTFS e fluxo nativo não foram verificados. Homologação nativa 0% executada; percentual global de implementação não aferível sem baseline ponderada. [Relatório, matriz, comandos CMD e evidências](docs/validation/MVP-HOMOLOGATION-2026-12-13.md). Artefatos sanitizados com manifesto SHA-256. Mantidos seis módulos, administrador único, parceiras externas, defaults desativados e R$ 0. Correção P1 isolada reutiliza o writer JSONL privado da #27 cdd5441 para os dois erros os.fchmod reproduzidos no Windows CI, com nove testes de segurança adicionais; Linux 94/94 passou, sem skips. Código corrigido 3bfa08e; ensaios finais 3e50d7c2f572a026432267c89949973de7914462. CI integral 49137544049 SUCCESS: 94/94 Ubuntu e 94/94 Windows hospedado, sem skips/ResourceWarnings, integração em ambos PASS. Inspeção independente de DACL usa .NET Framework para evitar falha de autoload de módulo PowerShell. Nenhuma mudança em PR anterior, conta real, publicação ou merge. Próxima ação única: executar o roteiro no Windows 10 do proprietário e registrar o aceite/bloqueios.


## Implementação autorizada em 13/12/2026 — IN REVIEW

Base main 40f149e0e71c4e31e3a121b1d8a1e91f8721109f. Branch `feat/market-intelligence-pilot-001`, refs #6–#10/#12/#13. Painel local, SQLite separado, catálogo/evidências, score comercial com cobertura, revisão de links, conteúdos, campanhas, exportação e resultados reportados implementados. Reuso do núcleo e adaptador OpenPost. Manual-first funcional, sem novas dependências de runtime. Pesquisa e geração externas são contratos configuráveis não homologados ao vivo. Não há três ofertas reais aprovadas nem links reais validados. Homologação Windows do proprietário e aceite pendentes. [Evidências e matriz](docs/validation/STUDIO-2026-12-13.md).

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

No profitability has been demonstrated. Use actual paid/approved commissions, cancellations, taxes, direct costs and owner time. The project is not to be described as profitable until the economic viability gates in [MVP-001-SCOPE.md](docs/MVP-001-SCOPE.md) are met.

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
