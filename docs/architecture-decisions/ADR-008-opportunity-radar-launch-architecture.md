# ADR-008 — Opportunity Radar Launch Architecture

**Estado: PROPOSED — Fase 0 documental, aguardando aprovação do proprietário.** Data: 14/12/2026. Referência: [issue #45](https://github.com/Mayerikson/intelligence-commerce-studio/issues/45). Não autoriza implementação, migração, deploy, APIs, Telegram, despesas ou LIVE01.

## 1. Baseline e dependência bloqueante

Main consultada: `ad230e630cbe7acea7b59cdeb36fec0b3ed2c8dd`. Há backend Python funcional local, Store SQLite, painel HTTP, Research & Evidence, scoring, conteúdo/campanhas e runtime/ledger. README contém descrições históricas de funcionalidades ainda não iniciadas; os fluxos executáveis, não esses parágrafos isolados, determinam este inventário.

A [PR #44](https://github.com/Mayerikson/intelligence-commerce-studio/pull/44) continua **aberta/Draft**, head `336fe2636bc3d5404c9a94abb45923f8083af5c6`, código `be9d8c7bfdee40cd0b73543a04a920099ffe323b`, sem revisão independente registrada na consulta. [ADR-007 nessa revisão](https://github.com/Mayerikson/intelligence-commerce-studio/blob/336fe2636bc3d5404c9a94abb45923f8083af5c6/docs/architecture-decisions/ADR-007-external-authorization-policy.md) e AuthorizationPolicy **não estão integrados na main auditada**. Main tem baseline de 142 testes; #44 registra 161 e CI Linux/Windows verde. Não transferir esse total para a main/documentação.

Esta documentação nasce da main, sem cherry-pick/cópia do código #44. Implementação futura depende da decisão de governança daquela PR e da aprovação deste plano; a issue permite revisão independente real ou decisão explícita/registrada do proprietário sobre a limitação. Nenhum waiver é presumido aqui. Antes de iniciar código, reconferir heads, reviews, base efetiva e regressões. Não operar sobre a main antiga como se os gates já existissem.

## 2. Decisão de arquitetura

Monólito modular Python, duas apresentações: painel local existente, preservado; interface Streamlit pretendida no Community Cloud. Ambos usam serviços de domínio, sem reimplementar regras na UI. PostgreSQL será a persistência cloud **quando** houver fornecedor/conta gratuitos comprovados e contratos homologados; SQLite continua local e nos testes. Nenhum fornecedor PostgreSQL é escolhido nesta fase.

```mermaid
flowchart TD
  S[Streamlit: oito páginas] --> A[Identidade e autorização do administrador]
  A --> Q[RadarQueryService: leitura e filtros]
  A --> C[Comandos: serviços Studio e Research existentes]
  W[Worker finito: agendador independente] --> G[Gates e SourceGrants aprovados]
  G --> C
  C --> D[Domínio: evidências, scoring, revisão e promoção]
  Q --> D
  D --> P[Portas de persistência]
  P --> L[Store SQLite local preservado]
  P --> PG[Adapters PostgreSQL futuros]
  C --> F[Runtime e PersistentRuntime existentes]
  F --> LE[Ledger via factory: SQLite ou PG homologado]
  D --> E[AlertEvent e outbox duráveis]
  E --> I[Central interna]
  E --> N[Gate de notificação: fechado por padrão]
  N --> T[Telegram futuro]
```

Diagrama de destino, não código entregue. Sem microserviços, Redis, daemon hospedado no Streamlit ou banco compartilhado com Biblr. A UI cloud importa Python diretamente; não chama `127.0.0.1` do proprietário nem publica o servidor loopback como API remota.

Os seis módulos ICS permanecem: Market Intelligence, Product Intelligence, Content Engine, Distribution Engine, Commerce Intelligence e Analytics & Learning. As oito páginas do Radar não removem o conteúdo/campanhas/exportações existentes nem afirmam que toda a UI histórica foi portada. Público prioritário feminino/A/B; beleza é prioridade de apresentação, mantendo as cinco categorias atuais. A/B/C é público histórico; Econômico/Custo-benefício/Premium é posicionamento da oferta. P01–P10/X1–X3 e revisões existentes não são renomeados ou importados automaticamente.

## 3. Reuso e read model

Studio é a fachada de produtos, ofertas, links manuais, conteúdo, campanhas e resultados. Research fornece briefing, evidências, candidatos, revisão, rejeição e promoção; promoção mantém manifesto v2 e compatibilidade v1. Reutilizar contracts/evidence/ranking/promotion em vez de reconstruir pesquisa ou scoring.

RadarQueryService futuro produz DTOs paginados a partir de Store.get/list/history e funções existentes de indicadores/comparação. DTO mínimo: entidade/tipo/id/version/hash, categoria/marketplace/brief_id, preço/moeda, comissão, estado/rejeição, observed_at/valid_until, freshness, fit/economics/cobertura, lacunas, referências de proveniência e origem do dado (manual/simulado/API). Nenhum dado ausente vira zero. Studio.offer guarda preço pelo contrato local em R$, mas não persiste campo currency próprio; o DTO de evidência só considera BRL confirmado quando houver observação/prova correspondente, sem inventar moeda para completar consumer-fit. Contagem de registros vazios é 0; venda/comissão não observada é UNKNOWN.

Comparar apenas no mesmo contexto de briefing e máscara comum elegível. Não criar ranking global entre briefs/categorias incompatíveis. consumer-fit-v1 é o padrão de adequação; affiliate-economics-v1 é indicador separado; commercial-v1 e offer-price-v1 continuam visíveis com seus rótulos históricos, sem combinação em score novo. Priorizar beleza ordena seções/filtros, não aumenta nota. Filtros não convertem dados expirados/conflitantes em oportunidades.

**Consultas com efeitos:** Studio.state lista dados; Research.state também recupera RUNNING expirado para UNKNOWN. Portanto a página não deve chamar research_detail irrestritamente a cada rerun como se fosse query pura. Snapshot de leitura usa referências fixas; recuperação é comando explícito/autenticado ou etapa controlada do worker. Nunca recalcular aprovação ou executar providers ao renderizar.

## 4. Contratos de persistência e adaptação necessária

BusinessStorePort futuro preserva get/list/put(expected)/atomic/reserve/events/history. Store SQLite atual continua implementação original, eventualmente envolvido por adapter fino de ciclo de vida. PostgreSQL exige adapter novo, não uma URI colocada em Store.path.

- Revisões: PK `(kind,id,version)`, append-only; corpo canônico TEXT e hashes/JSON originais preservados. JSONB pode ser projeção de consulta, nunca substituir bytes canônicos históricos. Preservar tipos JSON, Unicode, número 1 versus 1.0, timestamps e versões de rubrica.
- `put`: versão esperada e unicidade no banco; same-body idempotente; evento e revisão na mesma transação. Conflito resulta em erro de domínio/ValueError compatível ou bloqueio conservador, nunca sobrescrita silenciosa. Tratar sqlite3.IntegrityError existente e SQLSTATE PG sem expor SQL/credenciais; testar os resultados observáveis, não mascarar todas as falhas.
- `atomic`: transação externa + savepoints aninhados, mesma conexão por comando; rollback integral da promoção produto/ofertas/manifesto. Não manter transação de catálogo aberta enquanto houver HTTP externo.
- Quota: dia UTC e sem reset. Ledger PG mantém reserva/consumo/claims/cache/migrations do runtime e quota compartilhada; serializar orçamento por projeto/dia (lock transacional estável, não hash aleatório do processo), além das chaves únicas de operação. Evitar write skew de limites por finalidade/modelo sob READ COMMITTED.
- Consultas do read model usam snapshot consistente por ação (ou referências fixas), com as_of_utc comum; não manter snapshot aberto enquanto o usuário decide. Comandos relêem versão, hash e validade antes de gravar. Separar conexões por operação/thread e pool pequeno. Não reutilizar sqlite3.Connection global entre sessões Streamlit nem remover check_same_thread para esconder problema. Nenhum cache global de Studio mutável.
- Schemas PG e migração aditiva versionados serão criados apenas em PR aprovada. DDL sob comando administrativo explícito, não em reruns. App role sem DROP/TRUNCATE/DELETE de revisões/ledger. Conta migradora separada; TLS com validação de certificado/host.

**Acoplamento real:** OpenRouter._complete cria `Ledger(self.store.path)`, e Ledger usa sqlite3, BEGIN IMMEDIATE, UPSERTs e trigger SQLite. Um PostgresStore sozinho não resolve durabilidade de IA. PersistentRuntime já recebe objeto ledger por injeção; propor apenas uma factory opcional na fachada OpenRouter/contexto, preservando o default SQLite e propagando-a em for_purpose. Criar PostgresLedger que cumpra history(project), check_operation(project,purpose,provider,operation_id,request_hash), lookup(key), reserve(...limits/key), finish(id,state,...), recover e invalidate, com os mesmos campos/estados/scopes retornados, sem alterar Runtime, Ledger SQLite ou AuthorizationPolicy. Essa pequena adaptação futura de providers.py exige PR aprovada depois da governança #44; não muda o head/histórico da #44. Factory só é invocada depois do gate, preservando AC04 do ADR-007.

**Gate cloud:** todos os dados operacionais, quotas, claims e ledger precisam ser duráveis no mesmo backend lógico. Nunca manter ledger/quota em SQLite efêmero enquanto catálogo está em PG; nunca cair silenciosamente para SQLite se PG faltar. Até os adapters e restauração passarem, cloud com dados reais/providers permanece BLOCKED. Operação local explícita continua disponível.

BackupService futuro normaliza receipts de backup (backend, localização autorizada, hash, data, verificação). SQLite mantém Store.backup/Path e integrity_check; PG usa dump lógico/restauração em banco separado, sem assumir que uma branch/snapshot gratuita equivale a backup externo. Nenhum restore sobre o original. Migração futura copia revisões/eventos/quota/tabelas runtime para destino novo, confere contagens/hash/IDs/versões, corrige sequência somente no destino e faz cutover explícito; não dual-write, re-score ou apagar origem. Orçamento e incerteza seguem preservados.

## 5. Streamlit: oito páginas e serviços

| Página | Alimentação | Comandos explícitos / limite |
|---|---|---|
| Visão geral | Studio.state + DTO de cobertura/atualidade | contagens persistidas, sem receita prevista/fixtures na base real |
| Opportunity Radar | RadarQueryService + ranking.compare/indicators e scoring existente | filtros multicategoria e beleza inicial; agrupamento por contexto; sem promoção automática |
| Produtos | Studio.product/import_products; Store.history | expected version; evidência e segmento preservados; importação JSON existente |
| Ofertas | Studio.offer/link + score/positioning | múltiplas ofertas por produto; editar invalida validação/link conforme backend; sem geração de link por IA |
| Pesquisa | research_brief/run/material/review/reject/promote | request_id persistente, revisão/hash atuais; manual contingente; external default OFF |
| Alertas | AlertService/Store (novos) | leitura/ack e motivo persistidos; sem enviar Telegram no render |
| Histórico | Store.history/events, manifests e ledger.history por serviço | eventos atuais retornam apenas últimos 100; paginação futura explícita, não prometer histórico global completo nessa lista |
| Configurações | Settings.status + capabilities/políticas + BackupService | exibir apenas presença de secrets, gates e conectividade administrativa; sem botão que autorize LIVE01 por si só |

Streamlit é apresentação. Forms e handlers usam serviços; reruns/session_state armazenam apenas navegação/inputs, não autoridade, quotas ou jobs. Usar IDs de intenção persistidos: pesquisa aproveita request_id; promoção usa versão/hash; geração com IA precisa de command_id/operation_id durável antes de habilitar repetição via UI. Não envolver chamada externa inteira em transação universal de UI. Sem pesquisa/agendamento na importação do módulo, em st.cache_data ou ao abrir página.

Dependências futuras opcionais: Streamlit/Authlib quando requeridos pela versão escolhida, psycopg/pool para PG, pacote core local. Nenhum foi instalado/agregado nesta fase; pyproject continua sem dependências runtime. A versão será fixada e testada em Python 3.12 na PR de implementação; manifesto de deploy na raiz deve instalar core + extras, sem cópia do domínio para a UI.

## 6. Single-admin e privacidade

O painel atual confia em OS local + loopback/Host/Origin/cookie/nonce. Essa fronteira não é autenticação cloud. Para cloud: privacidade da plataforma e autorização de app antes de construir serviços/abrir banco/expor dados. O repositório atual é público; Community Cloud pode tornar app público por padrão. Nunca implantar dados reais confiando na privacidade automática do repo.

Recomendar OIDC st.login/st.user com allowlist de **issuer + subject** do proprietário, validada em cada página/comando. Login não equivale a autorização; outro usuário autenticado recebe deny sem query, cache, export ou provider. Sem identidade/config válida, fail closed. Não armazenar senha do proprietário nem criar contas de parceiras. Segredos administrativos no Streamlit/GitHub secrets, fora do Git/logs; não expor tokens OIDC para acessar marketplaces.

A documentação consultada informa uma única app privada por vez e cookie de identidade de 30 dias; disponibilidade desse slot e elegibilidade/termos da conta ainda não foram verificados. Revisar expiração/revogação, MFA no provedor e outros desenvolvedores com acesso ao repo. Não presumir que as proteções HTTP locais se transferem ao framework: a documentação de Community Cloud lista overrides de configuração, inclusive XSRF. Testar o ambiente real antes do deploy autorizado. Detalhes/fontes em [matriz de fontes](../opportunity-radar-001/DATA-SOURCE-MATRIX.md).

## 7. Fontes e autorizações sem bypass

Brave é busca de leads, não confirmação de preço/estoque/comissão. OpenRouter é extração/síntese de evidências, não fonte comercial. APIs oficiais Amazon/ML têm prioridade de investigação; não há conector real homologado. Shopee/TikTok permanecem contratos futuros. JSON autorizado existe; CSV precisa de mapper validado, não de um motor de importação paralelo.

ADR-007 hoje reconhece apenas manual/brave em Settings e require_search. **Não disfarçar Amazon/ML como brave nem alterar AuthorizationPolicy nesta fase.** Futuro RadarConfig separado poderá carregar SourceGrants (fonte/escopos/termos, comprovante de custo zero, autorização, limites, validade); nova AcquisitionPolicy por composição aplica princípios do ADR-007 para operações novas. Brave/OpenRouter continuam chamando os gates existentes, sem override/monkeypatch. Extensões exigem aprovação explícita e testes de zero transporte/zero quota antes de qualquer conector.

A coleta oficial deve preservar method=official_api; não usar material() para reclassificar coleta automática como authorized_document. Planejar ingresso mínimo novo no Research que reutilize acquire/validate_extraction/review/promotion e receba a coleção autorizada/versionada. Não chamar métodos privados para contornar gates. Valores recebidos nunca chegam como human-approved por conta do adapter. LIVE01 é autorização/homologação posterior, separada de todos os mocks.

## 8. Alertas e execução fora da sessão

Central interna é registro durável, não toast da sessão. AlertRule versionada determina predicado, contexto, campos críticos, janela de atualidade e destinatário. Defaults sugeridos: candidato revisável apenas fit COMPARABLE; oportunidade monetizável exige economics 4/4 e validações aplicáveis; mudança de preço exige duas observações comparáveis e datadas. Não alertar ausência como queda de preço nem comissão estimada como venda.

Chave lógica do evento: digest canônico de projeto, rule_id/rule_version, objeto, contexto e fingerprint dos valores elegíveis normalizados. O fingerprint usa campos relevantes à regra (por exemplo preço anterior/atual/moeda e estado de elegibilidade), não scan_id, horário do relógio, hash do payload completo ou observed_at renovado isoladamente. As referências de prova/revisão ficam no corpo do evento, fora dessa identidade lógica. Unicidade transacional e referência à revisão/hash avaliada. Rerun/restart/concorrência da mesma condição retornam o mesmo alerta. Por padrão, fatos inalterados não geram alerta recorrente. Oscilação/recorrência precisa de janela/cooldown explícita; ack e rejeição são novas revisões, nunca deleção. Nova versão não relevante não deve reenviar evento idêntico; mudança de regra pode criar evento novo identificado como reavaliação.

Persistir como kinds adicionais do Store (alert_rule, radar_alert, alert_delivery e job_lease), sem outro banco; PostgreSQL implementará os mesmos contratos. Criar evento e intent de entrega em uma atomic; IDs determinísticos/expected=0 impedem duas primeiras inserções. Outbox por alerta/canal/destinatário: PENDING → CLAIMED → DISPATCHING → DELIVERED ou UNKNOWN/FAILED. Claim/fencing e marca de despacho são persistidos antes de enviar. Sucesso exige message_id/receipt. Timeout ou queda após possível envio vira UNKNOWN, **sem reenvio automático após reinício**. Telegram não é assumido idempotente: não prometer exactly-once remoto. O sistema prefere perda conciliável a duplicação cega; retry de UNKNOWN depende de reconciliação/decisão humana e registra risco de duplicata.

Telegram terá gate próprio (enabled + autorização de notificação, chat allowlist e secrets válidos), independente de permissões de busca/IA/cache. Implementar por composição, sem modificar AuthorizationPolicy #44. Desativado por padrão; sem paid broadcasts, sem fallback monetizado ou conexão nesta fase. Enviar só metadados mínimos/referência privada ao Radar, sem prova bruta, dados de clientes ou campanha de afiliados para grupos.

Worker finito futuro, sem threads/cron dentro do Streamlit. GitHub Actions em runner padrão Linux público é candidato documentado gratuito; cron pode atrasar/perder execução e desativa após 60 dias de inatividade. Revalidar custos/armazenamento e não usar runners maiores pagos. Não criar workflow agora. JobKey por janela/fonte/brief/version + lease em PG impedem dois schedulers; quota/ledger são a última defesa. Retomada não refaz transporte UNKNOWN. Agenda inicial conservadora diária, sem promessa de tempo real; horário UTC e timezone de exibição explícitos. Alternativa local: agendador do Windows com PC ativo, sem SLA. Nenhuma varredura externa é ativada por abrir a UI.

## 9. Gates e plano de entrega

G0 aprovação desta Fase 0; G1 governança #44; G2 fonte/provedor/auth com custo zero comprovado; G3 contratos PG + backup/restore; G4 identidade/acesso cloud; G5 autorização/homologação LIVE01 e Telegram específica. Ausência de qualquer gate mantém a capacidade correspondente pendente, sem upgrade pago ou serviço simulado apresentado como real.

[Plano de implementação](../opportunity-radar-001/IMPLEMENTATION-PLAN.md) separa recorte de 18 h (3×6 h) de estimativa adicional para cloud/PG/Telegram/fontes. [Critérios](../opportunity-radar-001/ACCEPTANCE-CRITERIA.md) distinguem aprovação documental, PASS offline/CI, homologação nativa, cloud e operação comercial real. [Riscos](../opportunity-radar-001/RISK-REGISTER.md) registram os bloqueios e limites. Não se declara prazo de aprovação externa nem serviço escolhido com base em marketing.
