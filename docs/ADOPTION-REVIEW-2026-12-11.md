# Revisão de adoção — pacotes de referência (2026-12-11)

**Status:** REVIEWED — DOCUMENTATION ONLY  
**Projeto beneficiado:** Intelligence Commerce Studio (ICS)  
**Escopo protegido:** MVP 001 / Affiliate Pilot 001  
**Decisão:** aproveitar referências conceituais selecionadas; não incorporar código, dependências, serviços ou conteúdo integral.

## 1. Objetivo e limites

Esta revisão classifica os três arquivos ZIP recebidos, identifica conteúdo potencialmente útil ao ICS e relaciona as oportunidades aos itens de backlog existentes.

A revisão não:
- altera o escopo aprovado do MVP 001;
- promove itens de BACKLOG para READY ou IN PROGRESS;
- cria módulos, serviços, agentes ou integrações;
- altera prioridades, orçamento ou arquitetura;
- instala Hermes, n8n, plugins, MCPs, bibliotecas ou modelos;
- autoriza publicação, prospecção, compra, scraping ou ações externas;
- copia para o repositório PDFs, imagens, prompts, notebooks ou aulas dos pacotes.

Os materiais são referências fornecidas pelo proprietário. A presença de uma ideia em aula, PDF, checklist ou notebook não comprova eficácia comercial, compatibilidade técnica, direito de reutilização ou conformidade atual com políticas de plataforma.

## 2. Matriz de triagem dos pacotes

| Pacote recebido | Conteúdo inspecionado | Decisão para ICS | Destino alternativo |
|---|---|---|---|
| `05. AULA 05 - Ciclo da VITÓRIA PÚBLICA - Descrição - Catálogo Telegram @ListagemCursos @mestredoscursoss.zip` | Descrições de aulas sobre viabilidade de produtos, pesquisa, demanda, métricas, anúncios, preço, kits, ciclo de vida e marketplaces; descrição resumida da aula “Ciclo da Vitória Pública”. | Usar apenas os temas de e-commerce como pistas para pesquisa e validação. Não adotar um método fechado. | A descrição de “Ciclo da Vitória Pública” é genérica e não contém passos, critérios ou evidências suficientes para virar método do ICS. |
| `02. VPS KVM1.zip` | PDF sobre Cron no Hermes Agent; páginas HTML sobre `/goal`, plugins e subagentes; exemplos YAML de agente pesquisador e tarefa; links de documentação e material de VPS. | Não integrar ao ICS. Não é um guia completo de implantação de VPS nem uma arquitetura de produção validada. | Registrar os conceitos de objetivos verificáveis, limites de execução, agendamento e delegação para avaliação futura no AVP/PIA, sem adoção ou instalação. |
| `5. Ideias--visuais.zip` | Referências de ganchos, formatos, cliffhangers, ideias visuais, edição, e-books, modelos de imagem e seis notebooks de engenharia de agentes. | Aproveitar padrões criativos abstratos como hipóteses de conteúdo e testes futuros, dentro do backlog atual. Não copiar prompts, textos, imagens ou materiais integrais. | Os notebooks de Agent Loop, schemas/function calling, seleção de ferramentas e tratamento de erros são referências para AVP/PIA, não uma justificativa para ampliar o runtime do ICS. Materiais de e-book ficam para a fase de expansão. |

## 3. Oportunidades mapeadas ao backlog existente

### 3.1 Market Intelligence e Product Intelligence

O primeiro ZIP contém descrições de aulas que apontam temas candidatos:
- evolução da demanda em fases (ascensão, retrocesso e estagnação);
- identificação de produtos com menor concorrência ou demanda recente;
- pesquisa por termos e campo semântico do produto;
- uso de indicadores e ferramentas de pesquisa;
- viabilidade de kits;
- preço, anúncios, mídia paga e posicionamento em marketplaces;
- momento de entrada, manutenção ou saída de um produto.

Mapeamento, sem criar novos itens:
- **MI-003:** registrar origem, data, amostra, cobertura e limitações das observações;
- **MI-004:** comparar concorrentes, posicionamento, ofertas e diferenciais;
- **MI-005:** separar interesse, intenção de compra e vendas efetivamente observadas;
- **MI-006:** distinguir fatos, inferências, hipóteses e validações pendentes;
- **PI-001 / PI-002:** registrar atributos e avaliar candidatos com o scorecard existente;
- **PI-004:** calcular custo total, comissão, taxas, frete e margem de forma determinística;
- **PI-005 / PI-006:** registrar riscos, lacunas de dados e necessidades de validação manual.

**Limite de evidência:** o ZIP de “Ciclo da Vitória Pública” contém principalmente descrições de catálogo, não as aulas completas. Portanto, os temas acima são pistas para pesquisa, não técnicas verificadas nem pesos para o scorecard. Referências a ferramentas comerciais, métricas de marketplace, Buy Box, ranqueamento ou precificação não devem ser tratadas como regras atuais sem validação em fontes oficiais e dados autorizados.

A descrição da aula “Ciclo da Vitória Pública” menciona genericamente ciclo de vida empresarial, atração e retenção de talentos, finanças e execução. Não apresenta metodologia operacional suficiente para adoção no ICS.

### 3.2 Content Engine e Analytics

O terceiro ZIP contém referências que podem ser abstraídas como hipóteses criativas:
- ganchos de curiosidade, identificação, pergunta e demonstração;
- formatos curtos e variações de apresentação;
- progressão narrativa por conflito e consequência (padrão descrito como “MAS/ENTÃO” no material);
- cliffhangers e perguntas para estimular continuidade ou comentários;
- direção visual com close-up, contraste, movimento, zoom e animação;
- edição simples com cortes, áudio, legendas e imagens de apoio;
- referências visuais para briefs e storyboard.

