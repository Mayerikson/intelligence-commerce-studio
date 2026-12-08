# Architecture — proposta lógica, não implementada

## Direção
Monólito modular inicialmente, com limites de domínio claros e interfaces de integração. Evitar microserviços prematuros. Separar orquestração de IA, evidências, ativos e integrações por contratos explícitos.

## Módulos
1. Market Intelligence
2. Product Intelligence
3. Content Engine
4. Distribution Engine
5. Commerce Engine
6. Analytics Engine

## Capacidades transversais
Identity & Access; Evidence Registry; AI Orchestration; Evaluation; Observability; Policy & Approval.

## Fluxo de referência
Brief/hipótese → pesquisa autorizada → registro de evidências → análise/recomendação → aprovação da oportunidade → geração de conteúdo → avaliação automática → revisão humana → distribuição autorizada → métricas observadas.

## Contratos conceituais
- `Evidence`: origem, referência, tipo, data, locator, licença/termos conhecidos e hash quando aplicável.
- `Observation`: valor, unidade, janela temporal, origem, qualidade e limitações.
- `Recommendation`: conclusão, critérios, evidências, incerteza, dados faltantes e validade.
- `GenerationRun`: tarefa, modelo/provedor, versão de prompt, tokens/custo, duração, status e artefatos.
- `Approval`: ator, decisão, escopo, timestamp e justificativa.
- `ContentAsset`: objetivo, público, canal, versão, alegações e evidências.
- `Experiment`: hipótese, variantes, métrica primária, janela e resultado.

## Preparação para SaaS
Evitar pressupor usuário global único nos contratos. Reservar conceito de workspace/owner quando isso não gerar complexidade desnecessária. Não implementar isolamento multi-tenant completo até existir decisão comercial, threat model e requisitos de privacidade definidos.

## Integrações
Adapters para IA, pesquisa, armazenamento e plataformas. Domínios não devem depender diretamente de SDKs de fornecedores. Redes sociais e marketplaces via APIs oficiais, scopes mínimos e políticas vigentes.

## Decisões em aberto
Stack/runtime; banco e armazenamento de mídia; workflow/filas; provedores de IA; autenticação/autorização; hospedagem/observabilidade; fontes e permissões de dados. Exigir ADRs após requisitos da fase 0.
