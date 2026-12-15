# GATE-HARDENING-001 — autorização externa centralizada

Data: 14/12/2026. **PASS técnico offline dos gates; PR #44 permanece Draft, sem merge.** Auditoria e implementação realizadas pelo mesmo agente. Revisão independente e LIVE01: NOT_RUN. Não se homologa integração comercial ou gratuidade de contas/modelos reais nesta entrega.

## Base, isolamento e achados

Base solicitada e confirmada na main remota: `ad230e630cbe7acea7b59cdeb36fec0b3ed2c8dd`. Novo worktree `/workspace/ics-gate-hardening-001`, branch `fix/gate-hardening-001`, criado dessa revisão. Não se fez checkout, reset, rebase, merge ou escrita em outra branch/worktree. A main somente foi consultada/fetched; o fetch atualiza a referência remota compartilhada, não o conteúdo de um worktree existente.

A auditoria reproduziu, usando exclusivamente fakes/HTTP interceptado:

| Sonda | Base ad230e6 | Correção |
|---|---|---|
| Brave com external_enabled=true, mas sem autorização de pesquisa | 1 chamada HTTP interceptada | bloqueado, 0 chamadas |
| OpenRouter com chave/modelo/global, mas sem autorização específica de inferência | 1 chamada e 1 quota | bloqueado antes do Ledger, 0 chamadas/quotas |
| Porta injetada no agente legado com external_enabled=false | 1 chamada à porta e 1 quota | 0 chamadas/quotas, inclusive nomes não conhecidos |
| Cache de inferência apenas com opt-in global | resposta persistida/reutilizada | 0 entradas; duas chamadas falsas autorizadas, sem reutilização pública |

Fontes: probes-before.json/probes-after.json e adversarial-probes.py na pasta de evidências. Os números de chamadas são contagens de mocks, nunca tráfego real. O script adicional instala bloqueio de sockets; os verificadores oficiais também bloqueiam rede externa. Na base, a reserva de busca podia anteceder o bloqueio do adaptador por chave/confirmação ausente; agora o preflight cobre os requisitos completos antes da reserva.

## Política e caminhos de entrada

`studio/policy.py:AuthorizationPolicy` é a fonte da decisão de autorização. Não faz I/O, reservas, migração ou logging de credenciais. `ProviderBlocked` mantém a importação compatível em studio.providers.

| Operação | Requisitos | Comportamento |
|---|---|---|
| Pesquisa externa | external_enabled=true; research_external_authorized=true; search_provider=brave; ICS_SEARCH_KEY válida; ICS_SEARCH_ZERO_COST_CONFIRMED=1 | negar antes de quota/transporte se faltar qualquer requisito |
| Inferência externa | external_enabled=true; inference_external_authorized=true; modelo com vendor/ID e sufixo :free; ICS_OPENROUTER_KEY válida; finalidade e limites válidos | negar antes de abrir o Ledger/reservar; preço prompt/completion=0 e allow_fallbacks=false preservados |
| Cache público de busca | cache_enabled=true E research_search_cache_authorized=true | ambos necessários para ler/escrever; não concede transporte |
| Cache público de inferência | cache_enabled=true E inference_cache_authorized=true; finalidade product_research/market_analysis | ambos necessários; geração de conteúdo continua sem cache público; modo sem Store não mantém cache compartilhado |
| Importação documental manual | authorized é estritamente True | independente de chave, modelo, transporte ou cache; validação/proveniência preservadas |

As permissões de cache são distintas das de transporte. Nesta versão conservadora, a fachada recusa uma operação com transporte não autorizado/configurado antes de abrir o Ledger, mesmo se existir cache. Opt-in de cache nunca funciona como autorização LIVE01. Não há limpeza de cache/quota/ledger para efetuar um bloqueio.

Inventário auditado:

