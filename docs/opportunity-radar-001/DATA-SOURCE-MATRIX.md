# Data Source Matrix — Opportunity Radar 001

14/12/2026. Fase 0: investigação documental pública, sem coleta de produtos, chamadas Brave/OpenRouter/marketplaces/Bot API, contas ou infraestrutura. **Nenhuma fonte live homologada nesta fase.** [ADR-008](../architecture-decisions/ADR-008-opportunity-radar-launch-architecture.md).

Estados: **CODE** contrato/adapter observado no ICS; **DOC** informação lida em fonte oficial versionada; **UNVERIFIED** informação/conta/limite não comprovado; **BLOCKED** não pode ser ativado; **LIVE** só após homologação autorizada futura. DOC não significa conta elegível, capacidade disponível, termos aceitos ou conexão testada.

## 1. Protocolo da investigação e evidência

A consulta direta a sites oficiais foi indisponível neste ambiente; o proxy retornou CONNECT HTTP 403 no diagnóstico Streamlit. Não foi desabilitado TLS nem alterada a allowlist. Documentação oficial mantida em GitHub foi lida por API de arquivos, em SHAs fixos, sem sessões/logins dos serviços. GitHub usado apenas para repositórios/documentação, não para dados comerciais.

`evidence/public-document-sources.json` registra URL imutável, SHA da revisão, path, bytes e SHA-256 do conteúdo consultado. `evidence/direct-document-fetches.json` registra as tentativas indisponíveis, sem tratá-las como documentos verificados. Limites ainda inacessíveis permanecem UNKNOWN. Não usar memória sobre um free tier antigo como confirmação atual.

## 2. Fontes comerciais e pesquisa

| Fonte / estado no ICS | API oficial e finalidade | Dados possíveis e limites da prova | Elegibilidade, autorização e termos | Limites / custo zero | Credenciais | Viabilidade / próximo gate |
|---|---|---|---|---|---|---|
| Amazon — MANUAL; registro de Creators API BLOCKED em providers.MARKETPLACES | Creators API é a candidata indicada no ICS; protocolo/SDK/escopos atuais UNVERIFIED. Não declarar PA-API 5 e Creators API equivalentes | catálogo/atributos de oferta apenas se liberados pelo contrato; comissão/venda/atribuição não derivadas de catálogo, reviews ou texto IA | programa Associados/região, sites/canais aprovados, acesso específico à API e direitos de exibição/cache/imagens precisam ser verificados no portal oficial | quotas vigentes, requisitos de atividade e gratuidade da conta: UNKNOWN; não copiar números históricos | credenciais do mecanismo oficial vigente, separadas de OpenRouter; não obtidas | **BLOCKED**. Prioridade 1 de diligência; SiteStripe/export autorizado como alternativa manual se permitido; não criar links automaticamente |
| Mercado Livre — MANUAL, sem API de links homologada | API oficial MercadoLibre para catálogo/itens/OAuth; SDK oficial Python encontrado arquivado, não escolhido | atributos/preço/estoque dependem de endpoint/escopo/termos; API de seller não comprova comissão de afiliado ou venda atribuída | conta/app de desenvolvedor e OAuth/escopos adequados; programa Afiliados é verificação separada; não acessar contas de terceiros | quotas por endpoint/app/conta e custo atual: UNKNOWN nesta investigação; documentação web direta bloqueada | app/OAuth se exigidos; token somente em secrets; não criado | **BLOCKED**, prioridade 1 com Amazon. Confirmar API vigente em developers.mercadolivre.com.br; não instalar SDK arquivado por conveniência |
| Shopee — BLOCKED/NOT_STARTED | distinguir Open Platform de sellers/partners e eventual API de afiliados; existência/acesso do produto correto por região UNVERIFIED | catálogo próprio não implica leitura de oportunidades de todo o marketplace nem comissões do programa | cadastro/partner/app/canal e termos/escopos oficiais aplicáveis; sem promessa de acesso pelo simples cadastro de afiliado | UNKNOWN; nenhuma assinatura ou chamada | específicas do programa, se elegível | somente contrato futuro; não implementar fase 0/recorte de 18 h |
| TikTok Shop — BLOCKED/NOT_STARTED | distinguir developer/seller/creator/affiliate; produto/região/escopos corretos UNVERIFIED | dados autorizados da Shop/creator, não presume catálogo amplo ou atribuição de vendas por parceiro | elegibilidade Brasil, autorização do titular, direitos e políticas do canal | UNKNOWN, sem plano escolhido | somente se oficialmente concedidas | somente contrato futuro; não confundir API social de TikTok com Shop/afiliados |
| Exportações oficiais autorizadas — contingência | não exige API; produto/relatório obtido pelo proprietário conforme termos | preços/estoque/comissões e métricas somente quando constarem do arquivo; registrar período, unidade, moeda, fonte e versão | licença/uso/retenção e ausência de credenciais/dados privados confirmados; autorizado por operação | leitura local tem custo incremental zero; acesso ao relatório não é presumido | nenhuma para processamento local; acesso ao portal fica fora desta fase | JSON/rows estruturados já existem; CSV precisa de mapper novo. Realidade do arquivo ≠ homologação automatizada LIVE01 |
| Brave Search — adapter CODE, default OFF | API de busca já adaptada, endpoint fixo no código; docs atuais não acessíveis diretamente | título/URL/excerpt de busca, leads não confirmados. Snippet não confirma preço, estoque ou comissão | SourcePolicy/termos, conta e plano autorizados; ADR-007 exige global + research_external_authorized + seleção brave + chave + ICS_SEARCH_ZERO_COST_CONFIRMED=1 | plano/quotas/preço de conta não comprovados. ICS default 6 requisições/dia e máximo configurável 20 são tetos internos, NÃO limites externos nem prova de gratuidade | ICS_SEARCH_KEY, nunca no Git | **BLOCKED** até comprovação atual de custo zero; sem alternativa paga automática |
| OpenRouter — adapter CODE, default OFF | API de inferência existente; não é buscador nem fonte factual | extração/síntese limitada às evidências citadas; nenhum preço/estoque/comissão/venda inventado pelo modelo vira fato | #44 acrescenta inference_external_authorized, chave, finalidade/modelo :free válido e limites. Cache tem opt-in próprio | max_price prompt/completion=0, allow_fallbacks=false implementados; disponibilidade/gratuidade/quotas reais do modelo/conta UNVERIFIED. Não afirmar que sufixo :free homologa faturamento | ICS_OPENROUTER_KEY em secrets | **BLOCKED** nesta fase. Reutilizar runtime/ledger; modelo real só em LIVE01 aprovada |

