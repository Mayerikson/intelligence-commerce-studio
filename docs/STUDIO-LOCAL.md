# Market Intelligence & Affiliate Pilot 001 — operação local

Implementação isolada na branch `feat/market-intelligence-pilot-001`, baseada em main `40f149e0e71c4e31e3a121b1d8a1e91f8721109f`. Referências #6–#10, #12 e #13. Estado IN REVIEW. Sem autorização de publicação, conexão social ou despesa.

## Windows CMD

Na raiz do checkout desta branch, com Python 3.11 ou superior

```bat
python --version
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m affiliate_automation.studio
```

Abrir `http://127.0.0.1:8765/` no navegador do mesmo computador. Não há login, senha ou chave para parceiras. A conta do sistema operacional do proprietário é a fronteira de confiança. Cookie HttpOnly/SameSite e validação de Host, Origin e requisição protegem a sessão do navegador. Outro processo ou usuário local com acesso ao computador não é isolado por esse modelo. Não usar túnel, proxy reverso, compartilhamento de porta ou bind de rede. O servidor não oferece opção de exposição externa.

O banco padrão no Windows é `%LOCALAPPDATA%\ICS-Studio\studio.sqlite3`. No Linux é `~/ICS-Studio/studio.sqlite3`. Dados e backups devem permanecer em diretório privado da conta do proprietário. Arquivos herdam a proteção do diretório no Windows. Esta implementação não promove a DACL da PR #27 nem certifica permissões NTFS. Não guardar segredos no catálogo ou pacote. No POSIX a inicialização usa umask 077.

Para banco explícito ou porta alternativa

```bat
.venv\Scripts\python.exe -m affiliate_automation.studio --db "%LOCALAPPDATA%\ICS-Studio\studio.sqlite3" --port 8766
```

Encerrar com Ctrl+C. Reiniciar com o mesmo caminho restaura os registros. Toda edição cria revisão, preservando versões anteriores. A imagem é URL/metadado e orientação visual, sem baixar mídia externa automaticamente. Não há editor ou renderizador de vídeos.

## Configuração e provedores

Sem configuração, o catálogo manual funciona, pesquisa informa BLOCKED e geração usa templates existentes. Não existe dado sintético pré-carregado no banco operacional.

Exemplo de JSON local, sem segredos

```json
{"model":"","search_provider":"manual","external_enabled":false,"max_requests":6,"max_tokens":1200,"priority":80,"trial":65,"economic":50,"value":200}
```

Salvar fora do repositório ou em `data/studio-config.json`, diretório já ignorado. Carregar pelo CMD

```bat
.venv\Scripts\python.exe -m affiliate_automation.studio --config data\studio-config.json
```

As chaves são lidas somente das variáveis administrativas `ICS_OPENROUTER_KEY` e `ICS_SEARCH_KEY`. Não são gravadas em SQLite, logs, frontend, pacote ou JSON de configuração. Não colocar valores em arquivos versionados nem enviar em chat. Se usar arquivo ou gerenciador para injetar variáveis, cabe ao operador manter proteção local de acesso. A aplicação não lê `.env` automaticamente.

A ativação futura exige autorização e configuração administrativa explícita. OpenRouter usa o contrato de chat completions, modelo configurável terminado em `:free`, limite de preço de prompt/completion igual a zero, sem fallback pago, até 2.000 tokens por chamada e quota persistente de até 20 requisições por provedor/dia. O padrão é 6 e 1.200 tokens. Falhas consomem reserva para não provocar tentativas ilimitadas. Não há retry automático. A compatibilidade e disponibilidade do modelo gratuito precisam ser verificadas antes de uso. A restrição de preço é uma defesa de requisição, não uma certificação de faturamento de uma conta externa.

A pesquisa usa porta SearchProvider independente. Esta entrega inclui modo manual e adaptador Brave. Brave exige `search_provider` igual a `brave`, `external_enabled` verdadeiro, `research_external_authorized` verdadeiro, chave local e `ICS_SEARCH_ZERO_COST_CONFIRMED=1` para afirmar que a conta dispõe de quota gratuita. Sem isso permanece bloqueado. Não se contratou nenhum plano. Os contratos externos foram testados com mocks, sem homologação ao vivo.

O MarketIntelligenceAgent pode pedir ao modelo até duas consultas de pesquisa, limitadas e executadas somente pelo provedor configurado, deduplicar URLs e sintetizar resultados com histórico de modelos. Não permite que texto de modelo escolha endpoints, credenciais, publicação ou outras ferramentas. Resultados de busca são evidências não verificadas. A extração e confirmação de produto, vendedor, preço e comissão são manuais nesta versão. Não há coletor automático completo de marketplaces. A IA não atribui notas comerciais sem revisão humana.