1. CLI `affiliate_automation.studio` carrega Settings; HTTP/UI invocam Studio.research/research_run/generate. Permissões não são lidas do corpo HTTP nem de prompts. Campos extras de autorização enviados no request não habilitam Settings.
2. `Studio.research` → `MarketIntelligenceAgent.run`: valida busca antes de planejamento/quota e novamente antes de cada busca; valida inferência antes de cada factory for_purpose/reserva/chamada. Busca autorizada pode permanecer útil sem IA; mantém evidências para revisão e fallback manual.
3. `Studio.research_run` → `Research.run`: o pipeline estruturado precisa de busca E extração, por isso preflight de ambos antes da primeira quota. Bloqueio permanece BLOCKED e permite importação autorizada. Gates são reaplicados no despacho; fencing de worker/UNKNOWN permanece.
4. `Studio.generate(use_ai=true)`: valida inferência antes de factory/quota; falha conserva rascunho template_manual, sem alterar produto/ofertas existentes.
5. `BraveSearch.search` aplica a mesma política diretamente; não depende de o chamador ser o agente novo ou legado.
6. `OpenRouter.complete`, `complete_json`, `for_purpose`, com/sem Store: todos terminam em _complete, com a mesma política antes de Runtime/Ledger e antes da execução. Não há cache efêmero implícito na fachada sem Store. Runtime, ledger e transporte de preço zero existentes são reutilizados.
7. `research.extraction.extract` é helper interno, recebe o modelo da fachada e callback de preflight/fencing do workflow. Não é rota HTTP/CLI independente; uma chamada direta com OpenRouter também encontra o gate da fachada.
8. CLI de importação JSON antiga é local/template, sem busca ou IA. Preview do Studio substitui _open por simulação local. O conector OpenPost de biblioteca mantém aprovação explícita de hash/versão/destino e testes anteriores; nenhuma rota de publicação real foi acrescentada/ativada. Não foi confundido com autorização de pesquisa.

Limite de escopo: esta política protege todos os caminhos de produto identificados até Brave/OpenRouter. A biblioteca genérica OpenAICompatible/Runtime continua independente de Settings do Studio; não é um entrypoint configurável pelo painel/CLI, e só é instanciada no Studio pela fachada protegida. Não se pretende criar sandbox contra código Python arbitrário executado pelo proprietário nem impedir uso externo deliberado da biblioteca. Novas integrações de produto devem passar pela mesma política; não aceitar nomes de providers ou manages_quota como autorização.

## Matriz AC01–AC08

| Critério | Estado | Evidência | Pendência/limitação |
|---|---|---|---|
| AC01 política central | PASS | policy.py; operações/cache separados; bools estritos e defaults false | nenhuma no escopo offline |
| AC02 agente/Brave | PASS | casos de cada gate, porta injetada e factory | nenhuma no escopo offline |
| AC03 OpenRouter | PASS | texto/JSON/finalidades/com e sem Store; preço zero sem fallback | nenhuma no escopo offline |
| AC04 bloqueio antecipado | PASS | dump idêntico, Ledger não aberto e quotas zero; UNKNOWN pós-despacho conservado | nenhuma no escopo offline |
| AC05 adversariais | PASS | 19 novos testes, matrizes por subcaso e sondas antes/depois | nenhuma no escopo offline |
| AC06 regressão | PASS | 142 anteriores +19 =161 PASS em Linux e Windows CI; duas integrações nas duas plataformas e dois browsers Linux | Windows 10 real NOT_RUN; não exigido como execução nativa nos AC desta etapa |
| AC07 integridade | PASS | sem migração/reset/alteração de dados; testes de dump, história e quota consumida | revisão independente separada |
| AC08 entrega | PASS | relatório, rollback, manifestos e branch independente | revisão independente separada |

## Regressões e configuração de testes

Baseline em ad230e6: 142/142, zero falhas/skips/ResourceWarnings. Mesmos 142 identificadores preservados; 19 novos, total 161. Inventário por unittest e inspeção AST mostram nenhuma assertion original removida/alterada. Apenas fixtures que exercitam chamadas falsas receberam autorizações/configuração explícitas e credenciais sintéticas no processo de teste. Não se criou bypass de produção por nome de provider, flag de ambiente de testes ou exceção de cache.

Configurações antigas com external_enabled=true não recebem autorização implícita de inferência/cache: os dois novos campos têm default false. Não se editou nenhum arquivo de configuração operacional nem credencial. O helper gate_test_support só é importado pelos testes, nunca pelo app. O servidor descartável de pesquisa autoriza exclusivamente seus providers falsos/transportes interceptados; o servidor operacional continua fechado por padrão.

Comandos oficiais reproduzidos:

```text
python -I -B -X dev -W always tools/verify_mvp_regressions.py
python -I -B -X dev -W always tools/verify_mvp_integration.py
python -I -B -X dev -W always tools/verify_research_integration.py
```

Ensaios Chromium headless: verify_studio_browser.cjs e verify_research_browser.cjs, em bancos/servidores/TMPDIR novos. Fluxo antigo inclui catálogo, oferta, conteúdo, campanha e ZIP; uma resposta HTTP 400 esperada no teste de duplicação, zero pageerrors/erros inesperados. Fluxo novo inclui promoção, indicadores, rejeição/reload e móvel 390×844; zero pageerrors/console errors. Nenhum perfil pessoal ou conta real usado. Servidores descartáveis encerrados.

