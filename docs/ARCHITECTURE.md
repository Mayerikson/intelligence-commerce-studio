# Architecture — proposta lógica com núcleo Python inicial em revisão

## Research & Evidence 001 — implementação em revisão, PR #40

Briefing → pesquisa → evidências → candidatos → indicadores separados → aprovação → catálogo funciona offline sobre Store/revisions e Runtime/Ledger existentes. Fontes/provas permanecem versionadas, promoção transacional conserva manifesto por campo; projeções antigas de evidence não são a cópia integral. Consumer-fit, affiliate-economics e cobertura não substituem commercial-v1/offer-price-v1. Defaults externos desativados, sem banco Biblr ou novo serviço. [ADR-006](architecture-decisions/ADR-006-research-evidence-001.md) e [matriz de execução](validation/RESEARCH-EVIDENCE-001.md) separam testes offline de LIVE01 não autorizado.


## Persistent Cache & Budget Ledger 001 — etapa autorizada em 13/12/2026

Branch preparada `feat/persistent-cache-budget-001`, base da #36 e SHA inicial `29d0b5f34ef75235978861ac077efebb4b1b9360`, conferidos antes de alterações. A nova PR é Draft sobre feat/isolated-llm-runtime-001. Evolui Runtime pelo contrato Provider e usa somente o SQLite indicado por Store.path. As tabelas próprias runtime_migrations/ledger/claims/cache não substituem quota nem usam user_version.

Reserva diária e incremento de quota são atômicos com BEGIN IMMEDIATE. Cache público opt-in usa namespace estável não secreto, versão, TTL e limites. Lease vencida/timeout mantém UNKNOWN sem refund ou reenvio. Geração de conteúdo não usa cache persistente. Não se ativaram OpenRouter, Brave ou contas reais. Não se alteraram regras comerciais ou candidatos históricos.

Testes locais cobrem 85 casos, incluindo 59 regressões, processo interrompido, concorrência, limites e backup/restauração. Chromium offline passou. [ADR-005](architecture-decisions/ADR-005-persistent-cache-budget-ledger.md) e [validação](validation/PERSISTENT-CACHE-BUDGET-001.md) registram escopo, migração e limites.

Próxima prioridade é revisão humana e homologação da cadeia #35 → #36 → #37 no computador do proprietário. Não fazer merge, apagar pendências ou iniciar outra etapa sem autorização. Rollback preserva quota, histórico e tabelas aditivas, sem exclusão automática.


## Evolução local autorizada em 13/12/2026

Market Intelligence, Product Intelligence, Content Engine, Distribution Engine, Commerce Intelligence e Analytics & Learning permanecem os seis domínios. A implementação `affiliate_automation.studio` oferece o fluxo local vertical sem substituir o núcleo de domínio existente. Store SQLite conserva revisões e eventos transacionais, quotas e backup, em banco distinto do laboratório.

SearchProvider e IntelligenceProvider são portas independentes. MarketIntelligenceAgent limita planejamento a duas consultas e registra modelo e fontes. OpenRouter não é buscador. O core de sinais alimenta rubrica comercial com cobertura explícita. Produto tem múltiplas ofertas; oferta tem programa, identificador externo e validação manual de link. Usuário é a conta local administrativa. Parceiras e canais são metadados, sem login. Histórico A/B/C de público e posicionamento de preço são campos separados.

O servidor usa somente 127.0.0.1, Host/Origin exatos, cookie HttpOnly/SameSite e nonce de requisição. Sem frontend remoto, telemetria externa, credenciais de parceiras ou API de publicação. OpenPost é reutilizado para preview de contrato com transporte em memória, nunca apresentado como draft externo. [Manual e limites](STUDIO-LOCAL.md). O modelo local foi autorizado pelo novo pedido, sem eliminar os registros anteriores da direção cloud. Segurança NTFS e computador do proprietário exigem homologação própria.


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


## GATE-HARDENING-001 — autorização antes de orçamento/transporte

studio.policy.AuthorizationPolicy unifica os gates nos ingressos e adaptadores. Pesquisa, inferência, cache de busca, cache de inferência e material manual são permissões distintas. Defaults permanecem false; novas autorizações de inferência/cache não são inferidas de external_enabled. Configuração bloqueada não abre Ledger nem reserva quota; incerteza depois do despacho conserva reservas/UNKNOWN. Sem mudança no schema, scoring ou história comercial. A biblioteca LLM permanece independente do domínio; o Studio usa sua fachada protegida. ADR-007 e docs/validation/GATE-HARDENING-001.md registram contratos, limites e regressões.
