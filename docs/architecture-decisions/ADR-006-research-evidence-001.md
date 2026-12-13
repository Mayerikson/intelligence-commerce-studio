# ADR-006 — Research & Evidence 001

13/12/2026. Implementação autorizada do plano #39 `4a1b0ef312e9cfdf803ff6f568174cddf6992722`, AC01–AC17. PR #40 Draft, base docs/research-evidence-001-plan. Independent false: mesmo agente implementa e autorrevisa; execução assistida pelo proprietário e CI são evidências de execução, não revisão independente do código.

## Decisão e reuso

Manter monólito Python local, proprietário único, parceiras externas sem login. Acrescentar studio/research sobre Store/revisions/events/atomic, sem outro banco, migração ou import vbp. Runtime, ledger, scoring.py e testes anteriores permanecem intactos. Fachada OpenRouter recebe complete_json compatível com complete textual anterior e informa chamadas efetivamente reservadas no ledger. agent.py legado permanece funcional.

Origem conceitual fixada: Biblr 66677c54ec8085adfaf9dbe5ba07b00373162df7, video-biblico-pipeline/vbp/research_contracts.py e knowledge_builder.py: fontes/citações por ID, hash, lote de evidências delimitado, validação antes de persistir. Hash/normalização de ingestion.py orientam a aquisição de material. Não copiar State/ResearchStore, schema FTS5, pipeline de mídia, vocabulário editorial, orçamento em BRL ou loop de avaliação por claim. O Biblr local informado pelo proprietário a9f2169 não contém esses módulos novos; não foi atualizado. A licença permissiva não foi presumida; a adaptação autorizada pelo proprietário registra origem e implementa contratos próprios em stdlib.

## Dados e promoção

Corpos selados por digest canônico, referências a kind/id/version/hash e texto de fonte preservado. research_source/evidence/candidate/brief/run/promotion no Store existente. Modelos só podem citar evidence_id fornecido e trecho literal; números exigem token correspondente, moeda é BRL, campos de ofertas distintas não se misturam. Toda observação começa não verificada; revisão humana explícita é necessária. Nenhuma nota de adequação vem preenchida por padrão.

service.evidence() mantém somente a projeção url/observed_at/fact/limitation. Por isso research_promotion guarda a cadeia integral autorizada, observações e mapeamento campo a campo para corpos/versões efetivamente persistidos de produto/ofertas. Limites de 30 evidências/2000 caracteres da projeção não apagam a prova; manifesto identifica resumo/omissão da projeção e mantém todas as referências. Referência/hash inválido bloqueia o lote. Chave determinística de promoção e PK existente de revisions, mais transação, evitam duplicação; conflito/lock não provoca retry externo. Destinos são verificados antes do commit. Aprovação obsoleta recusada, rollback integral e histórico de catálogo preservado.

Associação a produto existente exige ID/versão explícitos, identidade e segmento compatíveis. Oferta já existente exige reconciliação separada e é bloqueada, sem sobrescrever sua história. Não há fusão semântica automática. Imagem nova não é importada sem revisão de direitos. Links não são gerados nem validados automaticamente. Candidatos sem identificação de oferta confirmada permanecem em revisão.

## Indicadores

consumer-fit-v1 usa necessidade 40, orçamento 30, identidade 20, entrega 10. Críticos +90% de cobertura são obrigatórios. UNKNOWN é null, zero conhecido é zero; candidatos insuficientes ficam INSUFFICIENT_DATA sem score/rank. Preço comprovado fora do briefing é NOT_COMPARABLE (valor conhecido preservado). Comparação usa contexto e máscara comum elegíveis; empates não usam comissão. affiliate-economics-v1 é separado: preço BRL, comissão oficial, elegibilidade e canal, 4/4; mostra comissão bruta estimada em centavos, contribuição líquida UNKNOWN. evidence-coverage-v1 informa cobertura/limitações por indicador. commercial-v1 e offer-price-v1 não são reescritos.

## Autorização, orçamento e cache

external_enabled, research_external_authorized e research_search_cache_authorized são falsos por padrão. Source/modelo de verdade só após autorização LIVE01 e comprovação de plano/termos a R$0. Não houve ativação. Fake providers existem nos testes e no servidor descartável explicitamente identificado por header, nunca no servidor operacional.