Mapeamento, sem criar novos itens:
- **CE-001:** contextualizar público, problema, objetivo e canal no brief;
- **CE-002:** relacionar ganchos e ângulos à evidência disponível;
- **CE-003 / CE-004:** experimentar estruturas narrativas, demonstrações, perguntas e CTAs adequados ao estágio do conteúdo;
- **CE-005 / CE-006:** descrever direção visual, cenas e adaptações por plataforma;
- **CE-008:** manter somente prompts próprios ou autorizados, versionados e avaliados;
- **CE-009 / CE-010:** avaliar factualidade, alegações, direitos e aprovação humana;
- **AN-004 / AN-005:** comparar retenção e variantes somente quando houver dados autorizados e janela de observação definida.

Essas referências não demonstram que um formato seja “viral”, nem que um gancho aumente conversão. Atribuições de autoria presentes nos materiais, inclusive para a técnica “MAS/ENTÃO”, não foram verificadas independentemente e não devem ser apresentadas como fato no produto.

### 3.3 Engenharia de agentes e automação — fora do escopo ICS

Os seis notebooks do terceiro ZIP abordam:
- estrutura de prompts e saída estruturada;
- Agent Loop, estado e critérios de encerramento;
- schemas e function calling;
- seleção de ferramentas;
- classificação de erros, retry de falhas temporárias e limites de repetição.

Os próprios notebooks indicam que a lógica foi exercitada offline com modelo simulado e que as chamadas ao modelo real não foram executadas durante a preparação. Isso é material didático, não validação de produção.

O segundo ZIP descreve recursos do Hermes Agent:
- tarefas Cron;
- objetivo com critério verificável de conclusão;
- plugins, skills e MCP;
- delegação para subagentes.

Esses conceitos podem ser catalogados para avaliação posterior pelo AVP/PIA, mas não justificam adicionar runtime multiagente, cron, Telegram, Hermes, n8n ou infraestrutura VPS ao ICS. O roadmap do ICS já determina que agentes especializados só sejam considerados quando avaliações demonstrarem benefício sobre workflows simples e determinísticos.

## 4. Restrições de adoção e qualidade

1. **Evidência antes de alegação:** números, estatísticas, resultados, autoridade, benefícios e promessas em ganchos precisam de fonte verificável e contexto. Exemplos numéricos dos materiais não são dados de mercado.
2. **Sem urgência ou escassez fictícia:** não usar “segredo”, “proibido”, “vai sair do ar”, resultados garantidos ou cliffhangers que prometam algo que o conteúdo não entrega.
3. **Sem prova social inventada:** não fabricar depoimentos, cases, avaliações, vendas, resultados ou imagens que pareçam prova real.
4. **Direitos e consentimento:** não copiar e-books, prompts, imagens, vídeos, cursos ou ativos de terceiros; registrar licença, origem e autorização antes de qualquer reutilização.
5. **Conformidade de plataforma:** não usar orientações que prometam contornar moderação, monetização ou detecção de conteúdo reutilizado. O documento “Carta na manga” contém uma alegação de alta probabilidade de aprovação que não está comprovada; fica expressamente fora da adoção.
6. **Sem cadência prescrita sem dados:** o checklist que sugere escalar para múltiplas publicações diárias não é adotado como regra. Frequência deve ser compatível com capacidade e validada por experimento.
7. **Cálculos determinísticos:** preço, comissão, margem, custos e métricas financeiras continuam calculados por código reproduzível; IA pode explicar resultados e apontar lacunas, não inventar ou substituir números.
8. **Sem cópia integral:** o repositório registra apenas a classificação e a síntese necessária à decisão. Os arquivos originais permanecem fora do Git.

## 5. Experimentos possíveis — não autorizados por esta revisão

Quando o MVP e a capacidade operacional permitirem, o owner poderá aprovar testes pequenos:
- comparar duas ou três aberturas para o mesmo conteúdo, mantendo público, oferta e canal constantes;
- comparar uma narrativa linear com uma estrutura de conflito/consequência;
- testar close-up, demonstração do produto e texto na tela como variações visuais;
- medir retenção, cliques e conversões separadamente, registrando janela, origem e limitações.

Nenhum teste deve ser considerado aprovado apenas por visualizações. A decisão comercial depende de cliques, pedidos atribuídos, vendas aprovadas, comissões, cancelamentos e margem, conforme os contratos do Affiliate Pilot 001. Correlação não comprova causalidade.

## 6. Decisão final

- **Adotar agora:** somente o registro documental das referências criativas e dos temas de pesquisa, vinculados aos itens de backlog existentes.
- **Não adotar no ICS:** Hermes Agent, VPS, Cron, plugins, MCP, subagentes, runtime multiagente, notebooks como dependências, publicação autônoma ou novos serviços.
- **Encaminhar para avaliação futura do AVP/PIA:** conceitos de Agent Loop, estado, critérios de parada, schemas, seleção de ferramentas, tratamento de erros, delegação e agendamento.
- **Adiar:** e-books e outros produtos digitais até a fase de Analytics & Expansion e decisão comercial específica.
- **Rejeitar:** alegações de aprovação garantida, atalhos para contornar políticas de plataforma, métricas sem fonte, falsa urgência e reutilização de conteúdo sem direitos.

**Resultado desta revisão:** nenhuma alteração de escopo ou prioridade. Os itens permanecem em BACKLOG; a adoção técnica depende de evidência, validação, revisão de direitos e aprovação específica do owner.
