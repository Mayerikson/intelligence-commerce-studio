# Núcleo Python de automação de afiliados

**Status:** implementação local em revisão; não implantada nem integrada a contas reais.
**Runtime:** Python 3.11+; biblioteca padrão, sem dependências de runtime.
**Escopo:** importação local de dados manualmente capturados ou exportados de fontes autorizadas; nenhum scraping ou coletor de marketplace ao vivo nesta fatia.

## Pipeline e fronteiras

```text
JSON autorizado → TrendSource → SignalProcessor → ContentGenerator → rascunho local
                                                           ↓ aprovação humana versionada
                                               DraftPublisher → OpenPost (draft only)
```

`TrendSource`, `SignalProcessor`, `ContentGenerator`, `DraftPublisher` e `AuditSink` são protocolos. O núcleo não importa SDKs de provedores. O primeiro adaptador de coleta lê JSON local de forma determinística; ele permite validar a cadeia e adicionar clientes oficiais depois de confirmar credenciais, escopos e termos. A importação aceita no máximo 1 MB e cada busca até 50 itens.

O processador `weighted-v1` exige regras explícitas por nome, unidade exata, faixa e peso. Observações com unidade diferente não são agregadas e contam como desconhecidas. As observações dentro da unidade configurada e fora da faixa são limitadas à faixa declarada; observações repetidas são normalizadas e promediadas. Métricas ausentes ficam `UNKNOWN`, não entram como zero e reduzem a cobertura. A nota de 0–100 ordena apenas candidatos segundo essas regras, não representa vendas, conversão ou chance de comissão. Ranking/posição de busca só pode ser usado se configurado pelo operador e permanece com a semântica documentada pela fonte.

`template-content-v1` cria hook, legenda, CTA e aviso de afiliado sem LLM nem alegações de produto. A saída inicia sempre como `draft`, inclui referências de evidência e SHA-256 canônico. A revisão humana segue obrigatória.

## Formato de entrada JSON

```json
{
  "provider": "export-autorizado",
  "collected_at": "2026-12-11T12:00:00Z",
  "items": [
    {
      "candidate_id": "sku-123",
      "title": "Produto informado pela fonte",
      "marketplace": "mercadolivre",
      "product_url": "https://www.mercadolivre.com.br/...",
      "source": "relatorio-oficial",
      "signals": [
        {
          "name": "trend_index",
          "value": 72,
          "unit": "index_0_100",
          "source": "tendencias-autorizadas",
          "observed_at": "2026-12-11T11:30:00Z",
          "period": "7d",
          "scope": "query:organizador",
          "evidence_url": "https://example.org/relatorio",
          "limitation": "indicador de busca; não representa vendas"
        },
        {
          "name": "sales",
          "value": null,
          "unit": "units",
          "source": "unknown",
          "observed_at": "2026-12-11T11:30:00Z",
          "limitation": "a fonte não fornece vendas"
        }
      ]
    }
  ]
}
```

Cada URL externa precisa ser HTTPS. O exemplo é um esquema, não dado comercial real. Conteúdo importado é dado não confiável e não altera políticas ou permissões.

## Executar localmente

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m affiliate_automation run \
  --input ./trends.json \
  --term organizador \
  --marketplace mercadolivre \
  --rule trend_index:index_0_100:1:0:100 \
  --output ./out/run.json \
  --audit-log ./var/audit.jsonl
