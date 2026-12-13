# Research & Evidence 001 — plano definitivo proposto

13/12/2026. Estado PROPOSED / AWAITING OWNER APPROVAL. Direção técnica aprovada; implementação e ativação externa NÃO autorizadas. Esta PR é exclusivamente documental. Independent: false.

## 1. Resultado e limites da entrega

O proprietário informa segmento, necessidade/categoria, faixa de preço e marketplaces. O ICS pesquisa por fonte autorizada, registra evidências, extrai candidatos a produto/oferta, apresenta comparação e ranking explicáveis e permite aprovar sua entrada no catálogo sem redigitação. Cadastro manual continua disponível como contingência identificada.

O fluxo **briefing → pesquisa → evidências → candidatos → ranking → aprovação → catálogo** pertence integralmente a esta proposta. A promoção ao catálogo não será adiada para uma etapa indefinida. Conteúdo e campanhas existentes continuam utilizáveis após suas verificações comerciais; esta entrega não acrescenta calendário, publicação, renderização de mídia ou novos conectores sociais.

Público prioritário feminino, baixa e média renda. Público histórico A/B/C e candidatos P01–P10/X1–X3 preservados. Poder de compra/orçamento, necessidade, categoria e posicionamento da oferta são dimensões distintas; não inferir renda ou comportamento individual por gênero. Shopee/TikTok Shop permanecem FUTURE. K-Means e Market Basket permanecem FUTURE.

## 2. Baselines, governança e forma de entrega

Heads reconferidos antes deste plano:

| Referência | SHA | Base |
|---|---|---|
| main | 40f149e0e71c4e31e3a121b1d8a1e91f8721109f | Integrada, sem a cadeia abaixo |
| #35 | 049e2798f23d1bf3c68029e67f765a23fd50fbaf | main |
| #36 | 29d0b5f34ef75235978861ac077efebb4b1b9360 | feat/market-intelligence-pilot-001 |
| #37 | 43d62bfdea2467b821eeef23fdcacecf7f96f27c | feat/isolated-llm-runtime-001 |
| #38 | 2851b7fbb55637bc789acf122248a5e4ea873314 | feat/persistent-cache-budget-001 |

#35–#38 abertas e Draft, sem mudança de histórico. Plano em branch docs/research-evidence-001-plan, worktree Cloud próprio, base exata #38. Nenhum arquivo do worktree Windows ou do Biblr é modificado. Aprovar este plano não autoriza merge, rebase das PRs anteriores, credenciais, chamada real ou publicação.

Após aprovação, criar branch de implementação independente da #38 reconferida, com PR Draft própria vinculada a este plano. Esta PR documental continuará sendo o registro do plano; não converter silenciosamente documentos em implementação. Se o head de base mudar, primeiro comparar diferenças e repetir as regressões pertinentes. Issues #6/#7/#8/#13 são dependências de nicho, termos, seleção e fluxo; #9/#10/#12 continuam conteúdo, resultados e OpenPost. Não fechá-las por inferência de implementação.

## 3. Arquitetura proposta

Monólito modular Python local existente, administrador único e parceiras externas sem acesso ao painel. Sem novo serviço, banco externo, SDK de agentes ou pipeline audiovisual.

```mermaid
flowchart TD
 B[Briefing estruturado] --> R[Workflow de pesquisa limitado]
 R --> S[SearchProvider existente e política de fontes]
 S --> E[Fontes e evidências versionadas no Store ICS]
 E --> X[Normalização determinística e extração via runtime ICS]
 X --> V[Validação de schema, citações e campos]
 V --> C[Candidatos e ofertas em revisão]
 C --> K[Comparação, ranking, cobertura e UNKNOWN]
 K --> A[Aprovação humana da versão]
 A --> P[Promoção idempotente e atômica]
 P --> D[Produto e ofertas no catálogo existente]
 D --> F[Links, conteúdos, campanhas e ZIP existentes]
```

### Briefing e estados

