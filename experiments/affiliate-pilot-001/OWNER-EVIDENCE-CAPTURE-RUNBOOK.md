# Legacy Evidence Runbook — WhatsApp Demo Fixtures (Affiliate Pilot 001)

**Status:** archival/regression reference only; NOT the active commercial product intake. The six records below were WhatsApp demo/test fixtures, not a commercial shortlist. No owner action is required to validate them for the pilot.  
**Budget:** R$ 0.  
**Preserved fixture data:** `experiments/affiliate-pilot-001/PRODUCT-EVIDENCE-INTAKE-001.json` (retain unchanged for traceability/regression; do not use as the current shortlist)  
**Original workbook SHA-256:** `d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31`

## 1. Scope and non-goals

This runbook documents the historical evidence contract associated with six WhatsApp test fixtures. Those records are not the commercial shortlist and must not block the 15-day pilot. Preserve the original URLs, rows and workbook hash for regression/traceability; do not spend owner time resolving or validating them as commercial offers. This document does not resolve affiliate short links, access accounts, scrape listings, create products, approve offers, or publish content.

For the real commercial pilot, wait for the owner-approved niche under Issue #6, then create a fresh shortlist under Issue #8. Use `PRODUCT-SCORECARD.md` for each new candidate and capture evidence from the actual marketplace listing and authenticated affiliate dashboard. Never copy the six fixture IDs or infer products from their links.

Keep the original affiliate URL and source row unchanged. Do not infer a product from a category hint, image, similar listing, search result, or URL slug. Do not treat an identity check as commercial clearance.

## 2. Evidence record minimum

Create a separate evidence item for each fact being asserted. Every item must include:

| Field | Requirement |
|---|---|
| `evidence_id` | Stable unique identifier within the intake |
| `field_name` | Exact field supported by this evidence |
| `source_type` | One of the allowed types below |
| `source_url` | Direct official page or document URL; never a guessed redirect |
| `observed_at` | ISO-8601 timestamp with explicit timezone offset |
| `fact` | Narrow factual observation; distinguish displayed data from interpretation |
| `limitation` | What this source does not establish |

Allowed source types in the canonical intake:

- `official_marketplace_listing`
- `official_affiliate_dashboard`
- `official_program_terms`
- `seller_policy_or_profile`
- `rights_holder_permission`

A single source may support more than one fact only when it explicitly shows each fact. Keep separate evidence items and field names so provenance remains auditable.

## 3. Field-by-field capture checklist

For each of ML01, ML02, ML03, ML04, AMZ01 and AMZ02, record:

| Critical field | Preferred evidence | Common limitation |
|---|---|---|
| `product_identity` | Official direct marketplace listing | Short link or search snippet is not identity proof |
| `variant` | Selected variant on the official listing | Listing may contain multiple sizes, colors or bundles |
| `resolved_listing_url` | Direct canonical listing URL captured by the owner | Do not auto-resolve or guess redirects |
| `price_brl` | Current official listing price | Price is time-sensitive; include observation time |
| `seller` | Seller identity on the listing | Marketplace brand is not necessarily the seller |
| `commission_percent` | Owner's official affiliate dashboard | Do not infer from category tables or another product |
| `affiliate_program_eligibility` | Official program dashboard or terms for this offer | Listing availability does not prove commission eligibility |
| `channel_eligibility` | Official program rules for the intended channel | Approval on one channel does not imply approval on another |
| `media_rights` | Rights-holder permission or applicable official program terms | Publicly visible media is not automatically reusable |

Optional commercial checks (seller reputation, shipping, returns, quality, marketplace fees and demand signal) should also retain their own source, date and limitation. Views are attention signals, not attributed sales.

## 4. Capture sequence

1. Open the original marketplace/affiliate account yourself. Do not share credentials, session cookies, recovery codes or identity documents in GitHub.
2. Inspect the original link manually in the official marketplace interface. If the destination is ambiguous, blocked or unavailable, leave identity unresolved.
3. Record the direct listing URL, exact product identity and selected variant. Preserve screenshots or permitted exports outside the public repository if they contain private account data.
4. Capture current price and seller separately, with timezone-aware timestamps.
5. Open the official affiliate dashboard and verify the specific offer's commission and eligibility. Capture the applicable price base and conditions in the limitation text.
6. Check whether the intended social channel is allowed by the program terms. Record the exact channel and any restrictions.
7. Confirm rights for every media asset intended for use. If rights cannot be established, do not use that asset.
8. Enter only observed facts. Keep all unsupported values as `null` or `UNKNOWN`.
9. Submit the evidence for review; do not change catalog status or approve publication as part of evidence capture.

## 5. Freshness and conflict rules

- Price, stock and availability can change; a timestamp is mandatory and old observations must be refreshed before use.
- A later observation does not automatically erase a conflict. Record both sources and mark the conflict for owner review.
- If sources disagree, if a source cannot be attributed, or if the timestamp lacks an explicit timezone, leave the field unresolved.
- Never turn an unknown value into zero, false, or an assumed default.
- Evidence must be current for the decision being made. A past capture is not a guarantee of today's price, commission or eligibility.

## 6. Preserved historical fixture inventory — not an action queue

| Source ID | Marketplace | Workbook row | Identity | Commercial evidence | Owner approval |
|---|---|---:|---|---|---|
| ML01 | Mercado Livre | 2 | Pending | Pending | Not approved |
| ML02 | Mercado Livre | 3 | Pending | Pending | Not approved |
| ML03 | Mercado Livre | 4 | Pending | Pending | Not approved |
| ML04 | Mercado Livre | 5 | Pending | Pending | Not approved |
| AMZ01 | Amazon | 6 | Pending | Pending | Not approved |
| AMZ02 | Amazon | 7 | Pending | Pending | Not approved |

These are historical fixture identifiers and source-row references only. They are not current commercial candidates, are not awaiting owner validation for the pilot, and must not be counted toward the ten-product shortlist.

## 7. Historical approval contract

The following rules describe the original test evidence contract. They do not create a request to validate ML01–ML04 or AMZ01–AMZ02 as real offers.

## 8. Approval gate

An offer remains blocked if any critical field is missing, stale, contradictory, or supported only by an unattributable source. Identity verification alone is insufficient. All critical fields require attributable evidence and explicit owner approval before catalog promotion.

No approval in this runbook authorizes:
- paid infrastructure or subscriptions;
- scraping or automated redirect resolution;
- affiliate account changes;
- purchases or financial transactions;
- public posts, comments or DMs;
- reuse of media without established rights.

## 9. Legacy evidence submission template

This template is retained only for regression/traceability of the historical fixtures. Do not submit new commercial evidence against these six IDs. For new products, use the owner-approved Issue #8 shortlist and the current Product Scorecard.

```yaml
source_id: ML01
evidence:
  - evidence_id: ""
    field_name: ""
    source_type: ""
    source_url: ""
    observed_at: "" # ISO-8601 with explicit offset, e.g. 2026-12-17T10:30:00-03:00
    fact: ""
    limitation: ""
```

Do not use the example timestamp as evidence. Do not commit private account details or credentials.
