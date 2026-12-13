# ADR-004 — Runtime LLM isolado, adaptado do Biblr

13/12/2026. IN REVIEW. Referência #13 e PR #35. Escopo exclusivo da primeira etapa autorizada. ADR-003 está reservado pela proposta documental #33. Não se integra aquela PR por este registro.

## Base conferida antes da implementação

ICS main `40f149e0e71c4e31e3a121b1d8a1e91f8721109f`. PR #35 aberta em Draft, branch feat/market-intelligence-pilot-001, HEAD `049e2798f23d1bf3c68029e67f765a23fd50fbaf`, sem alterações locais. Biblr main `66677c54ec8085adfaf9dbe5ba07b00373162df7`. A branch histórica feat/biblr-v0153-openrouter continua disponível. Esses estados foram reconfirmados via Git/GitHub, sem pressupor validade dos SHAs da sessão anterior.

A auditoria comparativa integral na conversa orientou o recorte. O Biblr já implementa LLMClient, OpenAICompat, reserva prévia em Budget, cache por hash, extração de JSON, circuit breaker por execução e Observer. Há acoplamento a State/Observer/episode e custos estimados com padrão financeiro incompatível com ICS R$ 0. O transporte padrão do Biblr também não oferece a recusa de redirecionamentos usada pelo ICS. Não se importa o pacote vbp nem sua configuração.

## Decisão

Adaptar o contrato de inferência, orçamento e recuperação testados do Biblr para `affiliate_automation.llm`, mantendo stdlib, dados e instâncias independentes. Runtime é uma execução explícita. Provider é uma porta estrutural. OpenAICompatible implementa transporte HTTPS com recusa de redirecionamentos, limite de resposta, timeout limitado pelo prazo restante e reserva anterior à chamada. OpenRouter continua exposto pela fachada compatível do Studio.

A nova branch e PR partem da #35 porque a main ainda não contém Studio. A PR deve ter como base feat/market-intelligence-pilot-001, limitando o diff à primeira etapa. Isso é dependência de revisão, não merge da #35 nem alteração de seu head. A integração final e eventual mudança de base dependem de aprovação e nova validação.

## Reaproveitamento e adaptações

| Origem Biblr | Adaptação nesta etapa |
|---|---|
| vbp/llm.py Provider/OpenAICompat | Protocol Provider, Completion e OpenAICompatible, preservando compatibilidade OpenRouter sem SDK |
| vbp/llm.py LLMClient.json | Runtime com reserva prévia, circuito por execução, cache de sucesso e recuperação JSON limitada |
| vbp/llm.py extract_json | JSON puro, fenced e embutido, com raw_decode para escapes, limites de tamanho/candidatos e rejeição de constantes não finitas |
| vbp/budget.py Budget.reserve_llm | Chamadas/tokens estimados/tempo por execução, sem cenas, moeda estimada paga ou estado editorial |
| vbp/obs.py Observer | Eventos mínimos de execução por allowlist, sem prompts, respostas, URLs, segredos ou mensagem de erro do provedor |
| tests/test_units.py | Cenários de cache, falha, circuit breaker, orçamento antes da chamada, JSON e retries adaptados a unittest |

Referências fixadas de origem

- https://github.com/Mayerikson/Biblr/blob/66677c54ec8085adfaf9dbe5ba07b00373162df7/video-biblico-pipeline/vbp/llm.py
- https://github.com/Mayerikson/Biblr/blob/66677c54ec8085adfaf9dbe5ba07b00373162df7/video-biblico-pipeline/vbp/budget.py
- https://github.com/Mayerikson/Biblr/blob/66677c54ec8085adfaf9dbe5ba07b00373162df7/video-biblico-pipeline/vbp/obs.py
- https://github.com/Mayerikson/Biblr/blob/66677c54ec8085adfaf9dbe5ba07b00373162df7/video-biblico-pipeline/tests/test_units.py

## Limites de segurança e consumo

- Não há importação de Biblr, SQLite compartilhado, .env compartilhado, chave herdada ou orçamento global. Provider de transporte é vinculado a projeto e Budget não pode ser reutilizado em outra execução.
- Cache/deduplicação são em memória, limitados à execução e ao número de entradas. A chave inclui projeto, finalidade, escopo do provedor, modelo, mensagens e parâmetros. Um lock serializa chamadas concorrentes na mesma execução. Respostas são copiadas para não permitir mutação do cache pelo consumidor.
- Padrão do runtime é 3 chamadas, 16.000 tokens reservados estimados, 45 segundos e custo permitido zero. Esses limites são de execução, não de faturamento. Modelo pago é recusado pelo adaptador; toda cadeia explícita exige provedores declarados de custo zero. Não existe cadeia alternativa automática.
- Transporte solicita max_price zero e allow_fallbacks falso. Serviços OpenAI-compatible externos precisam respeitar o contrato para qualquer execução real, que permanece não homologada. Um mock aprovado não demonstra preço de conta externa.
- A fachada OpenRouter preserva Settings e a variável ICS_OPENROUTER_KEY. Cada complete é uma execução de uma chamada, com saída limitada por Settings e prazo de 15 s. A quota diária Studio existente continua reservada pelo fluxo anterior. Não se adiciona retry de rede ou de modelo nessa fachada, evitando multiplicar chamadas dentro de uma única reserva diária.
- Runtime.complete(json_mode=True) recupera JSON localmente. Um retry de formato pode ser explicitamente habilitado, no máximo um por provedor/requisição e sempre dentro do orçamento total. Timeout/erro de transporte abre o circuito sem retry automático. Nova execução explícita cria circuito novo. Não se simula recuperação financeira após restart.
- A API estruturada retorna o JSON recuperado em campo json. Validação semântica de domínio continua responsabilidade do consumidor. O Studio preserva seu contrato textual anterior nesta etapa.
- O prazo total é verificado antes e depois das chamadas e passado ao transporte. Um provedor falso/customizado que ignore timeout não pode ser interrompido à força por esse contrato síncrono.

## Fora do escopo

Ledger durável, cache persistente/TTL entre processos, coordenação entre processos, compartilhamento de biblioteca entre repositórios, métricas comerciais, evidências/Research Store, autorização de publicação, K-Means e Market Basket. Reiniciar encerra a memória da execução. A quota diária existente permanece no SQLite próprio do ICS. Não se afirma que o orçamento em memória substitui um ledger financeiro persistente.

## Rollback e aceite

Reverter somente os commits desta PR restaura a fachada OpenRouter anterior. Não há migração de banco, transformação de candidatos ou alteração de catálogo/ofertas/links/campanhas. Preservar service.py, store.py, agent.py, scoring.py, ui.py, web.py, histórico de candidatos e testes anteriores byte a byte.

Aceite exige testes do runtime, 41 regressões da #35 em Linux, 19 regressões Studio em Windows, runtime em ambos os sistemas e fluxo Chromium offline preservado. A auditoria JSONL Windows herdada da main continua sendo tratada pela #27, fora desta etapa. Homologação de provedores reais e do computador do proprietário não é inferida por CI.

Próxima PR recomendada, sujeita a nova aprovação, é cache e orçamento persistentes por projeto/finalidade. Nenhum trabalho dessa próxima etapa foi iniciado.
