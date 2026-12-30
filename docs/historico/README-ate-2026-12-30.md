# Intelligence Commerce Studio

## Owner operating mode — cloud only

**The owner uses ICS through a browser. No local installation, terminal commands, local database, or local server is required or expected.** Local SQLite/Streamlit instructions elsewhere in this historical README are for developer/test compatibility only; they are not the approved owner workflow and do not represent a cloud deployment.

The cloud-only operating contract, cost restrictions, and deployment gates are documented in [CLOUD-ONLY-OWNER-CONTRACT-001](../nuvem/CLOUD-ONLY-OWNER-CONTRACT-001.md). The private browser Owner Workspace is implemented in source, but live hosted deployment, interactive browser E2E, provider-managed backup/restore, and production readiness remain pending; a green CI run alone does not mean the cloud application is deployed.

Current provider comparison: [CLOUD-PROVIDER-FEASIBILITY-001](../nuvem/CLOUD-PROVIDER-FEASIBILITY-001.md). Railway Free is staging-only and requires separate approval before provisioning.

## Market Intelligence & Affiliate Pilot 001 — implementação local em revisão

A branch `feat/market-intelligence-pilot-001` evolui a main com painel privado loopback, administrador local único, catálogo persistente, fontes, score comercial, comparação de ofertas, links manuais, campanhas e exportação para parceiras externas. Os seis módulos continuam preservados. Veja [operação e Windows CMD](../STUDIO-LOCAL.md) e [matriz/evidências](../validation/STUDIO-2026-12-13.md). Provedores externos e publicação permanecem desativados por padrão. Nenhuma oferta, comissão ou venda foi presumida. As seções históricas abaixo não descrevem integralmente esta branch.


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
Este repositório contém documentação de produto, arquitetura, roadmap, backlog e governança, além de um núcleo Python inicial para importação autorizada de tendências, processamento de sinais, geração determinística de rascunhos e adaptador OpenPost draft-only. A aplicação web e os conectores de marketplace ao vivo ainda não foram iniciados. O primeiro experimento comercial interno foi organizado como **ICS Affiliate Pilot 001**, com hipótese inicial no nicho de utilidades práticas para casa/cozinha/organização, operação faceless e orçamento incremental de R$ 0. Consulte [o plano do piloto](../../experiments/affiliate-pilot-001/README.md).

## Documentos
- [Visão do produto](../PRODUCT-VISION.md)
- [Requisitos](../PRODUCT-REQUIREMENTS.md)
- [Arquitetura proposta](../ARCHITECTURE.md)
- [Roadmap](../ROADMAP.md)
- [Agentic Content & Commerce Roadmap](../ideias/ICS-AGENTIC-CONTENT-ROADMAP.md)
- [Agentic Commerce Opportunities 2027](../ideias/AGENTIC-COMMERCE-OPPORTUNITIES-2027.md)
- [Backlog mestre](../../backlog/BACKLOG.md)
- [Governança de IA](../padroes/AI-GOVERNANCE.md)
- [Segurança](../padroes/SECURITY-STANDARD.md)
- [Observabilidade](../padroes/OBSERVABILITY-STANDARD.md)
- [Padrão de avaliação](../padroes/EVALUATION-STANDARD.md)
- [Registro de fontes](../padroes/SOURCES-REGISTER.md)
- [ICS Affiliate Pilot 001 — plano de execução](../../experiments/affiliate-pilot-001/README.md)
- [Pesquisa e seleção de nicho](../../experiments/affiliate-pilot-001/NICHE-RESEARCH.md)
- [Plano do experimento de 14 dias](../../experiments/affiliate-pilot-001/EXECUTION-PLAN.md)
- [Scorecard de produtos](../../experiments/affiliate-pilot-001/PRODUCT-SCORECARD.md)
- [Playbook de conteúdo faceless](../../experiments/affiliate-pilot-001/CONTENT-PLAYBOOK.md)
- [Prontidão dos programas de afiliados](../../experiments/affiliate-pilot-001/PLATFORM-READINESS.md)
- [ADR-001](../architecture-decisions/ADR-001-internal-first-saas-ready.md)
- [ADR-002 — Isolated Data Intelligence Pilot 001](../architecture-decisions/ADR-002-data-intelligence-pilot-001.md)
- [Data Intelligence Pilot 001 — technical plan](../../experiments/data-intelligence-pilot-001/TECHNICAL-PLAN.md)
- [Data Intelligence Pilot 001 — validation plan](../../experiments/data-intelligence-pilot-001/VALIDATION-PLAN.md)
- [Data Intelligence Pilot 001 — AI handoff](../../experiments/data-intelligence-pilot-001/HANDOFF.md)
- [Núcleo Python de automação de afiliados](../integracoes/affiliate-automation-python.md)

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
A proposta [ICS Agentic Content & Commerce Roadmap](../ideias/ICS-AGENTIC-CONTENT-ROADMAP.md) detalha Market Intelligence, Product Intelligence, Content Engine, GPEC, biblioteca versionada de frameworks/Skills, evals, Bounded Efficiency, Explainability e Observability. É planejamento complementar; não autoriza implementação nem altera os gates de aprovação vigentes.