## Fluxo diário

1. Em Pesquisa, registrar a pergunta. Sem pesquisa configurada, usar as fontes autorizadas manualmente. Cadastrar produtos com nome/variante, categoria, público e evidência com data e limitação.
2. Manter P01–P10/X1–X3 e público histórico A/B/C. O posicionamento de oferta é separado. `até R$ 50` é Econômico, `acima de R$ 50 até R$ 200` é Custo-benefício, e `acima de R$ 200` é Premium. Os limites são configuráveis. Não inferir renda de pessoas.
3. Cadastrar uma ou mais ofertas no mesmo produto. SKU/ASIN é único por marketplace. Nomes de produto idênticos não podem criar outro registro. Equivalência entre nomes diferentes ou variantes exige curadoria humana, sem fusão automática.
4. Registrar evidências e notas 0–100 por critério, fonte, justificativa e data. O processador existente é reutilizado com pesos 25/25/15/15/10/10. A soma observada é mostrada sobre a rubrica inteira, separada da média dos critérios observados. Campos desconhecidos continuam nulos. Classificação prioritária/teste só aparece com cobertura completa. Pesos antigos e histórico não são reescritos.
5. Abrir o gerador oficial Amazon/ML em sessão própria, gerar o link manualmente e conferir no navegador a URL final, produto e variante. Não há login automatizado. Registrar link original sem alterar etiqueta e os canais autorizados. O ICS verifica sintaxe e domínio e registra a conferência humana, sem seguir redirecionamentos ou comprovar comissão por API. Links sem validação bloqueiam aprovação. ML no WhatsApp é sempre bloqueado. Shopee e TikTok Shop permanecem bloqueados para aprovação de links.
6. Gerar conteúdo para canais selecionados. Com IA indisponível, o sistema preserva um rascunho de edição manual e a limitação. Revisar roteiros, claims, publicidade e direitos. Conteúdo só é aprovado com produto aprovado, evidências, disponibilidade, comissão conhecida, link conferido e canais autorizados.
7. Criar campanha com conteúdos vigentes, selecionar as duas parceiras externas, conferir destinos e aprovar exportação. Alterações em produto, oferta ou conteúdo invalidam o uso da versão anterior. A revisão da campanha pode ser refeita criando campanha com os conteúdos atualizados. Nenhum teste ou API de publicação real é exposto no painel.
8. Exportar ZIP com textos e orientação visual por parceira/canal e manifesto. Mídias renderizadas precisam ser produzidas e licenciadas separadamente. A prévia OpenPost passa pelo construtor de requisição e validação do adaptador existente, usando transporte em memória, sem conta ou token real. Não cria rascunho no serviço externo. A publicação real continua desabilitada.
9. Apenas após autorização comercial futura, o registro manual permite guardar URL, canal, responsável e data de publicação já realizada. Não envia nada. Importar resultados autorizados separando métricas e comissão em centavos. Origem não fornecida pelo programa permanece UNKNOWN.

Em Catálogo é possível filtrar categoria, marketplace, preço e pontuação e comparar ofertas de um produto. A ação de atualizar oferta preserva histórico de preço e invalida a validação do link. Em Histórico, eventos registram hashes de alterações, sem payloads de credenciais. A trilha local não é inviolável contra o administrador do computador.

## Importação de candidatos históricos

O arquivo [fila de candidatos](../experiments/affiliate-pilot-001/CANDIDATOS-HISTORICOS.json) contém dez referências P01–P10 e três extras X1–X3 recuperados de documentos, sem preços, comissão ou evidência atual de oferta. Colar a lista na importação do Catálogo é opcional. Não foram inseridos automaticamente. A importação é transacional e idempotente por ID. Os registros continuam candidatos, sem aprovação, sem link e sem campanha liberada.

Essa fila não equivale a dez produtos pesquisados ao vivo nesta sessão. Não é possível escolher honestamente três ofertas prioritárias com comissão e disponibilidade atuais a partir dela. P02 e P01 continuam primeiras referências históricas de conferência, sem aprovação comercial inferida. A categoria mulheres/beleza foi priorizada pelo novo pedido, sem validar o nicho retrospectivamente.

## Importação de resultados

