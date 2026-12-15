# Decisão de implementação — Opportunity Radar 001 (local/offline)

Data: 15/12/2026. Branch autorizada: `feat/opportunity-radar-001-local-mvp`. Base: `b48de470b9184fdd142467844a6cef3bcfa9d017`. Issue de escopo: #45.

## Decisão do proprietário

O proprietário autorizou explicitamente a implementação do recorte local/offline e pediu que a limitação de governança fosse registrada. A PR #44 (`fix/gate-hardening-001`) permanece aberta, Draft e sem revisão independente registrada na consulta inicial. Essa PR não é alterada, não recebe commits desta implementação e não é tratada como integrada. Esta implementação local não afirma que o gate de revisão independente foi satisfeito nem autoriza ativação de provedores.

## Escopo executado nesta branch

- Interface local Streamlit com oito páginas, integrada diretamente à fachada Python/Store SQLite existentes.
- Opportunity Radar multicategoria com beleza priorizada somente na apresentação; filtros são read-only e reaproveitam valores persistidos e notas/rubricas existentes.
- Controles locais fail-closed: sem `ICS_LOCAL_OPERATOR_TOKEN` válido, a aplicação não inicializa Store nem consulta dados.
- Alertas internos limitados a dados que exigem revisão, persistidos como revisões SQLite e idempotentes. Não são alegações de oportunidade, venda ou comissão.
- Importação manual por CSV `ics-products-v1`, consentimento explícito e passagem pelo `Studio.import_products`; novos registros entram como `candidate`, nunca aprovados automaticamente.
- Motion graphics sutis via CSS local, sem imagens/CDN/serviços externos e respeitando `prefers-reduced-motion`.

## Não autorizado / não implementado

Nenhuma alteração em `main` ou PR #44; sem merge, deploy, PostgreSQL, API real, scraping, LIVE01, Telegram, scheduler, custo incremental, publicação ou sincronização local/cloud. O Ledger/Runtime, scoring comercial e fluxo de Research existentes permanecem a fonte de verdade. A interface Streamlit não substitui o painel local legado, que continua disponível pelo seu entrypoint original.

## Baseline prévia

No HEAD-base, antes das mudanças: `tools/verify_mvp_regressions.py` passou com 142 testes, sem falhas/erros/skips/ResourceWarnings; `tools/verify_mvp_integration.py` e `tools/verify_research_integration.py` passaram em dados sintéticos offline. `pytest` não estava instalado; a suíte nativa do projeto é `unittest` pelos verificadores acima.

## Limitação de segurança

O token local protege a execução no ambiente local e não equivale a OIDC com allowlist de issuer+subject nem a autorização cloud. Esta entrega não deve ser implantada ou exposta numa rede pública. Para abrir o app, vincular o servidor a loopback e manter a credencial no ambiente local, fora do Git. Cloud continua bloqueado até autenticação, persistência, privacidade, backup/restore e gates próprios serem homologados.