Fontes oficiais candidatas para diligência posterior (links não consultados com sucesso pelo ambiente):

- Amazon: https://associados.amazon.com.br/ ; https://associados.amazon.com.br/help/operating/agreement ; documentação Creators API indicada no registro ICS, a confirmar pelo portal oficial.
- Mercado Livre: https://developers.mercadolivre.com.br/pt_br/autenticacao-e-autorizacao ; https://developers.mercadolivre.com.br/pt_br/itens-e-buscas ; https://www.mercadolivre.com.br/afiliados . [SDK oficial arquivado](https://github.com/mercadolibre/python-sdk), apenas referência histórica.
- Shopee: https://open.shopee.com/ ; https://affiliate.shopee.com.br/ . A elegibilidade de um produto não concede automaticamente o outro.
- TikTok Shop: https://partner.tiktokshop.com/ ; https://www.tiktok.com/shop/br . Não foram feitas consultas de catálogo/conta.
- Brave: https://brave.com/search/api/ . OpenRouter: https://openrouter.ai/docs/ . Limites e termos vigentes continuam pendentes.

**Condição mínima SourceGrant futura:** ID da fonte/versão do contrato e termos, país/programa/escopo, finalidade e campos autorizados, comprovante administrativo de custo zero, quotas e comportamento ao exceder, data/validade da autorização, owner decision, política de cache/retenção e identidade de credencial (sem o segredo). Sem campos conhecidos e aprovação, negar antes da quota/transporte. Campos de coleta devem preservar origem/método/data/hash/trecho/valid_until/conflito. API oficial não marca human-reviewed automaticamente.

Não renomear um conector Amazon/ML para brave para passar em AuthorizationPolicy. Operações novas demandam extensão por composição e aprovação, preservando ADR-007/#44. Cache autorizado não concede transporte; IA autorizada não concede pesquisa ou Telegram.

## 3. Infraestrutura e canais — não são fontes de verdade comercial

