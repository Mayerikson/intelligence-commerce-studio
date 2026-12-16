# Backlog mestre

**Estado inicial:** planejamento. Todos os itens são BACKLOG/IDEA; nenhum está READY ou IN PROGRESS.

## P0 — Fundação e controles
| ID | Item | Resultado | Dependência |
|---|---|---|---|
| ICS-001 | Definir casos de uso internos prioritários | Fluxo inicial e resultado claros | — |
| ICS-002 | Especificar arquitetura modular e contratos | Fronteiras documentadas | 001 |
| ICS-003 | Threat model e classificação de dados | Riscos e controles identificados | 001 |
| ICS-004 | Orçamento/limites por tarefa de IA | Custos, retries, timeouts e concorrência delimitados | 002 |
| ICS-005 | Registro de evidências e proveniência | Recomendações rastreáveis | 002 |
| ICS-006 | Aprovação humana e auditoria | Nenhuma ação externa sem autorização | 003 |
| ICS-007 | Logs, métricas e traces mínimos | Execuções diagnosticáveis | 002 |

## P1 — Inteligência e produção
| ID | Item | Resultado | Dependência |
|---|---|---|---|
| ICS-101 | Comparador de nichos | Critérios, fontes e incerteza | 005 |
| ICS-102 | Mapa de dores, desejos e objeções | Problemas priorizados por evidência | 101 |
| ICS-103 | Análise de concorrência | Ofertas e diferenciais comparados | 101 |
| ICS-104 | Ficha/scorecard de produto | Candidato avaliado | 005 |
| ICS-105 | Modelo de margem e custos | Margem estimada com premissas | 104 |
| ICS-106 | Avaliação de logística/devoluções | Riscos e lacunas visíveis | 104 |
| ICS-107 | Brief, ângulos e ganchos | Ideias vinculadas a público/evidência | 104 |
| ICS-108 | Roteiro curto e cenas | Conteúdo estruturado | 107 |
| ICS-109 | Adaptação por canal/formato | Variantes adequadas | 108 |
| ICS-110 | Evals editoriais e factualidade | Regressões detectadas | 005,108 |
| ICS-111 | Produção em lote com limites | Reuso sem custo descontrolado | 004,108 |

## P2 — Distribuição e conversão
| ID | Item | Resultado | Dependência |
|---|---|---|---|
| ICS-201 | Calendário editorial | Planejamento de ativos | 109 |
| ICS-202 | Conectores oficiais | Integração permitida e auditável | 003,006 |
| ICS-203 | Links e tracking | Origem/resultado atribuíveis | 201 |
| ICS-204 | Ofertas e afiliados | Ofertas e comissões registradas | 104 |
| ICS-205 | Funis e landing pages | Caminho até conversão | 203 |
| ICS-206 | Aprovação de publicação | Autorização e histórico | 006,202 |

## P3 — Expansão
| ID | Item | Resultado | Dependência |
|---|---|---|---|
| ICS-301 | Criador assistido de e-books/low-ticket | Conteúdo baseado em pesquisa | 101,110 |
| ICS-302 | Esteira de produtos | Ofertas complementares | 204 |
| ICS-303 | UGC/avatar/influenciador sintético | Ativos com consentimento/transparência | 003,110 |
| ICS-304 | Biblioteca de ativos | Reuso e versionamento | 111 |
| ICS-305 | Analytics de desempenho | Métricas de conteúdo/campanha/negócio | 007,203 |
| ICS-306 | Preparação SaaS multi-tenant | Isolamento, billing e suporte | Evidência de demanda externa |

## Ideias para pesquisa futura
Formatos POV/UGC; biblioteca de prompts versionada; prospecção UGC sem disparos; análise de comentários como sinal de demanda; comparação afiliado/marca própria/marketplace/dropshipping; geração de produtos digitais a partir de problemas validados.

## Descartado ou bloqueado
Compra de seguidores/engajamento artificial; bypass de limites ou scraping não autorizado; depoimentos/provas sociais fabricados; clonagem de identidade/voz sem consentimento e direitos documentados.

## P4 — Agentic Content & Commerce (proposta documental)
Documento: [docs/ICS-AGENTIC-CONTENT-ROADMAP.md](../docs/ICS-AGENTIC-CONTENT-ROADMAP.md).
- ICS-401 Definir contratos de Market Opportunity Brief, Product Scorecard e Content Brief.
- ICS-402 Versionar framework GPEC e rubrica de avaliação.
- ICS-403 Criar registry de frameworks/Skills com proveniência, licença, validade e versão.
- ICS-404 Definir schema de evidências, claims, hipóteses e incertezas.
- ICS-405 Definir budgets, métricas, eventos e critérios de abstenção por workflow.
- ICS-406 Criar fixtures e baseline para Market Intelligence, Product Intelligence e Content Engine.
- ICS-407 Comparar baseline com Few-shot e Skills especializadas.
- ICS-408 Avaliar integração de tracking/analytics com dados autorizados.
- ICS-409 Avaliar módulos especializados; agentes separados apenas com ganho demonstrado.
**Aceite:** fontes permitidas; claims rastreáveis; cálculos reproduzíveis; rubricas versionadas; custo/latência dentro de limites; revisão humana; sem ações externas automáticas. Itens propostos, não implementados.


