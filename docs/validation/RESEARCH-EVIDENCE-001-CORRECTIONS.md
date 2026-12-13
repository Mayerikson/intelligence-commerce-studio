# Research & Evidence 001 — correção e revalidação da PR #40

13/12/2026. **EM REVALIDAÇÃO; sem aceite integral.** Autor da implementação e desta correção: mesmo agente. Revisão independente NOT_RUN. LIVE01 NOT_RUN, nenhuma conta comercial/conector real ativado, orçamento incremental R$0.

## Base e escopo

PR #40 continua Draft, base `docs/research-evidence-001-plan` em `4a1b0ef312e9cfdf803ff6f568174cddf6992722`. HEAD inicial corretivo `375f68ff04d45f6c70052bf3616fcce8129c6d5c`; código homologado anterior `d663362c7c4bc26d7f166504e04737d515c04bb4`. A base e os 122 testes existentes não foram alterados. Sem reescrita dos commits anteriores. O resultado anterior PASS dos ensaios não significava conformidade integral: seis reproduções posteriores revelaram lacunas, agora com testes específicos.

O único worktree alterado é `/workspace/ics-research-evidence-001`, branch `feat/research-evidence-001`, confirmado limpo antes de editar. Demais worktrees preservados. A inspeção CMD fornecida pelo proprietário confirma o diretório principal Windows na branch docs/align-pilot-measurement-targets e o mesmo .patch não rastreado. O novo teste Windows deve usar outro worktree detached; não reutilizar os quatro existentes.

## Correções e provas

| Auditoria | Correção | Prova reproduzível |
|---|---|---|
| F01 validade perdida | Menor vencimento fonte/observação, datas com timezone, política identificada; extração não estende validade | expired_commission_survives_import_review_promotion_and_restore; source_expiry_cannot_be_extended_or_removed_by_extractor |
| F01 conflito perdido | Booleano validado; conflito da fonte não pode ser removido; valor histórico mantido, efetivo null e fora do ranking | conflicting_price_is_visible_but_never_ranked_or_promoted; source_conflict_cannot_be_cleared_by_model_or_review |
| F02 trabalhador antigo | worker_id, versão esperada, prazo e estado conferidos em transições/despacho; resposta atrasada descartada | late_search_cannot_revive_unknown; second_connection_recovers_while_worker_is_in_flight; late_model_response_is_discarded; stale_worker_identity_and_version_cannot_write |
| F03 moeda no contrato | Enum do prompt derivado de FIELDS, inclui currency; valida BRL, não infere moeda ausente | prompt_strict_extractor_includes_currency_and_completes_promotion; missing_currency_is_unknown_not_implicitly_brl |
| F04 manifesto incompleto | Exige mapa completo e único, aprovação/referências/destinos/projeções e indicadores consistentes | manifest_incomplete_or_mutated_even_if_resealed_is_rejected |
| F05 ordem de seleção | Canonicaliza candidatos por ID; reconhece manifesto v1 sem migração | order_independent_promotion_and_repeat_after_restore; concurrent_reversed_promotions_have_one_result; actual_d663362_database_and_manifest_remain_readable_without_changes |
| F06 rejeição | API/UI, motivo, proprietário, timestamp, versão/hash e revisão persistida; sem ranking/promoção | rejection_is_versioned_blocks_review_and_promotion_and_survives_restore; Chromium com reload e tela móvel |

Os nomes abreviados acima pertencem a `tests/python/test_research_corrections.py`. São 20 testes adicionais; subcasos não são contados como testes independentes. A fixture `research_promotion_v1.json` foi produzida por execução offline do código antigo, com origem d663362 (idêntico ao export documental 375f68f). Não contém dados operacionais/credenciais. O teste verifica manifesto e repetição invertida sem alterar o dump do banco legado.

Valores históricos não são apagados quando expiram ou conflitam: observações conservam prova e motivo, enquanto `effective_values` é null e o gate usa somente dados elegíveis. Comissão não participa de consumer-fit nem de desempate. commercial-v1/offer-price-v1 e Store/runtime/ledger não foram reescritos.

UNKNOWN não cancela I/O já despachado. Uma resposta em voo é recusada depois da recuperação; nenhuma nova etapa/reserva é autorizada pelo trabalhador obsoleto. Quota/ledger não são restituídos ou apagados. Não há retomada/retry automático. Erros de concorrência são bloqueio conservador, não autorização para reenviar.

