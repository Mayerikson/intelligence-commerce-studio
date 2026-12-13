# ADR-003 — Administrador único e parceiras externas

Decisão operacional do proprietário em 13/12/2026. Proposta técnica IN REVIEW, vinculada à issue #13. Implementação depende de aprovação. Esta PR é exclusivamente documental e independente das PRs de código.

## Decisão e recomendação

Mayerikson será o único usuário administrativo do produto comercial. As duas irmãs serão parceiras externas, sem login, senha, acesso ao painel ou obrigação de operar software. Receberão materiais e links aprovados para divulgação em suas próprias contas. O ICS continuará como monólito modular, com banco próprio, auditoria e aprovação humana. OpenPost continuará independente e não será necessário para entregar manualmente materiais às parceiras.

Recomenda-se B para o produto, com preservação de A como laboratório de regressão. Essa combinação implementa a decisão do proprietário sem descartar evidências anteriores. Não se recomenda C como portal de parceiras, multiusuário, multi-tenant ou novos serviços, pois essas alternativas adicionam acesso e operação sem necessidade aprovada.

| Alternativa | Benefício | Custo e limite | Recomendação |
|---|---|---|---|
| A — manter laboratório de três papéis | Preserva testes de permissões, isolamento e recuperação | Não entrega o produto administrativo único; autenticação temporária local | Manter como laboratório separado |
| B — administrador único e parceiras como registros comerciais | Centraliza operação e preserva análise por origem | Exige separar usuário, parceira, canal e vínculo de afiliado | Adotar após aprovação técnica |
| C — portal de parceiras ou multiusuário | Permitiria autoatendimento futuro | Contraria o modelo escolhido e aumenta autenticação, suporte e segurança | Não implementar |

## Estado remoto e arquitetura atual

Conferido em 13/12/2026 por Git e GitHub API.

| Referência | Estado e revisão | Papel na análise |
|---|---|---|
| main | 40f149e0e71c4e31e3a121b1d8a1e91f8721109f | Núcleo Python e documentação; sem painel comercial |
| #25 | Aberta, 610681c953977dadf06838f162eca6bc99637494, base main | Laboratório de três titulares |
| #27 | Aberta, cdd5441b5fef6a7ea23603db6cc61dc92ced7af2, base #25 | Proteção JSONL Windows/POSIX; contém #29 integrada |
| #32 | Aberta em rascunho, 200d9df1fc15dbff3043ec64ec82cb5ae3f74f06, base #27 | Homologação parcial histórica |
| #13 | Aberta | Fluxo vertical completo, ainda não concluído |

A cadeia existente é #27 → #25 → main, com #32 baseada na #27. A nova PR documental parte de main e não incorpora essas branches. Nenhuma integração é proposta como automática.

Na #25/#27, `offline.py` cria três chaves Bearer temporárias a partir de `PEOPLE`, atende apenas em loopback e não autentica identidades reais. `lab.html` apresenta os três papéis. `lab.py` usa `owner`, `p1` e `p2` como identidades fixas e como dimensões comerciais. O estado inteiro é um snapshot JSON em SQLite com eventos transacionais em tabela de auditoria. As aprovações e rascunhos reutilizam o núcleo e um transporte OpenPost em memória. O calendário e os resultados são simulados.

| Acoplamento atual | Evidência de implementação na #27 | Natureza e mudança futura |
|---|---|---|
| Identidades fixas | `PEOPLE`, `initial`, `Lab.apply`, `Lab.view` em lab.py | Fixture do laboratório e dependência efetiva de autorização; não basta ocultar dois logins |
| Chaves por pessoa | `server` em offline.py | Autenticação local de homologação, inadequada para painel remoto comercial |
| Contas por usuário | `account`, `seed`, `change(permission)` | Consentimento sintético ligado ao ator; produto deve cadastrar destino externo sem credenciais sociais |
| Links por titular | `offer.links`, `make_piece` | Fixture .invalid; separar vínculo do programa, parceira, campanha e canal |
| Permissão por revisão | `valid`, `make_piece`, `change` | Proteção real contra autorização antiga; preservar conceito para cancelamento e invalidação de pacotes |
| Resultados por conta | `Lab.view`, `metrics`, entregas e peças | Filtragem e vínculo comercial reais do simulador; substituir no produto por origem comprovada do relatório |
| Auditoria | `Lab.apply` e `Lab.view` | Ator será administrador; parceira vira objeto da ação, nunca identidade autenticada |

