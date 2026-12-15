## ICS-AFFILIATE-001 — execution checkpoint 2026-12-15

**Status:** PREPARATION IN PROGRESS; approved delivery window 2026-12-16 to 2026-12-30; operational readiness target 2027-01-02. Canonical issue: [#51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51).

- PR #49 remains OPEN / Draft at current branch head `01f02c3c1c190d408a7294b155374f2f427fb2f7`; compare with main `7aeec86739f9a4b65798fe91f2ae217128f2334f`: 57 ahead, 0 behind.
- PR #53 Excel intake was merged into the PR #49 feature branch, not main. Both offline workflows passed on current head: [49635981943](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49635981943) and [49635982115](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49635982115).
- PR #44 remains independent and unchanged at `336fe2636bc3d5404c9a94abb45923f8083af5c6`.
- Four authorized Manus remediation areas are present. Native Windows 10 evidence is for earlier snapshot `0297fe90...`; current head has hosted Windows CI only. Windows 11 remains NOT_RUN.
- Six source affiliate records were recovered from the original campaign artifacts, but names are blank, category is provisional (“Beleza (confirmar)”), and price/commission/seller are blank. Short links remain unresolved. The simplified schedule and 17-day campaign workbook differ; both are preserved. No real product has been imported or approved.
- Next: implement a non-destructive intake for unresolved selected links with source provenance; block catalog promotion until destination identity is verified.

No merge, PR #44 modification, spending, live providers, cloud deployment, publication, DMs, purchases or account changes. Incremental cash budget remains R$ 0. Continue the existing WhatsApp experiment without restart.

---

## Owner-approved autonomous operating principle — 2026-12-15

ICS is an agent-operated affiliate-commerce business, not a manual operator console. The owner builds/evolves the software, sets objectives and global policies, reviews outcomes and handles exceptional/high-impact approvals. Agents own routine research, product evaluation, calculations, content preparation, campaign coordination, performance analysis, reporting and permitted optimization. Do not route routine analysis or ordinary in-policy decisions back to the owner.

Autonomy is risk-based, not unlimited. Current Issue #51 constraints remain binding: R$ 0 incremental budget; no paid services/spending without new approval; no unauthorized scraping or fabricated claims; no autonomous publication, DMs, purchases, financial transactions or account changes. Use least privilege, explicit action scopes, deterministic decision rules, evidence/provenance, idempotency, audit trails, budgets/rate limits, stop conditions and exception escalation. Missing or unverifiable data remains UNKNOWN. Owner approval is reserved for actions outside policy or high-impact/irreversible decisions.

Target operating loop: authorized discovery → normalized product/offer data → evidence-backed scoring → content package → factuality/rights/disclosure checks → permitted draft/distribution workflow → authorized performance import → commerce reconciliation → agent analysis/optimization → learning loop. Agents must share durable versioned state and execute tools/workflows; chat-only coordination is insufficient.

Canonical details:
- [Autonomous Operating Model](docs/governance/ICS-AUTONOMOUS-OPERATING-MODEL.md)
- [Agentic Delivery Plan](docs/planning/ICS-AFFILIATE-001-AGENTIC-DELIVERY-PLAN.md)
- [Canonical execution Issue #51](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)

The existing selected products, affiliate links, checks, campaign artifacts and 15-day WhatsApp experiment are preserved inputs; do not restart selection or the experiment. Reuse the existing catalog, SQLite store, scoring, research/provenance and Opportunity Radar. Avoid duplicate modules and parallel catalogs. AVP remains the portfolio source of truth; this repository's plan is the detailed ICS execution record.

# ICS-AFFILIATE-001 — 15-day delivery decision (2026-12-15)

**Owner-approved priority:** P0 / sole principal ICS delivery  
**Execution window:** 2026-12-16 to 2026-12-30  
**Operational readiness target:** 2027-01-02  
**Canonical execution issue:** [#51 — Commercial vertical slice & Jan 2 readiness](https://github.com/Mayerikson/intelligence-commerce-studio/issues/51)  
**Status:** APPROVED / NOT STARTED (window begins Dec 16)

The Founder approved replacing the prior three-day emergency preparation as the software-development priority. That emergency preparation is treated as a bounded manual commercial experiment already launched. The owner reports that products were selected and checked and that a 15-day WhatsApp experiment is running. Preserve that product selection and experiment; do not restart selection or interrupt the run. Its outcomes are not yet independently verified and must be recorded from actual results.

The delivery reuses the existing ICS backend and Opportunity Radar; it is not a rewrite or a separate application. Sequence: (1) Dec 16–18 reconcile PR #49/#44, verify four authorized Manus corrections in #49, preserve #44 and validate native Windows ACL; (2) Dec 19–21 import the existing selected products with provenance and non-destructive duplicate review; (3) Dec 22–24 deliver sourced, versioned content packages; (4) Dec 25–27 deliver hash/version-bound human approval and OpenPost draft workflow if license/security/provider/zero-cost gates pass, otherwise manual fallback; (5) Dec 28–30 deliver affiliate result reconciliation, dashboard, backup/restore, end-to-end evidence and readiness report. Dec 31 and Jan 1 are contingency days.

**Guardrails:** incremental budget R$ 0; no paid services or spending without new approval; no unauthorized scraping or fabricated claims; no autonomous publication, DMs, purchases or account changes; preserve SQLite and modular monolith; PostgreSQL only after contract and recovery validation. PR #44 and #49 remain Draft and cannot be merged without separate explicit approval. PR #44 must not be modified as part of #49 remediation. PR #25 is stale and must not be merged blindly.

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
