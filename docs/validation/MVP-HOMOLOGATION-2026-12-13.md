# Homologação da cadeia MVP #35 → #36 → #37

13/12/2026. Auditor único, independent false. Parecer PARTIAL para evidências disponíveis; homologação Windows 10 do proprietário BLOCKED. O proprietário confirmou expressamente que não há acesso conectado ao Windows 10 nesta sessão. Nenhuma instalação, inspeção do diretório C: ou execução nativa foi realizada por este auditor.

## Reconciliação anterior aos testes

Consulta GitHub antes das execuções e reconferência posterior em [snapshot](evidence/mvp-2026-12-13/github-snapshot.json). As três PRs estão abertas, Draft, mergeable true/clean no instante consultado.

| PR | Head exato | Base |
|---|---|---|
| [#35](https://github.com/Mayerikson/intelligence-commerce-studio/pull/35) | `049e2798f23d1bf3c68029e67f765a23fd50fbaf` | main `40f149e0e71c4e31e3a121b1d8a1e91f8721109f` |
| [#36](https://github.com/Mayerikson/intelligence-commerce-studio/pull/36) | `29d0b5f34ef75235978861ac077efebb4b1b9360` | feat/market-intelligence-pilot-001, head #35 |
| [#37](https://github.com/Mayerikson/intelligence-commerce-studio/pull/37) | `43d62bfdea2467b821eeef23fdcacecf7f96f27c` | feat/isolated-llm-runtime-001, head #36 |

`git merge-base --is-ancestor` confirmou #35 dentro da #36 e #36 dentro da #37. Nenhum commit posterior aos heads históricos #36/#37. Árvore completa coerente na #37; isso não integra nenhuma PR na main. Runs dos heads exatos: #35 [49116858460](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49116858460), #36 [49133760198](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49133760198), #37 [49135836767](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49135836767). Todas success nos dois jobs consultados. As contagens documentadas são 41/19, 59/37 e 85/63 para Ubuntu/Windows, respectivamente. O Windows histórico exclui 22 testes legados, portanto esses checks não comprovam suíte integral Windows. A PR #38 acrescenta a execução integral, sem alterar os workflows anteriores.

## Ambiente e proteção

Checkout Cloud original `/workspace/intelligence-commerce-studio`, branch feat/persistent-cache-budget-001, SHA #37, limpo antes do trabalho, sem arquivos locais alterados. Inspeção de worktrees mostrou somente o original. Criado `/workspace/ics-homologacao-2026-12-13` na branch audit/mvp-homologacao-2026-12-13, base exata #37. Nenhum reset, clean, rebase, merge ou alteração em branches anteriores. Windows original `C:\Users\Mayerikson\intelligence-commerce-studio`: NÃO INSPECIONADO, não acessível.

[Versões coletadas](evidence/mvp-2026-12-13/environment.json): Linux x86_64, Python 3.12.14, SQLite 3.53.1; Git/Chromium/Node no arquivo. Novo `.venv`, instalação oficial `python -m venv .venv` e `.venv/bin/python -m pip install -e .` concluídas. Dependências de runtime vazias; setuptools de build obtido do índice público. Nenhuma instalação no Windows do proprietário. Playwright/Chromium já disponíveis na Cloud.

## Resultados locais individualizados

[Log integral por teste](evidence/mvp-2026-12-13/regression-linux.txt): 85 executados, 85 aprovados, 0 falhas, 0 erros, 0 skips, 0 ResourceWarnings. Runner novo mantém todos os padrões test*.py em todos os sistemas e bloqueia rede externa por audit hook. Primeira execução reflete código de produto #37. Após reproduzir a falha Windows, houve correção isolada da auditoria legada, descrita abaixo, sem mudança nas regras comerciais ou runtime.

| Grupo | Quantidade | Validação |
|---|---:|---|
| Núcleo herdado | 22 | Importação, score, CLI, aprovação, OpenPost falso, auditoria e logs |
| Studio #35 | 19 | Catálogo, duas ofertas, deduplicação/histórico, evidência/score, links e restrições ML, aprovação/invalidação, ZIP, importação e backup, HTTP/cookie/Host/Origin/nonce/XSS |
| Runtime #36 | 18 | JSON e recuperação limitada, orçamento, circuito, fallback gratuito explícito, timeout, limites, cache/dedup, escopo, isolamento, redirecionamento, sanitização |
| Persistência #37 | 26 | Migração idempotente, TTL/namespace/versão/modelo/checksum, reserva/idempotência, quota anterior, concorrência, crash de processo, UNKNOWN sem refund/reenvio, backup, isolamento/finalidade, prompt/usage, opt-out e desativação |

### Correção mínima da regressão Windows herdada

A [run integral inicial 49137022389](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49137022389) no SHA `1b141c36a02028427f29d4415ccd1d9899200ac7` passou Ubuntu e o fluxo integrado Windows, mas reprovou a suíte integral Windows. [Anotações preservadas](evidence/mvp-2026-12-13/windows-before-fix-annotations.json) demonstram dois erros: TestSafeAuditLog.test_audit_sink_redacts_token_values_and_omits_secret_fields e TestCLI.test_cli_imports_authorized_json_and_writes_draft_and_audit, ambos AttributeError por os.fchmod indisponível.

P1: incompatibilidade da auditoria JSONL da main, anterior ao Studio. Menor correção segura reaproveita exatamente `_windows_audit.py` e `observability.py` da PR #27, head reconferido `cdd5441b5fef6a7ea23603db6cc61dc92ced7af2`. Sem merge/cherry-pick da #27 ou alteração daquela branch. Não foram trazidos workflow, conector OpenPost ou escopo comercial daquela PR. O writer Windows cria arquivo com owner SID explícito, DACL protegida de único ACE, valida mesmo handle, rejeita links, outro proprietário e volumes sem ACL persistente. POSIX verifica arquivo regular próprio sem links e modo 0600. Falha de proteção bloqueia escrita. A correção exige preservar essas garantias; simplesmente remover fchmod permitiria aprovar testes sem proteção equivalente.

Testes anteriores preservados, com adaptação da asserção POSIX 0600 para inspeção independente da DACL em Windows e fixture de arquivo privado cujo proprietário é explícito. Acrescentados nove testes de segurança da #27 em test_audit_portability.py: criação/reabertura/redação, proprietário divergente, propriedade padrão, hard links, escrita parcial/zero, falha de proteção e três casos específicos de cada sistema. Nenhum skip. A primeira tentativa dessa adaptação expôs falha do autoload de Microsoft.PowerShell.Security em Windows CI. O diagnóstico 5f20ddd preservou stderr; a revisão 3e50d7c usa diretamente `[System.IO.File]::GetAccessControl` do .NET Framework no PowerShell nativo, com as mesmas verificações de SID, owner, herança, ACE e direitos. Não há dependência de Get-Acl/módulo nem relaxamento das asserções. PowerShell é usado somente pela inspeção independente de ACL nos testes Windows, invocado pelo Python; o roteiro do operador continua CMD. Mudanças de ACL limitadas a arquivos descartáveis desses testes, sem alterar segurança do GitHub ou pastas operacionais.

SHA da correção `3bfa08ea55d51790c9668f0d265b426505c4329e`. Ensaios finais no SHA `3e50d7c2f572a026432267c89949973de7914462`. [Regressão Linux após correção](evidence/mvp-2026-12-13/regression-linux-fixed.txt): **94/94**, zero falhas, erros, skips ou ResourceWarnings. [Integração repetida](evidence/mvp-2026-12-13/integration-linux-fixed.json): PASS. Primeira falha mantida como evidência, sem exclusão de testes. Não foi alterado catálogo, links, ofertas, campanhas ou controle de orçamento/cache.

### Fluxo integrado entre processos

[Ensaio executável](../../tools/verify_mvp_integration.py) e [resultado Linux](evidence/mvp-2026-12-13/integration-linux.json). Banco descartável criado pelo ensaio, sem aceitar caminho de banco operacional na execução normal. Servidor real Studio em processo filho e cliente HTTP loopback com cookie/Origin/nonce. Produto sintético aprovado, duas ofertas Amazon/ML, evidências sintéticas datadas, rubrica completa 90, link manual fictício Amazon, conteúdo Instagram, aprovação, campanha para duas parceiras e ZIP NOT_PUBLISHED.

Runtime usa fachada OpenRouter real com transporte em memória interceptado e chave fictícia, em processo separado sobre o mesmo Store.path. Não é pesquisa real, chamada externa, link homologado nem execução de IA pelo formulário do painel. Antes do restart: uma chamada simulada, quota 1, ledger 1 COMPLETED, cache 1. Servidor encerrado e iniciado em outro processo sobre o mesmo banco: catálogo e ZIP preservados. Nova execução do runtime em outro processo: transporte 0, quota 1, ledger 1, cache 1. O teto diário é 1 neste ensaio, logo eventual segunda chamada falharia.

Backup solicitado via HTTP, servidor encerrado, cópia para arquivo separado, nova inicialização do aplicativo nesse arquivo. Catálogo, ofertas, ZIP, ledger/cache/quota iguais. integrity_check ok e foreign_key_check vazio no original, backup e restaurado. Dump de cada arquivo não contém os marcadores da chave fictícia ou prompt de entrada. Arquivos temporários removidos pelo ensaio. Não há restauração sobre banco original.

### Chromium Linux

[Log](evidence/mvp-2026-12-13/browser-linux.txt), [visão geral](evidence/mvp-2026-12-13/ics-studio-overview.png), [campanha](evidence/mvp-2026-12-13/ics-studio-campaign.png), [móvel](evidence/mvp-2026-12-13/ics-studio-mobile.png). Aplicativo iniciado pelo comando documentado `python -m affiliate_automation.studio --db <banco temporário novo> --port 8766`. Playwright bloqueou URLs externas.

Cadastro/aprovação, oferta, evidências, filtros categoria/marketplace/preço/score, link manual, conteúdo cinco canais, aprovação, campanha, ZIP, aviso de duplicação e ausência de overflow horizontal em 390×844 passaram. Zero pageerrors JavaScript e zero mensagens inesperadas de console. O cadastro duplicado proposital produz exatamente uma mensagem HTTP 400 no console, exigida pelo ensaio e registrada como rejeição esperada, sem erro impeditivo. Inspeção visual da captura móvel confirmou o layout. Esse ensaio usa uma oferta sem critérios completos e exibe corretamente dados insuficientes; o ensaio HTTP separado comprova duas ofertas com score completo. Navegação e captura desktop 1440×1000. Não certifica todos os tamanhos, navegadores ou acessibilidade. Nenhuma credencial para parceiras.

## Segurança e orçamento

Rede externa bloqueada nos runners/filhos por audit hook; transporte de provedor falso. Defaults de produto permanecem external_enabled false e cache_enabled false, sem configuração operacional alterada. Testes de redirecionamento preservam credenciais, falhas/timeouts têm logs sanitizados. SQLite persiste hashes de requisição, não prompts; cache guarda resposta pública opt-in e usage filtrado. Marcadores sintéticos ausentes nos três bancos integrados. Não é uma prova universal contra qualquer dado sensível inserido pelo administrador; cache não criptografa nem classifica segredos.

Isolamento por projeto/finalidade/namespace e caminhos ICS coberto por regressões. Biblr não acessado ou modificado. Reserva/quota atômicas, concorrência e lease incerta mantêm UNKNOWN sem reenvio ou refund. Não há garantia de exactly-once externo ou conciliação de fatura. Custo incremental R$ 0; nenhuma conta ou provedor real ativado. Fronteira de confiança é conta local do proprietário; permissões NTFS/DACL e usuários locais do computador ainda NÃO VERIFICADOS.

## Matriz de aceite e percentuais

| Critério final solicitado | Evidência disponível | Windows 10 proprietário |
|---|---|---|
| Três PRs reconciliadas | PASS GitHub/ancestralidade | Não depende do SO |
| Ambiente instalado corretamente | PASS Linux novo venv | BLOCKED |
| Regressão completa | PASS Linux 85/85; PASS CI integral 94/94 | BLOCKED |
| Painel abre e funciona | PASS Chromium Linux | BLOCKED |
| Fluxo comercial offline | PASS HTTP e navegador Linux | BLOCKED |
| Runtime simulado | PASS processo filho | BLOCKED |
| Orçamento persiste | PASS quota 1 após restart | BLOCKED |
| Cache persiste | PASS transporte 0 após restart | BLOCKED |
| Concorrência protegida | PASS testes de disputa/claim/crash | BLOCKED |
| Backup/restauração | PASS arquivos separados | BLOCKED |
| Segurança | PASS controles offline testados; NTFS pendente | BLOCKED |
| Ausência de regressão impeditiva | Linux PASS; CI integral Windows PASS 94/94 | BLOCKED |

Homologação nativa executada: **0%** dos 11 critérios dependentes do computador, pois nenhum foi executado ali. Reconciliação independente do SO: 1/1 PASS. A cobertura local dos 85 testes é 100% aprovada no Linux, não é percentual de homologação Windows. Implementação técnica global: **NÃO AFERÍVEL** em percentual, pois não existe inventário total ponderado e aprovado; seis módulos têm capacidades pendentes e integrações reais não homologadas. Não transformar presença de testes ou mocks em “100% do ICS”. Recorte offline de catálogo/runtime/persistência implementado e verificado conforme linhas acima, em revisão e fora da main.

## Reprodução Windows CMD e evidências pendentes

Executar no Windows 10 real quando houver sessão assistida ou operador disponível. Primeiro inspecionar, sem tocar nos arquivos locais:

```bat
cd /d C:\Users\Mayerikson\intelligence-commerce-studio
git status --short --branch
git worktree list
git fetch origin audit/mvp-homologacao-2026-12-13
git rev-parse FETCH_HEAD
```

Comparar SHA com a PR #38, revisar diferenças e confirmar destino novo ainda inexistente. Não reutilizar worktree desconhecido. Criar um worktree destacado da revisão verificada (substituir SHA_VERIFICADO pelo SHA efetivamente conferido):

```bat
git worktree add --detach C:\Users\Mayerikson\ics-homologacao-mvp SHA_VERIFICADO
cd /d C:\Users\Mayerikson\ics-homologacao-mvp
ver
python --version
git --version
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_mvp_regressions.py > "%TEMP%\ics-regression-windows.txt" 2>&1
echo %ERRORLEVEL%
.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_mvp_integration.py > "%TEMP%\ics-integration-windows.txt" 2>&1
echo %ERRORLEVEL%
```

Exigir retorno 0 de ambos, todos os testes sem skips e ausência de ResourceWarnings. Guardar logs completos. Se a auditoria legada falhar, registrar e corrigir em branch própria, preservando controles de acesso. Não importar #27 inteira por inferência. Para painel, criar diretório privado de teste novo, conferir que o banco não existe e usar comando oficial com esse caminho; nunca usar banco operacional no teste automatizado:

```bat
.venv\Scripts\python.exe -m affiliate_automation.studio --db "%TEMP%\ICS-Homologacao-NOVO\browser.sqlite3" --port 8766
```

Abrir Chromium local em http://127.0.0.1:8766, repetir checklist de catálogo/ofertas/score/filtros/aprovação/exportação, erros, reinício e backup. Se Node/Playwright/Chromium já estiverem instalados, `set STUDIO_CHROMIUM_PATH=CAMINHO_VERIFICADO_DO_CHROMIUM` e `node tools\verify_studio_browser.cjs` automatizam parte do fluxo em banco novo. Não pressupor essas ferramentas instaladas. Registrar versões, console e screenshots. Conferir proteção da pasta via `icacls CAMINHO_DA_PASTA_DE_TESTE`, herança e leitura por outros usuários conforme threat model, sem alterar DACL automaticamente. Inventariar arquivos de evidência e gerar SHA-256 via `certutil -hashfile ARQUIVO SHA256` ou Python hashlib.

## Limitações e próxima ação

Ausência de acesso Windows é bloqueio operacional P1, sem origem no código. Auditoria JSONL legada Windows foi reproduzida na CI integral e corrigida na branch isolada com o componente da #27, mantendo proteção. Validação nativa dessa correção e da pasta do proprietário permanece pendente. Não há P0 observado no Linux. Revisão humana e aceite final continuam obrigatórios.

Estimativa após disponibilização de operador/sessão Windows: 2–4 h para instalação, suíte, fluxo/navegador e evidências; reservar 2–6 h adicionais para diagnóstico/correção e revisão caso baseline Windows falhe. Sem prazo de calendário enquanto não houver acesso. Não inclui ativação comercial, mídia, elegibilidade ou integrações externas.

Próxima ação única: executar este roteiro no Windows 10 do proprietário, registrando falhas antes do aceite. Nenhum merge, fechamento de PR/issue, publicação, conta social ou etapa comercial foi realizado.

## Arquivos e rastreabilidade

SHA inicial #37 `43d62bfdea2467b821eeef23fdcacecf7f96f27c`. Primeiro ensaio `1b141c36a02028427f29d4415ccd1d9899200ac7`. Correção da auditoria em commit `3bfa08ea55d51790c9668f0d265b426505c4329e`, ajuste de diagnóstico `5f20ddd4d150ab8f693875b9d3c117cc91bba070` e ajuste de inspeção independente `3e50d7c2f572a026432267c89949973de7914462`, seguidos de commit documental que não altera o código validado. SHA final da entrega é o HEAD da PR #38 registrado na descrição e no histórico Git; não se grava um SHA autorreferente dentro do próprio commit.

Arquivos: tools/verify_mvp_regressions.py (suíte integral offline), tools/verify_mvp_integration.py (fluxo HTTP/processos/restart/restore), tools/verify_studio_browser.cjs (ampliação das verificações existentes), .github/workflows/mvp-homologation.yml (Ubuntu/Windows completos), src/affiliate_automation/observability.py e _windows_audit.py (correção reutilizada), tests/python/test_automation.py (sem remoção, permissão Windows equivalente), tests/python/test_audit_portability.py (segurança), HANDOFF.md, PROJECT-STATUS.md, docs/ROADMAP.md, este relatório e docs/validation/evidence/mvp-2026-12-13/* (logs, snapshot, imagens e manifesto). `git diff --name-only 43d62bf..HEAD` reproduz o inventário final. A PR #38 permanece Draft sobre #37; se #27 for integrada futuramente, reconciliar arquivos compartilhados explicitamente em revisão humana.

Manifesto SHA256SUMS inclui todos os artefatos do diretório de evidências, sem autorreferência. Bancos, ZIP com links de fixture, cookies/nonce de sessão, ambiente virtual e variáveis reais não são versionados. Os PNG e logs contêm somente dados sintéticos.

### Empacotamento

Wheel puro Python gerado com `python -m pip wheel --no-deps --wheel-dir <temporário> .` no SHA 5f20ddd. [Inventário e SHA-256](evidence/mvp-2026-12-13/wheel.json) confirmam inclusão de Studio, persistência e writer Windows. Não substitui instalação nativa. Runtime de produto é idêntico nos SHAs 5f20ddd e 3e50d7c; apenas ferramentas/testes mudaram.

## CI integral após a correção e conclusão

[Run 49137544049](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49137544049), SHA `3e50d7c2f572a026432267c89949973de7914462`: **SUCCESS**. Ubuntu e Windows hospedado passaram **94 testes cada**, 0 failures, 0 errors, 0 skips e 0 ResourceWarnings, conforme notices das check-runs. Ambos passaram também o fluxo integrado entre processos. [Snapshot das quatro runs e anotações](evidence/mvp-2026-12-13/homologation-ci.json) preserva a falha inicial, os diagnósticos e o resultado final. Não houve reexecução cega: cada tentativa intermediária corresponde a uma mudança de diagnóstico ou correção identificada.

A suíte final inclui os 85 casos anteriores e nove de segurança; 94 casos distintos, executados em Linux local, Ubuntu CI e Windows CI. [Log Linux final](evidence/mvp-2026-12-13/regression-linux-final.txt) e [integração Linux final](evidence/mvp-2026-12-13/integration-linux-final.txt). Chromium Linux foi repetido após a correção com banco novo e captura também de console.error: PASS com exatamente um HTTP 400 esperado para cadastro duplicado e nenhum erro inesperado. Não somar execuções repetidas como novos casos. Logs brutos de Actions não foram acessíveis pela infraestrutura de download (HTTP Forbidden); as conclusões usam API de jobs/check-runs e notices emitidas pelo runner estrito, preservadas no snapshot. Não se atribui evidência inexistente aos logs brutos.

| Ambiente | Regressão completa | Integração/restart/restore | Chromium |
|---|---|---|---|
| Linux Cloud, local | 94/94 PASS | PASS | PASS |
| Ubuntu CI | 94/94 PASS | PASS | Não executado |
| Windows hospedado CI | 94/94 PASS | PASS | Não executado |
| Windows 10 proprietário | NÃO EXECUTADO | NÃO EXECUTADO | NÃO EXECUTADO |

Parecer final **PARTIAL**. Bloqueio restante **P1: Windows 10 nativo indisponível**, incluindo instalação, diretório original, NTFS e navegador no computador do proprietário. A regressão Windows hospedada foi resolvida nesta PR Draft; não permanece como falha aberta. Homologação nativa executada 0%; implementação técnica global sem percentual verificável, por ausência de baseline total ponderada. As três entregas têm o recorte offline funcional em revisão, sem equivalência a ICS comercial integral ou publicação real homologada. Próxima ação única e estimativa permanecem as do roteiro Windows acima.
