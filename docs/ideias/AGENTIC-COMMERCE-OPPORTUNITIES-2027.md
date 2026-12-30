# Agentic Commerce Opportunities — 2027

**Registro:** 2026-12-09  
**Estado:** descoberta e planejamento; não implementado nem autorizado para execução.  
**Estratégia do portfólio:** Commerce First, Media Second, Intelligence Always.

## 1. Problema e hipótese

Assistentes pessoais de IA começam a atuar como intermediários na pesquisa, comparação e execução de tarefas de consumo. A interface comercial poderá ser avaliada tanto por pessoas quanto por agentes que precisam encontrar informação precisa, comparar condições e executar ações autorizadas.

**Hipótese:** negócios que disponibilizarem informações consistentes, estruturadas, atualizadas e verificáveis poderão reduzir fricção na descoberta e na compra mediada por agentes.

Isso não significa substituir a experiência humana por persuasão dirigida a modelos. A empresa deve atender ao consumidor final, enquanto fornece dados claros e auditáveis para o agente autorizado pelo consumidor.

## 2. Oportunidades de produto e capacidade

### A. Agent-readiness para ofertas e catálogos

Avaliar um diagnóstico que verifique se a oferta pode ser compreendida e comparada por agentes:
- Identidade e descrição inequívoca do produto/serviço.
- Preço total, moeda, taxas e condições.
- Disponibilidade e atualização temporal.
- Entrega, cobertura, prazo e restrições.
- Políticas de troca, cancelamento, garantia e suporte.
- Dados estruturados, endpoints documentados e consistência entre canais.
- Origem, timestamp e validade das informações.

Saída proposta: Agent-readiness report com lacunas, evidências, riscos e recomendações priorizadas.

### B. Contratos de decisão e modelos especializados

Avaliar um estágio de decisão leve para classificar intenção, categoria, urgência, elegibilidade ou rota antes de chamar um LLM generalista.

Requisitos:
- Taxonomia versionada e saída estruturada.
- Baseline determinístico e baseline LLM.
- Métricas por classe e custo por decisão correta.
- Calibração, limiar de abstenção e escalonamento.
- Fallback explícito em caso de baixa confiança ou erro.
- Registro de modelo/provedor, versão, latência e resultado.

Modelos especializados não devem aprovar compras, alterar preços ou executar ações de alto impacto sem autorização explícita.

### C. Orquestração de IA com Skills

Priorizar workflows e Skills modulares, com um agente principal e ferramentas limitadas. Agentes separados só entram após avaliação comparativa demonstrar ganho mensurável e justificar o custo de coordenação.

Cada Skill deve declarar:
- Objetivo, entradas e saídas.
- Fontes e ferramentas autorizadas.
- Dados que pode acessar.
- Limites de custo, tempo e tentativas.
- Critérios de qualidade e abstenção.
- Riscos, revisão humana e versão.

### D. Conteúdo e mídia assistidos

Manter o Content Engine integrado à estratégia comercial, com separação clara entre pesquisa, geração, avaliação, aprovação e distribuição. Provedores de imagem/voz/vídeo devem ser adapters substituíveis, com direitos e custos registrados. A especificação operacional de geração audiovisual permanece no Biblr; este projeto não deve duplicar o pipeline de produção do Biblr.

### E. UI generativa declarativa (A2UI e padrões equivalentes) — candidata / adiada

Avaliar interfaces compostas por componentes para tarefas em que uma resposta em texto não seja suficiente, por exemplo: comparar scorecards, revisar evidências, selecionar uma oferta ou aprovar um pacote de conteúdo. A referência A2UI 1.0 é um sinal de mercado/protocolo, não uma adoção técnica nem uma camada de segurança.

Se houver um caso de uso comprovado, preferir composição declarativa sobre um catálogo fixo de componentes permitidos: o agente propõe dados e composição; o backend valida schema, identidade, permissões e estado; o frontend renderiza componentes conhecidos; ações externas continuam atrás dos gates de aprovação existentes. Não aceitar código arbitrário gerado pelo modelo nem permitir que a descrição da UI conceda autorização.

**Gate de avaliação:** somente após o MVP 001 demonstrar fricção real na interface estática. Comparar formulário/tela predefinida, composição de componentes e alternativas; medir conclusão da tarefa, erros, acessibilidade, latência, custo, previsibilidade e segurança. Manter fallback para UI estática. Sem dependência A2UI ou runtime novo no MVP atual.

## 3. Princípios de experiência e confiança

- Não manipular agentes com instruções ocultas, conteúdo enganoso ou dados deliberadamente enviesados.
- Não fabricar avaliações, escassez, popularidade, garantias ou prova social.
- Exibir preço total, condições e limitações com clareza.
- Distinguir disponibilidade confirmada de estimativa ou dado desatualizado.
- Permitir confirmação humana em decisões ambíguas ou de alto impacto.
- Não realizar compra, contratação, envio de mensagens ou gasto com anúncios sem autorização específica.
- Preservar a agência do consumidor e permitir correção/cancelamento quando aplicável.

## 4. Métricas candidatas

| Dimensão | Métrica |
|---|---|
| Compreensão | Percentual de campos essenciais estruturados e válidos |
| Atualidade | Idade média dos dados de preço/estoque/política |
| Consistência | Divergências entre catálogo, site e API |
| Decisão | Precisão, recall e calibração por classe |
| Abstenção | Taxa de encaminhamento quando faltam dados/confiança |
| Operação | Latência, disponibilidade, falhas e retries |
| Economia | Custo por decisão/lead qualificado e margem incremental |
| Confiança | Reclamações, cancelamentos, divergências e ações revertidas |

Não inferir causalidade de métricas de vaidade ou de amostras insuficientes.

## 5. Plano de descoberta

**P0 — Definição do problema**
- Selecionar um segmento e um tipo de oferta.
- Entrevistar potenciais clientes e observar como hoje fornecem catálogo, preço e políticas.
- Identificar onde agentes ou integrações poderiam reduzir fricção real.
- Estimar disposição a pagar e custo de manter dados atualizados.

**P1 — Diagnóstico manual**
- Criar checklist e relatório de agent-readiness.
- Avaliar 3–5 ofertas com autorização.
- Registrar lacunas, evidências, tempo de análise e utilidade percebida.

**P2 — Protótipo read-only**
- Somente após aprovação de escopo e segurança.
- Consumir catálogo/dados autorizados.
- Comparar respostas de agente com fonte comercial de verdade.
- Medir erros, desatualização, abstenção e custo.

**P3 — Integração transacional**
- Fora do escopo inicial.
- Exige autorização específica, autenticação, confirmação de preço/estoque, idempotência, auditoria, prevenção de fraude, cancelamento e revisão jurídica.

## 6. Limites e não objetivos

- Não construir checkout autônomo nesta fase.
- Não criar scraping ou automação que viole termos de plataforma.
- Não fazer engenharia social ou otimização para enganar sistemas de recomendação.
- Não implantar multiagentes por padrão.
- Não duplicar o pipeline audiovisual do Biblr.
- Não desviar da prioridade comercial do ICS: clientes, ofertas, conteúdo comercial, distribuição, vendas e margem.

## 7. Gate de promoção

Uma hipótese só passa a READY quando houver segmento, problema observado, cliente/owner, evidência, escopo limitado, orçamento, dependências, threat model, critérios de aceitação e aprovação. Até lá, permanece IDEA/CANDIDATE.

**Relação com documentos vigentes:** complementa `docs/ideias/ICS-AGENTIC-CONTENT-ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md` e `backlog/BACKLOG.md`. Não altera os compromissos de execução nem autoriza implementação.
