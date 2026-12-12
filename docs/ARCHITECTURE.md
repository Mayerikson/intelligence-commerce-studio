# Architecture — proposta lógica com núcleo Python inicial em revisão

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
