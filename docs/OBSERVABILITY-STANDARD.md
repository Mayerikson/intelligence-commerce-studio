# Observability Standard

## Objetivo
Reconstruir execuções de ponta a ponta, diagnosticar falhas e medir custo/qualidade sem expor segredos ou dados pessoais desnecessários.

## Telemetria mínima
- Logs estruturados: timestamp, severity, event, run_id, trace_id, module, status e duração.
- Métricas: volume, sucesso/falha, retries, timeout, latência, tokens, custo, filas e aprovação humana.
- Traces: pesquisa, geração, avaliação, revisão, distribuição e analytics.
- Auditoria separada: aprovações, políticas e ações externas.

## Qualidade
Pesquisa: fontes localizadas/válidas, idade e cobertura.  
Recomendação: evidências, lacunas e divergência entre avaliadores.  
Conteúdo: schema, aderência, factualidade, alegações não suportadas e aprovação.  
Operação: custo por tarefa/ativo, ciclo e falhas por provedor.  
Negócio: CTR, conversão, receita e margem somente com fonte e atribuição confiáveis.

## Privacidade
Não registrar chaves, tokens, credenciais, payloads sensíveis completos ou dados pessoais desnecessários. Aplicar redaction, retenção limitada e controle de acesso.

## Alertas
Estouro de orçamento; aumento de falhas/latência; retries excessivos; indisponibilidade; anomalia de custo; falha de avaliação; ação externa não autorizada; tracking inconsistente.

Nenhum SLO numérico está aprovado. Definir após medir baseline real.