Windows 10 real nesta PR: NOT_RUN (sem acesso conectado). Windows CI hospedado passou em Python 3.12, registrado separadamente; não transferir automaticamente a homologação nativa anterior da main para este código. Isso não é prova de acesso/gratuidade de provedores reais. Revisão independente continua NOT_RUN.

## Arquivos e integridade

Implementação: novo studio/policy.py, studio/providers.py, studio/agent.py, studio/research/workflow.py e duas linhas em studio/service.py. Testes: novo test_gate_hardening.py e gate_test_support.py; somente fixtures de autorização em test_studio/test_llm_persistence/test_research_workflow/test_research_corrections e nos dois verificadores integrados. Documentação: relatório, ADR-007, manual, architecture, HANDOFF/PROJECT-STATUS e evidências.

Evidências em `docs/validation/evidence/gate-hardening-001/`, com SHA256SUMS e árvore SHA-256 de src/tests/tools/workflows. Logs completos locais, baseline, inventário e sondas estão separados da CI. Capturas versionadas são da Cloud, não do Windows do proprietário. Dados comerciais, candidatos, provas, revisões, schema, quotas e ledger operacionais não foram abertos para escrita ou migrados. Nenhum arquivo do Biblr foi modificado. main e branches anteriores permanecem preservadas.

## Rollback não destrutivo (instruções; NÃO executado)

1. Interromper apenas novas operações do processo a substituir; preservar chamadas de resultado incerto e a necessidade de reconciliação. Não reenviar UNKNOWN.
2. Manter esta branch/PR e os commits disponíveis. Para comparar versões, criar outro worktree; não fazer reset --hard, apagar branches, arquivos, bancos ou .env.
3. Antes de qualquer execução da base antiga (que contém as lacunas), usar um arquivo de configuração NOVO e explicitamente fechado, selecionado por --config. Não sobrescrever a configuração de produção nem copiar credenciais. Exemplo compatível com a base e a correção:

```json
{"model":"","search_provider":"manual","external_enabled":false,"cache_enabled":false,"research_external_authorized":false,"research_search_cache_authorized":false}
```

4. Usar --db apontando para cópia de backup em arquivo novo, nunca restaurar por cima do banco existente. Conferir integrity_check/foreign_key_check e histórico antes de qualquer decisão operacional. Não zerar quotas nem excluir cache/claims/ledger para obter sucesso.
5. Alternativa preferível: manter o código corrigido com configuração fechada até revisão; a volta à versão anterior reintroduz lacunas e não constitui solução de autorização. Qualquer revert na branch deve ser explícito/revisado e preservar os registros; nenhum merge em main é autorizado aqui.

Conclusão técnica: AC01–AC08 PASS no escopo offline verificado. Nenhum bloqueio conhecido nos caminhos de produto inventariados. Isso não é revisão independente, aceite comercial ou autorização LIVE01.

## Checkpoint publicado e CI

- PR Draft independente: https://github.com/Mayerikson/intelligence-commerce-studio/pull/44, base main ad230e630cbe7acea7b59cdeb36fec0b3ed2c8dd.
- Commit de código: `be9d8c7bfdee40cd0b73543a04a920099ffe323b`.
- Homologação completa: https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49199857856 — SUCCESS; Ubuntu e Windows, cada um com 161 testes, failures=0 errors=0 skips=0 resource_warnings=0; integração antiga e nova SUCCESS.
- Workflow Studio: https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49199857905 — SUCCESS em Ubuntu/Windows Python 3.12. Quatro checks verdes no SHA de código.
- Resultados consultados por API e check annotations, preservados em ci-code-checkpoint.json. Logs completos locais e capturas pertencem ao código desse checkpoint; head documental posterior não modifica src/tests/tools/workflows.
- Git status do worktree de código estava limpo após o commit; fechamento documental adiciona somente relatório/evidências. O estado final deve ser conferido novamente no head publicado.
- Comparação dos outros quatro worktrees com preservation-snapshot.json: mesmos heads, status e SHA-256 do diff; main remota permaneceu ad230e6. Alterações já existentes no worktree anterior foram preservadas.

Pendências fora da implementação deste gate: revisão independente, eventual execução nativa Windows 10 do proprietário (NOT_RUN nesta PR), autorização LIVE01 específica e elegibilidade/termos/gratuidade reais. Não se executarão integrações ou publicação a partir deste parecer.