## AC01–AC17

PASS local descreve conformidade nos ensaios offline, não habilitação comercial. O aceite de plataforma permanece condicionado à CI e ao Windows 10 nativo do novo código.

| Critério | Estado local | Evidência | Pendência |
|---|---|---|---|
| AC01 briefing/filtros | PASS | testes anteriores + extrator estritamente conforme ao prompt | homologação nova |
| AC02 defaults/budget | PASS | defaults e autorização separada anteriores intactos | nenhuma ativação permitida |
| AC03 evidência/UNKNOWN | PASS | validade/conflito preservados e effective_values null | homologação nova |
| AC04 validação extração | PASS | citações/números/moeda/conflito e metadados inválidos | homologação nova |
| AC05 duas ofertas/incompleto | PASS | integração HTTP e navegador | somente dados sintéticos |
| AC06 indicadores/rubricas | PASS | testes anteriores intactos; comissão vencida não afeta fit | nenhuma |
| AC07 promoção/idempotência | PASS | ordem invertida, restauração e legado v1 | homologação nova |
| AC08 atomicidade/concorrência | PASS | rollback anterior + promoção concorrente invertida | homologação nova |
| AC09 UNKNOWN/quotas | PASS | recuperação em segunda conexão, respostas atrasadas e fencing | homologação nova |
| AC10 cache/isolamento | PASS | regressões anteriores + resposta tardia não escreve cache | nenhuma |
| AC11 regressão histórica | PASS | 122 anteriores preservados; integração antiga PASS | homologação nova |
| AC12 Linux/Windows/browser | PARTIAL | Linux 142 e Chromium PASS | Windows 10/browser novo SHA (CI Linux/Windows já PASS) |
| AC13 validade/conflito/90% | PASS | importação→revisão→gate e null; testes críticos anteriores | homologação nova |
| AC14 comparação contextual | PASS | máscaras/contexto preservados; conflito sem rank | nenhuma |
| AC15 proveniência | PASS | manifesto v2 completo; mutações reseal recusadas; v1 preservado | homologação nova |
| AC16 prova/restart/restore | PASS | fixture extensa anterior + rejeição/validade e restore HTTP | homologação nova |
| AC17 dependências | PASS | #39 permanece ancestral; branch #40 própria | conferir remoto ao publicar checkpoint |

## Execução local e evidências

Comandos reais, executados com rede externa bloqueada pelos próprios verificadores, bancos temporários e provedores falsos:

```text
python -I -B -X dev -W always tools/verify_mvp_regressions.py
python -I -B -X dev -W always tools/verify_mvp_integration.py
python -I -B -X dev -W always tools/verify_research_integration.py
```

Resultado: **142 testes, failures=0 errors=0 skips=0 resource_warnings=0**; integração antiga PASS; integração nova PASS incluindo ordem invertida, rejeição/restart/restore e validade/conflito via HTTP. Chromium headless local PASS com zero pageerrors/console errors, rede externa bloqueada, promoção e layout 390×844, rejeição persistida após reload. Servidor descartável encerrado após o teste. Nenhuma dependência instalada nem navegador real do proprietário controlado pela Cloud.

Evidências em `docs/validation/evidence/research-evidence-001/corrections-001/`: logs locais completos, capturas, resultados, sondas anteriores para comparação, hashes de código/testes/tools e SHA256SUMS. As evidências antigas permanecem intactas. O código testado deve ser identificado pelo commit no checkpoint seguinte e pela árvore SHA256; um hash de fechamento documental não substitui o hash do código.

## Arquivos de implementação e testes

- `studio/research/{contracts,evidence,extraction,workflow,ranking,promotion}.py`.
- `studio/{service,web,ui}.py` (fachada/rota/interface de rejeição).
- `tests/python/test_research_corrections.py`, `tests/python/fixtures/research_promotion_v1.json`.
- `tools/verify_research_{integration.py,browser.cjs}`.
- ADR-006, plano #39 somente na branch #40, ROADMAP, HANDOFF, PROJECT-STATUS, relatório de validação anterior com aviso e este relatório/evidências.

Nenhuma alteração nos módulos anteriores de testes, scoring, Store, runtime/ledger, configuração de provedores, catálogo/ofertas/links operacionais, contas ou Biblr. A API de produto/oferta existente continua sendo reutilizada. PRs #35–#39 e main não recebem commits desta fase.

