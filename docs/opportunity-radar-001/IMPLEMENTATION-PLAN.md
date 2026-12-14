# Implementation Plan — Opportunity Radar 001

**PROPOSED, 14/12/2026. Não iniciar código sem aprovação expressa.** Esta Fase 0 entrega somente arquitetura/documentos. Referências: [ADR-008](../architecture-decisions/ADR-008-opportunity-radar-launch-architecture.md), [preservação](BACKEND-PRESERVATION-MATRIX.md), [fontes](DATA-SOURCE-MATRIX.md), [aceite](ACCEPTANCE-CRITERIA.md), [riscos](RISK-REGISTER.md).

## 1. O que existe, reusar e desenvolver

Existe: monólito Python, HTTP local, Store SQLite/revisões/eventos/quotas/backup; catálogo/ofertas/links manuais; Research/Evidence/revisão/rejeição/promoção; quatro famílias de indicadores/rubricas; conteúdo/campanhas/ZIP; resultados reported_only; runtime e ledger SQLite; adapters de pesquisa/IA offline-testados. PR #44 acrescenta gates e 19 testes, mas não está integrada/aceita na main consultada.

Reusar os serviços e validações. Novo trabalho: thin UI Streamlit e acesso single-admin, read model Radar, mapper CSV, registro/outbox de alertas, PG adapters/backup/contratos, seam de factory do ledger, workers/agendamento e conectores reais aprovados. Não reconstruir catálogo, scoring, extrator JSON, runtime, ledger SQLite ou domínio comercial.

**18 horas não garantem todo o MVP cloud.** Há acoplamento SQLite real, sem adapter PG/ledger PG ou autenticação cloud hoje. O recorte abaixo é proposta explícita de primeira iteração técnica local/offline, não redução unilateral dos requisitos finais. Cloud durável, Telegram, agenda e fonte real continuam no backlog obrigatório do Launch MVP. Se o proprietário exigir todos no terceiro dia, a decisão correta é rever escopo/prazo antes de começar, não apresentar mocks como lançamento.

## 2. Gates prévios

1. Aprovar esta especificação/recorte e decisões em aberto. Sem código na Fase 0.
2. Resolver governança da #44: revisão independente ou decisão explícita registrada do proprietário conforme issue #45; não atribuir independência fictícia ao mesmo agente/CI.
3. Reconsultar main e #44; exigir baseline aprovada com os gates integrados ou base de implementação expressamente autorizada. Não copiar arquivo da #44 nem alterar sua branch para liberar o Radar.
4. Criar worktree/branch/PR Draft próprios, preservar testes e registrar SHA inicial/atual por checkpoint. A base desta documentação ad230e6 NÃO será presumida base segura futura de implementação.
5. Continuar com providers OFF e sem contas/secrets reais. Contratos/fixtures/DBs de teste têm caminhos novos; nenhuma migração operacional.

## 3. Primeira iteração — 3 dias ×6 h =18 h

Horas são referência de engenharia futura, não horas já trabalhadas nesta documentação e não prazo de concessão de acesso externo.

| Dia / bloco | Horas | Entrega funcional futura | Critério de parada e limite |
|---|---:|---|---|
| Dia 1 — baseline/gates | 1,0 | heads/base/161 ou suite vigente verificados; plano de preservação e worktree próprio | sem decisão #44, não iniciar construção |
| Dia 1 — fronteira de persistência | 3,0 | BusinessStorePort + delegação/ciclo de vida SQLite e contratos básicos; especificação executável de factory/PG | nenhum SQL PG operacional, sem reescrever Store/Runtime/Ledger |
| Dia 1 — Radar read model | 2,0 | DTO/filtros por contexto/categoria/marketplace/atualidade, beleza inicial e chamadas às rubricas existentes | sem ranking global incompatível nem classificação de UNKNOWN como zero |
| **Dia 1 total** | **6,0** | backend reutilizável e recorte de consulta | CI/checkpoint de arquivos/SHA |
| Dia 2 — acesso e composição | 1,5 | guard de administrador testado com identidades falsas; contexto local e capability cloud BLOCKED | sem conta OIDC/secrets conectados; nunca abrir app pública com dados |
| Dia 2 — oito páginas mínimas | 4,5 | Visão geral/Radar/Produtos/Ofertas/Pesquisa/Alertas/Histórico/Configurações conectados ao backend | mínimo de consulta e forms essenciais; não é port completo do painel histórico nem deploy cloud |
| **Dia 2 total** | **6,0** | navegação local/offline e sem duplicação de domínio | guard antes de qualquer query/comando; rerun não aciona provider |
| Dia 3 — central interna | 2,0 | AlertRule/AlertEvent/ack em SQLite, chave determinística e reabertura sem duplicar | Telegram permanece OFF; outbox remota completa fica no próximo incremento |
| Dia 3 — CSV contingente | 1,5 | um template CSV versionado e autorizado → schema de importação existente, com UNKNOWN/erros explícitos | não é importador arbitrário de qualquer marketplace; não autoaprova dados |
| Dia 3 — regressões/checkpoint | 2,5 | suite anterior intacta, novos contratos/read model/guard/alertas, smoke UI local, restart e backup | falha em segurança/quotas/proveniência bloqueia aceite; sem skips para cumprir prazo |
| **Dia 3 total** | **6,0** | slice técnico local verificável | relatório distingue capacidades pendentes |
| **Total** | **18,0** | **primeira iteração offline/local, se aprovada** | **não declarar Radar cloud comercial operacional** |

