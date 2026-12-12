# ICS Affiliate Engine 001 · Laboratório local

[Limites da autorização e issue #9](MVP-001-OFFLINE-GOVERNANCE.md) · Dados inventados, sem conexão social, link comercial ou publicação real. Não use dados pessoais ou credenciais. Os dados não alimentam o piloto.

## Executar a partir da raiz desta branch

Python 3.11 ou superior com SQLite, sem instalação de dependências e sem .env. Em PowerShell:

~~~powershell
$env:PYTHONPATH = "src"
python -m affiliate_automation.offline
~~~

Em Linux/macOS:

~~~sh
PYTHONPATH=src python3 -m affiliate_automation.offline
~~~

Abra http://127.0.0.1:8765/ no mesmo computador. Use --port 8766 se necessário. O terminal mostra três chaves temporárias distintas. A pessoa que inicia o processo local é administradora de confiança. Não encaminhe a saída completa. Use somente a chave do papel em teste. Sair limpa a página e reiniciar invalida todas as chaves. Não exponha o servidor na rede.

O banco padrão fica em ~/.ics-lab/offline.sqlite3. Para uma base nova, use --db com outro caminho fora do repositório. Encerre com Ctrl+C antes de copiar o banco. Teste a restauração apontando --db para uma cópia, sem sobrescrever o original.

## Demonstração reproduzível

1. Em uma base vazia, entre como owner e clique em **Carregar demonstração**. A carga representa consentimento simulado para 12 contas de 3 titulares fictícios. Não há conexão externa. Cada produto possui três URLs de texto no domínio reservado .invalid.
2. Em **Participantes**, confira owner, p1 e p2. Os três cadastros são fixos e admitem nomes fictícios editáveis. Em base vazia também é possível cadastrar contas uma a uma, inicialmente bloqueadas. Só o titular pode conceder ou revogar a permissão. A revogação invalida autorizações antigas mesmo após nova concessão.
3. Confira os três produtos em **Produtos**. Para cadastro adicional use o formulário ou o exemplo JSON. Preço em reais, avaliação de 0 a 5 e quantidade inteira. Evidência é descrição sintética, data UTC automática. Os grupos são A Econômico, B Custo-benefício e C Premium. Os IDs LAB não substituem P01–P10 ou X1–X3.
4. Em **Campanhas**, prepare o lote padrão com três ofertas e três contas, total de nove peças. A seleção combina cada oferta com cada conta. Para outro arranjo, crie lotes com horários distintos. Expanda as peças para revisar roteiro, título, pergunta, publicidade e link por titular. Revisar pergunta, horário ou seleção cria nova versão antes da confirmação do calendário.
5. Clique em **Aprovar lote e simular rascunhos**. O adaptador OpenPost real monta a requisição e valida o recibo usando transporte em memória. Confira a prévia e clique em **Confirmar calendário em lote**. Os horários são UTC simulados. Nenhum worker atua em tempo real.
6. Em **Calendário**, use **Pausar tudo** para bloquear avanço. Retome, marque a falha simulada e avance ao último horário. Oito peças ficam simuladas e uma falha. Reinicie o servidor com o mesmo banco, entre com a nova chave e avance de novo sem marcar falha. Somente a pendência será concluída. Repetir não duplica entregas.
7. Em **Resultados**, importe a amostra gerada a partir das entregas. Cada linha referencia um ID de entrega e contém contadores, comentário de exemplo e comissão em centavos. O mesmo registro é idempotente. Dados conflitantes são rejeitados. Não há correção destrutiva. O agrupamento pode ser por participante, produto, segmento, programa ou rede.
8. Com a amostra padrão importada de uma só vez após nove envios, espere 2.160 impressões, 90 cliques, nove pedidos, conversão agregada de 10% e R$ 22,50 simulados. Os valores são arbitrários e não permitem inferir demanda, remuneração ou desempenho de pessoas.
9. Confira **Auditoria**. Saia e entre como p1 para verificar a visão individual sem links nem métricas de outros titulares. Somente o administrador gerencia ofertas, campanhas, aprovações, relógio e importações. Os outros titulares controlam suas próprias contas. Atualize para consultar alterações de outra sessão.

## Testar

~~~sh
PYTHONPATH=src python3 -m unittest discover -s tests/python -v
~~~

No PowerShell, após configurar PYTHONPATH, use python -m unittest discover -s tests/python -v. O teste HTTP usa apenas loopback. A suíte testa o transporte simulado com o construtor de cliente externo bloqueado.

## Decisões e limites

- Snapshot JSON e eventos no mesmo commit SQLite com escrita serializada. O painel mostra os últimos 80 eventos do escopo. O histórico completo permanece local e não é inviolável contra o administrador do computador. Não usar para grandes volumes.
- A aprovação do conteúdo e a confirmação da agenda usam hashes de versões e verificam permissões. Não há alteração de peças já agendadas. A pausa impede novos envios. A falha sintética é conhecida e repetível, sem simular todos os estados incertos do provedor.
- O relógio e os resultados são fixtures locais. Somente rascunhos passam pelo contrato do adaptador. A agenda não chama OpenPost. Sem OAuth, postagem, APIs de afiliados, vídeos renderizados, tracking ou pagamentos.
- Papéis locais de demonstração, sem autenticação de produção. Não há operação multiusuário remota, campanha real, serviço contínuo ou habilitação comercial. Para produção, revisar novamente permissões, armazenamento, infraestrutura, políticas e aprovação humana.