ResearchBrief v1: request_id, público/segmentos históricos quando declarados, necessidade, categoria existente, moeda BRL, preço mínimo/máximo, marketplaces Amazon/ML, máximo de candidatos e política da fonte. Solicitação histórica original preservada. Estado da execução: DRAFT, BLOCKED, RUNNING, REVIEW_REQUIRED, COMPLETED ou FAILED. Estados de reserva financeira continuam exclusivamente os do ledger atual; não confundir UNKNOWN com ausência de dados.

Sem fonte configurada/autorizada, retornar BLOCKED antes de qualquer transporte. Contingência manual é ação explícita de importar evidência/registrar candidato, sem apresentá-la como pesquisa online. Simuladores permanecem apenas nas fixtures/testes; catálogo operacional continua vazio por padrão.

### Aquisição e política de fontes

Reutilizar BraveSearch e SearchProvider. Consulta inclui restrições de marketplace, mas elas não bastam: validar o domínio e vínculo real do resultado no retorno. Resultados genéricos/incompatíveis permanecem evidências não verificadas e não viram ofertas automaticamente.

SourcePolicy v1 registra tipo de fonte, campos permitidos, autorização administrativa, termos/retenção, verificação de custo zero, limite e data de revisão. A configuração não certifica a conta: antes de uso real o proprietário precisa autorizar e fornecer evidência administrativa da elegibilidade/gratuidade, sem segredos versionados.

O primeiro recorte usa busca web autorizada e material retornado legitimamente pelo provedor. Não construir crawler genérico nem seguir URLs escolhidas pelo LLM. Trecho de busca permite sugerir oportunidade, mas não confirmar preço/estoque/comissão. Material estruturado de API oficial ou documento autorizado pode dar observações adicionais. Caso a fonte não exponha campo, manter UNKNOWN. Importação de material autorizado é contingência; o modo principal planejado é pesquisa.

Preparar MarketplaceCapability para Amazon, ML, Shopee e TikTok Shop com estados e campos explícitos. Não implementar quatro coletores. Amazon/ML são os únicos marketplaces selecionáveis para descoberta nesta entrega. API direta de produto/afiliado só entra com contrato oficial elegível e autorização adicional; não é pré-requisito para construir e testar a arquitetura.

### Evidências e candidatos

SourceRecord: ID estável, URL canônica para identidade, URL original preservada, tipo, origem/provedor, acesso, autorização e data de captura.

FieldObservation: campo, valor/unidade/moeda ou UNKNOWN, source_id/evidence_id, locator/trecho mínimo permitido, hash, observed_at, período de referência quando disponível, método (API, documento, snippet, declaração humana), verificação e confiança qualitativa justificada. Validade expirada/confiança baixa não desaparecem do histórico. Dados conflitantes ficam visíveis; não escolher silenciosamente um valor.

ProductCandidate/OfferCandidate: nome, categoria, variante, marketplace/identificador quando observado, observações, ligações de fonte e limitações. ID interno de candidato não é ASIN/SKU fictício. Normalização determinística precede LLM; deduplicação marketplace/id e produto/variante, preservando divergências. Similaridade de nome só sinaliza possível duplicação para o proprietário.

Extração usa Runtime/PersistentRuntime existentes em modo JSON. Acrescentar à fachada um método estruturado compatível com complete textual anterior. Validar campos, referências, unidades, valores finitos e enumerações. Rejeitar citações fora do lote; identidade estrutural de citação não prova a verdade de uma afirmação. O proprietário deve poder abrir a referência textual e revisar a sustentação. Nenhuma informação é preenchida por memória do modelo.

### Store e recuperação

Usar revisions/events existentes para research_brief, research_run, research_source, research_evidence, research_candidate e research_promotion, com versão de contrato no body. Registro research antigo permanece legível e não é reescrito. Não importar State/ResearchStore nem o schema SQLite do Biblr. FTS5 e ingestão genérica de corpus ficam fora da primeira PR: pesquisa local lexical sobre o pequeno lote pode usar os dados existentes; busca documental ampliada exige entrega posterior.

Aprovação exige versão/hash vigentes, evidências visíveis, categoria válida e confirmações explícitas do proprietário. Em Store.atomic, reutilizar Studio.product/offer para criar ou associar produto/ofertas e registrar promoção, preservando proveniência. Repetir a mesma aprovação devolve os mesmos IDs; falha em qualquer oferta reverte o lote. Aprovação obsoleta/conflito de versão é recusada.