```

O CLI processa apenas arquivos informados, grava os rascunhos JSON no local selecionado e escreve logs estruturados em stderr. A saída contém dados de evidência necessários para revisão; o log de auditoria contém metadados da execução e não copia o payload completo. Erros de validação anteriores à criação do sink podem não gerar auditoria; a mensagem da CLI não presume que o arquivo exista.

## OpenPost: rascunho somente

O adaptador usa `POST /api/v1/publications` com `workspace_id`, `title`, `content_profile`, `source_text` e, se configuradas, as contas sociais selecionadas. Credenciais vêm exclusivamente de `OPENPOST_TOKEN`; configuração também aceita `OPENPOST_BASE_URL`, `OPENPOST_WORKSPACE_ID` e `OPENPOST_SOCIAL_ACCOUNT_IDS`. URL base exige HTTPS. O token não aparece em `repr`, saída de erro ou logs. O cliente rejeita redirects, limita tempo e tamanho da resposta e não chama endpoints de publicação/agendamento.

Para chamar o adaptador, o sistema que mantém o registro de revisão deve fornecer um `PublicationApproval` cujo SHA-256 e destino correspondam exatamente à versão revisada. Use `OpenPostConfig.approval_destination` como destino ao gerar o conteúdo:

```python
config = OpenPostConfig.from_env()
generator = TemplateContentGenerator(destination=config.approval_destination)
draft = generator.generate(candidate, assessment)
approval = PublicationApproval(
    content_hash=draft.content_hash,
    destination=draft.destination,
    approved_by="id-interno-do-operador",
    approved_at="2026-12-11T12:00:00Z",
)
receipt = OpenPostDraftPublisher(config).create_draft(draft, approval)
```

O exemplo só deve ser chamado por um fluxo que já tenha registrado aprovação humana real; não crie esse registro automaticamente. O adaptador gera `Idempotency-Key` estável a partir do corpo canônico. Em timeout, HTTP 408/5xx, redirect, resposta inválida ou estado remoto diferente de `draft`, o resultado é ambíguo e **não há retry automático**; reconcilie o estado no OpenPost antes de qualquer reenvio. Um reenvio manual só pode reutilizar a mesma chave e o mesmo corpo. O ID externo e `X-Request-ID` são registrados na auditoria. Se a criação remota for confirmada mas a escrita da auditoria falhar, o chamador recebe `DraftCreatedAuditFailure` com o recibo para reconciliação; não reenvie cegamente. A integração não foi testada contra uma conta real.

Referências do contrato: [Create publications](https://openpo.st/docs/automate/api/publications) e [API reliability](https://openpo.st/docs/automate/api/reliability).

## Logs, auditoria e deploy

- Logs operacionais são JSON com timestamp, severidade, evento, `run_id`, módulo, status e duração.
- Auditoria é separada em JSONL append-only, com arquivo criado em modo `0600`; use volume persistente e controle de acesso do host. Não são gravados tokens, payloads completos nem corpos de erro externos.
- `Dockerfile` executa o CLI como usuário não root e mantém `/data` como volume para entradas, saídas e auditoria. Segredos são injetados somente em runtime. Não há servidor web, daemon, migração, serviço pago ou implantação feita por esta mudança.
- No container: monte `/data` em armazenamento persistente e passe o subcomando `run`; configure `AFFILIATE_AUDIT_LOG=/data/audit.jsonl` quando executar em diretório somente leitura.

## Extensões futuras (interfaces, não implementadas)

- Conectores Mercado Livre, Shopee, Amazon ou TikTok Shop: um adapter por API oficialmente autorizada; capturar métrica, janela, país, escopo, proveniência e limites. Nunca assumir que catálogo/ranking/estoque significa vendas.
- Análise de sentimento: novo `SignalProcessor` ou extractor separado, com fonte/dataset, idioma, retenção, precisão avaliada e custo limitado; resultado permanece inferência separada das observações.
- Testes A/B: um gerador pode produzir variantes estáveis com `experiment_id`/`variant_id`; análise futura deve definir hipótese e métrica primária antes do teste, randomização, janela e reconciliação por canal. Não há tráfego nem publicação automática neste MVP.
- Persistência/API do monólito: implementar adapters na aplicação ICS sem acoplar domínio a banco ou marketplace. O container é um modo de execução finito, não uma nova arquitetura de microserviços.

## Verificação

```bash
PYTHONPATH=src python3 -m unittest discover -s tests/python -v
python -m compileall -q src/affiliate_automation
python -m affiliate_automation --help
```

Os testes usam fixtures locais e adaptador HTTP simulado; não exigem rede, credenciais ou banco. Resultados de desenvolvimento não validam elegibilidade de afiliado, dados comerciais reais, disponibilidade de marketplace nem deploy.
