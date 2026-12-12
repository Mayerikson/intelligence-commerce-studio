# Pacote 005 — Distribuição de campanhas do ICS

Proposta para revisão do proprietário · 12/12/2026 · [main auditada](https://github.com/Mayerikson/intelligence-commerce-studio/tree/e6ae6bc77fef65a26d4433f4ce1abe5cc6c7489e)

**Decisão recomendada.** Construir primeiro uma simulação offline de aprovação e recuperação de uma campanha pelo navegador. Três vídeos já preparados, dois destinos simulados e seis entregas permitem demonstrar o benefício do lote sem conectar contas. Nenhuma rede está homologada. A aprovação deste documento não autoriza alterar o piloto, agendar, publicar ou gastar.

## 1. Evidência e fronteiras atuais

[README](../README.md), [PROJECT-STATUS](../PROJECT-STATUS.md), [HANDOFF](../HANDOFF.md), [MVP 001](MVP-001-SCOPE.md), [arquitetura](ARCHITECTURE.md), [decisão OpenPost](OPENPOST-ADOPTION-DECISION.md) e [guia Python](affiliate-automation-python.md) foram confrontados com o GitHub. O handoff ainda descreve push recusado e o README fala em revisão. O [PR #19](https://github.com/Mayerikson/intelligence-commerce-studio/pull/19) foi integrado em [13c2540](https://github.com/Mayerikson/intelligence-commerce-studio/commit/13c2540561dac81780cf73c4076b4bf3b779f0b9). O #20 acrescentou o veredito estratégico.

Na coleta anterior a esta proposta, 14 branches (main, feat/affiliate-automation-mvp, uma de auditoria e 11 docs), nenhuma PR aberta. O PR #19 tem dois commits, 22 arquivos, 1.881 adições e 20 remoções. Conferidos o patch completo, os 22 blobs do head contra main (todos iguais), descrição, comentários e revisões retornados (zero comentários e zero revisões). A suíte de [22 testes](../tests/python/test_automation.py) passou em cópia temporária dos arquivos Python de main com ambiente limpo, unittest e bloqueio de sockets e subprocessos via audit hook. OpenPost simulado. Sem teste de instalação, banco, servidor ou OAuth.

| Área e arquivos do #19 | Confirmado | Lacuna e decisão de reuso |
|---|---|---|
| .env.example, .gitignore, Dockerfile, pyproject.toml, inicializadores, __main__.py e cli.py | Configuração de exemplo, empacotamento e CLI. O contêiner inicia a ajuda por padrão | Acrescentar interface web privada. Não apresentar a CLI como servidor |
| README, PROJECT-STATUS, HANDOFF, docs/ARCHITECTURE e guia Python | Escopo e documentação histórica | Reconciliar status na próxima entrega autorizada |
| [Núcleo](../src/affiliate_automation/) — ports.py, connectors/json_file.py, models.py, signals.py | Importação autorizada, validação, evidências, cobertura, UNKNOWN e pontuação ponderada | Preservar contratos. Faltam catálogo comercial persistente, scorecard versionado por oferta e ingestão de resultados |
| content.py, pipeline.py | Templates determinísticos e fluxo de rascunho | Faltam pacote de vídeo, revisão de direitos, variantes e interface. Usar arquivo autorizado ou editor existente, sem segundo editor |
| models.py, observability.py | Aprovação por hash e destino, logs sanitizados e auditoria JSONL | approved_by informado não autentica o operador. Persistir identidade, validade, revogação e decisões transacionais |
| [connectors/openpost.py](../src/affiliate_automation/connectors/openpost.py) e testes | HTTPS, Bearer, destino por workspace e contas, chave baseada no corpo, sem redirect, limite de resposta, recibo e resultado incerto | Apenas criação de draft textual. Faltam mídia, agenda, revisão remota, reconciliação e métricas. Não duplicar calendário, OAuth social ou worker de postagem |

### Constatações do adaptador

- POST /api/v1/publications envia workspace_id, title, content_profile, source_text e contas opcionais. O perfil padrão é short_text. O destino genérico do gerador deve ser resolvido antes da aprovação. Exigir instância própria explícita, workspace e conta exata. Não usar o default hospedado em produção.
- A resposta usa result.get("status", "draft"). Como o contrato exige status, ausência deve virar resultado incerto. Validar id, workspace, revision, estado, contas e conteúdo relido. Não tratar HTTP 200 como entrega social.
- A suíte cobre destino e hash divergentes, Bearer, idempotência, timeout, 408, 5xx, estado remoto inesperado e falha de auditoria após escrita (DraftCreatedAuditFailure preserva recibo). Não prova deduplicação após reinício. Falha ao registrar recibo exige reconciliação, nunca nova criação automática.

### Backlog e decisões

[Issues](https://github.com/Mayerikson/intelligence-commerce-studio/issues) #6 nicho e #7 elegibilidade abertas. #8 exige dez produtos e pelo menos três viáveis. [#9](https://github.com/Mayerikson/intelligence-commerce-studio/issues/9) exige conteúdo original e publicação manual sem scheduler no piloto. #10 mede 14 dias desde a primeira publicação aprovada. [#11](https://github.com/Mayerikson/intelligence-commerce-studio/pull/11) é PR integrada. [#12](https://github.com/Mayerikson/intelligence-commerce-studio/issues/12) e [#13](https://github.com/Mayerikson/intelligence-commerce-studio/issues/13) abertas exigem implantação independente, recuperação, draft autorizado e reconciliação de relatório. O aceite de software do #13 dispensa publicação pública.

**Conflito a decidir.** O MVP exige uma aprovação antes do draft e segunda confirmação antes de agendar ou publicar. Manter ambas, cada uma em lote. A primeira autoriza somente criar rascunhos. A segunda autoriza o calendário congelado. Para produção automática, o owner precisa aprovar explicitamente a mudança da regra manual da #9, ou reservar a automação para um ciclo posterior. Até lá o controle de execução real permanece desligado. Uma única confirmação total exigiria decisão adicional de escopo.

## 2. OpenPost e contrato de integração

[Upstream consultado](https://github.com/getopenpost/openpost/tree/a7d3559307db5c6672e328a4ad912d1228e2f745) · [licença](https://github.com/getopenpost/openpost/blob/a7d3559307db5c6672e328a4ad912d1228e2f745/LICENSE) AGPL-3.0-only conforme README. Manter serviço, banco, volume, segredos, versão e backup separados. Não incorporar código no ICS. Preservar avisos e licença, revisar distribuição e, se modificar o serviço oferecido em rede, cumprir a oferta de código-fonte correspondente aos usuários remotos nos termos da seção 13. A separação por HTTP não dispensa revisão jurídica.

[REST](https://openpo.st/docs/api-reference) · [OpenAPI](https://openpo.st/docs/openapi.json) 1.0.0, SHA-256 da cópia pública consultada 6997f966fe65047054f3447fa9141a7aae7ac20a05f7f7382fb29ad29fc753de. Documentação online pode divergir do release. Fixar versão e digest e testar a especificação dessa instalação antes de habilitar qualquer operação. Rotas abaixo relativas a /api/v1, propostas apenas para contrato e mocks.

1. Ler GET /accounts e /account-features. Cruzar conta, titular, workspace, formato, consentimento, permissões e limites. Bloquear capacidades desconhecidas. Não conectar contas por inferência.
2. Após aprovação A, usar mídia autorizada e fluxo documentado de /media/upload-session se necessário. Criar um draft por entrega com POST /publications sem horário, validar estado por GET /publications/{id} e examinar /validate. Confirmar os arquivos e variantes renderizados antes de B.
3. Após aprovação B, conferir revisão e agenda sem alterações. A especificação expõe scheduled_at em PublicationUpdateBody (PUT /publications/{id}) e expected_revision obrigatório em POST /publications/{id}/schedule. Não enviar horário diretamente ao segundo endpoint. Validar em mocks e na versão escolhida se salvar horário já agenda, e usar apenas uma transição efetiva. Avaliar /publications/batch-schedule/preview e /confirm somente com correspondência exata entre itens, horários e revisão. Nunca usar publish-now como fallback.
4. Ler GET /publications/{id}, /events e /analytics conforme permissões. Job aceito, agendamento e entrega são estados distintos. Verificar cada rendition e identificador remoto. Se cancelamento autorizado, POST /publications/{id}/cancel com revisão esperada e releitura. Não prometer remoção de conteúdo já publicado.

## 3. Painel e responsabilidades

Pesquisa → scorecard → conteúdo → vídeo licenciado → revisão → aprovação A → drafts → aprovação B → fila → calendário OpenPost → entrega autorizada → métricas sociais → reconciliação comercial.

Navegador privado → API ICS no monólito Python → PostgreSQL ICS + trabalhador da mesma aplicação → adaptador HTTP → OpenPost independente → APIs sociais. Endpoints e tokens de provedor nunca ficam no navegador. A página de campanha exibe prévias por destino, exceções, datas locais, custo, estado, última tentativa e comissão. O owner pode excluir itens antes de assinar, pausar e pedir cancelamento. Vê publicados, pendentes e falhas separadamente, sem precisar abrir cada rede nos canais homologados.

| Componente | Responsabilidade |
|---|---|
| Content Queue | ICS persiste campanha, versão editorial e entregas por conta. Outbox transacional para comandos autorizados |
| Content Approval | ICS registra A e B separadamente, com ator autenticado, data, versão, validade e digest da lista fechada |
| Publication Scheduler | ICS valida janela, limites, fuso IANA, UTC e expiração. OpenPost mantém o único calendário de disparo. Desativar deslocamento aleatório ou bloquear se exceder janela |
| Distribution Engine | ICS decide se pode encaminhar, reconcilia e bloqueia exceções. OpenPost executa o envio social |
| OpenPost Adapter | Reusar DraftPublisher. Separar leitura, preparação de mídia, agendamento e cancelamento em portas com permissões distintas |
| Social Account Registry | Espelho mínimo de IDs, capacidades, escopos concedidos, conexão e última verificação. OAuth social fica no OpenPost |
| Publication Status Monitor | Consultar estados com frequência limitada e guardar cursor, evento, rendition, URL e horário confirmados. Webhooks só após validar assinatura e repetição |
| Retry and Idempotency | Outbox, chave por operação e reconciliação antes de nova tentativa. Não competir com retries do provedor |
| Audit Trail | Eventos anexados com ator, motivo, correlação, digest, IDs, tentativa e transição. JSONL sanitizado permanece diagnóstico |

### Limites e recuperação

Manifesto canônico por campanha contém hash do vídeo, capa, texto, disclosure, áudio, licença e validade, SKU, versão da oferta, link autorizado, instância, workspace, conta, privacidade, horário UTC e local, janela, teto diário, tentativas e custo zero. B inclui IDs e revisões remotas. Nova conta, edição, mudança de link, horário ou mídia invalida a autorização afetada. Proibir destinos curinga, inclusão posterior em grupos, horários ambíguos e repetição indefinida.

Na mesma transação gravar aprovação, entregas e outbox. Restrição única por campanha + versão + item + conta + horário. Persistir chave de idempotência estável por entrega e operação, hash do corpo, lease com expiração, tentativa, próxima tentativa e recibo. Mudança de versão não libera duplicar item já enviado. Reconciliar a versão anterior primeiro.

Estados locais propostos: EM_REVISÃO → APROVADO_A → RASCUNHO_CONFIRMADO → APROVADO_B → NA_FILA → AGENDADO → PUBLICADO. Exceções: BLOQUEADO, INCERTO, FALHOU, CANCELAMENTO_PENDENTE, CANCELADO, EXPIRADO. Após reinício recuperar leases expirados e comparar diário com OpenPost antes de retomar. Timeout, 408, 5xx ou resposta incompleta após escrita ficam INCERTOS até prova do resultado. Sem identificador correlacionável, encaminhar à revisão humana. Em recusa explícita por limite, respeitar Retry-After e recuo exponencial com jitter, máximo proposto de três tentativas dentro da validade. Em 401/403 bloquear a conta. Revisão divergente exige nova aprovação. Nunca repetir destinos já publicados.

Pausa local impede novos comandos. Uma agenda já aceita pode executar mesmo com ICS offline. Confirmar cancelamento remoto de cada pendência e alertar se não houver confirmação. Se o canal não garante os limites exigidos, oferecer só draft. Não prometer entrega exatamente uma vez diante de perda de confirmação.

## 4. Compatibilidade por canal

Fontes consultadas em 12/12/2026. Capacidade anunciada pelo provedor não comprova capacidade da instalação. Revisar escopos reais do consentimento, formato, limites por conta, uso comercial e revisão do aplicativo antes de oferecer uma opção. Usar conectores nativos sem custo. Na ausência de permissão, manter o item bloqueado ou exportar pacote para o proprietário quando permitido.

| Canal | Autenticação e revisão | Mídia, calendário e limites | Decisão |
|---|---|---|---|
| [Instagram](https://openpo.st/docs/self-hosting/integrations/instagram) · [Meta](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/) | Conta profissional Business/Creator. OAuth via Instagram Login com instagram_business_basic e instagram_business_content_publish. Insights requer permissão própria. Facebook Login é fluxo distinto com Página vinculada, instagram_basic, instagram_content_publish e permissões de Página. Verificar App Review, acesso avançado e empresa conforme público | Imagens JPEG, vídeos/Reels e carrossel conforme suporte. OpenPost dispara no horário e acompanha processamento do contêiner. Meta limita a 100 publicações por API em 24 h móveis por conta, carrossel conta uma vez. Consultar content_publishing_limit e validar mídia acessível pelo provedor | Primeiro candidato técnico para Reels se autorizado. Verificar se a rota comercial tem link permitido e mensurável. Sem isso, draft e exportação |
| [Facebook](https://openpo.st/docs/self-hosting/integrations/facebook) · [Pages API](https://developers.facebook.com/docs/pages-api/posts/) | OAuth Meta, token de Página e pessoa autorizada a criar conteúdo. Conferir pages_show_list, pages_read_engagement, pages_manage_posts e requisitos adicionais de vídeo e interação. Revisão para usuários externos e verificação empresarial quando exigida | Página, sem perfil pessoal. Texto, link, foto ou vídeo. Reels requer fluxo próprio. Feed nativo permite 10 min a 30 dias de antecedência. Usar só um calendário e não estender essa janela a outros formatos. Limites variam com app e caso de uso, monitorar cabeçalhos de uso e 429 | Candidato para links permitidos. Sem permissão, exportar para revisão na Página |
| [YouTube](https://openpo.st/docs/self-hosting/integrations/youtube) · [upload](https://developers.google.com/youtube/v3/docs/videos/insert) · [agenda](https://developers.google.com/youtube/v3/docs/videos) · [quota](https://developers.google.com/youtube/v3/determine_quota_cost) | OAuth Google, youtube.upload, youtube.readonly e yt-analytics.readonly conforme função. OpenPost também documenta youtube e youtube.force-ssl. Rever consentimento, verificação OAuth e auditoria YouTube separadamente | Vídeo, inclusive vertical elegível a Shorts. Não prometer classificação como Short. publishAt só para vídeo privado ainda não publicado. Projetos não verificados criados após 28/07/2020 podem ficar restritos ao privado. Documentação de quota consultada prevê 100 videos.insert/dia por padrão, confirmar limite real no console e limites do canal | Bloquear público até auditoria aplicável. Sem acesso, entregar arquivo e metadados para Studio. Não assumir link clicável em Shorts |
| [TikTok](https://openpo.st/docs/self-hosting/integrations/tiktok) · [diretrizes](https://developers.tiktok.com/doc/content-sharing-guidelines/) · [Direct Post](https://developers.tiktok.com/doc/content-posting-api-reference-direct-post/) | Login Kit OAuth, user.info.basic, video.publish para Direct Post ou video.upload para envio à caixa de entrada. Revisão do app, produto e auditoria distintos. Aplicativo interno apenas para contas da própria equipe não é elegível para Direct Post segundo as diretrizes | Vídeo, formatos e duração conforme creator_info. Inicialização Direct Post limitada a 6 requisições/min por token, teto de publicações variável, tipicamente 15/dia por criador compartilhado entre clientes. Cliente não auditado restrito a SELF_ONLY. Exigir prévia, controles de privacidade, consentimento e declaração comercial por conteúdo | **Desabilitar Direct Post no modelo interno.** Upload autorizado requer conclusão pelo criador no TikTok. Sem acesso, exportação. Agenda não substitui consentimento. TikTok Shop e marcação de SKU são permissões distintas |
| [WhatsApp Business](https://openpo.st/docs/self-hosting/integrations/whatsapp) · [Meta](https://developers.facebook.com/docs/whatsapp/cloud-api/overview/) · [política](https://business.whatsapp.com/policy) | OpenPost documenta somente respostas via Zernio. Na Cloud API direta, token Meta e whatsapp_business_messaging, gestão com whatsapp_business_management quando cabível. Verificar número, empresa e acesso do app | Respostas de texto a conversa iniciada pelo cliente, janela de atendimento de 24 h na integração documentada. Limites por conta, número e qualidade. Templates e mensagens iniciadas pela empresa têm regras e custos próprios | **Fora da campanha.** Sem disparos, listas, Status ou agendamento promocional. Apenas avaliar atendimento solicitado em projeto autorizado com custo confirmado zero |

O consentimento real do OpenPost pode solicitar escopos adicionais de comentários, mensagens ou gestão. Documentar a lista completa e recusar conexão se exceder o escopo autorizado. Não contornar análise de aplicativo, limites ou indisponibilidade com automação de navegador.

## 5. Operação comercial e segurança

Separar portas de elegibilidade, referência de produto, geração/importação de link, identificação de campanha, importação de relatório e conciliação financeira. Começar com arquivos autorizados e exemplos sintéticos. Usar API somente com documentação, acesso e permissão. O painel não cadastra contas automaticamente.

| Programa | Entrada e rastreio | Bloqueio |
|---|---|---|
| [Amazon Associados](https://associados.amazon.com.br/help/operating/policies) | Site/canal declarado, ASIN e oferta exatos, link especial e tracking ID permitido, relatório do programa | Não alterar parâmetros livremente. Confirmar licença, preço, sessão e receita qualificada |
| [Mercado Livre](https://www.mercadolivre.com.br/l/afiliados-home) | Validar separadamente afiliado e criador, listing, vendedor, campanha e link oficial | Confirmar atribuição direta/indireta, taxa e estornos |
| [Shopee](https://affiliate.shopee.com.br/) | Perfil aceito, loja, item, variação, campanha e identificador permitido pelo programa | Confirmar teto, bônus, janela e regras de mídia |
| [TikTok Shop](https://seller-br.tiktok.com/university/essay?knowledge_id=1396756526679824) | Permissão comercial do criador, colaboração, produto e vínculo nativo comprovado | Não inferir tagging por postagem social. Sem API autorizada, importar relatório e concluir associação na plataforma |

Preservar P03 e P01 de beleza e P08 de casa como candidatos do Pacote 004. Não usar preço de outro varejista para calcular sua comissão. Produtos, contas, direitos e taxas individuais seguem pendentes. Validar mídia, música, alegações, disclosure, disponibilidade e destino antes de aprovar. Bloquear evidência vencida. Não iniciar relógio de 14 dias com rascunho ou agendamento.

Guardar programa, campanha, creative_id, delivery_id, ID permitido do programa, oferta, período, moeda, fonte, versão do relatório e data de importação. Deduplicar por programa + conta + pedido pseudonimizado + item + evento de origem. Se faltar chave confiável, colocar em revisão. Registrar movimentos pendente → aprovada → paga, cancelamento ou estorno com ajuste auditável. Não somar saldos do mesmo pedido entre fases. Relatórios agregados permanecem agregados quando falta atribuição. Métricas sociais vêm do OpenPost. Vendas e comissões vêm do programa. EPC = comissão aprovada líquida de estornos aplicáveis / cliques válidos da mesma janela. Sem denominador compatível, UNKNOWN.

**Segurança.** Acesso privado por navegador, identidade do owner com MFA, sessão segura, proteção CSRF e autorização no servidor. Separar editor, aprovador e trabalhador, mesmo com um operador humano. Token OpenPost de workspace com menor privilégio e vencimento, guardado só no servidor. Separar credenciais de leitura e mutação se suportado. Tokens sociais no cofre do OpenPost. Rotação e revogação interrompem fila até revalidação. TLS, destinos permitidos, validação de mídia e limites de tamanho. Não registrar tokens, URLs assinadas, dados pessoais ou payload bruto. Restringir alteração direta de drafts no OpenPost e tratar divergência como incidente. Logs com retenção definida e acesso restrito, backups cifrados e verificação de restauração.

## 6. Incrementos, testes e critérios de saída

| Ordem | Entrega futura | Aceite mínimo |
|---|---|---|
| 1 | Painel privado mínimo e dois simuladores locais de destino com dados sintéticos | Uma campanha, três vídeos referenciados por hash e dois destinos. A gera seis drafts simulados. B agenda seis entregas sem seis confirmações. Reinício após o terceiro recibo mantém seis entregas únicas e histórico completo |
| 2 | Persistência transacional, adaptador de contrato e monitor | Reproduzir fixtures da versão fixada, concorrência de dois trabalhadores, limites, auditoria e falhas da tabela abaixo. Nenhuma chamada social |
| 3 | Instalação isolada da #12, somente após autorização de infraestrutura | Backup e restauração aprovados. Apenas destino simulado, sem conta real. Comparar contrato, mídia, revisões, agenda e cancelamento com versão fixada |
| 4 | Fluxo #13 com relatório sintético | Produto → scorecard → conteúdo → aprovação → draft de teste → relatório importado duas vezes com total invariável. Nenhuma postagem pública |
| 5 | Decisão de produção separada | Resolver #9 e duas aprovações, comprovar programa, canal, app, consentimento, licença, custo, rota clicável e reversão. Começar com um destino elegível. Qualquer publicação efetiva está fora dos testes e desta PR |

**Regressão offline obrigatória.** Preservar os 22 testes. Usar relógio, storage, transporte e relatórios de teste locais, sem segredos, e bloquear saída de rede. Medir tentativas por chave, eventos, estados e total financeiro.

- Sem A não há draft remoto. Sem B não há agendamento. Simular hash alterado, conta removida, revisão antiga, validade vencida, canal indevido, custo positivo e limite diário excedido. Esperado zero comandos não autorizados.
- Simular 429, 401/403, 408, 5xx, resposta sem status, falha do log após sucesso e queda entre envio e confirmação. Estado incerto impede reenvio cego. Um destino entregue e outro falho não repetem o primeiro.
- Simular mudança de fuso, evento fora de ordem, duplicado, mudança de horário após B e cancelamento durante indisponibilidade. Expirar janela perdida, não publicar atrasado.
- Restaurar banco anterior a uma entrega já concluída. Conciliar antes de liberar o trabalhador. Reimportar relatório com cancelamento após pagamento e conferir ajuste único. Garantir ausência de credenciais nos logs e isolamento entre workspaces.

## 7. Implantação e recuperação a custo incremental zero

Usar recursos existentes autorizados. [OpenPost self-hosted](https://openpo.st/docs/self-hosting) documenta Docker Compose com app, jobs, PostgreSQL e mídia local em volume persistente. Manter serviço Python e banco ICS isolados. Estimativa inicial para medir em homologação, sem garantia de capacidade: 2–4 vCPU e 4–8 GiB de RAM combinados, sem renderização pesada. Exemplo de disco: 10 vídeos de 50 MB × 3 versões = 1,5 GB por cópia, mais volumes, banco, temporários e backups. Medir uso, tráfego e restauração antes de aceitar carga.

| Recurso | Limite incremental e decisão |
|---|---|
| Computação e armazenamento | R$ 0 em máquina existente ou Oracle Always Free com elegibilidade, capacidade e ausência de cobrança comprovadas. Sem disponibilidade, simulação local apenas |
| Rede, HTTPS e callbacks | R$ 0 com endereço, certificado e tráfego já disponíveis. Painel privado separado dos callbacks mínimos autorizados. Sem HTTPS adequado, bloquear OAuth |
| OpenPost e canais | R$ 0, self-hosted e integrações nativas aprovadas. Sem Hosted, intermediário pago, assinatura, anúncios ou APIs faturáveis |
| Recuperação | R$ 0 com destino de backup já disponível e independente. Se faltar capacidade segura, impedir produção |

**Ordem futura.** Verificar custo e licença, fixar imagens, preparar volumes e credenciais separados, implantar com escrita externa bloqueada, testar saúde e restauração, habilitar apenas simuladores. Uma máquina desligada não garante calendário contínuo. Sem reserva de capacidade e continuidade, não prometer operação autônoma.

Backup diário proposto e antes de atualização: banco ICS, outbox, manifesto, histórico, backup da instância OpenPost, mídia e configuração protegida, com dump separado do PostgreSQL externo quando usado. Guardar chaves separadamente. Objetivos propostos para ensaio: perda máxima de dados de 24 h e recuperação em 4 h, ainda não comprovados. Antes de restaurar, isolar saída dos dois serviços e impedir dois agendadores ativos. Restaurar versões compatíveis, validar hashes, confrontar recibos e agenda externa, marcar lacunas INCERTAS e exigir liberação humana. Reverter para imagens e snapshot compatíveis em caso de falha, sem republicar itens passados.

**Única prioridade técnica:** demonstrar o incremento 1 com aprovação em lote, persistência mínima e recuperação sem duplicação, antes de investir em integrações reais.
