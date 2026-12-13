# Research & Evidence 001 — revisão técnica de prontidão para main

Data: 13/12/2026  
Branch auditada: `docs/research-evidence-001-plan`  
Branch de preparação: `audit/research-evidence-001-main-readiness`  
Escopo: revisão de segunda passagem da implementação offline e prontidão de integração.  
**Natureza da revisão: interna/assistida; NÃO equivale a revisão independente por terceiro.**

## Veredito

**APTA PARA ABRIR PR DRAFT PARA `main`, CONDICIONADA A CI PÓS-PR E REVISÃO INDEPENDENTE ANTES DE QUALQUER MERGE.**

Não há autorização para LIVE01, credenciais, coleta real, publicação ou ativação comercial. A integração em `main` não é recomendada até que o revisor independente examine o diff completo e os resultados do workflow direcionado a `main`.

## Fatos verificados no GitHub

- A PR #40 integrou `feat/research-evidence-001` à branch `docs/research-evidence-001-plan`, não diretamente à `main`.
- Na comparação consultada, `docs/research-evidence-001-plan` estava 29 commits à frente de `main`, sem commits atrás. O diff contém a cadeia de base e a entrega Research & Evidence 001.
- A PR #40 não possui reviews submetidos nem threads de revisão inline registrados no GitHub.
- A execução de homologação completa associada à PR #40 terminou SUCCESS: [Actions run 49172479673](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49172479673).
- O checkpoint Windows e Chromium em `e70b004` registra integração de pesquisa PASS e navegador offline PASS, com zero pageerrors/console errors. O registro declara expressamente que a suíte local completa de 142 testes não foi reexecutada nesse checkpoint; não se transfere o resultado de checkpoint anterior para esse SHA.
- O próprio plano e o relatório de correções mantêm revisão independente e LIVE01 como NOT_RUN.

## Escopo técnico inspecionado nesta segunda passagem

- Plano aprovado e limites: `docs/plans/RESEARCH-EVIDENCE-001.md`.
- ADR: `docs/architecture-decisions/ADR-006-research-evidence-001.md`.
- Relatório de correções e checkpoints: `docs/validation/RESEARCH-EVIDENCE-001-CORRECTIONS.md`.
- Workflow de execução, fencing de workers, estado UNKNOWN e bloqueio de respostas atrasadas: `src/affiliate_automation/studio/research/workflow.py`.
- Contratos, validação de observações, validade/conflito e moeda: `contracts.py` e `evidence.py`.
- Ranking separado de adequação/economia: `ranking.py`.
- Promoção atômica e validação do manifesto/proveniência: `promotion.py`.
- Testes adversariais de correções: `tests/python/test_research_corrections.py`.
- Workflows GitHub Actions.

A inspeção confirma a presença de controles relevantes descritos no plano: valores UNKNOWN permanecem nulos; validade e conflito são propagados conservadoramente; ranking de adequação é separado de economia de afiliado; promoção exige aprovação explícita e versão/hash atuais; o manifesto é validado contra candidatos, evidências e destinos; o trabalhador antigo é cercado após UNKNOWN; o modo real permanece desabilitado por padrão. Esta revisão de segunda passagem não substitui execução integral independente nem revisão linha a linha por outro profissional.

## Achado de integração corrigido nesta branch

O workflow `.github/workflows/mvp-homologation.yml` aceitava PRs destinadas a `feat/persistent-cache-budget-001` e `docs/research-evidence-001-plan`, mas não a `main`. Isso impediria que a homologação completa fosse acionada automaticamente na PR final para `main`.

Correção aplicada nesta branch: inclusão de `main` no filtro `pull_request.branches`. A execução dessa nova configuração ainda precisa ser confirmada na PR Draft direcionada a `main`.

## Pendências obrigatórias antes do merge

1. Revisão independente por terceiro, com aprovação explícita e resolução dos comentários.
2. CI completa da PR para `main`: Ubuntu e Windows, suíte sem exclusões, integração comercial e integração Research.
3. Verificação do diff completo da cadeia de 29 commits e da base efetiva da PR.
4. Aceite formal do proprietário para a entrega offline.
5. LIVE01 permanece fora do escopo desta PR e requer autorização separada, evidência de elegibilidade/custo/termos e limites da fonte.

## Segurança e limites

Nenhum segredo ou credencial foi adicionado. Nenhuma chamada real de marketplace foi autorizada. Nenhum dado comercial foi promovido por este relatório. Não fechar issues por inferência. Não rebasear ou reescrever a cadeia histórica para ocultar dependências.

## Resultado

A branch pode ser apresentada como **Draft para executar CI no alvo correto e permitir revisão independente**. Não declarar a Research & Evidence 001 integralmente aceita, pronta para produção ou comercialmente ativa até concluir as pendências acima.
