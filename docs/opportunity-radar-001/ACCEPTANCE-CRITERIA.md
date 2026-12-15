# Acceptance Criteria — Opportunity Radar 001

Snapshot documental de 14/12/2026. Critérios de arquitetura e de implementação futura são distintos. **Nenhuma capacidade nova de software havia sido implementada/testada nesta Fase 0.** Baselines consultadas: main ad230e6 (142 testes); #44 head 336fe26 (161 reportados e CI verificada). Revisão independente da #44 não foi registrada na consulta; seu estado permanece Draft. [ADR](../architecture-decisions/ADR-008-opportunity-radar-launch-architecture.md).

## A. Aceite documental da Fase 0

| ID | Critério objetivo | Evidência exigida / estado desta entrega |
|---|---|---|
| D01 | seis documentos completos, coerentes e conectados | ADR-008 + preservation/source matrices + plano + critérios + riscos; preparados para revisão, não aprovação automática |
| D02 | inventário baseado em fluxos reais | métodos/contratos/efeitos e acoplamentos Store.path/Ledger/Research.state documentados, sem declarar inexistência por filename |
| D03 | main e #44 separados | SHAs, estado Draft/reviews e 142 versus 161 explicitados; #44/branches anteriores inalteradas |
| D04 | destino Python/Streamlit/PG/local definido | portas, oito páginas, autenticação e durabilidade, sem escolher fornecedor ou criar infraestrutura |
| D05 | fontes, custos e desconhecidos identificados | matriz com oficiais/contingências, elegibilidade/quota/termos/custo e evidência ou UNVERIFIED; sem scraping/IA factual |
| D06 | alertas/scheduler especificados | evento/outbox, chaves, UNKNOWN, gate Telegram e worker fora da sessão, sem promessa de exactly-once remoto |
| D07 | plano 3×6 h, limites e incrementos | 18 h somam exatamente; estimativas de PG/cloud/live separadas, sem garantia de acesso em três dias |
| D08 | preservação comprovável | diff só documental, hashes de código protegido/heads/status de outros worktrees comparáveis; nenhum banco/credencial tocado |
| D09 | sem ativação/implementação | não há novos .py, SQL executado, requirements de app, workflow cron, chamadas comerciais, deploy ou Telegram |
| D10 | decisão do proprietário | **APPROVED em 15/12/2026** somente para o recorte local/offline; gates cloud e LIVE01 permanecem sem autorização |

## B. Critérios técnicos/funcionais definidos na Fase 0

A implementação local/offline foi autorizada em 15/12/2026. Seus resultados e limites verificados estão no [relatório de validação local/offline](LOCAL-OFFLINE-VALIDATION.md). Critérios que dependem de cloud, PostgreSQL, fontes comerciais reais, Telegram ou workers permanecem NOT_RUN.