Os IDs p1/p2 não existem no núcleo puro como requisito de negócio. Não há necessidade de três usuários para scorecards, conteúdo, contratos de rascunho ou auditoria JSONL. Isso permite evolução modular sem recomeçar o projeto. O snapshot do laboratório não é um esquema comercial pronto.

## Arquitetura comercial desejada

Fluxo proposto após aprovação

1. Administrador autenticado pesquisa e cadastra oferta com evidências e vínculo ao programa.
2. Cadastra parceira externa e seus canais como metadados, sem criar usuário ou obter senha social.
3. Associa link autorizado, produto, campanha, versão de conteúdo e destino.
4. Revisa e aprova pacote por hash, destino e versão. Registra entrega manual de arquivos e texto prontos à parceira.
5. Registra separadamente envio do material, confirmação de recebimento e evidência de divulgação. Enviar pacote não comprova publicação.
6. Importa resultados autorizados e conserva a granularidade realmente fornecida pelo programa.

Entidades propostas são usuário administrativo único, parceira externa, canal externo, vínculo de programa, produto, link, campanha, pacote versionado, entrega de material, divulgação observada, lote de importação e resultado. O titular da conta de afiliado é atributo do vínculo do programa, independente da parceira que divulga. A titularidade dos vínculos existentes precisa ser confirmada antes de uso comercial. Nenhuma transferência de conta ou regra de repartição de comissões é presumida.

Cada resultado deve conservar programa, conta de afiliado de origem, identificador nativo quando existente, período, moeda, fonte, estado da comissão e granularidade disponível. A chave idempotente deve refletir o relatório nativo, preservando atualizações e cancelamentos sem duplicar receitas. Registros agregados não podem ser duplicados entre campanhas, canais e parceiras. Dimensões ausentes permanecem desconhecidas.

Autenticação de produção deverá permitir somente a identidade administrativa autorizada, sem autocadastro público, com sessão revogável, expiração, proteção CSRF e limitação de tentativas. Segredos ficam no servidor. O mecanismo concreto deve ser escolhido após verificar a hospedagem gratuita disponível. As chaves de demonstração não serão promovidas a credenciais comerciais. Parceiras receberão arquivos e textos exportados manualmente, sem portal ou link que dê acesso ao banco ou painel.

## Atribuição por programa e limites

Em 13/12/2026 as consultas às páginas públicas abaixo falharam no proxy com CONNECT HTTP 403, inclusive após nova tentativa autorizada. Não foi possível confirmar regras atuais ou recursos das contas. Nenhuma conta foi conectada. As opções abaixo são hipóteses de integração a validar, não capacidades homologadas.

Referências oficiais para a futura verificação

- Amazon Associados Brasil — https://associados.amazon.com.br/help e https://associados.amazon.com.br/help/operating/agreement
- Mercado Livre Afiliados — https://www.mercadolivre.com.br/afiliados

| Programa | Opção a verificar | Evidência mínima antes de usar | Limite |
|---|---|---|---|
| Amazon Associados | IDs de rastreamento distintos emitidos pelo programa para separar campanhas ou origens | Recurso disponível na conta brasileira, uso permitido nos canais das parceiras e relatório segregado pelo mesmo ID | Não prometer identificação de comprador ou de venda individual; relatórios podem ser agregados |
| Mercado Livre Afiliados | Links gerados pelo programa e eventual identificador nativo de campanha/origem retornado nos relatórios | Demonstração no painel/exportação da conta de que o identificador distingue origens | Não presumir SubID, granularidade por link ou mecanismo equivalente ao da Amazon |
| Ambos | Registro interno parceira × canal × campanha × link | Vínculo local e evidência de qual material foi entregue | Identifica intenção de distribuição, não vendas sem correspondência no relatório |

