# Matriz de validação — Persistent Cache & Budget Ledger 001

13/12/2026. Branch feat/persistent-cache-budget-001. Base feat/isolated-llm-runtime-001. SHA inicial `29d0b5f34ef75235978861ac077efebb4b1b9360`. Sem mudanças nas PRs #35/#36 ou no Biblr. Estado IN REVIEW.

## Resultado local

Linux/Python 3.12.14. `python -I -B -X dev -W always -m unittest discover -s tests/python` passou 85 testes, sem skips, incluindo 59 anteriores e 26 de persistência. Chromium existente executou fluxo comercial com banco temporário novo e rede externa bloqueada, passou sem erros JavaScript. Nenhum provedor comercial foi chamado. As regressões anteriores não foram alteradas.

| Área | Evidência |
|---|---|
| Migrações | Inicialização repetida, versão única, integrity_check, foreign_key_check e user_version preservado |
| Restart | Cache e ledger reabertos em outra instância, consumo e estado mantidos |
| Reserva | Quota anterior preservada, uma cobrança por chamada, idempotência e conflito de operation_id |
| Limites | Dia/provedor, finalidade, modelo e tokens configuráveis, sem novo teto diário obrigatório |
| Concorrência | Duas instâncias e conexões, BEGIN IMMEDIATE, quatro concorrentes disputando teto 1 e claim impedindo segunda chamada |
| Crash e lease | Processo filho termina com reserva pendente, lease expira e recuperação marca UNKNOWN sem refund |
| Falhas | Timeout UNKNOWN, resposta JSON inválida FAILED, nenhuma inserção em cache bem-sucedido |
| Privacidade | Cache opt-out, ausência de prompt bruto no ledger, resposta de eco não cacheada e metadados filtrados |
| Cache | Hit/miss, TTL, expiração, modelo, namespace, versão, invalidação, tamanho, contagem e checksum |
| Isolamento | Projeto, finalidade, namespace e provedor; Biblr não é acessado pelo runtime |
| Backup | Cópia do Store existente restaura cache e ledger com quota preservada |
| Studio | Fachada sem dupla reserva, caminho Store.path, operação desativada sem chamada |
| Locks | Rollback libera transação e permite reserva posterior sem gasto parcial |

CI Windows executa 63 testes Studio/runtime/persistência e Ubuntu executa todos os 85. A auditoria JSONL Windows legada continua fora desse recorte, na #27. Isso não foi apresentado como correção daquela PR. Resultados remotos do SHA final serão conferidos e registrados na PR.

## Arquivos alterados

- llm/persistence.py, persistência e composição sobre Runtime.
- llm/runtime.py, identidade pública estável de endpoint, sem mudança do cache efêmero anterior.
- studio/providers.py, configuração opt-in, quotas por finalidade/modelo e fachada persistente.
- studio/service.py e studio/agent.py, apenas seleção de finalidade/injeção do Store e supressão de dupla reserva.
- tests/python/test_llm_persistence.py e workflow de CI.
- ADR-005, manual, arquitetura, roadmap, handoff e este registro.

Sem alteração em store.py, regras de produto/oferta/link/campanha, scoring.py, ui.py, web.py, candidatos históricos e testes anteriores. A alteração mínima do serviço não modifica regras comerciais.

## Limitações

UNKNOWN bloqueia reenvio automático e exige reconciliação humana, sem promessa de exactly-once externo. Lease não tem heartbeat. Cache é opt-in de resultados públicos e não é criptografia nem classificador de dados sensíveis. A expiração ocorre no acesso. Totais de tokens reais dependem do usage fornecido pelo provedor. operation_id explícito pode ser passado à fachada; quando omitido, cada invocação administrativa recebe um ID novo. Chamadas privadas sem cache não são deduplicadas por conteúdo entre IDs distintos.

Nenhuma chave, conta, Brave ou OpenRouter foi ativado. O orçamento continua zero. Próxima ação única é revisão e homologação da cadeia, sem merge automático ou avanço para outra etapa. Auditor único, independent false.

## Evidência remota confirmada

PR #37 em Draft, base feat/isolated-llm-runtime-001. A [run 49135690374](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49135690374) passou no SHA `1dfd5d9360cf3f94b321eb223d6193189a8c7d26`, com código `030498a`. Ubuntu/Python 3.12 passou 85 testes e Windows/Python 3.12 passou 63 testes Studio/runtime/persistência, sem skips. A contagem Windows preserva o recorte já documentado de auditoria JSONL legada. O wheel contém o módulo persistente e Chromium offline passou.

As PRs #35 e #36 continuam abertas em Draft, com seus SHAs anteriores preservados. O SHA final documental é registrado na descrição da PR #37 e consultável no HEAD. Nenhuma alteração destrutiva ou ativação de provedor foi realizada. Tokens consumidos antes da existência do ledger não podem ser reconstruídos da tabela quota. Novos tetos de tokens não inventam esse histórico desconhecido.