| ID | Critério | Verificação reproduzível requerida |
|---|---|---|
| T01 — preservação | suite anterior inteira passa, sem skips e sem remover/afrouxar assertions | mesma baseline vigente após decisão #44 (pelo menos os 161 se integrada intacta), mais casos novos; verificar diff dos testes e CI por SHA |
| T02 — backend | UI delega domínio, sem regras SQL/scoring duplicadas | testar comandos com versões/hashes stale, inspeção de imports/handlers e comparação de saídas com Studio/Research |
| T03 — oito páginas | todas abrem com estados vazio, erro, sucesso/UNKNOWN e dados persistidos | smoke browser desktop/390×844; sem overflow; conteúdo/campanhas backend anterior continuam passando |
| T04 — privacidade | não autenticado ou outro subject autenticado não acessa dados, cache, export, comandos ou providers | spies de DB/query/transporte zero antes do guard; teste de todas páginas/deeplinks e logout/revogação; owner único permite operações |
| T05 — rerun | rerun/refresh/double submit não agenda chamada nem repete aprovação/gasto | request_id/command_id/op_id persistentes; simular sessão perdida e segundo processo; render não chama research_run/generate(use_ai)/Telegram |
| T06 — Radar | beleza prioritária sem alterar notas; multicategoria e segmentação histórica preservadas | cinco categorias, A/B/C e posicionamento independentes; IDs históricos mantidos; filtros de marketplace/preço/comissão/estado/data, UNKNOWN em grupo explícito |
| T07 — indicadores | mesmas rubricas e sem adequação inflada por comissão | variar só comissão: fit/gate/rank/desempate inalterados; commercial-v1 histórico preservado; críticos+90%, máscara comum/contexto, economics 4/4 e NOT_COMPARABLE testados |
| T08 — evidências | fonte/revisão/hash/método/data/validade/conflito completos | recusar citações falsas, fonte vencida, moeda inválida, troca de tipo JSON, conflito crítico; nenhum desconhecido vira zero |
| T09 — aprovação | apenas versão/hash atuais e aprovação humana promovem; rejeição persiste | um produto/duas ofertas, seleção invertida idempotente, rollback do lote, rejeição/restart, manifesto completo e compatibilidade v1 |
| T10 — Store duplo | SQLite e PG cumprem mesmos resultados observáveis | get/list/put CAS/no-op, atomic aninhado, unique conflito, eventos/revisões, UTC quota e tipos/hashes; erro de conexão não troca backend silenciosamente |
| T11 — orçamento PG | todas quotas/claims/ledger duráveis e consistentes | dois processos/provider/finalidade/modelo/dia competindo; orçamento não excedido; commit incerto, restart e UNKNOWN sem refund/replay; nunca ledger SQLite efêmero no cloud |
| T12 — preservação/cutover | cópia/migração aditiva não altera origem nem dados canônicos | contagens, IDs, versões, bytes/hashes, eventos, quotas consumidas e manifestos antes/depois; schema forward incompatível bloqueia sem DDL de UI |
| T13 — backup | backup e restore verificáveis em banco separado | SQLite integrity_check/foreign_key_check e cadeia de prova; PG dump/restore e comparação integral dos invariantes, nunca arquivo/app efêmero apresentado como backup externo durável |
| T14 — gates | nenhum caminho novo contorna ADR-007 | global OFF, consent ausente, credencial inválida, gratuidade não comprovada → zero transporte/reserva; cache sem opt-in duplo → zero acesso público; JSON manual autorizado continua disponível |
| T15 — operação nova | SourceGrant/notification grant não se passam por Brave/IA | Marketplace e Telegram gates separados; políticas e capabilities default OFF; sem alterar #44/AuthorizationPolicy para abrir caminho escondido |
| T16 — central interna | mesma condição elegível cria um alerta durável (renovar só observed_at não muda a identidade) | executar duas vezes, concorrentemente e após restore/restart → mesmo alert_id, sem duplicar mesmo com scan_id/prova renovada e valores inalterados; ack cria histórico; dado insuficiente não gera oportunidade falsa |
| T17 — Telegram offline | outbox não reenvia resultado incerto | fakes com sucesso/message_id, falha explícita, 429 conhecido, timeout pós-despacho e queda entre envio/receipt; restart de DISPATCHING → UNKNOWN, não PENDING; sem secret/prova bruta em log |
| T18 — worker | não depende de sessão/aba Streamlit | processo finito com JobKey/lease/fence; fechar UI não impede job; dois schedulers não duplicam; cron atrasado não refaz operação UNKNOWN |
| T19 — CSV/JSON | importação transparente e autorizada preserva proveniência | template versionado, decimal/moeda/unidade/data/limites, repetição idempotente, linha inválida reverte lote, CSV injection não é executada; nenhuma autoaprovação |
| T20 — segurança/regr | Windows/Linux, logs e ausência de rede externa nos testes | fixtures/bancos novos, hooks de transporte, zero ResourceWarnings/skips/falhas; nenhuma credencial em artefatos; preservar painel/CLI antigos e relatórios |

