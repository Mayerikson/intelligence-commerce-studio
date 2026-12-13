# Validação — Research & Evidence 001

13/12/2026. PR #40 Draft, branch feat/research-evidence-001, base #39. Código testado `d663362c7c4bc26d7f166504e04737d515c04bb4`. Parecer técnico: **PASS para o fluxo offline implementado**, IN REVIEW para aceite humano/merge. LIVE01 **NOT_RUN / NÃO AUTORIZADO**. Independent false, revisão independente do código NOT_RUN.

## SHAs e checkpoints

| Marco | SHA / evidência |
|---|---|
| Base exata aprovada #39 | 4a1b0ef312e9cfdf803ff6f568174cddf6992722 |
| Ajustes antes do código | 599f1f9: 18 h/primeiros três dias e esclarecimento Independent false |
| Checkpoint 1 | f0a69b193b2c129f74427ffd1b63a8b4d54eb4de; Linux/CI 116 testes, ensaio anterior |
| Checkpoint 2 | 240f47ccab1580127207fd50ee5688115fbd8a42; Linux/CI 121 testes, novo HTTP/restart/restore e browser |
| Checkpoint 3, código congelado | d663362c7c4bc26d7f166504e04737d515c04bb4; 122 testes, filtro/preço e UI explícitos |
| Fechamento documental | Commit(s) seguintes, sem mudança de código; SHA final na descrição da PR e Git |

Cadeia main→#35→#36→#37→#38→#39→#40 confirmada por ancestralidade. Base main 40f149e, #35 049e279, #36 29d0b5f, #37 43d62bf, #38 2851b7f, #39 4a1b0ef. Sem alteração dos heads anteriores, main ou Biblr. Primeiro checkout Cloud e worktrees anteriores preservados. Arquivos modificados são consultáveis por `git diff --name-only 4a1b0ef..HEAD`; Store, runtime/ledger internos, scoring.py e os 94 testes antigos não foram alterados.

## Resultados separados por ambiente

| Ambiente | Suíte completa | Ensaio #38 | Novo ensaio pesquisa | Browser |
|---|---|---|---|---|
| Linux Cloud/Python 3.12 | 122/122 PASS, zero skips/ResourceWarnings | PASS | PASS | Chromium PASS, novo e legado |
| Ubuntu CI/Python 3.12 | 122/122 PASS | PASS | PASS | Não executado na CI |
| Windows hospedado CI/Python 3.12 | 122/122 PASS | PASS | PASS | Não executado na CI |
| Windows 10 do proprietário/Python 3.12.15 | 122/122 PASS em 31,715 s, exit 0 | PASS, exit 0 | PASS, exit 0 | Chrome/Playwright 1.62.1 PASS, exit 0 |

CI do código: [49166284989](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49166284989). Checkpoints anteriores [49145474904](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49145474904) e [49146510990](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49146510990). API de jobs/check-runs e notices do runner estrito preservadas no snapshot de evidências. Não inferir Windows nativo da CI: resultado nativo foi fornecido pelo proprietário nesta sessão, após executar comandos assistidos.

## Windows 10 real e preservação

Windows 10.0.19045.6466, Python 3.12.15 x64; novo worktree C:\Users\Mayerikson\ics-research-evidence-win, detached em d663362, venv novo e pip check PASS. Instalação editable 0.1.0, wheel de build SHA256 168d65184ecc447c133c92a0181bbbbe0ea1f099bc5564fff33c57daf2e989c8. Node 26.14.0. Playwright ausente inicialmente; instalado somente em pasta temporária própria com versão fixa 1.62.1, scripts de instalação/lockfile/audit desativados; Chrome já existente em Program Files, sem download de navegador ou instalação global. Versão exata do Chrome não foi coletada.

