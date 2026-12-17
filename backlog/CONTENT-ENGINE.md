# Backlog — Content Engine

- CE-001: Brief com público, problema, objetivo e canal.
- CE-002: Ganchos e ângulos ligados à evidência.
- CE-003: Roteiros curtos com contexto, demonstração, benefícios, prova e CTA.
- CE-004: Conteúdo educativo, curiosidade, comparação, review, tutorial, demonstração, relacionamento e oferta.
- CE-005: Storyboard/cenas e continuidade visual.
- CE-006: Adaptação por plataforma/formato.
- CE-007: Produção em lote com orçamento e concorrência limitados.
- CE-008: Biblioteca de prompts versionada e avaliada.
- CE-009: Evals de factualidade, aderência, sustentação de alegações, originalidade/POV, demonstração/prova, repetição/AI slop e qualidade editorial.
- CE-010: Aprovação humana e histórico de versões.
- CE-011: Briefs POV/UGC/avatar com consentimento e transparência.
- CE-012: Rubrica de conteúdo defensável: ponto de vista específico, demonstração ou evidência original, identidade editorial reconhecível, continuidade de séries e biblioteca de ativos próprios; rejeitar experiência inventada, depoimentos/engajamento fabricados e conteúdo em massa sem valor adicional.

### CE-012 — Critérios de avaliação

- A prova deve ser verificável e proporcional à alegação; não inventar teste, experiência pessoal, avaliação ou resultado.
- Para conteúdo de afiliados, demonstrar uso/benefício quando houver acesso legítimo ao produto; se não houver teste, declarar a limitação e não simular experiência.
- A identidade editorial pode ser faceless, mas deve ter consistência de ponto de vista, linguagem e critérios — não exige personagem artificial.
- Séries e ativos reutilizáveis devem aumentar continuidade e reconhecimento sem repetir templates mecanicamente.
- Visualizações, likes e volume de publicações não substituem cliques atribuídos, vendas aprovadas, margem ou feedback real.

CE foundation and deterministic quality evaluator are merged. CE-012 remains an editorial acceptance rubric, not a substitute for factual review.

### CE-QG-001 — integração da avaliação estrutural

- [x] Persistir o resultado do avaliador junto ao pacote imutável.
- [x] Exibir checks, bloqueios e limitações na interface local.
- [x] Recalcular os quality gates no momento da aprovação; não confiar somente no resultado persistido.
- [x] Bloquear aprovação se evidências, divulgação, referências ou revisão humana falharem.
- [ ] Validar a integração em Linux e Windows no CI.

A avaliação estrutural não confirma veracidade/atualidade da fonte, direitos de mídia, teste de produto nem elegibilidade comercial externa. A aprovação humana continua obrigatória. CE-001–CE-012 permanecem em andamento até a aceitação ponta a ponta.
