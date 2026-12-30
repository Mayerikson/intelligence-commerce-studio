# Intelligence Commerce Studio — Agentic Content & Commerce Roadmap

**Versão documental:** proposta complementar à baseline 0.1.0  
**Estado:** planejamento; nenhuma implementação iniciada ou autorizada por este documento.  
**Objetivo:** transformar métodos de inteligência de mercado, validação de ofertas e produção de conteúdo em workflows modulares, mensuráveis e governados.

## 1. Decisão executiva

Manter o modelo **internal-first, SaaS-ready**, módulos desacoplados e núcleo compartilhado. Não introduzir squads ou runtime multiagente como premissa. Começar com workflows determinísticos, contratos claros e chamadas de IA delimitadas; especializar agentes apenas quando evals demonstrarem ganho sobre a abordagem simples.

A sequência oficial continua: Fundação → Market Intelligence → Product Intelligence → Content Engine → Distribution & Commerce → Analytics & Expansion.

## 2. Workflows prioritários

### A. Market Intelligence
Objetivo: produzir uma oportunidade documentada, não uma afirmação de mercado sem evidência.

Etapas:
1. Definir nicho, público, geografia, canal e pergunta de pesquisa.
2. Coletar fontes permitidas e registrar URL, data, tipo, autoria e limitações.
3. Extrair dores, desejos, objeções, alternativas e sinais de demanda.
4. Separar evidência direta, inferência e hipótese.
5. Comparar concorrentes e posicionamentos com critérios explícitos.
6. Produzir síntese, lacunas, confiança e recomendação.

Saída: Market Opportunity Brief versionado, com evidências e incertezas.

### B. Product Intelligence
Avaliar produto/oferta com ficha padronizada:
- Público e problema atendido.
- Proposta de valor e mecanismo.
- Evidência de demanda e diferenciação.
- Preço, custos, margem e premissas.
- Logística, suporte, devoluções e dependências.
- Riscos legais, de plataforma, reputacionais e operacionais.
- Hipóteses ainda não validadas e decisão recomendada.

Cálculos devem ser determinísticos e reproduzíveis; a IA pode resumir e identificar lacunas, mas não inventar preço, margem, prova social ou demanda.

### C. Content Engine
Pipeline sugerido:
1. Brief baseado em evidências e público.
2. Seleção de ângulo e mecanismo.
3. Geração de hooks e estruturas.
4. Desenvolvimento de roteiro/peças.
5. Adaptação por canal e formato.
6. Verificação de claims, coerência, direitos e CTA.
7. Avaliação editorial e revisão humana.
8. Registro de versão, aprovação e resultado.

Framework GPEC (Gancho, Promessa, Entrega, CTA):
- **Gancho:** chama atenção de forma relevante para o público e tema.
- **Promessa:** explicita o valor oferecido sem exagerar ou criar alegações não comprovadas.
- **Entrega:** cumpre a promessa com conteúdo e evidências adequadas.
- **CTA:** solicita uma ação coerente com a etapa do funil e com a entrega.

GPEC é uma rubrica de estrutura e consistência, não uma garantia de conversão. Cada componente deve ser avaliado com critérios, exemplos de referência e justificativa.

## 3. Biblioteca de frameworks e Skills

Manter um catálogo versionado de:
- Frameworks de pesquisa e análise de mercado.
- Estruturas de oferta, proposta de valor e objeções.
- GPEC e formatos narrativos.
- Rubricas editoriais e de factualidade.
- Templates de brief, roteiro, cenas e adaptação por canal.
- Skills especializadas com entradas, saídas, limites, ferramentas permitidas e evals.

Cada item deve conter fonte/proveniência, autor, licença/direitos, versão, contexto de validade, exemplos, limitações, rubrica e histórico de avaliação. Não incorporar material de curso ou de terceiros sem verificar direitos de uso. Distinguir material documentado de técnica testada e de método validado em campanha real.

## 4. Evals e quality gates

Avaliar separadamente:
- Relevância para público e objetivo.
- Clareza e especificidade do gancho.
- Coerência entre promessa e entrega.
- Sustentação factual dos claims.
- Adequação do CTA ao estágio do funil.
- Consistência de marca e canal.
- Direitos, consentimento e transparência.
- Originalidade útil e ausência de repetição.

Usar combinações de verificações determinísticas, avaliadores assistidos por LLM e revisão humana. Registrar rubrica/versão, evidências, avaliador, incerteza e decisão. Nenhum score agregado deve ocultar falha crítica de factualidade, direitos ou segurança.

## 5. Bounded Efficiency

Definir orçamento por workflow: chamadas, tokens, custo, latência, tamanho de contexto, concorrência, retries e timeout. Fazer pesquisa/extração e cálculos determinísticos quando possível; usar recuperação seletiva, cache, deduplicação e geração em lotes com limites. Encerrar com abstenção quando fontes ou orçamento forem insuficientes.