Um lote JSON contém até 200 linhas, sem dados pessoais. Exemplo de esquema, com valores desconhecidos

```json
[{"marketplace":"Amazon","report_id":"arquivo-2026-12","row_id":"linha-1","period":"2026-12","source":"https://associados.amazon.com.br/","clicks":null,"orders_attributed":null,"orders_approved":null,"cancelled":null,"commission_pending_cents":null,"commission_approved_cents":null,"commission_paid_cents":null}]
```

A chave é programa/relatório/linha. Reimportação igual não duplica. Conflito é rejeitado atomicamente, sem substituir o histórico. Correção/estorno de relatório exige reconciliação administrativa, sem somar cegamente arquivos de períodos sobrepostos. Esta entrega não implementa automaticamente versionamento de relatórios corretivos ou liquidação bancária. Para informar `origin`, fornecer também `native_origin_evidence` com a evidência do identificador da fonte. Isso registra declaração humana, sem certificar que o programa fornece rastreamento individual.

Não repartir totais da conta entre parceiras. Não inferir vendas a partir de cliques, rankings ou vídeos. O painel mostra linhas reportadas, sem cálculo de receita ou conversão com denominadores incompatíveis. Resultados comerciais começam vazios.

## Backup, restauração e testes

O botão de backup usa a API de backup SQLite e verifica integrity_check. O arquivo fica junto ao banco e não é baixado para terceiros. Para restaurar, encerrar o servidor e iniciar com uma cópia, preservando o original

```bat
.venv\Scripts\python.exe -m affiliate_automation.studio --db "%LOCALAPPDATA%\ICS-Studio\backup-copiado.sqlite3"
```

Suíte offline sem APIs comerciais

```bat
.venv\Scripts\python.exe -B -X dev -W always -m unittest discover -s tests\python -v
.venv\Scripts\python.exe -B -X dev -W always -m unittest discover -s tests\python -p test_studio.py -v
```

A suíte completa herdada da main tem problema Windows na auditoria JSONL, tratado na PR #27 ainda não integrada. O Studio novo usa trilha transacional SQLite e não importa a DACL dessa PR. A CI desta entrega roda a suíte nova em Windows e Linux e a suíte completa em Linux, sem declarar que a auditoria legada Windows foi corrigida. A homologação no computador real do proprietário permanece necessária. Os comandos CMD não exigem PowerShell.

Evidências e bloqueios estão no [registro de validação](validation/STUDIO-2026-12-13.md). A configuração local de desenvolvimento nesta nuvem não valida o computador Windows do proprietário.

Verificação opcional de interface para quem já dispõe de Playwright e Chromium, sem adicionar dependência ao runtime. Iniciar instância de teste com banco temporário vazio em 8766 e executar `node tools/verify_studio_browser.cjs`. O script bloqueia rede externa, cria somente fixtures em banco de teste e exporta ZIP/screenhots para a pasta temporária do sistema. `STUDIO_CHROMIUM_PATH` permite escolher o executável existente. Nunca apontar esse teste para o banco operacional do proprietário.

## Persistent Cache & Budget Ledger 001 — PR #37

A configuração local existente passa a aceitar `cache_enabled` (padrão falso), `cache_namespace` (ics-public), `cache_config_version` (1), `cache_ttl_seconds` (3600), `cache_max_entries` (128) e `cache_max_bytes` (1000000). São limites operacionais configuráveis, sem autorização de ativação externa. A escolha de namespace deve ser pública e não conter identificador secreto ou hash de credencial.

`purpose_daily_calls` e `model_daily_calls` são mapas opcionais de limites de chamadas. `daily_tokens_est` é um teto opcional por projeto/dia UTC, ausente por padrão. Não se atribuiu novo orçamento financeiro nem teto diário de tokens por inferência. `max_requests` continua sendo o limite diário por provedor e respeita o consumo anterior da tabela quota. Não apague quota após atualização.

O cache só participa de pesquisa pública autorizada. `content_generation` permanece sem cache persistente no Studio. Opt-in é declaração administrativa de que as entradas e resultados podem ser cacheados. Não enviar dados pessoais, material privado ou segredos ao fluxo de pesquisa. A implementação não é um classificador universal de dados sensíveis. Trocar namespace/config_version ou usar Ledger.invalidate invalida a reutilização anterior, sem apagar histórico financeiro. Ao rotacionar credenciais, revisar também essa versão, pois a identidade de cache não usa a chave nem seu hash.

