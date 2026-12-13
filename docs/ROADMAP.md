# Roadmap

**Status:** proposto; nenhuma fase de implementação iniciada. Fases são gates, não prazos prometidos.

| Fase | Objetivo | Entregáveis | Gate de saída |
|---|---|---|---|
| 0. Fundação | Validar escopo e governança | Visão, requisitos, arquitetura, ADRs, threat model, critérios de aceitação | Escopo e riscos aprovados |
| 1. Market Intelligence | Descobrir oportunidades | Nichos, dores, audiência, concorrência e evidências | Recomendações reproduzíveis e auditáveis |
| 2. Product Intelligence | Avaliar produtos | Ficha, demanda, margem, logística e risco | Decisão sustentada por dados suficientes |
| 3. Content Engine | Produzir e avaliar conteúdo | Brief, ganchos, roteiros, cenas, variações e evals | Qualidade aceita em casos de referência e revisão humana |
| 4. Distribution & Commerce | Conectar conteúdo a canais e ofertas | Calendário, conectores autorizados, tracking e funis | Integrações conformes e ações aprovadas/auditadas |
| 5. Analytics & Expansion | Aprender com resultados | Métricas, atribuição, e-books/low-ticket e expansão | Dados reais justificam expansão |

## Sequência
Fase 0 → 1 → 2 → 3. Fases 4 e 5 avançam após validar o fluxo de oportunidade até conteúdo. Segurança, Bounded Efficiency, Explainability e Observability são transversais desde a primeira implementação.

## Promoção de backlog
IDEA → BACKLOG: problema claro e alinhamento à visão.  
BACKLOG → READY: escopo, dependências, riscos, evidências e aceitação definidos.  
READY → IN PROGRESS: capacidade e prioridade aprovadas.  
REVIEW → DONE: testes/evals, segurança, observabilidade e homologação concluídos.

## Explicitamente adiados
SaaS público, multi-tenancy completo e billing; publicação autônoma; compra automática e mídia paga autônoma; clone de pessoa sem consentimento/direitos; editor proprietário completo; rede de agentes sem necessidade comprovada.

## Extensão proposta — Agentic Content & Commerce Roadmap
Documento complementar: [ICS-AGENTIC-CONTENT-ROADMAP.md](ICS-AGENTIC-CONTENT-ROADMAP.md).

- **P0:** contratos de Market Opportunity Brief, Product Scorecard e Content Brief; rubrica GPEC; proveniência e limites.
- **P1:** primeiro workflow interno assistido, com evidências, cálculos determinísticos e revisão humana.
- **P2:** tracking e analytics com dados autorizados; experimentos controlados.
- **P3:** módulos/Skills especializados; agentes separados somente se evals demonstrarem ganho.
- **DEFERRED:** squads, runtime multiagente, publicação/prospecção/compra autônomas e SaaS público.

A extensão complementa as fases oficiais sem antecipar distribuição, operação autônoma ou implementação.


## Execução no portfólio — 2027

- [ ] Proteger uma alocação-base de 12 horas semanais para ICS.
- [ ] Direcionar pelo menos metade do tempo a descoberta de clientes, oferta, conteúdo comercial, distribuição, vendas e análise — não apenas programação.
- [ ] Definir uma hipótese comercial e um resultado principal por semana.
- [ ] Registrar leads, conversas qualificadas, propostas, vendas pagas, reembolsos, custos variáveis e margem de contribuição.
- [ ] Registrar diariamente horas planejadas/realizadas, evidência e tarefas deslocadas.
- [ ] Exigir trade-off explícito para cada nova tarefa que entre em execução.
- [ ] Revisar mensalmente o progresso para a meta atribuída de receita bruta mensal em dezembro de 2027; o valor oficial está pendente de confirmação do proprietário, pois os documentos divergem entre R$ 3.500 e R$ 5.000.

Contrato comum: [Portfolio Execution Control (PIA)](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). Compromissos específicos: [Portfolio Execution Commitments 2027](PORTFOLIO-EXECUTION-COMMITMENTS-2027.md).

**Gate de execução:** READY exige hipótese, público, escopo, evidência, orçamento, dependências e critério de aceite; progresso comercial é medido por evidência de cliente e resultado econômico, não por volume de código.

## Distribution & Commerce — OpenPost evaluation record

OpenPost adoption is approved for the bounded ICS MVP 001 as a separate service, conditional on free cloud capacity, license/security review and verification of the exact social-channel capability. It does not authorize autonomous publishing or paid infrastructure. See [OPENPOST-ADOPTION-DECISION.md](OPENPOST-ADOPTION-DECISION.md).


## Experimento comercial interno — ICS Affiliate Pilot 001 (2026-12-10)

Este piloto é uma validação comercial manual e assistida, não uma autorização para antecipar a implementação da aplicação ou integrações automáticas.

- **Modelo:** afiliados de marketplaces; sem estoque, produto próprio, compra de amostras ou mídia paga.
- **Formato:** novo perfil faceless, com narração e edição.
- **Nicho candidato:** utilidades práticas para casa/cozinha/organização; hipótese provisória a comparar com beleza e acessórios tecnológicos.
- **Canais/programas:** Shopee, TikTok Shop, Mercado Livre e Amazon, conforme elegibilidade, regras e disponibilidade de mídia.
- **Ciclo:** 14 dias após a primeira publicação aprovada; 10 produtos avaliados e até 10 vídeos originais.
- **Orçamento:** R$ 0 incremental.

**Gate de saída:** evidência rastreável de publicação, cliques, pedidos atribuídos, vendas aprovadas, comissões e cancelamentos; decisão documentada de continuar, ajustar ou trocar nicho. Visualizações isoladas não comprovam vendas.

Plano e templates: [experiments/affiliate-pilot-001/README.md](../experiments/affiliate-pilot-001/README.md). Issues: #6 nicho, #7 elegibilidade, #8 produtos, #9 conteúdo, #10 mensuração.


## Approved delivery slice — MVP 001

The owner approved the MVP scope in [MVP-001-SCOPE.md](MVP-001-SCOPE.md). The earlier phase sequencing is retained as the broader product roadmap; this narrow vertical slice is the authorized first implementation:

1. Evidence-backed product candidate and deterministic scorecard.
2. Sourced faceless content package.
3. Version-bound human approval.
4. OpenPost draft creation through a documented API/SDK adapter.
5. Explicit approval before schedule/publication.
6. Affiliate report import and reconciliation.
7. Minimal dashboard showing source, reporting window and unknown values.

The first real test starts with one eligible affiliate program and one eligible social channel. Four-marketplace integrations, SaaS, autonomous publication and paid spend remain deferred.


## Reconferência de 13/12/2026

Auditoria em `audit/mvp001-homologacao-2026-12-13`, base exata `cdd5441b5fef6a7ea23603db6cc61dc92ced7af2` da #27. Issue #13. 41 testes Linux passaram e smoke HTTP das três identidades e restauração SQLite passaram. Homologação Windows do proprietário e aceite formal pendentes. MVP 001 IN REVIEW. Próxima ação única é a homologação Windows nesta revisão. Evidências e dependências no [registro de auditoria](audits/MVP-001-HOMOLOGACAO-2026-12-13.md). Este registro atualiza as afirmações históricas anteriores de ausência de painel e PRs. Sem merge ou operação comercial.