Oferta sem marketplace/id/url de origem válida não pode ser criada por invenção. É possível aprovar produto com oferta ainda pendente, mas isso deve aparecer explicitamente e não contar como oferta confirmada. Preço/comissão/estoque desconhecidos continuam nulos; gates existentes de link/conteúdo/campanha continuam bloqueando o uso comercial inadequado. Nenhum candidato se promove sem aprovação humana, nem mesmo por texto do modelo.

Promoção usa ID determinístico da revisão/hash aprovada e um registro research_promotion inserido antes das entidades, na mesma transação. A chave primária existente de revisions impede a segunda inserção concorrente da mesma promoção. Em conflito, reverter a transação concorrente e consultar o resultado já confirmado; lock/resultado ainda indisponível retorna bloqueio seguro. Testar duas conexões e reexecução após commit/rollback. Não assumir que verificar e depois inserir em memória garante unicidade. Não há migração de esquema prevista: usar a restrição existente, sem alterar Store ou quota.

### Ranking e segmentação

Preservar commercial-v1 e offer-price-v1 nos registros históricos. Acrescentar research-priority-v1 como rubrica distinta de priorização de pesquisa, com componentes observáveis, justificativas, cobertura e limitações. Não mapear silenciosamente demanda/avaliações para número de vendas.

Proposta inicial de pesos: adequação ao briefing/necessidade 30, acessibilidade no orçamento declarado 25, qualidade/cobertura das evidências 20, reputação observável 10, condições de oferta/disponibilidade 10 e comissão oficial conhecida 5. Pesos submetidos à aprovação deste plano; toda mudança posterior gera nova versão. Evidência/adequação são prioridade de investigação, não chance de conversão. Campos desconhecidos não recebem nota zero como fato; mostrar contribuição conhecida, cobertura e estado dados insuficientes. Ordem de pesquisa não equivale à classificação comercial prioritária da rubrica existente.

Mulheres e baixa/média renda são foco declarado do briefing, sem estereótipos ou inferência individual. A/B/C preservados; Econômico/Custo-benefício/Premium continuam posicionamento de oferta, sem substituir poder de compra. Tendências e mais vendidos só aparecem como fatos se a fonte fornecer métrica/janela correspondente; sem isso são UNKNOWN. Margem, conversão e demanda por segmento dependem de dados apropriados; não inferir a partir de preço/nota.

## 4. Reutilização e origem Biblr

| Componente existente | Decisão |
|---|---|
| ICS llm/runtime.py | Reutilizar Provider, Completion, Budget, JSON, timeout, cache/dedup, circuito e sanitização |
| ICS llm/persistence.py | Reutilizar Ledger/PersistentRuntime, reservas, idempotência, TTL, namespaces e UNKNOWN |
| ICS studio/providers.py e agent.py | Evoluir fachada e workflow preservando contratos textuais e comportamento manual anterior |
| ICS studio/store.py | Reutilizar revisões, transações, eventos, quota e backup; sem segundo repositório de evidências |
| ICS studio/service.py/scoring.py | Reutilizar produto/oferta, versões, score antigo e gates de conteúdo/campanha |
| Biblr research_contracts.py | Adaptar validação de source/evidence/claim/citation para domínio comercial |
| Biblr knowledge_builder.py | Adaptar lote delimitado, evidence_ids e persistência após validação; não copiar loop ilimitado de avaliação por claim |
| Biblr ingestion.py | Aproveitar normalização/hash/limites para material autorizado; não importar leitor de filesystem arbitrário ou crawler |
| Biblr research_store/query_expansion/benchmark | Reaproveitar invariantes e casos de teste; não transportar Store, vocabulário bíblico ou bm25 como score comercial |

Origem remota fixada: Biblr 66677c54ec8085adfaf9dbe5ba07b00373162df7, caminho video-biblico-pipeline/vbp/. HEAD Windows informado pelo proprietário a9f2169898f48394db10abbf94319feb1708f8b7 está 264 commits atrás; não afirmar que a cópia local contém os novos módulos. Não executar fetch, atualização ou alteração naquele repositório.