Se a UI de oito páginas/formulários ou testes não couber no bloco, registrar incompletude e renegociar entrega, sem retirar páginas/critérios silenciosamente. Leitura de dados persistidos e central interna são úteis sem provedores; configuração sem PG mantém cloud bloqueada. Nem manual local nem fixtures contam como LIVE01. Identidade falsa existe apenas no harness de teste, sem flag de bypass de produção; sem OIDC/allowlist operacionais, a UI nova permanece fechada para dados reais. O painel local atual continua disponível.

## 4. Incrementos necessários até o Launch MVP pretendido

| Incremento obrigatório adicional | Horas estimadas | Dependências e prova |
|---|---:|---|
| PostgresStore + schema/migrations aditivas em DB de teste | 6–10 | fornecedor não é necessário para teste local; contrato de Store, CAS, nesting/eventos/hash |
| PostgresLedger + factory preservada em for_purpose | 8–12 | #44 aprovada; preservar Runtime/Ledger originais; reservas/limites/cache/UNKNOWN em PG |
| Paridade SQLite/PG, concorrência, cópia e backup/restore | 6–10 | classes anteriores; dois processos e commit incerto; restauração em destino novo |
| Cloud/privacidade/OIDC/secrets/restart | 3–5 | conta/slot privado/PG Free efetivo, versão/deps e conectividade aprovadas; nenhum deploy antes disso |
| Outbox Telegram + gate/receipts/UNKNOWN | 3–5 | regras internas, autorização administrativa de notificação; mocks primeiro, ativação separada |
| Worker finito e scheduler independente | 2–4 | PG durável/JobKey/lease/quotas; custo e limites do runner comprovados; cron opt-in |
| Uma fonte real autorizada (Amazon OU ML) | 6–12 | API/termos/acesso/limites/custo confirmados; política de fonte + ingresso API verdadeiro no Research; LIVE01 explicitamente aprovada |
| **Adicional** | **34–58** | exclui espera por terceiros/conta e imprevistos de API |
| **Total indicativo com a iteração de 18 h** | **52–76** | aproximadamente 9–13 dias a 6 h/dia, sem garantia de prazo comercial |

A estimativa de uma fonte pressupõe documentação/acesso adequados; se API necessária não existir ou não for concedida gratuitamente, a funcionalidade fica pendente. Não escolher assinatura, paid fallback ou scraping para manter prazo. Shopee/TikTok são contratos preparatórios, não conectores incluídos. Aprimoramentos de UX/port completo de campanhas, escalabilidade SaaS, K-Means e Market Basket ficam fora.

## 5. Ordem técnica segura

1. **Baseline/contratos:** preservar IDs/revisões/hashes e boundaries; capturar evidência de configuração fechada. Definir testes de contrato antes de trocar persistência.
2. **Read model/UI local:** consultas diretas ao Python, auth antes do contexto, Studio/Research usados pelos comandos. Separar consulta de recuperação de UNKNOWN. Repetições ligadas ao mesmo request/approval não gastam ou promovem novamente.
3. **Central de alertas:** condição e chave determinísticas; Store.atomic e referências a provas; nenhuma integração externa.
4. **PG:** schema em banco vazio sintético, adapter e ledger completo, factory e budget por projeto/dia. Não instalar/abrir PG nem alterar facade nesta Fase 0. Não cloud-launch com ledger em arquivo efêmero.
5. **Teste de restauração/cutover:** cópia independente de revisões/eventos/quotas/claims/cache, quando retenção for autorizada, hashes e contagens; preservar SQLite fonte e trilha antiga. Não operar dois backends com autorização externa simultânea como se compartilhassem orçamento.
6. **Deploy fechado:** nova implantação sem dados reais inicialmente, guard deny-by-default, privacidade efetiva e conta gratuita confirmadas. Sem conta autorizada, permanecer local.
7. **Notificações e agenda:** gate independente; dispatcher finito e outbox durável; mensagem perdida após despacho vira UNKNOWN, sem resend automático. Cron nunca depende de app acordada e não é SLA.
8. **LIVE01:** autorização específica, preflight da fonte, quota/planos zero comprovados, mínimo de dados autorizados, rastreabilidade e revisão humana antes de catálogo. Testar Telegram em autorização própria; não confundir com fonte comercial.
9. **Aceite independente:** diff, preservação de testes, evidências, estabilidade do orçamento e limitações revisadas. Nenhum merge/deploy/fase seguinte por inferência.

## 6. Checkpoint exigido em cada PR futura

Registrar base/head SHAs, diff/arquivos e justificativa de adaptação; testes anteriores+novos e códigos de saída; origem de cada evidência, CI com SHA correspondente, ambiente e SHA-256; fonte simulada versus real; restore no destino separado; restrições/custos/limites conhecidos e pendências. Nunca alterar assertions antigas, desabilitar gates, apagar provas, resetar quotas ou converter UNKNOWN em sucesso para cumprir calendário.

Rollback preserva dados: manter versão anterior e backup, novos bancos de teste, providers OFF; não restaurar em cima do original. Se PG estiver indisponível, negar comandos cloud e conservar intents/UNKNOWN, sem fallback SQLite transparente. O painel local anterior permanece funcional; sincronização automática local/cloud não faz parte do MVP.

## 7. Decisões a aprovar, sem execução agora

- Aprovar ou ajustar o recorte técnico de 18 h e reconhecer os incrementos obrigatórios até cloud/live.
- Resolver #44 e fixar a base segura de implementação.
- Autorizar eventual adaptação mínima de factory da fachada, mantendo AuthorizationPolicy/Runtime/Ledger originais intactos.
- Definir a identidade allowlisted e verificar capacidade privada/PG gratuito em etapa administrativa futura; nenhum fornecedor escolhido agora.
- Aprovar regras/periodicidade e tolerância a atraso/perda de alerta; não prometer exactly-once Telegram.
- Decidir separadamente LIVE01/Telegram/deploy. A aprovação da arquitetura não os ativa.