Owner executou os runners pelo CMD, com caminhos absolutos do novo venv e scripts. O único PowerShell foi o helper ACL já existente, autorizado; nenhum terminal PowerShell ou política de execução foi alterado. Suite completa, dois ensaios e browser retornaram 0. Servidor exclusivo de fixtures em 8767 foi encerrado por Ctrl+C e voltou ao prompt sem erro. Servidor/worktree antigo da #38 em 8766 não foi reutilizado. Novo worktree terminou limpo. Diretório principal continuou em docs/align-pilot-measurement-targets com intelligence-commerce-corrections.patch não rastreado, conforme status antes/depois. Worktree antigo ics-mvp001-win preservado.

As saídas completas foram recebidas no chat; arquivo de evidência Windows contém transcrição resumida identificada como tal e hashes das capturas lidos no Windows. Os PNG nativos permanecem no computador do proprietário; não alegar download/inspeção visual desses arquivos. Capturas Linux foram vistas/coletadas na Cloud. Não se promove um resumo a log bruto independente.

## Fluxos comprovados

Novo runner: servidor real HTTP em processo isolado, busca falsa e transporte OpenAI interceptado, runtime/ledger existentes, dois candidatos com duas fontes, revisão humana por campo, indicadores separados, um produto/duas ofertas e manifesto completo. Duas consultas falsas, uma chamada LLM simulada e uma linha de ledger. Repetição, reinício do app e restauração em banco separado não acrescentaram chamada. integrity_check ok, foreign_key_check vazio e chave sintética ausente do dump. Nenhum provedor real acionado.

Runner anterior: score comercial 90, conteúdo/aprovação/campanha/ZIP, quota/cache persistentes, backup e restore separados PASS. Não trocar esse resultado pelo score de adequação da pesquisa: são rubricas distintas.

Browser novo: briefing, candidatos inicialmente INSUFFICIENT_DATA, notas/revisão explícitas, ordenação e comissão separadas, aprovação, manifesto, catálogo Amazon/ML e filtro, viewport móvel sem overflow e zero pageerrors/console errors. Recusa servidor sem header de fixture antes de mutações. Browser legado: conteúdo de cinco canais/campanha/ZIP e validações anteriores preservados; um HTTP400 esperado no teste de duplicação, nenhum erro inesperado.

Corpus anotado sintético: 12 cenários de completo, falta de revisão/variante/preço/entrega/comissão, comissão zero, expiração, conflito, snippet e elegibilidade/canal ausentes. Não é avaliação estatística do mercado nem precisão comercial de um modelo real. Suite tem 28 novos testes além dos 94 preservados.

## Matriz AC01–AC17

| Critério | Evidência / resultado offline |
|---|---|
| AC01 | Brief validado, marketplaces/URL filtrados e preço comprovado fora da faixa NOT_COMPARABLE; testes de contrato e briefing |
| AC02 | Defaults desativados e gate research_external_authorized falso; spy verifica zero transporte/quota no bloqueio |
| AC03 | Evidências/observações por campo, método/origem/data/hashes/confiança e UNKNOWN; estado/UI do candidato e corpus |
| AC04 | JSON/schema/quote/número/moeda/variante/origem de oferta validados, fontes inválidas e corrupção recusadas; casos de contrato/workflow |
| AC05 | Dois candidatos de oferta do mesmo produto e duas fontes; teste/materiais sintéticos, revisão e promoção sem fusão semântica |
| AC06 | Comissão None/0/5/20 não altera fit; corpus e comparação independentes; scoring.py e históricos preservados |
| AC07 | HTTP/serviço promovem produto e duas ofertas sem redigitação, repetição com mesmos IDs e manifesto |
| AC08 | Revisão/aprovação obsoleta bloqueada; duas conexões não duplicam; falha na segunda oferta faz rollback |
| AC09 | Limites de consultas/resultado/lote/LLM, quota e request_id; timeout/falha sanitizados, UNKNOWN sem reenvio; suite runtime/ledger anterior preservada |
| AC10 | Cache busca opt-in/TTL e cache/ledger #37; restart/repeat sem nova chamada, chaves sintéticas ausentes; isolamento anterior passa |
| AC11 | 94 testes antigos e runner #38, browser legado/campanha/ZIP PASS, nenhuma alteração em rubricas ou testes antigos |
| AC12 | Linux, Windows CI e Windows 10 real com 122 testes + dois ensaios; browser novo nativo e Cloud PASS |
| AC13 | Corpus verifica null/motivos explícitos, críticos/90%, score/rank ausentes nos insuficientes e zero conhecido |
| AC14 | Máscara 90/100, contexto diferente NOT_COMPARABLE, monetização 4/4 e independência entre indicadores |
| AC15 | field_mapping e corpo persistido reconciliados com hashes/referências; corrupção/manifesto incompleto/falha bloqueiam promoção |
| AC16 | Mais de 30 evidências/texto longo com projeção marcada e acervo completo; histórico após edição e backup/restore validados |
| AC17 | Branch parte do SHA aprovado #39, PR Draft base #39, heads/bases e ausência de rewrite de #35–#39/main reconferidos |
| LIVE01 | NOT_RUN, não autorizado; fontes/contas/custos atuais ainda precisam de comprovação e autorização específica |

