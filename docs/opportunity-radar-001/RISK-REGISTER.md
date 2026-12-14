# Risk Register — Opportunity Radar 001

14/12/2026. Fase 0 somente documental. Probabilidade/impacto são avaliações de planejamento, não probabilidades de venda. Riscos não são encerrados por existência de interface ou mock PASS. [ADR](../architecture-decisions/ADR-008-opportunity-radar-launch-architecture.md), [fontes](DATA-SOURCE-MATRIX.md), [critérios](ACCEPTANCE-CRITERIA.md).

| ID / risco | Prob. / impacto | Mitigação / evidência exigida | Gate / responsável pela decisão | Estado |
|---|---|---|---|---|
| R01 — usar main como se #44 estivesse integrada | alta / crítico | fixar SHAs, verificar reviews e decisão do proprietário; não copiar/cherry-pick silenciosamente nem lançar sobre gate antigo | G1; proprietário + revisão | OPEN: #44 Draft, sem revisão independente consultada |
| R02 — app pública por default de repo público | alta / crítico | guard deny antes de DB/dados, privacidade comprovada; nunca conectar dados reais para depois ajustar permissão | C01/C02; proprietário | OPEN: nenhum deploy |
| R03 — uma app privada já ocupada | média / alto | verificar slot/termos da conta; não expor publicamente ou contratar plano para cumprir prazo; manter local | C01; proprietário | UNVERIFIED |
| R04 — login OIDC tratado como autorização | alta / crítico | issuer+subject allowlist, outros logins negados, expiração/revogação/MFA; não confiar em email não verificado ou session_state | T04/C02; implementação/revisor | NOT_RUN |
| R05 — assumir proteção HTTP local no Streamlit | média / alto | testar framework/overrides cloud (doc inclui XSRF); guard em todos handlers; TLS/secrets; não publicar loopback | C01/C02; revisor | NOT_RUN |
| R06 — SQLite/disco/session_state efêmero como durabilidade cloud | alta / crítico | PG integral para comercial/ledger/alertas; sem fallback SQLite transparente; startup sem backend falha fechado | T10/T11/C04 | BLOCKED antes de adapters |
| R07 — trocar Store e esquecer Ledger(self.store.path) | alta / crítico | factory explícita + PG Ledger, preservando Runtime/Ledger originais; teste restart, limites e caches | T11; implementação/revisor | OPEN: acoplamento identificado |
| R08 — JSONB/datas/conversões mudam hashes/tipos históricos | média / crítico | conservar corpo canônico TEXT, IDs, números, Unicode e timestamps originais; comparar manifestos e fixture v1 | T08/T12 | NOT_RUN |
| R09 — concorrência PG ultrapassa orçamento ou duplica promoção | média / crítico | transações/savepoints, unique/CAS, lock por projeto/dia, PG real com dois processos; SQLSTATE mapeado sem ocultar falhas | T09–T12 | NOT_RUN |
| R10 — pool/SQLite connection global cruza sessões/threads | média / alto | contexto por comando, pool limitado e seguro; sem desabilitar check_same_thread; nada mutável compartilhado via st.cache_resource | T02/T04/T10 | NOT_RUN |
| R11 — plano free sem capacidade/conta, Pro herdado ou autocharge | média / crítico | recibo de plano R$0, cap/suspensão, região/termos e sem add-ons; Supabase não mistura planos na organização; fornecedor não escolhido | C03; proprietário | UNVERIFIED |
| R12 — pausa/scale-to-zero/limite de conexão e backup insuficiente | alta / alto | lidar com indisponibilidade/cold start, pool e timeouts; backup próprio autorizado e restore independente; sem prometer SLA free | C03–C05 | UNVERIFIED |
| R13 — usar replica/snapshot de fornecedor como único backup | média / crítico | dump verificado em destino novo, cópia autorizada fora da app; retenção/criptografia/custo comprovados; não restaura sobre original | T13/C05 | NOT_RUN |
| R14 — app hiberna e cron para junto | alta / alto | worker finito fora da sessão; Community Cloud dorme após 12 h; Actions pode atrasar/perder job/desativar em 60 dias inativo | T18/C06 | DOCUMENTADO, não implementado |
| R15 — rerun/double click/resposta perdida repete gasto/comando | alta / crítico | request_id/command_id/op_id persistentes, nenhuma chamada no render, UNKNOWN sem refund ou replay; conciliar commit incerto | T05/T11 | NOT_RUN para Streamlit |
| R16 — Telegram duplica após crash entre send e receipt | alta / alto | outbox/claim/fence e UNKNOWN conservador, sem retry automático incerto; não prometer exactly-once remoto | T17/L06 | NOT_RUN |
| R17 — Telegram publica prova/dados sensíveis ou usa recurso pago | média / crítico | gate/chat allowlist do proprietário, payload mínimo, paid broadcast OFF, sem segredos/URLs-token no log | T15/T17/L06 | BLOCKED, canal não conectado |
| R18 — SDK/API oficial sem elegibilidade ou direito ao dado | alta / alto | fonte/escopo/termos/limites confirmados antes do adapter; SDK ML arquivado não é escolha de implementação; sem scraping/bypass | L01; proprietário/revisor | UNVERIFIED |
| R19 — API de catálogo confundida com dados de afiliado | alta / alto | separar produto/preço/estoque de comissão/elegibilidade/venda; UNKNOWN e origem nativa; não prometer rastreio individual igual nos programas | L02/L04/L07 | OPEN até fontes reais |
| R20 — IA/snippet vira verdade comercial | alta / crítico | citações, SourcePolicy, validade/conflito e revisão; snippet não confirma campos críticos; modelo não aprova | T07/T08/L02 | baseline preservada; real NOT_RUN |
| R21 — comparação multicategoria cria ranking enganoso | média / alto | agrupar por brief/máscara, NOT_COMPARABLE, beleza só ordena apresentação; separar consumer-fit de commercial-v1/economia | T06/T07 | especificado |
| R22 — CSV perde metadados ou executa fórmulas | média / alto | template limitado/versionado, schema/quotas, importação atômica; texto tratado como dado; prevenir fórmula em exports para planilha | T19 | parser CSV ainda não existe |
| R23 — dupla operação local/cloud divide quota e história | média / crítico | sem sincronização/dual-write implícitos; um backend ativo para operações externas; cutover explícito, cópias e revisão | T11/T12/C04 | NOT_RUN |
| R24 — orçamento de 18 h vira falsa promessa de lançamento | alta / alto | recorte local 18 h aprovado expressamente; PG/cloud/Telegram/fonte em incrementos com horas próprias e bloqueios; sem cortar testes/gates | D07; proprietário | aguardando aprovação |
| R25 — acervo/evidência crescem além do free tier | média / alto | limites/monitoramento por projeto, projeção paginada e cache autorizado; não apagar evidência referenciada nem ledger para caber | C03/T08/T13 | estimativa de volume pendente |
| R26 — mudar gates para encaixar novos conectores | média / crítico | SourceGrant/AcquisitionPolicy/notification gate aprovados por composição; não mascarar Amazon/ML como Brave; #44 intacta | T14/T15 | implementação bloqueada nesta fase |
| R27 — fonte oficial indisponível para investigação | alta / médio | registrar consulta bloqueada; usar docs oficiais versionadas quando disponíveis; UNKNOWN para dados não comprovados; não inventar plano/rate limit | D05/L01 | ativo, registrado nas evidências |

## Decisões e gatilhos de parada

- Sem governança #44 ou aprovação do plano: parar antes de implementação.
- Sem conta/capacidade privada/PG gratuito: não fazer deploy com dados internos; alternativa local explícita, sem compra.
- Sem paridade/restore de Store e ledger: não ativar providers em cloud nem trocar backend silenciosamente.
- Sem fonte/termos/custo zero: manter fonte BLOCKED e importação autorizada/manual; não declarar LIVE01 com mocks.
- Estado de entrega/commit desconhecido: preservar UNKNOWN/consumo e pedir conciliação, nunca reenviar automaticamente.
- Limites free ou tempo insuficiente: registrar PARTIAL/pendência, não excluir testes, refazer rubrica ou apagar dados para produzir PASS.

Nenhuma mitigação operacional foi executada nesta Fase 0. Arquitetura não é homologação; todos os riscos de implantação/integração continuam sujeitos às provas descritas.
