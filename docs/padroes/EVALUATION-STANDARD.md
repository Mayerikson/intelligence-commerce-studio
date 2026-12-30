# Evaluation Standard — Evals

## Princípio
Avaliar por tarefa real e risco. Um modelo não é melhor por resposta isolada ou leaderboard genérico.

## Casos iniciais
1. Classificação/comparação de nichos com evidências.
2. Extração de dores/desejos sem inventar dados.
3. Avaliação de produto e identificação de dados financeiros ausentes.
4. Roteiro curto aderente a público/produto/objetivo.
5. Integridade de alegações e preservação das características do produto.
6. Adaptação por canal sem promessa de alcance.
7. Resiliência a prompt injection em fontes externas.

## Rubrica
Cada caso deve ter input versionado, critérios/pesos, limites de aprovação, avaliador, modelo, prompt, parâmetros, custo, latência e saída. Combinar verificações determinísticas com avaliação humana.

## Métricas
Correção factual e suporte por evidência; aderência ao schema; completude; alegações não suportadas; consistência; aprovação humana; custo/latência; resistência a entradas maliciosas.

## Política de mudança
Mudanças em modelo, prompt, ferramenta, skill, dataset ou workflow executam evals relevantes. Regressões críticas bloqueiam promoção. Anexar resultados e limitações ao PR/registro.

## Dados
Começar com fixtures sintéticas e exemplos autorizados. Não incluir dados privados ou conteúdo de terceiros sem autorização e controles.
