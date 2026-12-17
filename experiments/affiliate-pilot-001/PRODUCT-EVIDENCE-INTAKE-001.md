# Product Evidence Intake 001

**Status:** owner evidence required  
**Budget:** R$ 0  
**Source of truth:** `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx`  
**Workbook SHA-256:** `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`

## Purpose

Provide one controlled intake record for each of the six original affiliate URLs. The intake preserves source identity and row provenance while separating unknown commercial facts from verified evidence.

## Rules

- Do not resolve or scrape short links automatically.
- Do not infer product identity from the unverified category hint.
- Do not fill price, seller, commission, eligibility, channel rights or media rights from search snippets or similar offers.
- Each fact must have its own attributable evidence record with a source URL and timezone-aware observation timestamp.
- Use `null` for unknown values and keep `record_status: UNRESOLVED`.
- Do not create or promote catalog products until critical evidence is complete and the owner approves.
- A marketplace listing alone does not prove affiliate-program eligibility or permission to reuse media.
- Keep affiliate credentials and personal account data out of this file.

## Six preserved records

| Source ID | Marketplace | Source row | Current status |
|---|---|---:|---|
| ML01 | Mercado Livre | 2 | UNRESOLVED |
| ML02 | Mercado Livre | 3 | UNRESOLVED |
| ML03 | Mercado Livre | 4 | UNRESOLVED |
| ML04 | Mercado Livre | 5 | UNRESOLVED |
| AMZ01 | Amazon | 6 | UNRESOLVED |
| AMZ02 | Amazon | 7 | UNRESOLVED |

## Required evidence per offer

1. Exact product identity and variant, tied to the resolved listing URL.
2. Current price and capture timestamp.
3. Seller/store identity and relevant reputation evidence.
4. Commission rate and its eligible price base from the official affiliate dashboard.
5. Affiliate-program eligibility and allowed destination channels.
6. Media asset provenance and rights for each intended channel.
7. Shipping, returns, quality and marketplace fees where relevant.
8. Demand signal with source and date; do not treat views as attributed sales.

## Acceptance gate

An offer remains blocked if any critical field is unknown, stale, contradictory or supported only by an unattributable source. Evidence intake does not itself approve an offer or authorize content publication.

The machine-readable template is `PRODUCT-EVIDENCE-INTAKE-001.json`. It starts with all six records unresolved and contains no inferred product or commercial values.