## P5 — Portfolio Execution Control integration (2027)
Documento específico: [docs/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md](../docs/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md). Contrato transversal: [PIA PEC](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md).
- ICS-501 Definir compromisso semanal e resultado comercial principal.
- ICS-502 Registrar capacidade planejada versus horas reais.
- ICS-503 Adicionar check-in diário com evidências de clientes, ofertas e vendas.
- ICS-504 Criar scorecard semanal do funil e margem de contribuição.
- ICS-505 Sinalizar scope creep e mudanças de prioridade sem trade-off.
- ICS-506 Produzir relatório mensal de progresso da meta comercial.
**Aceite:** alocação-base de 12h/semana; ≥50% do tempo em trabalho de mercado/cliente/oferta/venda/análise; evidência de vendas e margem; sem despesas pagas sem caixa e aprovação; nenhum compromisso novo desloca outro silenciosamente.


## ICS Affiliate Pilot 001 — primeiro experimento comercial
Plano operacional: [experiments/affiliate-pilot-001/README.md](../experiments/affiliate-pilot-001/README.md).

| Issue | Prioridade | Item | Gate |
|---|---|---|---|
| [#6](https://github.com/Mayerikson/intelligence-commerce-studio/issues/6) | P0 | Comparar nichos e aprovar hipótese comercial | Scorecard com evidências; owner aprova nicho |
| [#7](https://github.com/Mayerikson/intelligence-commerce-studio/issues/7) | P0 | Validar elegibilidade e regras dos quatro programas | Matriz oficial, datada e sem requisitos presumidos |
| [#8](https://github.com/Mayerikson/intelligence-commerce-studio/issues/8) | P1 | Selecionar e pontuar dez produtos | 10 fichas; pelo menos 3 candidatos viáveis |
| [#9](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9) | P1 | Produzir e testar dez vídeos faceless originais | 10 peças aprovadas, claims e direitos revisados |
| [#10](https://github.com/Mayerikson/intelligence-commerce-studio/issues/10) | P1 | Medir funil, comissões e decidir próximo ciclo | Relatório de 14 dias com dados atribuídos |

**Status:** planejamento preparado; não marcar tarefas como DONE até haver evidência. O nicho casa/cozinha/organização é uma hipótese inicial, não uma decisão de mercado comprovada.


## P0 — MVP 001 implementation (approved 2026-12-10)

Scope: [docs/MVP-001-SCOPE.md](../docs/MVP-001-SCOPE.md). Cross-agent handoff: [HANDOFF.md](../HANDOFF.md).

| Issue | Item | Acceptance |
|---|---|---|
| [#6](https://github.com/Mayerikson/intelligence-commerce-studio/issues/6) | Compare niches and approve niche | Dated evidence and owner-approved niche |
| [#7](https://github.com/Mayerikson/intelligence-commerce-studio/issues/7) | Validate affiliate program eligibility/rules | At least one accessible program and official current terms |
| [#12](https://github.com/Mayerikson/intelligence-commerce-studio/issues/12) | Deploy OpenPost separately on free cloud | HTTPS, persistence, backup/restore, security verified; no paid resource |
| [#13](https://github.com/Mayerikson/intelligence-commerce-studio/issues/13) | Build ICS MVP 001 vertical slice | Product score → content package → approval → OpenPost draft → results import; tests pass |

P1 after the vertical slice:
- #8 score the first 10 products with actual program data.
- #9 produce up to 10 faceless videos with verified rights/claims and approval.
- #10 measure clicks, attributed/approved/cancelled orders and commissions for 14 days after the first approved publication.

Do not close or mark work DONE based only on documentation. Require implementation evidence and acceptance tests.


## P6 — Free Compute Orchestrator (proposta; R$ 0)
Documento de arquitetura e fases: [docs/ROADMAP.md — Free Compute Orchestrator](../docs/ROADMAP.md#free-compute-orchestrator--infraestrutura-gratuita-e-híbrida-proposta).

| ID | Item | Resultado | Dependência |
|---|---|---|---|
| ICS-601 | Validar elegibilidade Oracle Always Free no Brasil | Matriz de região, cadastro, capacidade, cotas, inatividade e storage | — |
| ICS-602 | Prova de conceito OCI ARM CPU | Worker leve com fila e health check, sem produção | 601 + autorização |
| ICS-603 | Definir contrato de executor e estados de job | Interface provider-neutral, idempotência, timeout, retry e artefatos | 602 |
| ICS-604 | Adaptador Kaggle GPU experimental | Execução temporária com quota/artefatos registrados | 603 |
| ICS-605 | Scheduler quota-aware com fail-closed | Seleção por recurso e pausa ao esgotar cota; sem fallback pago | 603,604 |
| ICS-606 | Comparar outros free tiers e GPU gratuita | Matriz oficial de compatibilidade/custo/termos | 601,604 |

**Aceite:** execução comprovada CPU+GPU em recursos gratuitos, custo observado R$ 0, artefatos íntegros, limites respeitados e ausência de cobrança automática. Todos os itens permanecem propostos; não provisionar contas/recursos nem ativar trial/upgrade sem autorização separada.