No workflow: até duas consultas de busca, dez resultados por consulta e cinco candidatos; uma chamada de extração, estimativa conservadora de 6000 tokens, abaixo do envelope aprovado de 12000/duas chamadas. Entrada é limitada antes do transporte; evidências excluídas do lote LLM ficam identificadas e preservadas. Cada chamada reutiliza seu Budget/ledger, sem compartilhar a instância Budget entre runtimes. Prazo total 60 s, além dos limites dos adaptadores. Sem retry automático. UNKNOWN após interrupção permanece bloqueado; criação concorrente do mesmo request_id não reinicializa o run.

Cache público de busca exige opt-in duplo (cache_enabled + research_search_cache_authorized), TTL/namespace/versão e limites lógicos de novas entradas/bytes, sem apagar provas ou quota. Registros históricos de cache podem permanecer no arquivo: o teto lógico não é um teto do tamanho total do SQLite. Cache LLM continua o da #37. Repetir request_id não repete transporte; modelo JSON informa cache hit versus chamada. A parada em erro/429 é conservadora; esta entrega não implementa scheduler ou espera/reenvio por Retry-After. Fonte real continua fechada até prova dos limites aplicáveis.

## Segurança e rollback

Sem downloader genérico, URLs de fonte restritas aos hosts Amazon/ML existentes, transporte sem redirect, UI com textContent e cookie/Host/Origin/nonce preservados. Prompt/modelo não escolhe endpoints nem aprova. Texto público autorizado pode ser retido como evidência; isso não é detector universal de dados pessoais/segredos. Não importar material privado. Trilha local não protege contra administrador que reescreva todo o banco e seus hashes.

Rollback de código preserva banco/quota e todas as revisões novas; versão antiga ignora os kinds adicionais. Backup/restauração existentes incluem as provas. Não apagar dados/claims ou promover reset financeiro. Alterações de main e PRs #35–#39, Biblr, conta comercial e publicação não fazem parte da execução. LIVE01 permanece NOT_RUN.

## Correção após auditoria de aceite — checkpoint em 13/12/2026

A auditoria posterior ao head 375f68f reprovou o aceite global apesar de 122 testes verdes. A correção não muda a base #39 nem reescreve commits. Acrescenta testes pela entrada pública, normalização conservadora de validade/conflito e mapeamento completo v2. Evidências e candidatos retêm os valores históricos; effective_values expõe null para campos inelegíveis. Fonte vencida/conflitante não pode ser reabilitada pela extração nem pela marcação de revisão humana. Ausência de moeda não implica BRL; moeda diferente é recusada.

Cada execução tem worker_id persistido. Toda gravação de run exige versão, identidade, estado RUNNING e prazo vigentes; UNKNOWN é terminal para aquele pedido. Resposta de chamada já despachada pode chegar após recuperação: é descartada, sem novas chamadas, cache/provas/candidatos ou devolução de quota. A verificação imediatamente antes do despacho define o limite de autorização; não é mecanismo de cancelamento de I/O já em voo. Não há retry ou retomada automática de worker antigo. Recuperação usa versão esperada, não save com corpo desatualizado.

Promoção canonicaliza seleção por ID; v1 ordenado continua retornando seus IDs originais. O validador verifica completude/unicidade dos mapas, candidatos aprovados, destinos, vínculo produto/oferta, projeções, referências e snapshot de indicadores na data de aprovação. v2 preserva validade/conflito/política no field_mapping; v1 permanece legível sem migração. Uma fixture sintética gerada pelo código d663362 comprova compatibilidade com dados antigos, sem reescrita.

Rejeição de candidato é revisão explícita, com motivo obrigatório, proprietário, data, versão/hash, histórico e provas preservadas. Candidato rejeitado não recebe ranking, não é selecionável/promovível e não é reaberto por salvar revisão. Novo processo de pesquisa/revisão deve ser explícito. Rejeitar um candidato após promoção não apaga o manifesto histórico nem altera silenciosamente o catálogo já aprovado.

Fonte de verdade deste checkpoint: docs/validation/RESEARCH-EVIDENCE-001-CORRECTIONS.md. Aceite integral e revisão independente continuam pendentes; não executar LIVE01.