| Serviço | Evidência documental consultada | Limites e custo documentados | O que permanece não comprovado / decisão |
|---|---|---|---|
| Streamlit Community Cloud | S-ST-SHARE, S-ST-SLEEP, S-ST-STATUS, S-ST-AUTH, S-ST-SECRETS | uma app privada por vez; repo público pode gerar app público por padrão; hibernação após 12 h sem tráfego; secrets administrativos; OIDC disponível no framework | slot privado, conta/termos e uso interno comercial, versões compatíveis, recursos e conectividade da implantação do proprietário: UNVERIFIED. Não publicar dados para testar isso. Não tratar disco local/session_state/cache como banco durável |
| PostgreSQL OSS/local para testes | adapter e biblioteca PostgreSQL são arquitetura pretendida; ambiente de teste sintético poderá usar serviço/container local | não exige escolher fornecedor cloud nem consumir API comercial; depende de recursos locais já disponíveis | não foi instalado nem iniciado banco PG nesta fase; durabilidade/contratos ainda NOT_RUN |
| Neon Free — candidato, NÃO escolhido | S-NEON-PLANS, snapshot atualizado no repo oficial em 11/12/2026 | tabela documenta $0/mês, 100 CU-h/projeto/mês, 1 GB PG por projeto, 5 GB egress/projeto; suspensão por excesso; scale-to-zero após 5 min; janela histórica free limitada e 1 snapshot manual | disponibilidade real na conta/região, conexão segura, limites de conexões e restore/durabilidade do caso ICS precisam de prova. Não aderir a Launch/Scale/Agent Plan. Marketing free não significa elegibilidade fornecida |
| Supabase Free — candidato, NÃO escolhido | S-SUPA-BILLING, S-SUPA-PROD | duas instâncias free entre organizações onde é owner/admin; tabela: DB 500 MB/projeto, egress 5 GB; possível pausa por baixa atividade em 7 dias; backups free não disponíveis para download no painel | verificar organização realmente Free: a doc diz que planos não se misturam numa mesma organização. Pooling/IPv4/região/conectividade/export precisam de prova; não ativar Pro/add-ons/PITR |
| GitHub Actions, scheduler candidato | S-GH-SCHEDULE, S-GH-DELAY, S-GH-COST; repo ICS confirmado público | runners padrão públicos documentados como gratuitos; schedule só na default branch, pode atrasar/perder jobs e desativa após 60 dias sem atividade | não há scheduler Radar agora; escolher runner padrão Linux, limites de artifacts/cache e conectividade devem ser confirmados antes de habilitar. Sem SLA/tempo real, sem runners maiores pagos |
| Telegram Bot API | S-TG-REPO confirma API HTTP oficial e aponta documentação | API existe; autenticação por bot e destinatário autorizado são dependências. Não foram verificados limites/termos/preços atuais do serviço hospedado | token/chat não criados. Envio free comum não é prova contratual de custo; revalidar antes de NOTIFICATION01. Paid broadcast proibido; Telegram OFF até aprovação/config/teste. Não autohospedar novo servidor Bot API nesta arquitetura |

Neon e Supabase são comparados para futura seleção, **sem recomendação de fornecedor vencedor**. A prova documental de um plano gratuito não comprova capacidade disponível nem a conta do proprietário. Exigir receipt de plano ativo sem cobrança/upgrade, cap/suspensão, quotas/conexões, região/TLS e teste não produtivo antes da escolha. Sem prova, operação cloud fica pendente; alternativa gratuita já comprovável é o backend local SQLite/importação autorizada, sem prometer cloud durável.

## 4. Atribuição, conteúdo e dados incompletos

Relatórios de afiliados e identificadores nativos determinam atribuição, não cliques internos isolados, engajamento social ou modelo LLM. Amazon e Mercado Livre podem fornecer mecanismos diferentes; SubIDs/tracking IDs só entram quando oficialmente suportados. Studio.results usa marketplace/report_id/row_id e origin=UNKNOWN por padrão; origem individual requer native_origin_evidence. Nenhuma promessa de identificar venda de cada parceira se o programa não fornecer esse dado.

Taxa de comissão ausente/vencida permanece UNKNOWN. Reviews não são vendas. Preço observado não prova desconto oficial. Valor zero conhecido é preservado, dado ausente nunca imputado como zero. Evidência de fonte, direitos de mídia, validade e conflito permanecem separadas de aprovação/nota do consumidor. URLs afiliadas são geradas/confirmadas no mecanismo oficial, sem OpenRouter inventar etiqueta.

## 5. Checklist para aceitar uma fonte futura

1. Confirmar documentação oficial e proprietário/registro do app; não usar SDK arquivado ou wrapper não oficial como prova de direitos.
2. Registrar termos/versão, escopos, região, retenção/cache/display de preços e imagens, limites e o plano efetivo R$0; sem débito automático/upgrade.
3. Determinar exatamente quais campos e métricas o acesso fornece. Preencher desconhecidos com null e motivo, sem procurar equivalência artificial entre programas.
4. Testar preflight negado sem transporte/reserva; depois, somente com autorização separada, fixture contra contrato oficial e ensaio live mínimo, limites e receipt sanitizado.
5. Preservar hashes de request/response autorizados e revisão humana; nunca token/DSN no log ou acervo. Confirmar políticas de dados pessoais e não enviar prova bruta ao Telegram.
6. Contabilizar request_id/op_id/quotas/UNKNOWN duráveis e testar restart antes de agendar. Falha de plano/limite interrompe a fonte, não troca para pago.
7. Classificar separadamente: contrato implementado; mock PASS; acesso concedido; LIVE01 PASS; fonte comercial utilizável. Só a última autoriza alegação operacional correspondente.

