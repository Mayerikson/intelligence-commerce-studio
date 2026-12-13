# Architecture — proposta lógica com núcleo Python inicial em revisão

## Reconciliação da visão integral em 13/12/2026

O ICS preserva Market Intelligence, Product Intelligence, Content Engine, Distribution Engine, Commerce Intelligence e Analytics & Learning. Commerce Engine e Analytics Engine são os nomes históricos dos dois últimos domínios. O Affiliate Engine MVP 001 é o primeiro fluxo vertical. O laboratório offline é ferramenta de testes. Nenhum deles substitui a visão completa.

Mayerikson é o único administrador e as duas irmãs são parceiras externas sem login. Preservam-se o público histórico A — Baixa renda, B — Classe média e C — Maior poder aquisitivo e os IDs P01–P10/X1–X3. Recomenda-se avaliar Econômico/Custo-benefício/Premium da #24 como dimensão independente de posicionamento, sujeita a aprovação. A #33 deve ser lida como proposta de acesso e distribuição dentro dessa arquitetura completa.

A [auditoria de reconciliação](audits/ICS-VISAO-INTEGRAL-2026-12-13.md) separa main, PRs abertas, simulação e integrações não homologadas, reconcilia #19–#33/#6–#13 e propõe roadmap e critérios de operação. A main auditada é `40f149e0e71c4e31e3a121b1d8a1e91f8721109f`. O núcleo da #19 está integrado, apesar de afirmações históricas abaixo sobre push recusado ou código somente em branch. O laboratório #25 e a correção #27 permanecem em revisão. Não há painel comercial completo comprovado.

Esta proposta é somente documental, na branch `docs/reconcile-full-product-vision-2026-12-13`. Preserva decisões e registros anteriores. Orçamento incremental R$ 0. Estimativa de 100–164 horas de preparação e 112–186 horas de trabalho ativo até concluir o primeiro ciclo e relatório, além de observação e espera externa. Não somar estimativas sobrepostas das #24/#33. Próxima ação única é revisar e aprovar a reconciliação antes de implementar. Código, testes, integrações e main permanecem sem alteração nesta entrega.


## Direção
Monólito modular inicialmente, com limites de domínio claros e interfaces de integração. Evitar microserviços prematuros. Separar orquestração de IA, evidências, ativos e integrações por contratos explícitos.

## Módulos
1. Market Intelligence
2. Product Intelligence
3. Content Engine
4. Distribution Engine
5. Commerce Engine
6. Analytics Engine

## Capacidades transversais
Identity & Access; Evidence Registry; AI Orchestration; Evaluation; Observability; Policy & Approval.

## Fluxo de referência
Brief/hipótese → pesquisa autorizada → registro de evidências → análise/recomendação → aprovação da oportunidade → geração de conteúdo → avaliação automática → revisão humana → distribuição autorizada → métricas observadas.

## Contratos conceituais
- `Evidence`: origem, referência, tipo, data, locator, licença/termos conhecidos e hash quando aplicável.
- `Observation`: valor, unidade, janela temporal, origem, qualidade e limitações.
- `Recommendation`: conclusão, critérios, evidências, incerteza, dados faltantes e validade.
- `GenerationRun`: tarefa, modelo/provedor, versão de prompt, tokens/custo, duração, status e artefatos.
- `Approval`: ator, decisão, escopo, timestamp e justificativa.
- `ContentAsset`: objetivo, público, canal, versão, alegações e evidências.
- `Experiment`: hipótese, variantes, métrica primária, janela e resultado.

## Preparação para SaaS
Evitar pressupor usuário global único nos contratos. Reservar conceito de workspace/owner quando isso não gerar complexidade desnecessária. Não implementar isolamento multi-tenant completo até existir decisão comercial, threat model e requisitos de privacidade definidos.

## Integrações
Adapters para IA, pesquisa, armazenamento e plataformas. Domínios não devem depender diretamente de SDKs de fornecedores. Redes sociais e marketplaces via APIs oficiais, scopes mínimos e políticas vigentes.

## Decisões em aberto
Stack/runtime; banco e armazenamento de mídia; workflow/filas; provedores de IA; autenticação/autorização; hospedagem/observabilidade; fontes e permissões de dados. Exigir ADRs após requisitos da fase 0.


## Approved MVP 001 architecture addendum (2026-12-10)

- ICS is an internal single-workspace modular monolith; no public SaaS or multi-tenant billing.
- OpenPost is a separate service with its own database, media storage, secrets and release lifecycle.
- The owner accesses both through a browser; no local installation.
- Integration uses a documented OpenPost API/SDK adapter; first milestone is draft creation only.
- Product evidence, scorecards, content packages, approvals and affiliate outcomes belong to ICS.
- OpenPost social metrics do not establish marketplace orders or commissions.
- Human approval is bound to content version/hash and destination; material edits invalidate approval.
- Affiliate results come from authorized affiliate dashboards/exports/API, with manual CSV import as initial fallback.
- Oracle Always Free is conditional on actual free capacity; no paid fallback without explicit owner approval.
- Deployment requires HTTPS, persistent data/media, backup/restore, least privilege and secrets outside Git/logs.
- See [MVP-001-SCOPE.md](MVP-001-SCOPE.md) for contracts, boundaries and acceptance criteria.

## Núcleo Python de automação — implementação inicial (2026-12-11)

- `src/affiliate_automation/` contém domínio puro e portas `TrendSource`, `SignalProcessor`, `ContentGenerator`, `DraftPublisher` e `AuditSink`; os módulos não dependem de SDK de marketplace.
- A primeira entrada executável é `JSONFileTrendSource` para dados importados manualmente ou capturados por fonte autorizada. Conectores ao vivo de marketplace/trends dependem de autorização, escopos e disponibilidade confirmados e ainda não existem.
- `WeightedSignalProcessor` aplica somente regras configuradas por nome, unidade exata, peso e faixa; mantém cobertura e `UNKNOWN`, e produz ordenação relativa — nunca chance de venda/comissão.
- `TemplateContentGenerator` produz conteúdo rastreável sem LLM; conteúdo começa em `draft` e exige revisão humana.
- `OpenPostDraftPublisher` usa a API documentada para criar `Publication` em rascunho; não implementa schedule/publish. O registro humano de aprovação precisa corresponder ao SHA-256 do conteúdo e ao destino exato.
- Logs estruturados e auditoria JSONL são separados e redigem credenciais. `Dockerfile` executa uma tarefa CLI finita e não cria serviço/daemon/microserviço; não há deploy nesta mudança.
- Análise de sentimento, experimentação A/B, armazenamento persistente, API/UI ICS e clientes oficiais adicionais são pontos de extensão futuros, não capacidades implementadas.
