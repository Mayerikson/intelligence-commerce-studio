# Backlog — Market Intelligence

- MI-001: Comparar nichos usando potencial pagador, encontrabilidade, audiência, crescimento, escada de produtos, envolvimento emocional e valor gerado.
- MI-002: Mapear dores, desejos, objeções e frequência observada.
- MI-003: Registrar fonte, data, amostra, cobertura e limitações.
- MI-004: Analisar concorrentes, posicionamento, ofertas e diferenciais.
- MI-005: Distinguir interesse, intenção de compra e vendas observadas.
- MI-006: Produzir relatório separando fatos, inferências, hipóteses e validações pendentes.
- MI-007: Investigar GEO/visibilidade em mecanismos generativos como hipótese de descoberta para ofertas e marcas próprias, com painel fixo de consultas, idioma, região, modelo, data, menções, citações e consistência factual. Não prometer ranking nem tratar uma amostra de respostas como participação de mercado.

### MI-007 — Gate e limites

- Não é dependência do Affiliate Pilot 001 nem do fluxo atual de validação comercial.
- Só iniciar após existir uma oferta/identidade de marca validada e páginas ou ativos públicos próprios que possam ser avaliados.
- Separar SEO técnico, dados estruturados corretos e autoridade editorial de observações de visibilidade em respostas de IA; não presumir causalidade entre Schema.org, PR, podcasts ou uma posição em respostas.
- Usar consultas e condições reproduzíveis, registrando fonte, data, locale, modelo/superfície e variação entre execuções.
- Medir presença, precisão da descrição, citações/origens e concorrentes mencionados; distinguir observação, inferência e amostra insuficiente.
- Não usar scraping não autorizado, prompt stuffing, conteúdo enganoso ou ferramentas pagas sem aprovação e orçamento.

### MI-008 — Cloud owner-scoped feed import/read API (IMPLEMENTED IN BRANCH; CI PENDING)

- Added authenticated owner-only `POST /api/market-feeds/import` with dedicated `ics:market-intelligence:import` scope and explicit `confirm: true`.
- Accepts caller-supplied feed bytes (base64, decoded maximum 1 MB) and a request-scoped allowlist; no HTTP fetch, DNS, redirects, scheduler or background collection is performed.
- Persists only validated RSS 2.0 / Atom discovery signals as `UNVERIFIED` in the canonical Store. It never promotes a signal to a product or approves commercial claims.
- Added owner-only `GET /api/market-signals` with dedicated `ics:market-intelligence:read` scope, kind/limit filters, and explicit no-collection/no-approval response flags.
- The browser OIDC scope request includes both dedicated scopes. Provider-side scope grants and hosted OIDC remain NOT_RUN until the zero-cost staging gate is met.
- Cloud API tests cover owner/scope boundaries, explicit confirmation, raw payload handoff, and read semantics. Existing parser/ingestion tests cover XML bounds, idempotency, provenance, atomicity and no-network behavior.
- Google Trends API, Google Alerts email ingestion, automated feed fetching, scheduled collection, scoring and product promotion are NOT implemented.

All MI-001–MI-007 remain BACKLOG; MI-008 is an implemented code candidate pending exact-HEAD CI and merge.
