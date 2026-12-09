# Intelligence Commerce Studio

**Status:** planejamento aprovado; implementação não iniciada  
**Versão documental:** 0.1.0  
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
- Não iniciar implementação até a fundação estar especificada e aprovada.

## Estado atual
Este repositório contém exclusivamente documentação de produto, arquitetura proposta, roadmap, backlog e governança. Não contém aplicação executável, infraestrutura, integrações ou agentes.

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
- [ADR-001](docs/architecture-decisions/ADR-001-internal-first-saas-ready.md)

## Estados do backlog
`IDEA` → `BACKLOG` → `READY` → `IN PROGRESS` → `REVIEW` → `DONE`  
Alternativos: `DEFERRED`, `REJECTED`.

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
O ICS é a prioridade comercial principal, com alocação-base de 12 horas semanais. Consulte [Portfolio Execution Commitments 2027](PORTFOLIO-EXECUTION-COMMITMENTS-2027.md) e o contrato comum [Portfolio Execution Control (PIA)](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). A regra é priorizar evidência de clientes, ofertas, vendas e margem; novas funcionalidades não substituem validação comercial sem trade-off explícito.
