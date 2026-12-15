# Opportunity Radar 001 — validação local/offline

Data: 15/12/2026. Branch: `feat/opportunity-radar-001-local-mvp`.
Base autorizada: `b48de470b9184fdd142467844a6cef3bcfa9d017`.
Head homologado: `4550e8c4884fec23436a3a305d03f36dfe8677d1`.
PR #49: aberta como Draft, sem merge. PR #44 e `main` preservadas.

## Resultado

O MVP local/offline foi implementado sobre o Studio Python e seu Store SQLite. A interface oferece oito páginas: Visão Geral, Opportunity Radar, Produtos, Ofertas, Pesquisa, Alertas, Histórico e Configurações. A ordenação do Radar prioriza Beleza sem mudar notas ou rubricas. Produtos importados por CSV permanecem candidatos. Revisões, evidências, alertas, histórico e Ledger continuam no backend existente.

A autenticação falha fechada sem `ICS_LOCAL_OPERATOR_TOKEN` válido. O acesso usa o diretório SQLite local dedicado e backups privados. A edição de ofertas preserva evidências anteriores; a conferência de links passa por `Studio.link` e exige confirmações humanas. O formulário não abre ou segue URLs.

## Quatro correções autorizadas

1. **Gate documental:** a autorização de 15/12/2026 passou a distinguir a implementação local/offline dos gates posteriores de cloud, fontes comerciais, scheduler, secrets, publicação e migração.
2. **Reimportação CSV:** campos opcionais omitidos em reimportação preservam o valor persistido. Campos explicitamente divergentes continuam rejeitados sem sobrescrever histórico; há testes para omissão, valores vazios e conflito.
3. **ACL Windows:** implementada política exata e fail-closed em `windows_acl.py`. O diretório padrão `%LOCALAPPDATA%\\ICS-Studio` tem DACL protegida com apenas o SID do operador e SYSTEM, ambos com controle total e ACEs OI/CI. SQLite e backups são pré-criados com proprietário operador e DACL própria protegida antes de serem abertos pelo SQLite. WAL/SHM herdam apenas os dois ACEs do diretório. Caminhos customizados não têm ACL alterada: precisam já cumprir a política. Volumes de rede/removíveis, não NTFS/ReFS, reparse points, hardlinks e arquivos não regulares são rejeitados.
4. **Smoke HTTP reproduzível:** `tools/verify_streamlit_smoke.py` inicia Streamlit em loopback, testa `/_stcore/health` e `/`, registra head/merge SHA, ambiente e verifica que a aplicação sem token não cria o SQLite nem habilita providers.

A política detalhada e seus limites estão em [LOCAL-ACL-POLICY.md](LOCAL-ACL-POLICY.md). A DACL é conferida por proprietário, bit DACL-protected, contagem/tipo/flags/máscara de ACE e SIDs. Uma ACE adicional — inclusive Administrators, Users, Everyone ou Authenticated Users — reprova a verificação. Não há ACE explícita para Administrators; isso não elimina privilégios administrativos do próprio Windows. Um diretório padrão existente cujo proprietário não seja o operador atual falha fechado; o código não toma posse de objetos alheios. Caminhos customizados não são reparados.

## Testes executados — head homologado

| Verificação | Linux | Windows |
|---|---:|---:|
| Homologação completa `verify_mvp_regressions.py` | PASS — 172 testes | PASS — 175 testes |
| Falhas / erros / skips / ResourceWarnings | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Runtime: restart, backup e restore | PASS | PASS |
| Research: promoção, proveniência, restart e restore | PASS | PASS |
| Smoke HTTP sem token | PASS | PASS |
| Health `/_stcore/health` | HTTP 200 | HTTP 200 |
| Página `/` | HTTP 200 | HTTP 200 |
| Banco criado sem token | Não | Não |

A suíte adicional `Market Intelligence Pilot offline` também passou: Linux 172 testes; Windows 96 testes direcionados. Os testes Windows de ACL passaram: diretório padrão, SQLite e backup com DACL exata; rejeição de banco customizado sem DACL protegida; rejeição de ACL herdada como substituta da DACL protegida do banco.

Workflows:
- [MVP complete offline homologation — PASS em Linux e Windows](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49570361996)
- [Market Intelligence Pilot offline — PASS em Linux e Windows](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49570361964)

O smoke foi executado no Windows Server 2025 do GitHub Actions (Windows 10.0.26100) e em Linux. Isso não substitui um ensaio nativo na estação Windows 10/11 do operador. Nenhuma ACL foi aplicada remotamente na máquina do usuário; a aplicação fará isso quando for iniciada e abrir o Store no caminho local padrão.

Os logs/evidências estão em [evidence/](evidence/) e no [manifesto SHA-256](evidence/LOCAL-OFFLINE-SHA256SUMS). AppTest cobriu as oito páginas, login válido/inválido, UNKNOWN, filtros não finitos, movimento reduzido, preservação de evidências e gravação manual do link.

## Arquivos relevantes

- `src/affiliate_automation/studio/windows_acl.py`: DACL Win32 exata, criação segura e verificação.
- `src/affiliate_automation/studio/local_access.py`: integração do gate local com o Store.
- `src/affiliate_automation/studio/store.py`: destino opcional de backup pré-criado com ACL segura.
- `tests/python/test_local_access.py`: regressões POSIX e Windows.
- `tests/python/test_csv_import.py`: contrato de reimportação parcial.
- `tools/verify_streamlit_smoke.py`: smoke HTTP reproduzível.
- `docs/opportunity-radar-001/LOCAL-ACL-POLICY.md`: política aprovada.

## Governança

A PR [#49](https://github.com/Mayerikson/intelligence-commerce-studio/pull/49) continua aberta como Draft, head `4550e8c4884fec23436a3a305d03f36dfe8677d1`, base `main` em `a4a61a61d43ce66f7a0e659ca9b1568398d13b5c`. Não houve merge, rebase ou sincronização com `main`.

A PR [#44](https://github.com/Mayerikson/intelligence-commerce-studio/pull/44) permanece aberta como Draft, head `336fe2636bc3d5404c9a94abb45923f8083af5c6`; não foi alterada. `main` permanece em `a4a61a61d43ce66f7a0e659ca9b1568398d13b5c`.

## Limitações

O produto é manual, local e single-operator. O token não equivale a OIDC, allowlist ou autorização multiusuário. O armazenamento local e seus backups não são cópias remotas. Pesquisa externa, provedores, APIs comerciais, scraping, LIVE01, Telegram, scheduler, PostgreSQL cloud, publicação e deploy não foram ativados nem testados. Nenhuma métrica comercial real foi criada.

## Rollback

O rollback não exige migração de dados, pois nenhum schema cloud ou serviço externo foi alterado. Na branch do MVP, use `git log --oneline` para identificar os commits desta entrega e reverta somente os commits autorizados com `git revert`; não use reset, não altere `main`, não modifique #44 e não faça merge.