Não adicionar parâmetros arbitrários, alterar tags ou fabricar SubIDs. Link textual diferente não garante rastreamento diferente. UTMs locais e contadores de clique não provam atribuição de pedidos ou comissão. Não se propõe redirecionador ou encurtador próprio nesta etapa. Caso sejam considerados depois, exigem validação das regras específicas do programa e preservação do link oficial.

Verificar explicitamente se é permitido divulgar o link da conta afiliada do proprietário nos perfis das parceiras e em cada canal, inclusive WhatsApp, quais propriedades precisam ser cadastradas, como identificar publicidade e quais direitos existem sobre mídia de produto. O modelo administrativo único não resolve essa elegibilidade. Se a regra impedir o fluxo pretendido, o canal fica bloqueado até nova decisão, sem contorno técnico.

Para homologar a atribuição, usar exportação autorizada e registrar cabeçalhos, período, identificadores, granularidade e limitações. Se o programa entregar apenas totais da conta, mostrar totais da conta. Se entregar por tracking ID, agrupar pelo mapeamento comprovado. Se o mesmo link circular entre pessoas ou canais, informar a origem como compartilhada ou indeterminada. Não repartir comissões proporcionalmente a cliques como se fossem vendas observadas.

Conversão por origem só pode ser calculada com numerador e denominador compatíveis em fonte, janela e escopo. Cliques internos, cliques reportados, pedidos atribuídos, aprovados, cancelados e comissões pendentes, aprovadas e pagas permanecem separados. Métricas indisponíveis são UNKNOWN, nunca zero inferido. Limites entre dispositivos, aplicativos, janelas de atribuição e reuso de links devem acompanhar o relatório quando documentados pela plataforma.

## Testes e nova homologação

Nenhum teste ou código foi alterado nesta proposta. Os 41 testes relatados pela #32 são evidência histórica de laboratório em Linux e não homologam o produto redefinido.

| Grupo | Preservação ou adaptação futura |
|---|---|
| Isolamento p1/p2 e permissão exclusiva do titular | Manter no laboratório; não exigir logins das irmãs no produto |
| Acesso HTTP e origem | Manter regressões atuais; adicionar sessão administrativa, expiração, revogação, CSRF e rejeição de identidade não autorizada |
| Permissões e revogação | Preservar invalidação por versão; testar que material revogado não pode ser reexportado como vigente, sem prometer recolher cópias já enviadas |
| Produtos e links individuais | Testar associação correta entre programa, produto, parceira, canal e pacote, sem credenciais no material |
| Campanhas e duas aprovações | Preservar hashes e invalidação; adaptar a segunda aprovação para liberação do pacote/destino, não agendamento social automático |
| Pausa, falha parcial e recuperação | Preservar regressões do simulador; no produto distinguir material preparado, entregue e divulgado, com repetição segura |
| SQLite, backup e restauração | Preservar testes e incluir migração explícita; não converter resultados fictícios em comerciais |
| Auditoria JSONL e SQLite | Preservar POSIX/Windows, redação de segredos e trilha; ator administrativo separado de parceira referenciada |
| Importação idempotente | Preservar e ampliar para fontes comerciais, correções, cancelamentos, totais agregados e origem desconhecida |
| Limites de atribuição | Adicionar fixtures distintas por programa, identificador ausente, link compartilhado e proibição de duplicar totais |

A matriz da #32 deve continuar como registro histórico. Para o produto, criar matriz separada. O item 3 passa de três logins a administrador único com rejeição de outros acessos. O item 4 passa a controle de acesso ao painel e integridade de segregação analítica por origem. O item 5 passa a revogação de sessão e pacote. Os itens 7 e 17 exigem evidência nativa de atribuição. Os demais critérios de instalação, revisão visual, recuperação, persistência e auditoria continuam necessários. A proteção Windows continua pendente de homologação nativa quando aplicável e o aceite formal do proprietário não é substituído por CI.