## Referências oficiais lidas em revisões fixas

A lista abaixo é gerada da consulta de arquivos oficiais e seus SHAs; o índice JSON contém hashes/bytes. URLs web candidatas bloqueadas acima não são citadas como prova de limites.

- **S-ST-STATUS** — [streamlit/docs / content/deploy/community-cloud/status-and-limitations.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/deploy/community-cloud/status-and-limitations.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-SHARE** — [streamlit/docs / content/deploy/community-cloud/share-your-app/_index.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/deploy/community-cloud/share-your-app/_index.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-SECURITY** — [streamlit/docs / content/deploy/community-cloud/get-started/security-model.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/deploy/community-cloud/get-started/security-model.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-SECRETS** — [streamlit/docs / content/deploy/community-cloud/deploy-your-app/secrets-management.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/deploy/community-cloud/deploy-your-app/secrets-management.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-AUTH** — [streamlit/docs / content/develop/concepts/connections/authentication.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/develop/concepts/connections/authentication.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-PG** — [streamlit/docs / content/develop/tutorials/databases/postgresql.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/develop/tutorials/databases/postgresql.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-NEON-PLANS** — [neondatabase/website / content/docs/introduction/plans.md](https://github.com/neondatabase/website/blob/c560bec6ea13848738ad957c3c6be83d7985b0ec/content/docs/introduction/plans.md); SHA `c560bec6ea13848738ad957c3c6be83d7985b0ec`.

- **S-NEON-POOL** — [neondatabase/website / content/docs/connect/connection-pooling.md](https://github.com/neondatabase/website/blob/c560bec6ea13848738ad957c3c6be83d7985b0ec/content/docs/connect/connection-pooling.md); SHA `c560bec6ea13848738ad957c3c6be83d7985b0ec`.

- **S-NEON-SLEEP** — [neondatabase/website / content/docs/introduction/scale-to-zero.md](https://github.com/neondatabase/website/blob/c560bec6ea13848738ad957c3c6be83d7985b0ec/content/docs/introduction/scale-to-zero.md); SHA `c560bec6ea13848738ad957c3c6be83d7985b0ec`.

- **S-SUPA-BILLING** — [supabase/supabase / apps/docs/content/guides/platform/billing-on-supabase.mdx](https://github.com/supabase/supabase/blob/342e6e2af614f4b43a7347bd36d7195706cb86ef/apps/docs/content/guides/platform/billing-on-supabase.mdx); SHA `342e6e2af614f4b43a7347bd36d7195706cb86ef`.

- **S-SUPA-FAQ** — [supabase/supabase / apps/docs/content/guides/platform/billing-faq.mdx](https://github.com/supabase/supabase/blob/342e6e2af614f4b43a7347bd36d7195706cb86ef/apps/docs/content/guides/platform/billing-faq.mdx); SHA `342e6e2af614f4b43a7347bd36d7195706cb86ef`.

- **S-SUPA-PROD** — [supabase/supabase / apps/docs/content/guides/deployment/going-into-prod.mdx](https://github.com/supabase/supabase/blob/342e6e2af614f4b43a7347bd36d7195706cb86ef/apps/docs/content/guides/deployment/going-into-prod.mdx); SHA `342e6e2af614f4b43a7347bd36d7195706cb86ef`.

- **S-GH-SCHEDULE** — [github/docs / content/actions/reference/workflows-and-actions/events-that-trigger-workflows.md](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/actions/reference/workflows-and-actions/events-that-trigger-workflows.md); SHA `9fb65586695730468eb620cc391d312f00094793`.

- **S-TG-REPO** — [tdlib/telegram-bot-api / README.md](https://github.com/tdlib/telegram-bot-api/blob/5df614c91dab8662cfbb24a501ec89949fdcfebb/README.md); SHA `5df614c91dab8662cfbb24a501ec89949fdcfebb`.

- **S-ST-SLEEP** — [streamlit/docs / content/deploy/community-cloud/manage-your-app/_index.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/deploy/community-cloud/manage-your-app/_index.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-ST-LIMITS** — [streamlit/docs / content/kb/deployments/resource-limits.md](https://github.com/streamlit/docs/blob/29dd5849063814b7ad63cffc9062bcd56dc332c9/content/kb/deployments/resource-limits.md); SHA `29dd5849063814b7ad63cffc9062bcd56dc332c9`.

- **S-GH-DELAY** — [github/docs / data/reusables/actions/schedule-delay.md](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/data/reusables/actions/schedule-delay.md); SHA `9fb65586695730468eb620cc391d312f00094793`.

- **S-GH-COST** — [github/docs / content/billing/concepts/product-billing/github-actions.md](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/billing/concepts/product-billing/github-actions.md); SHA `9fb65586695730468eb620cc391d312f00094793`.