Registrar origem de cada trecho adaptado e suas diferenças no ADR e testes. Não adicionar import vbp, tzdata/FFmpeg/SDK Google ou dependências de mídia. Ambos exigem Python >=3.11; alvo principal Windows com 3.12 e regressão Linux 3.12. Nenhuma nova dependência de runtime prevista, usando stdlib. GitHub não identifica licença explícita no Biblr; verificar autoria e origem de terceiros dos trechos selecionados antes de copiá-los, sem presumir licença permissiva.

## 5. Orçamento e segurança

Defaults externos/cache continuam desativados. Nenhuma chave no briefing, evidência, fixture, log, SQLite ou ZIP. Uso real exige autorização adicional de fonte/modelo; pagamento ou crédito promocional não é inferido como orçamento disponível.

Limites iniciais propostos: R$0; até 2 consultas externas por execução; até 10 resultados por consulta; shortlist até 5 candidatos; até 2 chamadas LLM; saída <=1200 tokens/chamada e limites atuais de transporte/entrada preservados. Lote LLM deve ser reduzido/truncado por política explícita e auditada para caber no limite, nunca descartando silenciosamente dados que alterem conclusões. Orçamento agregado de tokens estimados de 12000 por pesquisa, com reserva anterior à etapa. Prazo total de pesquisa 60 s, limitado também pelos timeouts existentes. Sem reenvio automático de provedor/erro de formato nesta entrega.

Não compartilhar a mesma instância Budget entre runtimes, pois o contrato existente proíbe essa reutilização. O workflow controla o envelope da pesquisa e associa IDs de etapa à execução, usando Budget/ledger para os limites efetivos de cada chamada. Metadados do run registram saldo do envelope; isso não é um segundo ledger financeiro. Chamadas de busca mantêm quota existente e reserva de etapa idempotente no Store. Falha/incerteza preserva consumo/reserva e bloqueia replay ambíguo. Não multiplicar quota antiga e ledger LLM por dupla reserva.

Concorrência inicial 1; impedir pesquisa duplicada por request_id. Quota diária não basta para rate limiting: aplicar limite administrativo por fonte e Retry-After quando fornecido, sem dormir e reenviar automaticamente. Cache de busca só se termos autorizarem, separado do cache LLM existente, com identidade estável e validade da observação. Datas voláteis não devem gerar miss artificial; resposta vencida não certifica preço/estoque atual. Opt-out não persiste respostas privadas.

Sem downloader genérico nesta fase. Qualquer aquisição futura por URL exige política contra SSRF/IP privado/DNS/redirects e credenciais nunca encaminhadas a terceiros. Conteúdo externo tratado como dado não confiável. Modelo não escolhe ferramentas/endpoints ou aprova alterações. UI mantém cookie/Host/Origin/nonce existentes e renderização textContent.

## 6. Arquivos previstos na IMPLEMENTAÇÃO futura

Nomes definidos para orientar revisão; somente documentos são criados nesta PR. Novos módulos concentram responsabilidades comerciais ausentes, não reimplementam runtime/Store.

