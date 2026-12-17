# Backlog — Distribution Engine

## Implemented and verified in the current vertical slice

- **DE-004 — PARTIAL:** Content Engine quality evaluation, package preview, required affiliate disclosure, channel checks and explicit human review are integrated. Structural evaluation does not independently prove claim truth, media rights or destination eligibility.
- **DE-005 — IMPLEMENTED (manual approval gate):** Content packages require owner approval bound to the package hash and destination. Campaign approval is now bound to a deterministic snapshot of campaign identity, content references, partner set and resolved destinations; export revalidates the snapshot and all source content before producing a ZIP.
- **DE-006 — PARTIAL:** Versioned Store history, export SHA-256 records and human-reported publication records exist. Automated publication, external connector delivery and automated retry/reprocessing remain out of scope.

## Remaining backlog

- **DE-001:** Calendário editorial e status de ativos, com fonte persistente e estados explícitos.
- **DE-002:** Pacotes de publicação por canal com metadados e validações específicas por destino.
- **DE-003:** Conectores via APIs oficiais, permissões mínimas e homologação independente por plataforma.
- **DE-004:** Pré-visualização final por canal e checklist de conformidade com evidências.
- **DE-006:** Auditoria de publicação, falha e reprocessamento manual idempotente, sem presumir publicação bem-sucedida.

## Guardrails

- Publicação automática não faz parte do escopo inicial.
- Exportar um pacote não publica conteúdo nem comprova recebimento, alcance ou venda.
- A aprovação deve ser invalidada se campanha, conteúdo, oferta, produto ou destino mudar.
- Nenhuma integração paga, credencial de plataforma ou ação externa é ativada por esta entrega.
