# ADR-001 — Internal-first, SaaS-ready

- Status: Accepted
- Date: 2026-12-08

## Contexto
Validar utilidade em operações próprias sem assumir prematuramente custos e complexidade de um SaaS multi-tenant.

## Decisão
Começar como ferramenta interna. Projetar módulos, contratos e ownership de dados para não impedir futura evolução. Não implementar billing, isolamento multi-tenant completo ou suporte comercial até haver evidência de demanda externa e ADR específica.

## Consequências positivas
Menor complexidade/custo inicial; feedback mais curto; validação real; menor risco de construir infraestrutura sem clientes.

## Limitações
Migração futura pode exigir trabalho adicional. Não comercializar como SaaS antes de resolver isolamento, segurança, suporte, billing, privacidade e operação.

## Guardrails
Documentar ownership e autorização de dados. Revisar threat model antes de expor a terceiros.
