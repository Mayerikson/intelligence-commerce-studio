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

CE foundation implementation: deterministic evidence-first package builder and deterministic structural evaluator are merged. The current integration slice persists the evaluator result and a digest alongside each versioned package, displays status/checks/blockers/warnings in the cloud Owner Workspace, and rejects approval when the evaluation is missing, altered or blocked. The evaluator does not independently verify source truth, freshness, media rights or destination eligibility; those remain explicit human/provider gates.

CE-009 deterministic structural evaluation — storyboard integrity slice: IMPLEMENTED in the active branch. In addition to evidence presence and script traceability, the evaluator now requires every evidence item to be linked to a storyboard scene where its fact and source appear together; source limitations must remain visible in both the script and a scene voice-over; scene order must be contiguous; every scene must have visual direction, voice-over and on-screen text; required copy sections and hooks must be present. Voice-over word count is compared with a configurable brief duration using a rough 150-words/minute estimate. An overrun is a WARNING, not a factuality or release PASS/FAIL. The Streamlit package view exposes the same checks, blockers and warnings. These checks are deterministic structure/traceability tests only; they do not detect lies, verify freshness/rights, establish originality, or replace owner review. Exact-head CI is required before this branch can be accepted.

CE-012 editorial review gate (v1): IMPLEMENTED as an owner-attested approval contract. A new Content Engine package approval records a specific point of view, original value beyond the listing, editorial identity, series/standalone context, demonstration basis (owner-tested with a reference, source-only, or no product demonstration), and a note describing proof/limitations. Eight explicit attestations cover POV, originality, identity, continuity, proportional evidence, no invented experience, no fabricated social proof and no mass-template output. The normalized review is bound into the approval hash and revalidated before export. The cloud Owner Workspace and local Streamlit homologation form collect the same fields. Historical approvals without CE-012 remain compatible and are not silently rewritten. This is an auditable human attestation, not an automated truth/originality detector; false attestations remain a human-governance risk.



### CE-013 — Narration request preflight (IMPLEMENTED; no TTS provider)

A provider-neutral, idempotent narration request can now be prepared only from a currently approved Content Engine package. It binds the package ID/version, store revision, content hash, human approval hash, exact destination, ordered scene voice-over text and text SHA-256. The preflight is revalidated against the current approved package before any future provider call; package/offer/PI staleness or request tampering invalidates it. The request explicitly records `PREPARED_PROVIDER_UNSELECTED` and `NOT_GENERATED`; no model, voice, audio, API, or artifact storage is activated. Remaining gates: approve a voice/provider, define a compliant runtime, synthesize exact approved text, validate WAV metadata/hash, persist audio durably, and obtain separate human listening approval.

CE-001–CE-012 end-to-end acceptance remains BACKLOG until the integrated flow is validated on Linux/Windows/PostgreSQL and against authorized real campaign records. Real source identity, freshness, media rights and destination eligibility are still provider/owner gates; no real campaign facts are inferred.