| Arquivo | Tipo futuro / responsabilidade |
|---|---|
| src/affiliate_automation/studio/research/__init__.py | Novo: superfície interna do módulo |
| studio/research/contracts.py | Novo: briefing, fonte, observação, candidato, recomendação, validação e versões |
| studio/research/evidence.py | Novo: normalização, referências e proveniência sobre Store existente |
| studio/research/workflow.py | Novo: etapas, request_id, envelope de pesquisa e recuperação |
| studio/research/extraction.py | Novo: adaptação do padrão Biblr ao JSON estruturado ICS |
| studio/research/ranking.py | Novo: research-priority-v1 e cobertura; não substitui scoring.py |
| studio/research/promotion.py | Novo: aprovação/transação/idempotência para Studio.product/offer |
| studio/providers.py | Alterar: método JSON adicional, políticas/limites de fonte; preservar complete anterior |
| studio/agent.py | Alterar: delegação compatível ao workflow; preservar chamadas antigas/testes |
| studio/service.py | Alterar: entradas de briefing, revisão e aprovação; ligações ao catálogo existente |
| studio/store.py | Reutilizado sem alteração: transação/revisões e chave primária existentes; sem migração prevista |
| studio/web.py | Alterar: allowlist das operações de pesquisa/revisão/aprovação, com proteções atuais |
| studio/ui.py | Alterar: briefing, cards de candidatos, evidências, comparação, ranking e aprovação |
| tests/python/test_research_contracts.py | Novo: validação/UNKNOWN/referências |
| tests/python/test_research_workflow.py | Novo: providers falsos, quotas, fonte bloqueada e recuperação |
| tests/python/test_research_promotion.py | Novo: lote atômico, aprovação e concorrência |
| tests/python/fixtures/research_evidence_001.json | Novo: corpus comercial sintético anotado, sem links/credenciais reais |
| tools/verify_research_browser.cjs | Novo: reaproveitar abordagem Playwright existente, banco exclusivo de teste |
| tools/verify_research_integration.py | Novo: ensaio do novo fluxo usando convenções dos ensaios #38 |
| .github/workflows/mvp-homologation.yml | Alterar somente após aprovação: incluir nova base de PR e ensaio; preservar suíte integral |
| docs/architecture-decisions/ADR-006-research-evidence-001.md | Novo proposto: contratos, reuso/licença, ranking e persistência sem migração |
| docs/validation/RESEARCH-EVIDENCE-001.md | Novo futuro: matriz, SHAs, logs, limitações e aceite |
| docs/STUDIO-LOCAL.md, docs/ARCHITECTURE.md | Atualizar após implementação com operação/capacidades reais |
| HANDOFF.md, PROJECT-STATUS.md, docs/ROADMAP.md | Atualizar marcos e próximos gates sem declarar live PASS por mocks |

Não previsto alterar llm/runtime.py, llm/persistence.py, scoring.py, _windows_audit.py ou regras de links/conteúdo/campanhas. Se um contrato reutilizado exigir mudança, justificar a mínima alteração e regressão no diff, sem reimplementar o componente. Não acrescentar edição geral de produto/campanha ou calendário à PR sob pretexto de pesquisa; lacunas permanecem registradas para entrega separada.

## 7. Dependências externas e gates

1. Fonte de busca autorizada e gratuidade real da conta: Brave é o adaptador já existente; não pressupor plano gratuito vigente. Páginas oficiais tentadas na auditoria retornaram HTTP403. Termos, quota, preço e retenção continuam sem comprovação atual.
2. Modelo OpenRouter explicitamente gratuito disponível e compatível com resposta JSON. Sufixo :free e max_price=0 são proteções, não certificação de conta. Não ativar ferramenta de busca paga/plugin/fallback.
3. Amazon/ML: programa afiliado já declarado pelo proprietário não garante acesso a API de produtos, geração de links ou comissão automática. Fonte inadequada mantém campos UNKNOWN.
4. Biblr: fixar origem remota, verificar autoria/licença dos trechos selecionados; nenhuma atualização local ou dependência de execução Biblr.
5. Windows: sessão assistida pelo proprietário, Python 3.12 em venv próprio, Chromium e, somente para teste browser automatizado, Playwright já verificado/instalado com autorização quando necessário. Não tornar Node requisito do aplicativo.

Aceite técnico offline pode ser concluído com providers falsos. Aceite online fica BLOCKED enquanto fonte/custo/configuração e autorização não forem comprovados. Não usar a indisponibilidade externa para renomear importação manual como busca inteligente concluída.

## 8. Critérios de aceite verificáveis

