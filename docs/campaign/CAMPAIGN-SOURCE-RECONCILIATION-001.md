# Campaign source reconciliation 001

**Reviewed:** 2026-12-17  
**Scope:** Preserve the owner's existing WhatsApp affiliate campaign artifacts without merging conflicting plans or inventing commercial facts.

## Source artifacts and integrity

The original workbook bytes were read from the owner's Library and hashed locally. These hashes identify the exact source files reviewed; they are not hashes of an exported text representation.

| Artifact | Size | SHA-256 | Role |
|---|---:|---|---|
| `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx` | 18,547 bytes | `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31` | Canonical 17-day campaign source |
| `ICS_Plano_Simples_WhatsApp_15-31_Dez_2026.xlsx` | 7,215 bytes | `7b4ade9903bf684e5a169505e1c645b9446693a6184504b1e726bea987bc2009` | Separate simplified schedule |

The canonical workbook has six tabs: `Comece aqui`, `Produtos e links`, `Calendário 17 dias`, `Roteiros e textos`, `Mensagens WhatsApp` and `Resultados`.

The machine-readable audit mirror is [`CAMPAIGN-SOURCE-REGISTER-001.json`](CAMPAIGN-SOURCE-REGISTER-001.json). The workbook remains the canonical source; the JSON is a traceability register, not an alternate runtime importer.

## Six selected affiliate links — preserved, not resolved

| ID | Marketplace | Original URL | Product identity | Price / commission / seller | Status |
|---|---|---|---|---|---|
| ML01 | Mercado Livre | https://meli.la/2Fdj1dD | UNKNOWN | UNKNOWN | UNRESOLVED |
| ML02 | Mercado Livre | https://meli.la/1PTD8JD | UNKNOWN | UNKNOWN | UNRESOLVED |
| ML03 | Mercado Livre | https://meli.la/1ASrpVG | UNKNOWN | UNKNOWN | UNRESOLVED |
| ML04 | Mercado Livre | https://meli.la/1LedRtv | UNKNOWN | UNKNOWN | UNRESOLVED |
| AMZ01 | Amazon | https://link.amazon/B0eb33ksD | UNKNOWN | UNKNOWN | UNRESOLVED |
| AMZ02 | Amazon | https://link.amazon/B09YHpGoX | UNKNOWN | UNKNOWN | UNRESOLVED |

The source workbook contains the category hint `Beleza (confirmar)` for these rows. It is explicitly an unverified hint, not evidence of product category or identity. All six product-name cells, prices, commission rates and seller cells are blank.

A seventh row, `PESQUISA`, points to an Amazon beauty-ranking page. It is a research reference, **not a product offer**, and is excluded from the six selected affiliate links.

No short link was resolved, scraped, guessed or promoted during this reconciliation.

## Schedule reconciliation

- Canonical schedule: exactly 17 planned rows, 2026-12-15 through 2026-12-31.
- The separate simplified workbook contains six main post dates (16, 18, 21, 23, 25 and 28 December) and a 30 December repeat conditional on observed interest.
- These are two different planning artifacts. Do not merge, overwrite or substitute one schedule for the other.
- All 17 canonical schedule rows are marked `Planejado`; all link-check fields are `Pendente`.
- The 17-row Results tab contains a template only. No publication URL, clicks, orders, units or commission result is recorded in the source.

## Implementation decision

- The browser Owner Workspace accepts only the exact original campaign workbook filename and sends it to the existing authenticated `/api/campaign-import` route.
- The server's existing parser and canonical Store persistence path remain the only importer. No second parser, local SQLite dependency or parallel data store is introduced.
- Import is idempotent and preserves the source hash, six source-link records, 17 schedule rows, scripts, partner messages and result template.
- Import does not resolve short links, create catalog products, verify eligibility, or mark posts/clicks/sales as completed.
- Product identity, variant, price, seller, commission, channel eligibility, media rights, clicks, orders and payout remain UNKNOWN until supported by attributable evidence.
- The 17-row table is a plan/source record, not proof of publication or commerce outcomes.

## Evidence required to unblock each offer

For each of the six preserved links, obtain attributable evidence for:
1. Exact product identity and variant.
2. Current listing price and observation timestamp.
3. Seller/store identity.
4. Affiliate commission and account eligibility.
5. Allowed destination channels for the affiliate program.
6. Media assets and rights/permission to use them.

Evidence must be tied to the exact offer, not merely to a marketplace search page, ranking, similar product, or historical candidate. Missing fields remain UNKNOWN.

## Remaining validation

- Hosted OIDC authorization with the dedicated `ics:campaigns:import` scope.
- Import the owner's original workbook into the isolated cloud staging database only after the R$ 0 eligibility and staging gates pass.
- Verify idempotent re-import and persistence after hosted service restart.
- Confirm the Owner Workspace displays exactly the 17 source rows and six unresolved links, with zero catalog promotions.
- Complete the evidence capture above before any product/offer approval or content package promotion.

No external publication, messaging, purchase, provider provisioning, production mutation or paid resource is authorized by this change.


## Row-level provenance audit — 2026-12-17

The raw original XLSX files were re-opened offline and inspected without changing them. The canonical workbook SHA-256 remains `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`; the simplified workbook remains `7b4ade9903bf684e5a169505e1c645b9446693a6184504b1e726bea987bc2009`.

The canonical `Produtos e links` sheet places ML01–AMZ02 on rows 2–7 and the non-product `PESQUISA` reference on row 8. The `Calendário 17 dias` data occupies rows 2–18 (17 rows). The `Resultados` template also occupies rows 2–18 (17 unfilled rows).

The separate `Plano simples` sheet has its own schedule: six main publication rows 6–11 and one conditional repeat row 12. It remains a separate planning artifact and is not merged into the 17-row calendar.

The campaign parser now attaches `source_sheet` and one-based `source_row` to each selected product source and canonical schedule row. Existing records created before this metadata existed remain idempotently readable; a conflicting non-empty source-row value is rejected. The Owner Workspace shows the sheet and row number alongside the workbook hash and source fields.
