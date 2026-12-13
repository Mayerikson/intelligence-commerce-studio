# Intelligence Commerce Studio

## Reconciliação da visão integral em 13/12/2026

O ICS preserva Market Intelligence, Product Intelligence, Content Engine, Distribution Engine, Commerce Intelligence e Analytics & Learning. Commerce Engine e Analytics Engine são os nomes históricos dos dois últimos domínios. O Affiliate Engine MVP 001 é o primeiro fluxo vertical. O laboratório offline é ferramenta de testes. Nenhum deles substitui a visão completa.

Mayerikson é o único administrador e as duas irmãs são parceiras externas sem login. Preservam-se o público histórico A — Baixa renda, B — Classe média e C — Maior poder aquisitivo e os IDs P01–P10/X1–X3. Recomenda-se avaliar Econômico/Custo-benefício/Premium da #24 como dimensão independente de posicionamento, sujeita a aprovação. A #33 deve ser lida como proposta de acesso e distribuição dentro dessa arquitetura completa.

A [auditoria de reconciliação](docs/audits/ICS-VISAO-INTEGRAL-2026-12-13.md) separa main, PRs abertas, simulação e integrações não homologadas, reconcilia #19–#33/#6–#13 e propõe roadmap e critérios de operação. A main auditada é `40f149e0e71c4e31e3a121b1d8a1e91f8721109f`. O núcleo da #19 está integrado, apesar de afirmações históricas abaixo sobre push recusado ou código somente em branch. O laboratório #25 e a correção #27 permanecem em revisão. Não há painel comercial completo comprovado.

Esta proposta é somente documental, na branch `docs/reconcile-full-product-vision-2026-12-13`. Preserva decisões e registros anteriores. Orçamento incremental R$ 0. Estimativa de 100–164 horas de preparação e 112–186 horas de trabalho ativo até concluir o primeiro ciclo e relatório, além de observação e espera externa. Não somar estimativas sobrepostas das #24/#33. Próxima ação única é revisar e aprovar a reconciliação antes de implementar. Código, testes, integrações e main permanecem sem alteração nesta entrega.


**Status:** escopo do MVP 001 aprovado; núcleo Python inicial em revisão; fluxo end-to-end ainda não concluído
**Versão documental:** 0.3.0  
**Modelo inicial:** ferramenta interna, preparada para futura evolução SaaS  
**Repositório:** independente do Biblr

## Propósito
Organizar inteligência de mercado, validação de produtos, produção de conteúdo e operações de Social Commerce em um fluxo mensurável e governado por evidências.

## Decisões fundamentais
- Começar como ferramenta interna; não assumir prematuramente custos e complexidade de um SaaS multi-tenant.
- Projetar fronteiras e contratos que permitam evolução futura para multiusuário/multiempresa.
- Construir módulos desacoplados sobre um núcleo compartilhado.
- Não automatizar publicação, compra, gasto com anúncios ou contato comercial sem autorização explícita.
- Aplicar Bounded Efficiency, Explainability e Observability desde a primeira capacidade técnica.
- Implementação autorizada somente dentro do escopo aprovado em docs/MVP-001-SCOPE.md, preservando os gates de segurança e aprovação humana.

## Estado atual
Este repositório contém documentação de produto, arquitetura, roadmap, backlog e governança, além de um núcleo Python inicial para importação autorizada de tendências, processamento de sinais, geração determinística de rascunhos e adaptador OpenPost draft-only. A aplicação web e os conectores de marketplace ao vivo ainda não foram iniciados. O primeiro experimento comercial interno foi organizado como **ICS Affiliate Pilot 001**, com hipótese inicial no nicho de utilidades práticas para casa/cozinha/organização, operação faceless e orçamento incremental de R$ 0. Consulte [o plano do piloto](experiments/affiliate-pilot-001/README.md).