| ID | Condição e evidência exigida |
|---|---|
| AC01 | Briefing estruturado validado; filtros aplicados aos resultados e não apenas citados em prompt |
| AC02 | Defaults desativados produzem BLOCKED com zero transporte/reserva LLM indevida; teste com spy e rede externa bloqueada |
| AC03 | Fonte/evidência por atributo, timestamp, método e limitação visíveis; campo ausente permanece UNKNOWN no ranking e catálogo |
| AC04 | JSON inválido, citação inexistente, URL fora da política, moeda/variante conflitante e número não finito recusados ou enviados à revisão, sem produto inventado |
| AC05 | Fixture de duas fontes contém um produto com duas ofertas e outro candidato incompleto; dedup preserva ofertas e incerteza |
| AC06 | Ranking research-priority-v1 determinístico, pesos/versionamento explícitos e cobertura; nunca exibe previsão de conversão ou dado de segmento sem fonte |
| AC07 | Aprovação da versão vigente promove um produto e duas ofertas elegíveis sem redigitação; repetição retorna mesmos IDs, sem duplicar eventos de promoção |
| AC08 | Atualização de candidato invalida aprovação anterior; falha em uma oferta reverte todo o lote; duas conexões concorrentes não criam duplicatas |
| AC09 | Envelope/quotas respeitados antes das chamadas; 429/timeout/UNKNOWN não disparam retry automático; repeat request_id não repete transporte |
| AC10 | Cache público opt-in/TTL/namespace e restart preservam resultado autorizado/consumo; opt-out e logs não retêm segredos/prompts privados |
| AC11 | Catálogo, links, geração/revisão de conteúdo, campanhas e ZIP anteriores permanecem funcionais; os 94 testes anteriores continuam passando sem skips |
| AC12 | Windows/Linux e navegador Windows verificam o novo fluxo, estados vazio/bloqueado/erro/sucesso e layout móvel, com logs e capturas identificados por SHA |
| LIVE01 | Somente após autorização adicional: uma pesquisa pequena em fonte real permitida, sem gasto, com evidências atuais e métricas de consumo; sem publicação |

Corpus inicial proposto: 12 casos anotados por método determinístico/curadoria, incluindo duplicação, variante distinta, fonte inválida, dados conflitantes/ausentes, expiração e injeção de prompt. Todos os invariantes de segurança AC02/04/07–10 devem passar, sem tolerância. Extração correta dos campos explicitamente presentes e preservação dos ausentes são verificadas caso a caso. Antes de executar modelo real, fixar anotações e critério de qualidade com proprietário; aprovação deste plano não inventa taxa de precisão estatística sobre o mercado inteiro.

## 9. Testes necessários

- Contratos e referências: validação de schema, fontes, hash/locator, origem de atributo, limites de entrada/saída e UNKNOWN.
- Busca: política Amazon/ML, páginas não relacionadas, consulta sem resultado, quota, erro HTTP/429, resposta malformada e dependência desativada.
- Extração: JSON inválido/recuperável, campos inventados, evidência inexistente, instrução maliciosa, variante/moeda incompatíveis e nenhuma promoção automática.
- Ranking: ordem determinística no corpus, cobertura parcial, mudança de rubrica sem reescrever histórico e necessidade/preço separados de renda/gênero.
- Promoção: aprovação por versão, repeat idempotente, associação a catálogo existente, lote atômico, concorrência e preservação dos gates de link/conteúdo.
- Confiabilidade: request_id repetido, restart, cache expirado/inválido, isolamento projeto/finalidade, budget por run sem dupla reserva e quota após timeout/UNKNOWN.
- Segurança: ausência de secrets no SQLite/logs/UI, XSS/prompt injection, autorização local e nenhuma chamada externa em testes automatizados.
- Regressão: suíte integral descoberta pelo runner #38 (94 atuais + novos), ensaio #38 e novo ensaio; não usar contagem nova fixa antes da implementação.
- Navegador: Playwright opcional reaproveitando o harness existente; navegação manual Windows obrigatória antes de aceite. Testes reais separados e desativados na CI.

## 10. Estimativa por etapa

Estimativa 46–74 h de trabalho, incluindo desenvolvimento e testes de cada parte, preservando a faixa da auditoria. A execução externa depende de autorização e fonte elegível; espera de cadastro/termos não entra na estimativa. Não é promessa de entrega comercial em três dias.