## Execução no portfólio 2027
O ICS é a prioridade comercial principal, com alocação-base de 12 horas semanais. Consulte [Portfolio Execution Commitments 2027](../ideias/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md) e o contrato comum [Portfolio Execution Control (PIA)](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). A regra é priorizar evidência de clientes, ofertas, vendas e margem; novas funcionalidades não substituem validação comercial sem trade-off explícito.


## MVP 001 — Affiliate Engine (escopo aprovado em 2026-12-10)

O primeiro MVP executará um fluxo completo e restrito: oportunidade de produto → scorecard com evidências → pacote de conteúdo faceless → aprovação humana → rascunho no OpenPost → publicação autorizada → importação de resultados de afiliados.

- OpenPost será uma aplicação separada, com banco e mídia próprios.
- O proprietário acessará tudo pelo navegador; não haverá instalação local.
- Oracle Cloud Always Free é apenas a opção preferencial, condicionada à disponibilidade real de recursos gratuitos.
- O orçamento incremental continua em R$ 0; não autorizar upgrades ou serviços pagos por inferência.

Documentação oficial do escopo: [MVP 001](../MVP-001-SCOPE.md), [HANDOFF](../../HANDOFF.md) e [protocolo obrigatório de handoff](../padroes/HANDOFF-PROTOCOL.md).

### Execução técnica do núcleo Python

Os comandos abaixo são destinados a desenvolvimento e validação do pacote; não substituem a experiência final pelo navegador aprovada para o proprietário.

```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e .
affiliate-automation run --input ./trends.json --output ./out/run.json
```

O exemplo usa apenas um arquivo local com dados capturados manualmente ou por fonte autorizada. OpenPost só recebe um rascunho se uma aprovação humana versionada for fornecida pelo fluxo de integração; não existe publicação autônoma.

## Opportunity Radar 001 — interface local/offline

Na branch `feat/opportunity-radar-001-local-mvp`, a nova interface Streamlit complementa o painel local existente e reutiliza o backend Python/SQLite. Ela não habilita provedores externos, APIs comerciais, Telegram, publicação ou cloud.

```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[app]"
export ICS_LOCAL_OPERATOR_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
streamlit run streamlit_app.py --server.address 127.0.0.1
```

No Windows PowerShell, configure a variável com `$env:ICS_LOCAL_OPERATOR_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"` e execute `streamlit run streamlit_app.py --server.address 127.0.0.1`. O token deve ter pelo menos 24 caracteres e não deve ser salvo no Git. Sem token válido, o app não abre o SQLite. O banco usa o diretório legado `~/ICS-Studio/studio.sqlite3` (`%LOCALAPPDATA%/ICS-Studio/studio.sqlite3` no Windows); `ICS_STUDIO_DB` pode apontar para outro caminho local privado.

Leia [a decisão/limitações de implementação](../opportunity-radar-001/IMPLEMENTATION-DECISION.md) e [a direção de motion graphics acessíveis](../opportunity-radar-001/MOTION-GRAPHICS.md). Este MVP local não equivale a autenticação OIDC ou privacidade cloud; não o exponha em rede pública.
