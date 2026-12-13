# ADR-005 — Persistent Cache & Budget Ledger 001

13/12/2026. IN REVIEW. Escopo autorizado exclusivo da PR #37. Base feat/isolated-llm-runtime-001 e SHA inicial `29d0b5f34ef75235978861ac077efebb4b1b9360`. A PR #36 e a branch remota preparada foram reconferidas antes das alterações e coincidem com esse SHA. O checkout estava limpo e havia um único worktree. A branch preparada foi reutilizada, sem worktree duplicado, reset ou limpeza.

## Decisão

Evoluir o runtime da #36 pelo contrato Provider e acrescentar `llm/persistence.py`. Ledger usa o arquivo `studio.store.Store.path`, originado de `--db`/configuração de armazenamento do Studio. Não cria outro banco, não usa Biblr e não migra dados comerciais.

O esquema anterior não possui convenção de migrações nem usa user_version. Criar `runtime_migrations` com versão própria 1. Inicialização idempotente usa transação, não executescript dentro de uma reserva. Não se modifica PRAGMA user_version. Migrações futuras desconhecidas são recusadas. A tabela quota existente é obrigatória e preservada.

## Esquema e atomicidade

- runtime_ledger registra projeto, finalidade, provedor, modelo, dia UTC, run_id, operation_id, hash da requisição, uma chamada reservada, tokens estimados, tokens reais informados, estado e datas.
- runtime_claims vincula chave a reserva por FK e lease. runtime_cache guarda namespace/versão, resultado autorizado, hash, tamanho e expiração. Mensagens entram somente por hash na identidade da requisição.
- Cada operação usa conexão SQLite própria, foreign_keys, busy_timeout de 5 s e BEGIN IMMEDIATE. Reserva e incremento da quota são uma transação. Falha na transação não consome quota.
- A identidade idempotente é projeto/finalidade/provedor/operation_id. Mudar a requisição sob a mesma identidade é conflito. Uma operação repetida nunca cria segunda reserva. Sem resultado autorizado em cache, COMPLETED não causa reenvio nem devolve resposta privada persistida.
- quota mantém dia/provedor e seus valores anteriores. Para ICS o provedor conserva o nome anterior openrouter. Outros projetos de teste têm chave distinta. Não há banco compartilhado com Biblr. A reserva LLM anterior do Studio é pulada somente quando a fachada possui ledger próprio. Busca Brave continua usando o controle anterior, sem ativação.
- max_requests mantém o teto diário por provedor. Os novos tetos opcionais de chamadas por finalidade/modelo e tokens por projeto/dia não têm valor padrão inventado. Quando ausentes não impõem novo teto. Reservas FAILED e UNKNOWN continuam consumindo a reserva diária.

## Estados e recuperação

RESERVED antecede a chamada. COMPLETED sucede contrato e JSON válidos, quando aplicável. FAILED registra resposta recebida mas inválida. Timeout, falha durante transporte e exceções depois de possível envio são tratados conservadoramente como UNKNOWN. Tokens reais são os informados pelo provedor, nunca inferidos de estimativa.

Uma claim RESERVED ativa retorna IN_PROGRESS para a segunda instância, que termina sem chamar o provedor. Após lease vencida passa a UNKNOWN. Uma resposta que chega depois dessa transição não sobrescreve UNKNOWN nem publica cache. Não se assume que vencer lease prova ausência de envio. Inicialização e recuperação explícita reclassificam pendências vencidas, sem liberar orçamento ou reenviar.

Por padrão lease dura 60 s. Pode ser configurada na API Ledger. Não existe heartbeat; vencimento durante trabalho longo resulta em bloqueio conservador. UNKNOWN permanece bloqueado até análise humana fora do fluxo automático. Esta PR não oferece botão de apagar claim ou liberar orçamento. Não há garantia absoluta de exactly-once no provedor, pois não existe idempotência externa homologada.

## Cache e privacidade

Opt-in em dois níveis, configuração administrativa e autorização da operação. No Studio, apenas product_research/market_analysis podem usar cache quando cache_enabled é verdadeiro. content_generation nunca persiste resposta em cache. O padrão é falso.

A chave SHA-256 incorpora projeto, finalidade, namespace não secreto, versão da configuração, provedor, endpoint público, modelo, parâmetros e hash das mensagens. Não incorpora chave de API nem seu hash. O escopo efêmero da #36 continua atendendo seu cache de memória, mas não é usado como identidade persistente. Rotação de credencial deve acompanhar troca de namespace/versão ou invalidação explícita.

O resultado contém somente os campos de contrato e usage numérico permitido. Não se guarda prompt nem mensagem de erro. Uma resposta que ecoe integralmente uma mensagem de entrada não é inserida no cache. Essa regra não é um detector universal de informação sensível; o operador continua responsável por autorizar somente dados públicos, e o conteúdo comercial privado não participa do cache padrão.

TTL padrão operacional 3.600 s, até 128 entradas e 1.000.000 bytes no cache do arquivo. Valores são configuráveis, sem relação com orçamento financeiro. Expiração é preguiçosa nas consultas/reservas. Evicção remove cache antigo quando ultrapassa tamanho/contagem, sem remover ledger ou devolver quota. Não há daemon. Checksum detecta corrupção acidental, sem constituir proteção contra administrador capaz de alterar banco e checksum.

A persistência é integrada por PersistentRuntime envolvendo o Provider existente, sem reconstruir Runtime. Cada invocação preserva orçamento de execução, timeout, limites, circuito e regras de preço zero da #36. Esta fachada persistente usa um provedor e não habilita retries/fallback adicionais. O uso direto do runtime anterior permanece compatível.

## Backup, rollback e riscos

As novas tabelas ficam no mesmo arquivo e são incluídas pelo backup SQLite existente. Testes restauram a cópia e confirmam cache e ledger. Não há banco novo ou migração de produtos.

Rollback reverte somente a implementação desta branch. Preservar banco, novas tabelas e quota consumida. A versão anterior ignora as tabelas adicionais. Não executar DROP, DELETE ou reinicialização de quota como rollback automático. Fazer backup antes da troca de versão. Não remover uma integração anterior nem fazer merge da cadeia por inferência.

A contabilidade é de chamadas e tokens, custo permitido R$ 0. Não é conciliação de fatura externa. A indisponibilidade/lock de SQLite bloqueia antes da chamada, ou deixa pendência conservadora quando ocorre depois dela. A sincronização depende do relógio UTC do computador e de SQLite local com semântica de locks suportada, sem banco em compartilhamento de rede.

Próxima prioridade é revisão humana da cadeia #35 → #36 → #37 e homologação no computador do proprietário. Qualquer etapa posterior exige nova autorização.

O consumo de tokens anterior ao ledger é desconhecido e não é reconstruído de quota.used. Tetos novos de tokens se aplicam às reservas registradas, enquanto chamadas anteriores continuam contadas pela quota preservada.