## Impacto nas PRs, MVPs e documentação

- #25 permanece laboratório em revisão. A descrição de três titulares não deve ser apresentada como arquitetura comercial aprovada. Antes de qualquer integração futura, avaliar separação explícita do laboratório e do produto.
- #27 permanece correção útil e independente da quantidade de usuários. Sua DACL protege o arquivo por identidade do sistema operacional, sem fornecer login web nem isolamento entre parceiras.
- #32 permanece evidência histórica. Não apagar resultados nem converter seus PASS em aceite do novo modelo. A nova decisão substitui a exigência comercial de três logins, mas não muda testes já realizados.
- #13 exige atualização futura de critérios para administrador único, parceiras externas, exportação de materiais e importação com atribuição limitada. Esta proposta referencia a issue sem editar sua descrição.
- #28 continua relevante para CI, com revisão futura da referência histórica antes de qualquer integração. #30 deve ser conciliada como checkpoint histórico, sem fechamento automático.
- MVP 001 deve entregar operação administrativa autenticada, produtos, campanhas, pacotes aprovados, entrega manual, auditoria, recuperação e relatório que preserve UNKNOWN. Esta mudança não conclui o MVP nem elimina as pendências de segurança e aceite.
- MVP 002 continua condicionado à homologação e ao aceite do MVP 001. Começar com um programa e um canal elegíveis. Confirmar titularidade dos vínculos, permissão de distribuição por parceiras, divulgação publicitária, direitos da mídia e granularidade dos relatórios antes do ciclo real. Nenhuma ativação de OpenPost ou conta social decorre desta decisão.

Arquivos propostos nesta PR são este ADR, HANDOFF.md, PROJECT-STATUS.md e docs/ROADMAP.md. Após aprovação técnica, atualizar docs/MVP-001-SCOPE.md, docs/MVP-001-OFFLINE.md, docs/MVP-001-OFFLINE-GOVERNANCE.md, a nova matriz de homologação e os critérios da #13 para separar laboratório e produto, preservando registros históricos. Nenhum arquivo de código, teste ou workflow faz parte deste diff.

## Esforço e plano após aprovação

Estimativas de engenharia, não prazos garantidos. Pressupõem reaproveitamento do núcleo existente, uma instância interna de baixo volume, distribuição manual e importação por arquivo. Não incluem produção de vídeos, pesquisa de nicho, espera por contas, infraestrutura, parecer de plataforma ou integrações ao vivo. R$ 0 incremental continua obrigatório.

| Etapa | Trabalho e critério de saída | Horas |
|---|---|---|
| 1 | Refinar contratos, matriz e esquema de origem; decisão técnica aprovada | 3–5 |
| 2 | Implementar administrador único, sessão segura e separação do laboratório; acesso não autorizado bloqueado | 10–16 |
| 3 | Modelar parceiras, canais, vínculos e links; migração e restauração sem dados fictícios comerciais | 8–12 |
| 4 | Montar e exportar pacotes versionados, aprovar e registrar entrega manual; sem logins de parceiras | 8–12 |
| 5 | Importação e relatório por origem realmente disponível; idempotência e UNKNOWN comprovados | 10–16 |
| 6 | Homologação integrada, segurança, recuperação e documentação com evidências | 8–12 |
| Total | Produto mínimo redefinido, sujeito à descoberta técnica | 47–73 |

A verificação assistida de elegibilidade e atribuição de um programa/canal no MVP 002 acrescenta aproximadamente 4–8 horas de trabalho ativo, sem estimativa de espera externa. O total não inclui implantação HTTPS/OpenPost, hospedagem ou produção audiovisual. A simplificação evita construir acesso das parceiras, mas a autenticação atual do laboratório não permite tratar o esforço como mera remoção de dois logins.

Cada etapa futura deve resultar em diff pequeno, testes pertinentes e PR revisável, sem merge automático. A primeira etapa de implementação só começa após aprovação desta proposta. A sequência preserva o gate MVP 001 → aceite formal → MVP 002, sem antecipar MVPs futuros.