## Continuidade da homologação Windows

Não atribuir PASS nativo antigo do d663362 ao código novo. Conferir fetch/SHA remoto, destino novo livre e criar worktree detached; venv novo com Python 3.12.15 já disponível; instalar somente o projeto, pip check, três verificadores acima com -I -B -X dev -W always e confirmar ERRORLEVEL após cada execução. Usar somente o servidor descartável --browser-server, Playwright temporário já existente e Chrome do proprietário; coletar logs/hashes/capturas, encerrar fixture, conferir status do novo worktree e diretório principal. Comandos CMD assistidos um por vez, sem PowerShell aberto nem mudanças de política; eventual helper ACL interno permanece o anterior, inalterado.

Conclusão desta etapa depende das evidências reais. Revisão independente posterior e autorização específica LIVE01 continuam obrigatórias; nenhum lançamento comercial é declarado aqui.

## Checkpoint de código e CI

- Correção principal: `d16b3e031b273c66d07b773e5ac7a8d6e4f9c36f`.
- Código congelado para revalidação nativa: `0973cf5c505c4366449d5bf62400514e9a48fefe` (leitura UTF-8 explícita da fixture histórica).
- CI do primeiro checkpoint: https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49171362613 — Linux PASS; Windows falhou em um teste novo de manifesto legado porque a codificação padrão alterou os caracteres lidos da fixture. Testes anteriores e integrações passaram. Sem skips para contornar a falha.
- CI da correção UTF-8: https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49171454565 — Linux e Windows SUCCESS, 142 testes por plataforma, failures=0 errors=0 skips=0 resource_warnings=0; integrações antiga e nova SUCCESS.
- Detalhes conferidos por API/check annotations e preservados em corrections-001/ci-results.json. Download dos logs completos da Actions foi recusado pelo host results-receiver; as anotações acessíveis e os logs completos locais/execução nativa são evidências distintas, não foram apresentados como um mesmo arquivo bruto.

## Sonda complementar durante a revalidação

No checkpoint 0973cf5, suíte nativa 142/142, integrações e navegador passaram (transcrição fornecida pelo proprietário, resumida em windows-checkpoint-0973cf5.json). Durante o fechamento, uma sonda adicional mostrou que a igualdade Python aceitava `source_value=true` alterado para número `1` em manifesto resselado. A comparação de mapeamentos, aprovação, recomendações e valores passa a usar digest JSON canônico, preservando os tipos JSON, e o subcaso adversarial foi acrescentado ao teste de manifesto existente (total continua 142). Nenhum dado real foi alterado. O checkpoint anterior é mantido como evidência histórica; repetir os verificadores e navegador no novo SHA, sem transferir automaticamente aquele PASS.

O venv criado no CMD ficou na pasta irmã `C:\Users\Mayerikson\ics-pr40-corrections-win.venv`, em vez de .venv interno. O caminho foi diagnosticado e confirmado por sys.executable/venv=True antes da instalação. Esse ambiente novo e exclusivo foi utilizado sem remover/mover pastas e sem alterar os venvs anteriores.

## Checkpoint corrections-002 - e70b004

- Código validado: `e70b0042115a2133cfe303032ac9df7c7759f0bf`.
- Plataforma: Windows 10 build 19045; Python 3.12.15 x64.
- Servidor descartável: `127.0.0.1:8767`; encerrado normalmente.
- Chromium offline: PASS; exit code 0; zero pageerrors e zero console errors.
- Cenários: briefing, descoberta simulada, dois candidatos, INSUFFICIENT_DATA, revisão de evidências, indicadores independentes, aprovação humana, duas ofertas, proveniência, filtro de catálogo, layout móvel e rejeição persistida após reload.
- Rede externa bloqueada durante o teste.
- Quatro capturas preservadas em `docs/validation/evidence/research-evidence-001/corrections-002/`.
- Integridade: quatro hashes SHA-256 conferidos; manifesto `SHA256SUMS` e registro `windows-checkpoint-e70b004.json`.
- Suíte completa de 142 testes: não reexecutada localmente neste checkpoint.
- CI do novo SHA: pendente de conferência.
- Revisão independente: NOT_RUN. LIVE01: NOT_RUN. Aceite integral: NÃO CONCEDIDO.

Este checkpoint complementa `corrections-001`, sem substituir ou modificar suas evidências históricas.