Matriz mede invariantes nos casos executados, não certifica toda resposta futura de modelo ou fonte. PASS técnico offline não é autorização para ativar integração, publicar ou fazer merge.

## Reproduzir sem provider real

Na raiz de checkout isolado e instalado, Python 3.12:

```bat
.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_mvp_regressions.py
.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_mvp_integration.py
.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_research_integration.py
```

Exigir retorno 0 após cada comando, sem skips. Nenhum runner aceita banco operacional na execução normal; os filhos usam bancos descartáveis e todos bloqueiam rede externa.

Browser opcional de homologação: com Playwright/Chrome já verificados, primeiro CMD executa `.venv\Scripts\python.exe -I -B -X dev -W always tools\verify_research_integration.py --browser-server`; segundo CMD executa `node tools\verify_research_browser.cjs`, com STUDIO_CHROMIUM_PATH apontando para o executável confirmado e dependência resolvível. O servidor é só de teste, não é a inicialização operacional. O teste recusa servidor operacional por header. Artefatos em pasta temporária ou RESEARCH_EVIDENCE_DIR explícito. Não reutilizar dados de uma execução anterior; encerrar somente o fixture server para gerar nova pasta.

## Limitações e riscos residuais

Fonte externa/modelo real, cotas gratuitas, catálogo real, geração/validação de links oficiais e resultado comercial não foram homologados; LIVE01 fechado. Busca/snippet não confirma preço/estoque/comissão. Revisão humana não é detector universal de falsidade ou segredo. Retenção pública autorizada e validade dos dados são responsabilidade explícita do operador; hashes não impedem adulteração por administrador local.

Oferta já existente requer reconciliação separada, sem sobrescrita automática. Edição geral de produto/campanha e calendário não foram acrescentados. Contribuição líquida fica UNKNOWN sem custos. Cache tem teto lógico de escrita/entrada; histórico aumenta o SQLite. Em interrupção/lock ou conflito, bloquear e revisar sem retry automático. Não há scheduler de Retry-After ou nova API direta de marketplaces. Sem dados suficientes, o sistema guarda candidato em revisão e não gera classificação/venda inventada.

Próxima ação única: revisão humana da PR #40 e parecer de aceite offline. Qualquer autorização LIVE01 posterior deve provar fonte gratuita elegível e limites e continuar sem publicação/despesa por inferência. Não fazer merge automaticamente.

## Atualização posterior: aceite reprovado e correção em revalidação

Os resultados históricos acima permanecem como evidência dos cenários executados, mas não constituem aceite integral. A auditoria posterior ao 375f68f encontrou falhas adversariais. O estado atual e as correções estão em `RESEARCH-EVIDENCE-001-CORRECTIONS.md`; Windows nativo deve ser repetido no novo SHA antes de qualquer declaração final. LIVE01 continua NOT_RUN.
