## Campaign Source Intake 001 — checkpoint de integração em 15/12/2026

A PR [#56](https://github.com/Mayerikson/intelligence-commerce-studio/pull/56) foi integrada à `main` por Squash Merge no commit [`4908378`](https://github.com/Mayerikson/intelligence-commerce-studio/commit/4908378a347f7778622c69b9c5209f5821277274), após quatro jobs de CI hospedada passarem em Ubuntu e Windows (Market Intelligence Pilot e homologação completa). A branch de integração estava 0 commits atrás da main e 2 à frente. Foram integrados cinco arquivos: parser do workbook, integração no serviço/UI, auditoria e testes.

O fluxo preserva seis registros de origem e 17 linhas de agenda; verificação de identidade exige evidência direta e criação de produto candidato é uma ação separada. Candidatos permanecem não aprovados e nenhuma oferta é criada automaticamente. O workbook original ainda NÃO foi importado no banco operacional. Sem API de marketplace, scraping, publicação, gasto, deploy ou ativação de provedor.

A PR #54 permanece aberta e Draft, sem merge; #56 é a rota validada de integração para o mesmo conteúdo. Esta integração técnica não equivale ao aceite comercial/operacional da campanha.

**Gate seguinte:** antes de iniciar infraestrutura híbrida, cloud, execução agêntica ou novos custos, reconciliar a entrega ativa no `portfolio/active-delivery.yml` do AVP. No snapshot consultado, permanece ativa `ICS-OR-001-HOMOLOGATION`, com verificações de auditoria, validação nativa Windows e aceite pendentes. Não iniciar nova entrega nem alterar prioridades sem decisão explícita do Founder. Manter cloud, provedores externos, LIVE01, Telegram, publicação e gastos desativados.

---

# Roadmap do Intelligence Commerce Studio

## Fechamento Research & Evidence 001 — offline PASS / PR #40 IN REVIEW

Código congelado d663362c7c4bc26d7f166504e04737d515c04bb4. CI 49166284989 SUCCESS: 122 testes em Ubuntu/Windows, ensaios anterior/novo PASS. Linux local 122/122, dois ensaios e Chromium novo/legado PASS. Windows 10.0.19045.6466, Python 3.12.15: proprietário executou em novo worktree detached, 122 testes em 31,715 s e ambos ensaios PASS, todos exit 0; Chrome/Playwright 1.62.1 novo PASS, exit 0. Hashes nativos das três capturas registrados como fornecidos pelo operador; arquivos nativos não foram baixados. Novo worktree terminou limpo, main local documental/patch e worktrees anteriores preservados. Servidor de teste 8767 encerrado normalmente. Não confundir esses resultados com pesquisa real: LIVE01 NOT_RUN, providers operacionais desativados.

[Relatório/AC01–17 e limitações](validation/RESEARCH-EVIDENCE-001.md), ADR-006 e manual atualizados. Store/runtime/ledger internos/scoring/testes anteriores não alterados. Implementação usa contratos e padrões documentais Biblr remoto fixado, sem modificar Biblr. Independent false continua significando autorrevisão pelo mesmo agente; não atribuir independência à CI ou à operação assistida. Estimativa de planejamento 46–74 h, 6 h/dia e 18 h em três dias; não se declarou essa estimativa como horas efetivamente trabalhadas.

Próxima ação única: revisão humana da PR #40 e aceite offline. Merge e LIVE01 exigem decisões separadas. Nenhuma conta real, despesa, publicação ou integração definitiva realizada. Os checkpoints anteriores abaixo são históricos e não substituem este fechamento.


## Research & Evidence 001 — implementação autorizada, PR #40 Draft

Base aprovada #39 `4a1b0ef312e9cfdf803ff6f568174cddf6992722`, branch feat/research-evidence-001 em worktree próprio. main e heads #35–#39 preservados. Antes do código, commit 599f1f9 alinhou 18 h nos primeiros três dias (6 h/dia, 46–74 h / 8–13 dias) e explicou Independent false: mesmo agente implementa/autorrevisa; revisão independente de código NOT_RUN. Aprovação humana do plano não foi tratada como revisão independente do código.

Checkpoint 3 em validação: 122/122 testes Linux (94 anteriores +28 novos), sem skips/ResourceWarnings; filtro por preço comprovado retorna NOT_COMPARABLE fora do briefing, mantendo valor conhecido. CI do checkpoint 2 `240f47ccab1580127207fd50ee5688115fbd8a42`, run 49146510990, passou Ubuntu/Windows com 121 testes, ensaios anterior/novo de HTTP/restart/restore. Chromium novo repetido após ajustes de revisão/ranking passou. Native Windows em preparação assistida, sem tocar no patch/worktrees do proprietário.

Checkpoint 2 em validação: 121 testes Linux (94 anteriores +27 novos), zero failures/errors/skips/ResourceWarnings. Ensaio HTTP novo passou busca falsa com runtime/ledger reais, revisão, um produto/duas ofertas, promoção repetida, reinício e restauração com proveniência; ensaio #38 preservado. Chromium novo e legado passaram, rede externa bloqueada, sem pageerrors; suite nova valida corpus de 12 casos anotados, moeda/origem de oferta, gates, cache opt-in de busca e concorrência. Código não altera Store, runtime/ledger internos, rubricas históricas ou testes anteriores. CI Ubuntu/Windows do checkpoint 1 passou; novo SHA será verificado. Windows 10 nativo do código novo ainda NOT_RUN; LIVE01 não autorizado.

Checkpoint 1: contratos, evidências com hashes/referências fixas sobre Store, extração estruturada sobre runtime/ledger ICS, indicadores independentes, revisão humana e promoção atômica ao catálogo, HTTP/UI e testes novos implementados. Linux local: 116/116 testes (94 anteriores +22 novos), zero failures/errors/skips/ResourceWarnings; ensaio integrado anterior PASS. Arquivos e SHAs do checkpoint no histórico/descrição da PR #40; código ainda IN REVIEW, não DONE. Windows CI e testes de navegador da nova interface em validação. Windows 10 nativo desta nova revisão ainda NOT_RUN, depende do operador; execução anterior no SHA #38 não certifica código novo.

Defaults externos desativados; gate adicional research_external_authorized falso. Sem credenciais reais, Biblr, publicação, merge, despesas ou LIVE01. Próximo checkpoint: ampliar casos de qualidade/proveniência, ensaio HTTP/restart/restore novo, browser e CI Ubuntu/Windows. Preservar cadastro manual como contingência e rubricas históricas. Nenhum resultado simulado equivale a pesquisa externa real.


## Research & Evidence 001 — plano proposto em 13/12/2026

Revisão documental solicitada pelo proprietário, ainda pendente de aprovação definitiva: consumer-fit-v1 separado de affiliate-economics-v1; cobertura própria e INSUFFICIENT_DATA, mínimo 90% com critérios críticos para adequação e 4/4 para monetização; comparação somente sob contexto/máscara comum elegível. commercial-v1/offer-price-v1 preservados. Mapeamento integral das evidências/candidatos para produto/ofertas com manifesto versionado de promoção, hashes/origem/método e testes de não perda/restart/restore. Dependência explícita main → #35 → #36 → #37 → #38 → #39; futura branch própria e PR Draft de implementação sobre o head aprovado da #39. AC01–AC17 e LIVE01 separados. Esta revisão continua exclusivamente documental, sem pesquisa externa, inferência, implementação, merge ou alterações no Biblr, com R$0.

Direção técnica aprovada pelo proprietário; implementação e ativação externa ainda aguardam aprovação. Plano na [PR #39](https://github.com/Mayerikson/intelligence-commerce-studio/pull/39), Draft; commit inicial documental `2b004f7cb4c90fe920f8a8f56f99ca9a18caed6e`. [Plano definitivo proposto](plans/RESEARCH-EVIDENCE-001.md), branch docs/research-evidence-001-plan, base #38 `2851b7fbb55637bc789acf122248a5e4ea873314`. Esta entrega é somente documental, em PR Draft própria. #35–#38 e main preservadas.

Escopo proposto integral: briefing → pesquisa → evidências → candidatos → ranking → aprovação → catálogo, com reuso de runtime/ledger/Store ICS e padrões documentais Biblr remoto `66677c54ec8085adfaf9dbe5ba07b00373162df7`. Biblr local informado `a9f2169898f48394db10abbf94319feb1708f8b7` está 264 commits atrás; não foi atualizado. Fontes/contas, preços e cotas gratuitas ainda exigem prova e autorização. Defaults externos desativados, R$0, seis módulos, público feminino/baixa e média renda, A/B/C e contingência manual preservados. K-Means/Market Basket FUTURE.

Atualização de evidência fornecida pelo proprietário após o relatório histórico abaixo: Windows 10, Python 3.12.15, 94/94 testes e integração win32 PASS, exit codes 0 no SHA #38. Painel abriu; configuração desativada, bloqueio da pesquisa, cadastro/histórico/aprovação de produto observados em capturas. Homologação visual foi pausada e não está integralmente aprovada; pesquisa real não foi homologada. Não sobrescrever registros anteriores como se já contivessem essa evidência.

Estimativa proposta 46–74 h; primeiros três dias cobrem somente parte offline. Nenhum código, teste ou configuração foi alterado neste marco. Próxima ação única: aprovar o plano definitivo revisado; depois criar branch própria e PR Draft de implementação com base no head aprovado da #39. Ativação live continua gate separado.


## Homologação integrada em 13/12/2026 — PARTIAL / Windows proprietário BLOCKED

PR [#38](https://github.com/Mayerikson/intelligence-commerce-studio/pull/38), Draft, branch audit/mvp-homologacao-2026-12-13, base #37 `43d62bfdea2467b821eeef23fdcacecf7f96f27c`. Código dos ensaios `1b141c36a02028427f29d4415ccd1d9899200ac7`. #35/#36/#37 reconciliadas, abertas e Draft; main preservada. Linux: 85/85 testes sem skips, fluxo HTTP comercial com duas ofertas, runtime simulado em processo separado, reinício/cache/quota, backup/restauração e Chromium passaram. Nova CI cobre também todos os 22 testes legados no Windows, sem exclusões.

O proprietário confirmou ausência de acesso ao Windows 10; instalação, diretório original, NTFS e fluxo nativo não foram verificados. Homologação nativa 0% executada; percentual global de implementação não aferível sem baseline ponderada. [Relatório, matriz, comandos CMD e evidências](validation/MVP-HOMOLOGATION-2026-12-13.md). Artefatos sanitizados com manifesto SHA-256. Mantidos seis módulos, administrador único, parceiras externas, defaults desativados e R$ 0. Correção P1 isolada reutiliza o writer JSONL privado da #27 cdd5441 para os dois erros os.fchmod reproduzidos no Windows CI, com nove testes de segurança adicionais; Linux 94/94 passou, sem skips. Código corrigido 3bfa08e; ensaios finais 3e50d7c2f572a026432267c89949973de7914462. CI integral 49137544049 SUCCESS: 94/94 Ubuntu e 94/94 Windows hospedado, sem skips/ResourceWarnings, integração em ambos PASS. Inspeção independente de DACL usa .NET Framework para evitar falha de autoload de módulo PowerShell. Nenhuma mudança em PR anterior, conta real, publicação ou merge. Próxima ação única: executar o roteiro no Windows 10 do proprietário e registrar o aceite/bloqueios.


## Persistent Cache & Budget Ledger 001 — etapa autorizada em 13/12/2026

Branch preparada `feat/persistent-cache-budget-001`, base da #36 e SHA inicial `29d0b5f34ef75235978861ac077efebb4b1b9360`, conferidos antes de alterações. A nova PR é Draft sobre feat/isolated-llm-runtime-001. Evolui Runtime pelo contrato Provider e usa somente o SQLite indicado por Store.path. As tabelas próprias runtime_migrations/ledger/claims/cache não substituem quota nem usam user_version.

Reserva diária e incremento de quota são atômicos com BEGIN IMMEDIATE. Cache público opt-in usa namespace estável não secreto, versão, TTL e limites. Lease vencida/timeout mantém UNKNOWN sem refund ou reenvio. Geração de conteúdo não usa cache persistente. Não se ativaram OpenRouter, Brave ou contas reais. Não se alteraram regras comerciais ou candidatos históricos.

Testes locais cobrem 85 casos, incluindo 59 regressões, processo interrompido, concorrência, limites e backup/restauração. Chromium offline passou. [ADR-005](architecture-decisions/ADR-005-persistent-cache-budget-ledger.md) e [validação](validation/PERSISTENT-CACHE-BUDGET-001.md) registram escopo, migração e limites.

Próxima prioridade é revisão humana e homologação da cadeia #35 → #36 → #37 no computador do proprietário. Não fazer merge, apagar pendências ou iniciar outra etapa sem autorização. Rollback preserva quota, histórico e tabelas aditivas, sem exclusão automática.


## Runtime LLM isolado — primeira etapa em 13/12/2026

Branch `feat/isolated-llm-runtime-001`, base da #35 `049e2798f23d1bf3c68029e67f765a23fd50fbaf`. Adaptação de contratos, orçamento prévio, cache de execução, JSON e circuit breaker do Biblr `66677c54ec8085adfaf9dbe5ba07b00373162df7`, sem importar vbp ou compartilhar bancos, credenciais e orçamento. [ADR-004](architecture-decisions/ADR-004-isolated-llm-runtime.md) e [validação](validation/LLM-RUNTIME-001.md).

59 testes locais passaram, incluindo as 41 regressões da #35. Catálogo, ofertas, links, campanhas e candidatos permanecem sem alteração. OpenRouter delega ao contrato novo, mantendo padrão desativado, preço zero, uma chamada por execução e quota diária anterior. Cache e deduplicação são somente em memória da execução. CI verifica runtime e Studio no Windows/Linux. Provedores reais e publicação não foram ativados.

Esta etapa é IN REVIEW e não autoriza a próxima. A recomendação posterior é cache e orçamento persistentes por projeto/finalidade, dependente de nova aprovação. Próxima ação única é revisar os resultados e aprovar individualmente esta PR, sem merge automático.


## Prioridade autorizada — preparação local em três dias, 13/12/2026

A entrega `feat/market-intelligence-pilot-001` implementa fluxo local privado de pesquisa configurável/manual, catálogo, score, links, conteúdos e exportação. Preserva os seis módulos e os checkpoints anteriores. O novo pedido autoriza o recorte local, sem contas reais ou publicação. [Matriz e metas](validation/STUDIO-2026-12-13.md) e [manual CMD](STUDIO-LOCAL.md).

| Janela | Software entregue nesta branch | Gate ainda pendente |
|---|---|---|
| Dia 1 | Catálogo SQLite, evidências, score comercial, pesquisa configurável, comparação e links manuais | Dez candidatos atuais e três ofertas confirmadas, configuração/autorização de pesquisa |
| Dia 2 | Conteúdo para cinco canais, revisão, campanhas, exportação e preview OpenPost offline | Seis conteúdos-base reais e mídias com direitos, a partir de três ofertas aprovadas |
| Dia 3 | Checklist, histórico, backup/restore e handoff | Homologação Windows, links atuais, aceite e autorização específica antes de divulgação |

### FUTURE / NOT STARTED — K-Means

Agrupar produtos por preço, comissão, popularidade, avaliações, categoria e desempenho somente quando houver base suficiente, consistente e autorizada, com variáveis normalizadas, tratamento de desconhecidos e avaliação de utilidade. Nenhum algoritmo ou biblioteca instalado nesta entrega. Sem KNIME.

### FUTURE / NOT STARTED — Market Basket Analysis

Investigar compra conjunta e venda cruzada somente com transações reais, itens identificados, permissão de processamento e volume adequado para suporte/confiança/lift. Relatório agregado de afiliado sem cesta por transação não satisfaz o pré-requisito. Nenhuma implementação ou dependência nesta entrega.


**Decisão de 12/12/2026 · Prioridade P0 — homologar o Affiliate Engine e obter os primeiros resultados comerciais reais.** O MVP 001 está implementado na [#25](https://github.com/Mayerikson/intelligence-commerce-studio/pull/25), aguardando homologação humana. O núcleo da [#19](https://github.com/Mayerikson/intelligence-commerce-studio/pull/19) está integrado. A primeira operação real passa ao MVP 002. O AI Commerce Studio fica reservado ao MVP 004, sem trabalho de implementação agora.

**Próxima ação única:** executar a [homologação offline no Windows](https://github.com/Mayerikson/intelligence-commerce-studio/blob/610681c953977dadf06838f162eca6bc99637494/docs/MVP-001-OFFLINE.md) com os três participantes no commit [610681c](https://github.com/Mayerikson/intelligence-commerce-studio/commit/610681c953977dadf06838f162eca6bc99637494). Registrar um único parecer com versão do Windows, Python, navegador, resultado por perfil, falhas reproduzíveis e decisão de cada participante. O proprietário decide o aceite e autoriza o merge da #25 separadamente.

## Fase 5 · atualização proposta para o quadro central

Recorte do ICS para revisão humana. O [quadro institucional do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/b422b2354f3e84dfffc51396fbb77bd84165ab9d/portfolio/PHASE-5-EXECUTION-CONTROL.md) permanece intacto. O estado se aplica à entrega indicada. A conclusão do código não implica aceite operacional.

| Prioridade | Entrega | Estado | Evidência e condição de avanço |
|---|---|---|---|
| P0 | MVP 001 · implementação offline | DONE | [#25](https://github.com/Mayerikson/intelligence-commerce-studio/pull/25) registra 31 testes locais e simulação no Chromium. Código em revisão, fora da main no corte |
| P0 | MVP 001 · aceite humano e merge | BLOCKED | [Governança offline](https://github.com/Mayerikson/intelligence-commerce-studio/blob/610681c953977dadf06838f162eca6bc99637494/docs/MVP-001-OFFLINE-GOVERNANCE.md). Faltam parecer no Windows e autorização individual |
| P0 | MVP 002 · preparação comercial ICS-04 | IN PROGRESS | [#22](https://github.com/Mayerikson/intelligence-commerce-studio/pull/22), [#23](https://github.com/Mayerikson/intelligence-commerce-studio/pull/23) e [#24](https://github.com/Mayerikson/intelligence-commerce-studio/pull/24) documentam pesquisa, cadastro informado e estratégia. A investigação antecede esta reorganização |
| P0 | MVP 002 · operação real do piloto | BLOCKED | [#7](https://github.com/Mayerikson/intelligence-commerce-studio/issues/7), [#9](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9) e [#10](https://github.com/Mayerikson/intelligence-commerce-studio/issues/10). Falta homologar titulares, oferta, canal e mensuração. Nenhuma das nove posições comprovada no último dossiê |
| Posterior | MVP 003 · inteligência das três audiências | NOT STARTED | [#10](https://github.com/Mayerikson/intelligence-commerce-studio/issues/10) e [#25](https://github.com/Mayerikson/intelligence-commerce-studio/pull/25). Os indicadores atuais são sintéticos |
| Futuro | MVP 004 · AI Commerce Studio | NOT STARTED | Decisão de escopo abaixo. Apenas planejamento futuro, sem integração com Biblr |
| Futuro | MVP 005 · escala e automação | NOT STARTED | [#21](https://github.com/Mayerikson/intelligence-commerce-studio/pull/21) propõe distribuição, sem comprovar automação real |

Os números dos MVPs designam etapas de produto. O Pacote 005 de distribuição e a [#21](https://github.com/Mayerikson/intelligence-commerce-studio/pull/21) permanecem referências de arquitetura. Preservar os IDs P01–P10, as correspondências ainda provisórias, X1–X3 e os dados históricos. Manter os registros LAB e suas métricas separados de ofertas e vendas reais.

## Critérios de entrada e saída

### MVP 001 — Fundação offline

- **Entrada cumprida.** Núcleo Python, templates e adaptador OpenPost reutilizados sob autorização exclusiva para simulação.
- **Entrega implementada.** Painel local, três perfis, contas e links fictícios separados, campanhas versionadas, duas aprovações em lote, relógio virtual, recuperação, auditoria e resultados simulados.
- **Saída.** No Windows, verificar os três acessos, isolamento, revogação, pausa, falha parcial, reinício, ausência de duplicidade e importação idempotente. O lote padrão deve terminar com nove entregas fictícias. Registrar aceite ou devolver falhas à #25. Não conectar contas reais nessa verificação.

### MVP 002 — Homologação e operação real

- **Entrada.** A homologação no Windows é a primeira atividade e encerra o aceite do 001. Para passar a dados reais, exigir aceite humano do 001, decisão individual sobre a integração da #25 e autorização específica de operação. Não usar chaves do laboratório em produção.
- **Operação.** Configurar identidades individuais, consentimento revogável e acesso mínimo dos três participantes. Separar contas, programa, oferta, vendedor, link e atribuição por titular. Conferir Amazon Associados e Mercado Livre Afiliados, começando por P02 e P01. Validar variante, reputação, disponibilidade, comissão aplicável, divulgação publicitária e direitos. Shopee e TikTok Shop aguardam elegibilidade independente.
- **Distribuição assistida.** Iniciar com um programa e um canal comprovadamente aptos. Verificar formato, API oficial, permissões e limites por conta antes de integrar OpenPost. Reutilizar [#12](https://github.com/Mayerikson/intelligence-commerce-studio/issues/12) e [#13](https://github.com/Mayerikson/intelligence-commerce-studio/issues/13). Preservar a regra manual da [#9](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9) e a aprovação de conteúdo e destino. Sem suporte autorizado, limitar a preparação ao rascunho e usar publicação nativa assistida somente com autorização. Agendamento e envio automáticos reais exigem nova decisão explícita.
- **Saída.** Uma publicação real autorizada com identificador, data, peça, titular, destino e oferta rastreáveis. Registrar janela de 14 dias desde a primeira publicação aprovada, fontes, cliques e relatório do programa, inclusive resultados nulos comprovados. Conciliar pedidos, cancelamentos e comissões por estado. Documentar continuar, ajustar ou interromper. Dados ausentes permanecem desconhecidos. Uma publicação sozinha não comprova receita.

### MVP 003 — Inteligência de audiência

- **Entrada.** Ciclo real do 002 rastreável, com definições comuns por fonte e período.
- **Trabalho.** Comparar as três audiências por participante, rede, produto e proposta A Econômico, B Custo-benefício e C Premium. Não inferir renda. Separar alcance e interação, cliques, conversão, pedidos aprovados e comissões pendentes, estornadas e pagas. Usar denominadores compatíveis e registrar limites de atribuição.
- **Saída.** Relatório reproduzível com cobertura por titular, lacunas e uma decisão justificada para o ciclo seguinte. Adiar conclusões sobre diferenças entre audiências quando faltarem observações comparáveis.

### MVP 004 — AI Commerce Studio · reservado para o futuro

- **Entrada futura.** Evidências do 003 que justifiquem experimentar formatos, escopo e orçamento aprovados e revisão de direitos. Nenhuma atividade audiovisual autorizada nesta etapa.
- **Escopo futuro.** Personagens virtuais fixos e variáveis, identidades visuais variáveis, roteiros e vídeos comerciais gerados por IA e conteúdo em estilo UGC identificado como sintético e publicitário. Não simular depoimentos de uso real. Integrar peças ao versionamento e às aprovações das campanhas existentes.
- **Biblr.** Avaliar no futuro a reutilização modular de componentes audiovisuais, considerando interfaces, licenças, consentimento, custos e isolamento. Sem cópia do repositório, fusão, importação ou dependência de execução. A avaliação não condiciona os MVPs 001–003.
- **Saída futura.** Experimento autorizado com origem e direitos registrados, identificação adequada e comparação de desempenho por personagem e formato contra uma referência equivalente. Documentar se vale prosseguir.

### MVP 005 — Escala e automação

- **Entrada futura.** Fluxos do 002 homologados, evidências do 003 e autorização por canal. Resultados do 004 são necessários apenas para escalar formatos sintéticos.
- **Escopo futuro.** Ampliar distribuição, otimizar campanhas e recomendar ofertas com base nos resultados. Automatizar apenas fluxos autorizados com pausa, revogação, reconciliação de falhas e prevenção de duplicidade.
- **Saída futura.** Comprovar por canal a entrega, recuperação sem duplicação e atribuição comercial, com limites operacionais e decisão humana de expansão.

## Histórico preservado · fases e escopo anteriores

As seções seguintes registram a evolução do planejamento. Para prioridade e sequência, prevalece a divisão acima. Os controles do [escopo original](MVP-001-SCOPE.md) continuam aplicáveis. A parte do fluxo que exige publicação e relatórios reais será verificada no 002. Esta revisão documental não autoriza implantação, gasto ou merge.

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

### Checkpoint corretivo da #40 — 13/12/2026

Aceite anterior reprovado na auditoria adversarial. Correções restritas a Research & Evidence: validade/conflito ponta a ponta, UNKNOWN protegido contra workers obsoletos, contrato BRL, idempotência por conjunto, manifesto completo e rejeição versionada. 122 testes preservados; 20 novos, total local 142, mais integrações e navegador offline. Conferir evidências e estado atual em docs/validation/RESEARCH-EVIDENCE-001-CORRECTIONS.md. Não iniciar LIVE RESEARCH & MARKETPLACE CONNECTORS 001 até revalidação Windows 10 real no novo SHA e revisão independente. Orçamento incremental R$0, LIVE01 NOT_RUN.


## Free Compute Orchestrator — infraestrutura gratuita e híbrida (proposta)

**Estado:** ROADMAP/BACKLOG; não implementado, não provisionado e sem autorização para ativar contas, instâncias ou serviços externos. **Meta de custo recorrente: R$ 0.**

**Objetivo:** criar um roteador de execução que escolha entre executores gratuitos elegíveis conforme tipo de tarefa, capacidade disponível, cotas restantes, arquitetura/compatibilidade e persistência de artefatos. O roteador deve evitar depender do computador do operador e impedir cobrança por fallback automático.

### Pool inicial a investigar

| Executor | Papel esperado | Limites e ressalvas | Prioridade |
|---|---|---|---|
| Oracle Cloud Always Free | Coordenador/API leve, fila, tarefas CPU e armazenamento de artefatos dentro das cotas | Ampere A1: até 2 OCPUs ARM e 12 GB RAM equivalentes no conjunto Always Free; sem GPU. Região home, capacidade sujeita a disponibilidade, instâncias ociosas podem ser recuperadas. Verificar elegibilidade de cadastro no Brasil e disponibilidade real antes de planejar dependência. | P0 — investigar elegibilidade e prova de conceito |
| Kaggle Notebooks | Executor GPU temporário para benchmark/TTS/modelos compatíveis | Cota semanal e disponibilidade variáveis; referência pública de 30 h/semana, sessões temporárias, fila possível. Não é serviço de produção contínuo nem endpoint confiável. | P0 — manter como executor experimental |
| Outros recursos Cloud CPU gratuitos | Fallback para jobs leves, testes e tarefas que tolerem ARM/x86 e execução interrompível | Somente tiers realmente gratuitos, cotas verificadas e termos oficiais; não presumir disponibilidade permanente. | P1 — comparar após OCI |
| GPU dedicada gratuita | Inferência pesada quando houver recurso legítimo e gratuito | Nenhuma oferta confirmada neste roadmap. Não presumir GPU na Oracle Always Free. | P2 — pesquisar sem compromisso |

### Comportamento do roteador

1. Cada job declara classe de recurso (CPU/GPU/RAM), duração estimada, compatibilidade, prioridade, requisito de persistência e política de retry.
2. O scheduler consulta inventário de executores, saúde, quota restante, janelas/limites, capacidade e custo efetivo.
3. Roteia tarefas leves para CPU gratuita; reserva GPU para workloads que realmente precisam dela; usa Kaggle para execução temporária e controlada.
4. Mantém fila durável e estados explícitos (QUEUED, DISPATCHED, RUNNING, SUCCEEDED, FAILED, RETRY_WAIT, BLOCKED_QUOTA, EXPIRED).
5. Aplica idempotência, timeout, limite de concorrência, backoff e checkpoint. Jobs interrompidos podem ser retomados quando o executor permitir.
6. Persiste metadados e artefatos em armazenamento gratuito elegível, com checksum, retenção e limites; não depende do disco efêmero da sessão Kaggle.
7. Se a quota gratuita acabar, capacidade estiver indisponível ou limite for atingido, pausa/agenda o job e informa o motivo. **Nunca** troca automaticamente para serviço pago, ativa trial, faz upgrade, aluga GPU ou cria recursos faturáveis.
8. Painel/ledger mostra provedor, recurso, consumo, quota observada, última verificação, estimativa de capacidade e histórico de execução.

### Guardrails obrigatórios

- R$ 0 de gasto recorrente e nenhuma cobrança por fallback implícito.
- Não contornar cotas, limites de sessão, controles de fila, restrições regionais, limites de conta ou termos de serviço; não multiplicar contas para obter mais quota.
- Não tratar cota publicada como SLA nem capacidade garantida.
- Não armazenar credenciais cloud em notebook ou repositório; usar segredos/identidades com privilégio mínimo quando houver implementação aprovada.
- Provisionamento, upgrade de conta, mudança para Pay As You Go, cartão, GPU paga, endpoint pago e deploy público exigem autorização explícita separada.
- Oracle Always Free pode recuperar instâncias consideradas inativas; monitorar e manter contingência/exportação de dados.
- Kaggle é executor batch/experimental, não backend always-on; respeitar quota e encerrar sessões ociosas.

### Fases propostas

- **FC-01 — Pesquisa de elegibilidade:** validar conta/região Oracle para usuário no Brasil, termos atuais, capacidade A1, quotas, regras de inatividade e recursos gratuitos de armazenamento/rede. Entrega: matriz oficial de limites e riscos.
- **FC-02 — Prova de conceito OCI CPU:** somente após elegibilidade e autorização específica; instância Always Free ARM, worker mínimo, fila e health check. Não implantar produção.
- **FC-03 — Contrato de executor:** interface comum para submit/status/cancel/heartbeat/artifacts, estados, retries e idempotência; primeiro worker CPU.
- **FC-04 — Adaptador Kaggle:** execução manual/assistida e limitada para GPU, import/export de artefatos, medição de quota e encerramento; sem prometer dispatch invisível/always-on.
- **FC-05 — Quota-aware scheduler:** política de roteamento, reserva de cota, fila e bloqueio seguro ao atingir limite.
- **FC-06 — Avaliação de outros free tiers/GPU:** somente fontes oficiais, compatibilidade e custo total; sem adicionar dependência antes de evidência.

**Critério de aceite:** demonstrar tarefas CPU no executor gratuito e um job GPU no Kaggle, com rastreabilidade, recuperação/retentativa, artefatos íntegros, consumo observado e custo efetivo R$ 0; provar que ausência de quota resulta em fila/pausa e nunca em cobrança. A disponibilidade real e o funcionamento de cada provedor precisam ser testados; não prometer execução ininterrupta.

**Fontes oficiais para revalidar antes de implementar:** Oracle Always Free https://docs.oracle.com/pt-br/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm ; Oracle FAQ https://www.oracle.com/br/cloud/free/faq/ ; Kaggle GPU https://www.kaggle.com/docs/efficient-gpu-usage .