A adaptação PG deve passar em PostgreSQL real de teste (OSS/container/local), não apenas mock do cursor. Isso não exige nem autoriza serviço cloud ou migração operacional nesta Fase 0. Nenhuma mudança de rubrica/unidade/hash é aprovada para facilitar portabilidade.

## C. Gates de implantação cloud — NOT_RUN

| ID | Evidência mínima |
|---|---|
| C01 | conta Community Cloud, direitos/termos e slot privado disponíveis, sem custo; app não expõe dados num deploy inicialmente público |
| C02 | OIDC/allowlist e MFA/expiração/revogação verificados; outro usuário autenticado é negado antes de qualquer serviço |
| C03 | fornecedor PostgreSQL escolhido somente após prova de plano Free, limites/cap/suspensão, região/TLS/conexões e custos R$0; sem add-on/upgrade automático |
| C04 | catálogo, provas, alertas, quotas e ledger sobrevivem à parada/perda do processo e não dependem de disco/cache/session_state Streamlit |
| C05 | restore e rollback em destino novo; secrets separados para app/worker, fora do Git; app role sem poderes destrutivos; logs sanitizados |
| C06 | scheduler com custos/limites e comportamento de atraso documentados; sem thread de sessão como cron; nenhum gatilho externo antes da autorização |

A referência documental de planos Free não torna C01/C03 PASS. Não escolher fornecedor nem criar conta/projeto para preencher a tabela sem autorização administrativa posterior.

## D. Aceite comercial e alertas reais — NOT_RUN

| ID | Critério de aceite comercial |
|---|---|
| L01 | autorização LIVE01 específica, fonte/programa/conta elegível, termos/escopos/quotas/retenção e custo zero comprovados na data do ensaio |
| L02 | pelo menos uma fonte comercial oficial/autorizada produz ofertas reais com identidade, categoria, moeda, preço e campos relevantes datados/citáveis; ausências preservadas. Busca snippet/IA/mocks não bastam |
| L03 | ranking só compara candidatos elegíveis/compatíveis, mostra proveniência/limitações; revisão e aprovação humanas antecedem inserção no catálogo |
| L04 | quando se exibir monetização, comissão/elegibilidade/canal são comprovados e atuais; não chamar estimativa bruta de lucro, conversão ou receita observada |
| L05 | Radar real percorre fonte → prova → candidato → revisão → promoção → reinício → backup/restore; orçamento permanece zero e sem publicação/compra automática |
| L06 | Telegram recebe aprovação de canal distinta, chat do proprietário confirmado, payload mínimo, limites/ausência de recursos pagos comprovados e receipt; não equivale a publicação comercial ou LIVE01 da fonte |
| L07 | métricas de venda/comissão só de relatórios/IDs nativos; Amazon e ML tratados separadamente, origem UNKNOWN quando individualização não existir |

Entrada manual com dados reais é modo manual útil, mas não prova conector live automático. Uma chamada LLM real não comprova oportunidade comercial. Se L01–L05 faltarem, declarar explicitamente **MVP offline/manual**, nunca Radar comercial automatizado operacional. Alerta Telegram UNKNOWN exige reconciliação, não sucesso ou exactly-once inventado.

## E. Evidência e decisão

Para cada critério futuro: estado PASS/PARTIAL/FAIL/NOT_RUN, teste/comando, resultado/exit code, SHA do código, hash do artefato, ambiente e limitações. Separar: documentação; teste local; CI Linux/Windows; Windows 10 nativo; cloud real; LIVE01; Telegram. Aprovação documental pelo proprietário não é revisão independente do código, nem aceite automático dos marcos seguintes.

A aprovação expressa de 15/12/2026 autoriza somente a implementação e validação local/offline do Opportunity Radar. Ela não autoriza source grants, cron, contas, secrets, publicação ou migração; esses gates exigem aprovações específicas e posteriores.
