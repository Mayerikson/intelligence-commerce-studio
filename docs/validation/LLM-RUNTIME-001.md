# Validação da primeira etapa de runtime LLM

Data 13/12/2026. Branch feat/isolated-llm-runtime-001. SHA inicial ICS/PR #35 `049e2798f23d1bf3c68029e67f765a23fd50fbaf`. Origem técnica Biblr `66677c54ec8085adfaf9dbe5ba07b00373162df7`. Estado IN REVIEW, sem merge e sem provedores reais acionados. Revisão por um único agente, independent false.

## Arquivos modificados

- src/affiliate_automation/llm/__init__.py e runtime.py, contrato e execução adaptados do Biblr.
- src/affiliate_automation/studio/providers.py, somente delegação da fachada OpenRouter.
- tests/python/test_llm_runtime.py, testes novos sem alterar os anteriores.
- .github/workflows/studio-offline.yml, testes runtime nos dois sistemas e gatilho para base da #35.
- docs/architecture-decisions/ADR-004-isolated-llm-runtime.md, origem, decisões e limites.
- HANDOFF.md e docs/ROADMAP.md, continuidade desta etapa.
- Este registro de validação.

## Verificações locais

Linux/Python 3.12.14, `python -I -B -X dev -W always -m unittest discover -s tests/python`. Resultado 59 testes aprovados, sem skips. São 22 anteriores do núcleo, 19 da #35 e 18 novos do runtime.

Os testes novos cobrem JSON puro/fenced/embutido e escapes, tamanho, orçamento antes da chamada, falha de provedor, circuito, fallback explicitamente gratuito, reparação limitada com reserva, cache e cópias isoladas, deduplicação concorrente, cache desabilitado, parâmetros, restart sem autorização implícita, isolamento de projeto/finalidade, proibição de compartilhar Budget, prazo, timeout de transporte, preço zero, ausência de fallback remoto, limite de saída, uso sanitizado, fechamento de HTTPError e recusa de redirects. Eventos não contêm prompt, resposta ou erro bruto do provedor.

O fluxo Chromium existente tools/verify_studio_browser.cjs é executado com banco temporário novo em 8766, rede externa bloqueada e fixtures. Não aponta para banco operacional. Resultado PASS, incluindo cadastro, link manual fictício, conteúdo nos cinco canais, aprovação, campanha e ZIP, sem erros JavaScript. Testes não chamam OpenRouter/Brave ou contas comerciais.

## Regressão e isolamento

Nenhuma alteração em service.py, store.py, agent.py, scoring.py, ui.py, web.py, JSON de candidatos ou teste anterior é necessária. A fachada mantém os campos text/model/requested_model/usage e ProviderBlocked. O runtime não acessa SQLite nem lê .env. Somente a fachada existente lê a chave administrativa ICS. Não há dependência de vbp, FFmpeg ou timezone externo.

No Windows a CI executa 19 testes Studio e 18 runtime. A suíte completa de 59 inclui a auditoria JSONL legada, cujo problema Windows já existe na main e é objeto da #27. Não se remove teste nem se afirma que esse problema foi resolvido aqui.

## Comandos Windows CMD

Na raiz do checkout desta PR

```bat
.venv\Scripts\python.exe -B -X dev -W always -m unittest discover -s tests\python -p test_llm_runtime.py -v
.venv\Scripts\python.exe -B -X dev -W always -m unittest discover -s tests\python -p test_studio.py -v
```

## Limitações e próxima etapa

Cache e orçamento por execução são voláteis. Não há deduplicação entre processos nem ledger durável. A fachada Studio trata cada chamada como execução independente para preservar a quota diária da #35 e não habilita retry de modelo. O JSON estruturado e cadeias explícitas ficam disponíveis na nova API isolada, sem modificar orquestração comercial. Não houve homologação ao vivo ou medição de créditos. Próxima PR recomendada é cache/ledger persistente, apenas após aprovação.

## CI remota e registro da PR

A [PR #36](https://github.com/Mayerikson/intelligence-commerce-studio/pull/36) está em Draft, base feat/market-intelligence-pilot-001. A [run 49133629022](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49133629022) passou nos dois jobs no HEAD `bc08883a8f2f36a08153741dfbf9544ebe37a342`, código implementado em `9614c98`. Ubuntu/Python 3.12 executa os 59 testes e Windows/Python 3.12 os 37 testes Studio/runtime. Nenhum teste anterior foi removido ou alterado. Resultado sem skips. Chromium offline passou, pacote wheel contém runtime e painel e links/diff --check passaram.

A PR #35 foi reconferida e continua aberta em Draft, HEAD inicial 049e279, sem alteração. Arquivos comerciais e histórico foram comparados byte a byte com esse commit. Não houve chamadas reais, ativação de conta, migração de banco ou merge. O commit final de documentação é registrado no HEAD da PR #36 e na descrição da entrega, evitando referência autorreferente ao próprio hash. A homologação no computador do proprietário e de provedores externos não é inferida por esses resultados.
