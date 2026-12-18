# ICS · Operação de afiliados orientada por dados

Proposta para decisão do proprietário · 12/12/2026 · [base e6ae6bc](https://github.com/Mayerikson/intelligence-commerce-studio/tree/e6ae6bc77fef65a26d4433f4ce1abe5cc6c7489e). Esta revisão não habilita publicação nem altera regras vigentes.

## Decisão comercial proposta

Avaliar Amazon Associados e Mercado Livre Afiliados em paralelo. O proprietário informou que já possui links de ambos. Validar canal, oferta e política individualmente. Começar pelo primeiro par programa/canal comprovado e acrescentar o segundo programa após conciliar uma publicação. Shopee e TikTok Shop seguem em verificação independente. Nenhuma conta de terceiros presumida disponível.

Classificar a proposta de cada oferta na data da campanha. A · Econômico prioriza utilidade e baixo desembolso entregue. B · Custo-benefício compara qualidade, quantidade e custo por uso. C · Premium exige diferenciação comprovável em desempenho, durabilidade ou conveniência. Não atribuir renda a pessoas. Preservar segmentação histórica em versão anterior, sem reclassificar dados retrospectivamente.

P01–P10 mantêm correspondências provisórias, X1–X3 permanecem extras. Preservar [#22](https://github.com/Mayerikson/intelligence-commerce-studio/pull/22) e [#23](https://github.com/Mayerikson/intelligence-commerce-studio/pull/23). P02 Lola Argan Oil 50 ml e P01 Elseve Extraordinário são referências iniciais de verificação. Confirmar variante e volume. A matriz original 003 e a economia das nove posições continuam pendentes. Propor nove como meta de cobertura progressiva, sem exigir nove aprovações para o primeiro lote.

## Auditoria e reuso

| Evidência | O que existe | O que falta |
|---|---|---|
| [#11](https://github.com/Mayerikson/intelligence-commerce-studio/pull/11), [#15](https://github.com/Mayerikson/intelligence-commerce-studio/pull/15), [#18](https://github.com/Mayerikson/intelligence-commerce-studio/pull/18) | Planejamento de piloto, inteligência e medição | Não foi localizado CRM operacional, cadastro de contatos ou importador de resultados na aplicação |
| [#19](https://github.com/Mayerikson/intelligence-commerce-studio/pull/19) e [núcleo](../../src/affiliate_automation/) | CLI, JSON autorizado, validação HTTPS, fontes, sinais, cobertura e pontuação. A CLI usa trend_index por padrão | Persistir versões por oferta, regras comerciais, concorrentes, reputação e validade. Manter pesos 25/20/15/10/15/15 para demanda, comissão, conteúdo, concorrência, elegibilidade e risco. Dados ausentes continuam desconhecidos |
| [Conteúdo](../../src/affiliate_automation/content.py) e [modelos](../../src/affiliate_automation/models.py) | Título, gancho, legenda, chamada, aviso condicional e referências | product_url não entra em source_text. Vincular link autorizado, aviso publicitário afirmativo, roteiro, mídia licenciada e versão por destino. Não alegar experiência inexistente |
| [Pipeline](../../src/affiliate_automation/pipeline.py) e [adaptador](../../src/affiliate_automation/connectors/openpost.py) | Aprovação por hash/destino, auditoria JSONL, POST de rascunho textual com Bearer, chave de idempotência e recibo. Tratamento de resultado incerto | Autenticar operador, exigir conta exata e status explícito. Hoje status ausente assume draft. Faltam agenda, mídia, reconciliação, fila durável e recuperação |
| [Testes](../../tests/python/test_automation.py) e [#21](https://github.com/Mayerikson/intelligence-commerce-studio/pull/21) | 22 testes offline registrados com OpenPost simulado. Arquitetura de distribuição em revisão | Sem comprovação de instância, OAuth, publicação social ou coleta real. Nenhuma rede homologada |
| [#5](https://github.com/Mayerikson/intelligence-commerce-studio/pull/5), [#14](https://github.com/Mayerikson/intelligence-commerce-studio/pull/14), [MVP](../../docs/MVP-001-SCOPE.md) | Adoção limitada do OpenPost independente e aprovação em dois momentos | Comprovar implantação separada, backup, restauração, HTTPS, licença e custo incremental zero |

## Primeira versão viável

Uma conta de distribuição, um programa habilitado, um nicho e uma campanha. Priorizar [Página do Facebook](https://developers.facebook.com/docs/pages-api/posts/) se houver Página própria, permissão de publicar, canal aceito pelo programa e link clicável mensurável. Confirmar OAuth, pages_manage_posts e permissões de leitura conforme o caso. Instagram profissional só se a rota de clique for permitida e mensurável. YouTube depende de upload autorizado e formato com link utilizável. TikTok exige verificar restrições de uso interno e consentimento por publicação. WhatsApp fora da primeira campanha. Sem canal autorizado, manter simulação. Não automatizar interface, copiar cookies ou simular usuário.

**Painel privado no navegador → aplicação Python e PostgreSQL ICS → adaptador HTTPS → OpenPost independente → API oficial da rede.** Manter credenciais sociais no serviço de distribuição, token ICS no servidor e auditoria sem segredos. Usar infraestrutura já disponível e verificada. Se exigir contratação, parar. Sem novo editor de vídeo, CRM completo ou agendador social próprio.

1. Registrar produto, oferta, programa, vendedor, reputação e avaliações recentes, preço entregue, estoque, condições de devolução, evidências e comissão. Registrar link oficial em armazenamento privado e referenciar por ID. Não alterar parâmetros ou encurtar sem permissão. Verificar direitos e avisos. [Amazon](https://associados.amazon.com.br/help/operating/policies) restringe divulgação de preço e disponibilidade. Omitir esses dados de criativos quando o formato não for autorizado. Reconfirmar [Mercado Livre](https://www.mercadolivre.com.br/l/afiliados-home) antes de habilitar.
2. Preparar variantes com título, texto, benefício comprovado, roteiro ou criativo, chamada, pergunta e identificação clara de publicidade junto ao link. Usar mídia existente autorizada. Aprovação A por lote permite somente criar drafts. Conferir por releitura o conteúdo, a conta e a revisão.
3. Usar [OpenAPI](https://openpo.st/docs/openapi.json) consultada em 12/12/2026, SHA-256 6997f966fe65047054f3447fa9141a7aae7ac20a05f7f7382fb29ad29fc753de, com [versão de referência](https://github.com/getopenpost/openpost/tree/a7d3559307db5c6672e328a4ad912d1228e2f745). Verificar /accounts e /account-features na versão instalada. Prévia em /publications/batch-schedule/preview. Aprovação B congela conta, conteúdo, link, mídia, horários, fuso e revisão de cada item. Confirmar em /publications/batch-schedule/confirm com workspace_id, batch_id e itens. Invalidar aprovação se algo mudar. Sem publicação imediata de contingência.
4. Persistir intenções em fila transacional ICS, uma chave por campanha, versão, conta e horário. OpenPost mantém calendário e entrega. Registrar recibo individual, eventos, ID social e falhas. Em timeout ou reinício consultar estado antes de repetir. Repetir só falha transitória comprovada com espera crescente limitada. Em 429 respeitar Retry-After. Bloquear credencial revogada, divergência, item vencido ou desfecho incerto. Pausa geral e cancelamento verificado.
5. Importar métricas disponíveis por publicação e período. /analytics pode retornar dados da conta inteira. Não repartir totais entre posts. Usar relatórios autorizados dos programas via CSV inicialmente. Deduplicar importações, preservar cancelamentos e histórico. Usar identificador de campanha permitido. Sem chave comum, limitar atribuição ao nível comprovado.

## Aprendizado e decisão

Começar com três ofertas verificadas, idealmente uma por grupo no mesmo nicho, duas peças comparáveis por oferta. Alternar horários e testar uma variável por vez. Se houver só uma oferta habilitada, propor ensaio técnico separado, sem concluir preferência entre grupos. Não forçar produto premium. Com um produto por grupo, o efeito do produto e o do posicionamento permanecem confundidos. Repetir com outras ofertas antes de generalizar.

| Etapa | Medidas e decisão |
|---|---|
| Interesse | Alcance, impressões, curtidas, comentários, compartilhamentos, salvamentos e retenção. Perguntar qual problema resolver. Usar enquetes e caixas somente onde a API suporta. Caso contrário, perguntas na legenda e classificação agregada de comentários |
| Intenção | Cliques válidos e perguntas sobre preço ou compra. CTR = cliques / impressões compatíveis. Rever oferta ou chamada quando houver atenção sem cliques |
| Compra | Pedidos atribuídos, aprovados e cancelados do programa. Conversão = pedidos atribuídos / cliques compatíveis. Investigar frete, estoque e atribuição antes de descartar |
| Resultado | Separar valor vendido pelo lojista, comissão pendente, aprovada, estornada e paga. Comissão aprovada líquida de estornos por clique como indicador, sem dupla dedução. Pagamento exige extrato |

Não registrar mensagens pessoais ou inferir perfil de renda. Guardar temas, frequência, fonte e período. Ausência de dado ou denominador inválido fica ND. Revisar em 14 dias desde a primeira publicação aprovada e reconciliar depois da janela de devoluções. Se houver dados insuficientes, repetir comparação. Suspender oferta irregular ou sem mensuração confiável. Novas sugestões exigem revisão humana. Não alterar pesos automaticamente.

## Plano e homologação

Estimativa de engenharia para um operador familiarizado com a base, mídia pronta e serviços gratuitos disponíveis. Não inclui tempo de aprovação externa.

| Etapa | Horas | Saída verificável |
|---|---:|---|
| Regras, canal e ofertas | 4–8 | Conta e condições documentadas, direitos e caminho de clique aceitos |
| Painel e persistência | 14–22 | Uma campanha, três peças e dois destinos falsos. Seis entregas sobrevivem ao reinício |
| Pacotes de conteúdo e links | 8–14 | Link sintético, publicidade, versão e mídia validados. Edição invalida aprovação |
| OpenPost e reconciliação | 16–26 | Dois aceites em lote, prévia, falha parcial, timeout, 429 e revogação sem duplicação |
| Medição e decisão | 10–16 | Relatório sintético com venda, cancelamento, pagamento e nova importação sem duplicar |
| Implantação e recuperação | 8–14 | Restaurar backup em ambiente isolado com entrega desativada. Validar permissões e pausa |

Total 60–100 h, cerca de 5–9 semanas a 12 h/semana, mais dependências externas e observação comercial. Ensaios sem tráfego público, links rastreados, publicação real ou segredos. Qualquer operação externa exige autorização específica.

## Aprovações pendentes

Reconciliar [#9](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9) que exige publicação manual, [#10](https://github.com/Mayerikson/intelligence-commerce-studio/issues/10) de medição e [#12](https://github.com/Mayerikson/intelligence-commerce-studio/issues/12) e [#13](https://github.com/Mayerikson/intelligence-commerce-studio/issues/13) de integração. Propor ao [quadro central](https://github.com/Mayerikson/ai-venture-powerhouse/blob/b422b2354f3e84dfffc51396fbb77bd84165ab9d/portfolio/PHASE-5-EXECUTION-CONTROL.md) novos grupos por oferta, cobertura gradual e distribuição limitada como pré-requisito do piloto. Preservar a expansão multicanal posterior. Este documento não atualiza o AVP, não autoriza implementação e não revoga a regra manual por si só.