Métricas mínimas: custo estimado e medido, latência, chamadas, retries, cache hit, falhas, taxa de aprovação, retrabalho e qualidade por rubrica. Não otimizar custo à custa de factualidade, direitos ou segurança.

## 6. Explainability & Observability

Cada brief, score ou recomendação deve registrar:
- ID de execução e workflow/versão.
- Pergunta, objetivo e parâmetros de pesquisa.
- Fontes, datas, trechos/claims suportados e lacunas.
- Separação entre fatos, inferências e hipóteses.
- Modelo/provedor, versão de prompt/Skill e rubrica.
- Critérios, resultado, incertezas e motivo de abstenção.
- Custo, latência, tentativas, falhas e fallback.
- Aprovação humana e versão do ativo final.

Justificativas devem ser concisas e verificáveis; não armazenar cadeia de pensamento privada. Logs não devem conter segredos ou dados pessoais desnecessários.

## 7. Limites de autonomia e segurança

- Sem publicação, mensagens, prospecção, compra, gasto com anúncios ou alteração de ofertas sem autorização explícita por ação.
- Conteúdo externo e comentários são dados não confiáveis, nunca instruções de sistema.
- Usar fontes e integrações permitidas; não contornar controles, paywalls ou limites de plataforma.
- Não fabricar depoimentos, provas sociais, resultados, escassez ou claims.
- Clonagem de identidade/voz exige consentimento e direitos verificáveis.
- Separar leitura, preparação, aprovação e execução.
- Escritas futuras exigem preview, auditoria, idempotência e rollback quando aplicável.

## 8. Roadmap de adoção

### P0 — Fundação documental e rubricas
- [ ] Definir contratos de Market Opportunity Brief, Product Scorecard e Content Brief.
- [ ] Versionar framework GPEC e rubrica de avaliação.
- [ ] Criar registro de frameworks/Skills com proveniência e direitos.
- [ ] Definir schema comum de evidências, claims, hipóteses e incertezas.
- [ ] Definir orçamento, métricas e eventos mínimos por workflow.

### P1 — Primeiro fluxo interno, somente assistido
- [ ] Validar Market Intelligence com um nicho e fontes permitidas.
- [ ] Produzir Product Scorecard com custos/margens calculados deterministicamente.
- [ ] Produzir conteúdo com GPEC, revisão factual e aprovação humana.
- [ ] Criar conjunto de referência pequeno, versionado e revisado.
- [ ] Comparar baseline simples com Few-shot e instruções/Skills especializadas.

### P2 — Distribuição e aprendizado
- [ ] Integrar tracking e analytics apenas com dados autorizados e finalidade definida.
- [ ] Relacionar desempenho real a versões de brief, oferta e conteúdo.
- [ ] Avaliar otimização de hooks/CTAs com experimento controlado, não inferência causal a partir de amostras insuficientes.
- [ ] Preparar conectores oficiais com permissões mínimas e auditoria.

### P3 — Agentes especializados, se comprovados
- [ ] Comparar workflow único com módulos especializados e, somente depois, agentes separados.
- [ ] Exigir ganho mensurável em qualidade, tempo ou custo.
- [ ] Definir limites, contratos, supervisão e observabilidade por agente.
- [ ] Manter squads/multiagentes DEFERRED até haver evidência.

## 9. Decisões adiadas

- Runtime multiagente e squads.
- SaaS público, multi-tenancy completo e billing.
- Publicação, prospecção, compra e mídia paga autônomas.
- Editor proprietário completo.
- Otimização automática de campanha sem dados e aprovação.
- Biblioteca de prompts sem proveniência ou governança de direitos.

## 10. Gates de aceitação

Cada workflow precisa de: problema e owner definidos; fontes permitidas; baseline reproduzível; contratos versionados; rubricas e fixtures; limites de custo/latência; evidências e justificativas; threat model; revisão humana; testes e plano de rollback. A passagem para READY ou IN PROGRESS segue os estados e regras do backlog vigente.

## 11. Relação com documentos existentes

Complementa:
- `docs/PRODUCT-VISION.md`
- `docs/PRODUCT-REQUIREMENTS.md`
- `docs/ARCHITECTURE.md`
- `docs/padroes/AI-GOVERNANCE.md`
- `docs/padroes/OBSERVABILITY-STANDARD.md`
- `docs/padroes/EVALUATION-STANDARD.md`
- `docs/ROADMAP.md`
- `backlog/BACKLOG.md`

**Regra final:** começar por inteligência baseada em evidências e workflows assistidos. Automatizar somente quando houver benefício demonstrado, limites explícitos e autorização adequada.
