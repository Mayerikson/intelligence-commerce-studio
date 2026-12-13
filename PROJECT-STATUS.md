# Project Status

## Reconciliação da visão integral em 13/12/2026

O ICS preserva Market Intelligence, Product Intelligence, Content Engine, Distribution Engine, Commerce Intelligence e Analytics & Learning. Commerce Engine e Analytics Engine são os nomes históricos dos dois últimos domínios. O Affiliate Engine MVP 001 é o primeiro fluxo vertical. O laboratório offline é ferramenta de testes. Nenhum deles substitui a visão completa.

Mayerikson é o único administrador e as duas irmãs são parceiras externas sem login. Preservam-se o público histórico A — Baixa renda, B — Classe média e C — Maior poder aquisitivo e os IDs P01–P10/X1–X3. Recomenda-se avaliar Econômico/Custo-benefício/Premium da #24 como dimensão independente de posicionamento, sujeita a aprovação. A #33 deve ser lida como proposta de acesso e distribuição dentro dessa arquitetura completa.

A [auditoria de reconciliação](docs/audits/ICS-VISAO-INTEGRAL-2026-12-13.md) separa main, PRs abertas, simulação e integrações não homologadas, reconcilia #19–#33/#6–#13 e propõe roadmap e critérios de operação. A main auditada é `40f149e0e71c4e31e3a121b1d8a1e91f8721109f`. O núcleo da #19 está integrado, apesar de afirmações históricas abaixo sobre push recusado ou código somente em branch. O laboratório #25 e a correção #27 permanecem em revisão. Não há painel comercial completo comprovado.

Esta proposta é somente documental, na branch `docs/reconcile-full-product-vision-2026-12-13`. Preserva decisões e registros anteriores. Orçamento incremental R$ 0. Estimativa de 100–164 horas de preparação e 112–186 horas de trabalho ativo até concluir o primeiro ciclo e relatório, além de observação e espera externa. Não somar estimativas sobrepostas das #24/#33. Próxima ação única é revisar e aprovar a reconciliação antes de implementar. Código, testes, integrações e main permanecem sem alteração nesta entrega.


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
