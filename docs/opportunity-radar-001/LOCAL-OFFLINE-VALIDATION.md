# Opportunity Radar 001 — validação local/offline

Data: 15/12/2026. Branch: `feat/opportunity-radar-001-local-mvp`. Base autorizada: `b48de470b9184fdd142467844a6cef3bcfa9d017`. Commit de implementação: `c300256764486532d83057494daba53b6349114a`.

## Resultado

O MVP local/offline foi implementado sobre o Studio Python e seu Store SQLite. A interface oferece oito páginas: Visão Geral, Opportunity Radar, Produtos, Ofertas, Pesquisa, Alertas, Histórico e Configurações. A ordenação do Radar prioriza Beleza sem mudar notas ou rubricas. Produtos importados por CSV permanecem candidatos. Revisões, evidências, alertas, histórico e Ledger continuam no backend existente.

A autenticação falha fechada sem `ICS_LOCAL_OPERATOR_TOKEN` válido. O acesso usa o diretório SQLite legado, backups locais privados e nenhum provedor externo. A edição de ofertas preserva evidências anteriores; a conferência de links passa por `Studio.link` e exige confirmações humanas. O formulário não abre ou segue URLs.

## Testes executados

| Verificação | Resultado |
|---|---|
| `python -W always::ResourceWarning tools/verify_mvp_regressions.py` | PASS: 170 testes, 0 falhas, 0 erros, 0 skips e 0 `ResourceWarning`; hook de auditoria bloqueou rede externa |
| `python -I -B -X dev -W always tools/verify_mvp_integration.py` | PASS: dados sintéticos; runtime, restart, backup e restore; código 0 |
| `python -I -B -X dev -W always tools/verify_research_integration.py` | PASS: dados sintéticos; Research, promoção, proveniência, restart e restore; código 0 |
| `python -m compileall -q src tests/python` | PASS; código 0 |
| `git diff --check` | PASS; código 0 |
| Smoke HTTP Streamlit | PASS em `127.0.0.1`; `/_stcore/health` retornou `ok`; sem token, nenhum SQLite foi criado |

Os logs e seus hashes estão em [`evidence/`](evidence/) e no [manifesto SHA-256](evidence/LOCAL-OFFLINE-SHA256SUMS). AppTest cobriu as oito páginas, login válido/inválido, UNKNOWN, filtros não finitos, movimento reduzido, preservação de evidências e gravação manual do link.

Na [PR Draft #49](https://github.com/Mayerikson/intelligence-commerce-studio/pull/49), os quatro checks da CI passaram no head `f1c8a5b6b0bc86cff8b34c7904683687a791e2d6`: 0 falhas, 0 skips e 0 pendências. A execução cobriu os workflows de homologação do MVP e de testes offline. Não foi feito smoke visual em navegador real ou viewport móvel.

## Arquivos da implementação

- `.github/workflows/mvp-homologation.yml` e `.github/workflows/studio-offline.yml`: instalação do extra Streamlit e testes offline nos sistemas declarados.
- `README.md`, `pyproject.toml`, `streamlit_app.py` e `src/affiliate_automation/studio/streamlit_app.py`: instruções, dependência opcional e interface.
- `src/affiliate_automation/studio/local_access.py`, `radar.py`, `radar_alerts.py` e `csv_import.py`: gate local, projeção de leitura, alertas persistidos e importação versionada.
- `src/affiliate_automation/studio/service.py`: conflito de reimportação divergente rejeitado sem sobrescrever histórico.
- `tests/python/test_csv_import.py`, `test_local_access.py`, `test_radar.py`, `test_radar_alerts.py` e `test_streamlit_interface.py`: testes aditivos; nenhum teste anterior foi removido.
- `docs/opportunity-radar-001/ACCEPTANCE-CRITERIA.md`, `IMPLEMENTATION-DECISION.md`, `MOTION-GRAPHICS.md` e este relatório: decisão, requisitos e evidências.

## Estado de governança

A PR [#44](https://github.com/Mayerikson/intelligence-commerce-studio/pull/44) permanece aberta como Draft, sem reviews e sem alterações. `main` avançou para `a4a61a61d43ce66f7a0e659ca9b1568398d13b5c` por commits documentais das PRs #47 e #48. A base autorizada continua ancestral de `main`. A branch deste MVP não foi rebased nem sincronizada com `main`; a PR [#49](https://github.com/Mayerikson/intelligence-commerce-studio/pull/49) está separada, aberta como Draft e sem merge.

## Limitações

O produto é manual, local e single-operator. O token não equivale a OIDC, allowlist ou autorização multiusuário. O armazenamento local e seus backups não são cópias remotas. Pesquisa externa, provedores, APIs comerciais, scraping, LIVE01, Telegram, scheduler, PostgreSQL cloud, publicação e deploy não foram ativados nem testados. Nenhuma métrica comercial real foi criada.

## Rollback

O rollback não exige migração de dados, pois nenhum schema cloud ou serviço externo foi alterado. Na branch do MVP, use `git log --oneline` para identificar os commits de implementação e documentação. Reverta os commits posteriores de relatório/evidências, depois `f1c8a5b6b0bc86cff8b34c7904683687a791e2d6` e, por último, `c300256764486532d83057494daba53b6349114a`, sempre com `git revert`; não use reset, não altere `main` e não faça merge.