## Documentos
- [Visão do produto](docs/PRODUCT-VISION.md)
- [Requisitos](docs/PRODUCT-REQUIREMENTS.md)
- [Arquitetura proposta](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Agentic Content & Commerce Roadmap](docs/ICS-AGENTIC-CONTENT-ROADMAP.md)
- [Agentic Commerce Opportunities 2027](docs/AGENTIC-COMMERCE-OPPORTUNITIES-2027.md)
- [Backlog mestre](backlog/BACKLOG.md)
- [Governança de IA](docs/AI-GOVERNANCE.md)
- [Segurança](docs/SECURITY-STANDARD.md)
- [Observabilidade](docs/OBSERVABILITY-STANDARD.md)
- [Padrão de avaliação](docs/EVALUATION-STANDARD.md)
- [Registro de fontes](docs/SOURCES-REGISTER.md)
- [ICS Affiliate Pilot 001 — plano de execução](experiments/affiliate-pilot-001/README.md)
- [Pesquisa e seleção de nicho](experiments/affiliate-pilot-001/NICHE-RESEARCH.md)
- [Plano do experimento de 14 dias](experiments/affiliate-pilot-001/EXECUTION-PLAN.md)
- [Scorecard de produtos](experiments/affiliate-pilot-001/PRODUCT-SCORECARD.md)
- [Playbook de conteúdo faceless](experiments/affiliate-pilot-001/CONTENT-PLAYBOOK.md)
- [Prontidão dos programas de afiliados](experiments/affiliate-pilot-001/PLATFORM-READINESS.md)
- [ADR-001](docs/architecture-decisions/ADR-001-internal-first-saas-ready.md)
- [ADR-002 — Isolated Data Intelligence Pilot 001](docs/architecture-decisions/ADR-002-data-intelligence-pilot-001.md)
- [Data Intelligence Pilot 001 — technical plan](experiments/data-intelligence-pilot-001/TECHNICAL-PLAN.md)
- [Data Intelligence Pilot 001 — validation plan](experiments/data-intelligence-pilot-001/VALIDATION-PLAN.md)
- [Data Intelligence Pilot 001 — AI handoff](experiments/data-intelligence-pilot-001/HANDOFF.md)
- [Núcleo Python de automação de afiliados](docs/affiliate-automation-python.md)

## Estados do backlog
`IDEA` → `BACKLOG` → `READY` → `IN PROGRESS` → `REVIEW` → `DONE`  
Alternativos: `DEFERRED`, `REJECTED`.

## Primeiro experimento comercial — Affiliate Pilot 001
- Modelo: afiliados de marketplaces; sem estoque, fabricação ou compra de amostras.
- Plataformas-alvo: Shopee, TikTok Shop, Mercado Livre e Amazon, condicionadas à elegibilidade e às regras vigentes.
- Formato: perfil novo, vídeos verticais faceless, narração e edição.
- Hipótese inicial de nicho: utilidades práticas para casa, cozinha e organização; sujeita a comparação com beleza e acessórios tecnológicos.
- Orçamento incremental: R$ 0; sem mídia paga, ferramentas pagas ou compras de produtos.
- Execução assistida: publicação e ações externas somente após revisão e aprovação humana.

## Não objetivos iniciais
- SaaS público e billing multi-tenant.
- Publicação autônoma em redes sociais.
- Compra automática ou gestão autônoma de mídia.
- Clonagem de pessoa real sem autorização verificável.
- Scraping que viole termos de plataforma, controles de acesso ou privacidade.
- Editor de vídeo completo.

## Evolução documental — Agentic Content & Commerce
A proposta [ICS Agentic Content & Commerce Roadmap](docs/ICS-AGENTIC-CONTENT-ROADMAP.md) detalha Market Intelligence, Product Intelligence, Content Engine, GPEC, biblioteca versionada de frameworks/Skills, evals, Bounded Efficiency, Explainability e Observability. É planejamento complementar; não autoriza implementação nem altera os gates de aprovação vigentes.

## Execução no portfólio 2027
O ICS é a prioridade comercial principal, com alocação-base de 12 horas semanais. Consulte [Portfolio Execution Commitments 2027](docs/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md) e o contrato comum [Portfolio Execution Control (PIA)](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). A regra é priorizar evidência de clientes, ofertas, vendas e margem; novas funcionalidades não substituem validação comercial sem trade-off explícito.


## MVP 001 — Affiliate Engine (escopo aprovado em 2026-12-10)

O primeiro MVP executará um fluxo completo e restrito: oportunidade de produto → scorecard com evidências → pacote de conteúdo faceless → aprovação humana → rascunho no OpenPost → publicação autorizada → importação de resultados de afiliados.

- OpenPost será uma aplicação separada, com banco e mídia próprios.
- O proprietário acessará tudo pelo navegador; não haverá instalação local.
- Oracle Cloud Always Free é apenas a opção preferencial, condicionada à disponibilidade real de recursos gratuitos.
- O orçamento incremental continua em R$ 0; não autorizar upgrades ou serviços pagos por inferência.

Documentação oficial do escopo: [MVP 001](docs/MVP-001-SCOPE.md), [HANDOFF](HANDOFF.md) e [protocolo obrigatório de handoff](docs/HANDOFF-PROTOCOL.md).

### Execução técnica do núcleo Python

Os comandos abaixo são destinados a desenvolvimento e validação do pacote; não substituem a experiência final pelo navegador aprovada para o proprietário.

```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e .
affiliate-automation run --input ./trends.json --output ./out/run.json
```

O exemplo usa apenas um arquivo local com dados capturados manualmente ou por fonte autorizada. OpenPost só recebe um rascunho se uma aprovação humana versionada for fornecida pelo fluxo de integração; não existe publicação autônoma.