| Etapa | Horas | Saída |
|---|---:|---|
| Contratos, fonte e proveniência/licença Biblr | 6–8 | Contratos e política/gates definidos, origem fixada |
| Evidências e candidatos sobre Store | 6–10 | Dados versionados e referências verificáveis |
| Workflow de busca/envelope/idempotência | 6–10 | Busca limitada, configuração desativada e recuperação |
| Extração estruturada e validação | 8–12 | Adaptador JSON, citações e corpus |
| Ranking e comparação | 4–8 | Rubrica nova, cobertura, filtros e explicações |
| Aprovação/promoção e interface | 8–12 | Fluxo integral sem redigitação |
| Regressões, evals e homologação Windows/documentação | 8–14 | Evidências offline e, se autorizado, gate live separado |

Primeiros três dias de 6–8 h: contratos/políticas, dados de evidência e início do workflow offline, aproximadamente 18–24 h. Não equivalem ao aceite final de AC01–12. Primeiro ciclo real só será declarado após LIVE01, sem confundir resultados simulados ou importação manual.

## 11. Homologação Windows proposta

A execução assistida anterior no SHA #38 passou 94 testes e integração win32 (saídas fornecidas pelo proprietário), com Python 3.12.15 e exit codes 0. Painel aberto e verificação visual parcial; não declarar a etapa visual inteira aprovada. O worktree C:\Users\Mayerikson\ics-pr38-win e o banco sintético existente devem ser preservados.

Após implementação autorizada: reconferir head/CI; inspecionar git status e worktrees do proprietário; criar novo diretório isolado inexistente no SHA exato, sem reutilizar worktrees antigos ou reset/clean. Usar executável Python 3.12 efetivamente confirmado e novo venv, instalação oficial, pip check e verificação do SHA/estado limpo.

Executar pelo CMD, um comando por vez em sessão assistida: runner integral #38, ensaio integrado #38 e ensaio novo de pesquisa, capturando saída completa e código de saída. Comandos novos só serão documentados após os arquivos existirem e forem validados. Não inventar comandos hoje. A autorização anterior de powershell.exe é restrita ao helper ACL existente invocado pelo Python; sem terminal PowerShell, mudança de política ou ampliação desse uso.

Banco novo descartável e porta livre no servidor loopback. No navegador Windows: briefing feminino/A/B/necessidade/faixa de preço/Amazon e ML, modo desativado BLOCKED, dataset de teste em ambiente exclusivo, fontes/atributos/UNKNOWN, comparação/ranking, promoção aprovada, duplicação, conflito e lote com erro. Fixtures nunca são pré-carregadas em banco operacional. Reabrir app e verificar catálogo/evidências/consumo; backup existente e restore em arquivo separado, integrity_check/foreign_key_check e recuperação de dados.

Verificar console, responsividade, erros e controles locais/NTFS pertinentes. Guardar logs, capturas, hashes/manifesto SHA-256 e SHA do código. CI Windows hospedada é evidência separada do Windows 10 nativo. Gate live exige autorização adicional, no máximo o lote pequeno aprovado e custo zero comprovado; sem isso registrar BLOCKED e não certificar pesquisa real.

## 12. Roadmap, handoff e fechamento

Atualizações propostas para a implementação: HANDOFF com SHA inicial/final, origem Biblr, arquivos e testes, resultados distintos offline/live/Windows e bloqueios; ROADMAP com Research & Evidence antes da ampliação comercial/distribuição; PROJECT-STATUS e manual com funcionalidades realmente entregues. Manter seis módulos e todos os registros históricos. Registrar a verificação Windows já fornecida como evidência do proprietário, sem apagar o parecer histórico da #38 ou inventar homologação completa.

Esta PR documental altera apenas este plano, HANDOFF.md e docs/ROADMAP.md para registrar a proposta e seus gates. Nenhum módulo, teste, workflow, configuração externa, banco ou regra comercial é alterado. ADR, arquivos de implementação e atualizações operacionais são inventário futuro sujeito à aprovação.

Próxima ação única: proprietário aprovar este plano definitivo, incluindo escopo AC01–12, rubrica proposta, limites e faixa de horas. Somente então iniciar implementação em branch/PR Draft independente. Autorização externa LIVE01 permanece separada, mesmo após aprovação do código.