As tabelas runtime_migrations, runtime_ledger, runtime_claims e runtime_cache ficam no mesmo arquivo indicado por --db, incluídas no backup existente. Não há caminho para banco Biblr. Falha/lock SQLite bloqueia envio; timeout e reserva vencida ficam UNKNOWN sem devolução de quota. Ao reiniciar, a primeira inicialização do ledger recupera pendências vencidas. UNKNOWN exige diagnóstico humano e não tem botão de reenvio automático. Não excluir claims para forçar nova tentativa.

Para executar os testes desta etapa em Windows CMD

```bat
.venv\Scripts\python.exe -B -X dev -W always -m unittest discover -s tests\python -p test_llm_persistence.py -v
```

A API Ledger.history permite consultar metadados de reservas, sem prompts ou credenciais. A fachada OpenRouter.complete mantém a interface anterior e aceita operation_id opcional para idempotência explícita. IDs diferentes são operações distintas quando não há cache aplicável. Não há idempotência externa homologada.

[ADR-005](architecture-decisions/ADR-005-persistent-cache-budget-ledger.md) documenta migração, concorrência, retenção, recuperação e rollback. [Matriz de validação](validation/PERSISTENT-CACHE-BUDGET-001.md) separa testes de homologação comercial. Nenhuma integração foi ativada por esta atualização.

## Research & Evidence 001 — PR #40 em revisão

No menu Pesquisa, o briefing estruturado é a entrada principal: necessidade, categoria, público, A/B/C, faixa BRL, localidade e Amazon/ML. ID repetido recupera a execução sem novo envio; briefing divergente sob mesmo ID é recusado. Resultados mantêm fontes/trechos e observações ainda não verificadas. Revisar os campos e justificar notas; não há nota de adequação pré-preenchida. Indicadores de adequação, monetização e cobertura são separados, com INSUFFICIENT_DATA/NOT_COMPARABLE explícitos. Selecionar versões elegíveis e aprovar inclui produto/ofertas no catálogo e gera manifesto rastreável; não gera link ou publicação. Abrir pesquisa salva recupera evidências e candidatos.

Sem configuração autorizada, pesquisa estruturada retorna BLOCKED. `research_external_authorized` é um gate adicional falso por padrão. `research_search_cache_authorized`, também falso, autoriza cache de busca somente junto com cache_enabled e termos compatíveis; não autoriza chamada externa por si só. Não ativar esses campos ou OpenRouter/Brave sem autorização LIVE01 posterior e comprovação de custo zero. Nenhuma credencial nova é requerida para os testes offline.

Contingência Importar material autorizado aceita JSON público/licenciado com sources e extraction.candidates[].observations[]; cada observação tem field/value/source_index/quote literal. Sources têm marketplace/url/title/excerpt/observed_at/limitation. Moeda BRL deve estar comprovada. Importação não é busca online e exige declaração administrativa; não importar dados privados. Limite HTTP existente 256 KB continua vigente. Fixtures de testes não são pré-carregadas no aplicativo operacional.

Na tabela do catálogo, pontuação comercial histórica não equivale à adequação/monetização calculada em Pesquisa. Oferta recém-promovida sem critérios commercial-v1 pode exibir dados insuficientes mesmo com adequação de pesquisa revisada. Isso preserva as rubricas e não transfere nota automaticamente. Link/conteúdo/campanha mantêm suas revisões independentes.

[ADR-006](architecture-decisions/ADR-006-research-evidence-001.md) e [validação reproduzível](validation/RESEARCH-EVIDENCE-001.md) documentam limites e evidências Windows/Linux.


## GATE-HARDENING-001 — permissões separadas e fechadas

A política central do Studio protege agente legado, pesquisa estruturada, geração de conteúdo e chamadas diretas aos adaptadores. `inference_external_authorized=false` e `inference_cache_authorized=false` são novos defaults. `external_enabled=true` isolado não autoriza IA. Inferência também exige chave, modelo vendor/ID:free, finalidade/limites válidos e preço máximo zero sem fallback pago. Não ativar esses campos sem autorização LIVE01 separada e verificação de custo/termos.

Cache público de inferência requer cache_enabled E inference_cache_authorized, somente em pesquisa/análise pública; conteúdo não usa cache público. Busca conserva cache_enabled E research_search_cache_authorized. Permissão de cache não habilita transporte. Operações com configuração incompleta são bloqueadas antes de quota/Ledger; rascunho/importação manual continuam disponíveis. Nenhuma configuração operacional é migrada automaticamente. Veja [matriz e rollback](validation/GATE-HARDENING-001.md).
