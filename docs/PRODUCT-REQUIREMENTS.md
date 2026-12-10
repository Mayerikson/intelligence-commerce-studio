# Product Requirements — planejamento

## MI — Market Intelligence
- Comparar nichos, subnichos, públicos, problemas e desejos.
- Registrar critérios e pontuações justificadas.
- Armazenar fontes, data de coleta, cobertura e limitações.
- Produzir relatório comparativo; não declarar demanda comprovada sem dados.

## PI — Product Intelligence
- Registrar candidatos a produto e atributos relevantes.
- Avaliar utilidade, clareza do benefício, preço, avaliações, disponibilidade, compatibilidade e potencial de demonstração.
- Modelar custo, comissão, frete, taxas, devoluções e margem quando houver dados.
- Sinalizar dados ausentes e riscos; não inventar margem nem fornecedor.

## CE — Content Engine
- Gerar conceitos, ganchos, roteiros, cenas, legendas e CTAs.
- Suportar conteúdo educativo, demonstração, comparação, relacionamento e oferta.
- Adaptar formato e linguagem por plataforma sem prometer alcance.
- Preservar fatos, características do produto e alegações autorizadas.
- Avaliar automaticamente e exigir revisão humana antes de uso externo.

## DE — Distribution Engine
- Planejar calendário e preparar ativos para canais autorizados.
- Futuras integrações apenas via APIs oficiais e permissões aplicáveis.
- Publicação automatizada desabilitada por padrão; aprovação explícita e auditoria obrigatórias.

## CO — Commerce Engine
- Organizar ofertas, links rastreáveis, afiliados, leads e funis.
- Não executar pagamentos, compras, mensagens ou gastos de mídia sem confirmação e autorização.
- Registrar origem e validade das informações comerciais.

## AN — Analytics Engine
- Correlacionar campanhas, conteúdos e resultados com fontes autorizadas.
- Diferenciar métricas observadas de estimativas.
- Mostrar atribuição incompleta e limitações dos dados.

## Requisitos não funcionais
Segurança por padrão; segredos fora do Git/logs; proveniência; limites de orçamento/latência/tentativas; logs estruturados e correlação; testes de contrato, regressão, evals e segurança; exportabilidade; troca de provedor de IA.

## Fora do escopo aprovado
SaaS público; multi-tenancy operacional e billing; quatro integrações completas de marketplace no primeiro release; publicação, compras ou mensagens autônomas; mídia paga; editor proprietário; scraping que viole termos; agentes com autonomia irrestrita.


## MVP 001 — critérios funcionais adicionais

- O fluxo mínimo deve funcionar para um nicho, um programa de afiliados e um canal elegível antes de expandir.
- Scorecards e recomendações devem mostrar evidências, data, rubrica e campos UNKNOWN.
- Pacotes de conteúdo devem incluir ganchos, roteiro, cenas, narração, legenda, CTA, disclosure, claims e proveniência dos ativos.
- Aprovação deve estar vinculada ao hash/versão do conteúdo e destino.
- OpenPost deve receber um draft; publicação exige confirmação humana separada.
- Retries de distribuição devem ser idempotentes e reconciliados antes de qualquer repetição.
- Importação de resultados deve distinguir cliques, pedidos atribuídos, pedidos aprovados/cancelados e comissão pendente/aprovada/paga.
- Dashboard não pode misturar views sociais com atribuição de vendas.
- Ver escopo e testes de aceite em [MVP-001-SCOPE.md](MVP-001-SCOPE.md).
