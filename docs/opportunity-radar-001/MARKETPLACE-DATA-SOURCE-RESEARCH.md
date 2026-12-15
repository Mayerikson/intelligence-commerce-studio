# ICS Marketplace Data-Source Research — Opportunity Radar 001

- **Research input:** owner-provided Perplexity report, `Portfolio Intelligence Research — 2027`, 2026-12-15.
- **Status:** captured for review; source claims are not yet independently verified.
- **Applies to:** ICS only.
- **Implementation status:** none. This is a research and decision-support document.

## 1. Decision context

The Opportunity Radar must distinguish:
- **Verified sales:** sales attributed to the authenticated owner's seller/affiliate account and confirmed by that platform.
- **Demand/popularity signals:** trends, search interest, rankings and reviews.
- **Engagement signals:** views, clicks, ratings and shares.
- **Commercial intent:** an evidence-based combination of demand, price, availability, commission and the ICS's own observed conversion history.

No public marketplace API identified in the supplied report provides total sales for arbitrary third-party products. Do not label search trends, reviews, rankings or views as sales.

The existing ICS scorecard and authorization gates remain authoritative until a separate reviewed decision approves a change.

## 2. Marketplace source matrix — reported claims

The following table preserves claims from the Perplexity report. Every row requires primary-source verification before implementation.

| Source | Reported capability | Reported restriction or dependency | Current ICS decision |
|---|---|---|---|
| Mercado Livre API | Items, catalog, authorized orders and a `/trends` endpoint reportedly returning 50 most-searched products, updated weekly | OAuth and registered application; Bearer token reportedly required for `/trends`; orders only for the owner's seller account | Investigate first; do not activate yet |
| Mercado Livre Afiliados | Affiliate program; attributed sales and approved commissions for the owner's account | Registration/approval; report claims up to 16% depending on eligible product and R$30 minimum payout via Mercado Pago | Verify account-specific terms and commission display |
| Amazon Creators API | Catalog, offers, prices, images and ratings | Report claims active Associates account and 10 qualified sales in the preceding 30 days | Do not depend on this for initial MVP until eligibility is confirmed |
| Shopee Affiliate Open API | Offers, campaigns, commissions, links and attributed orders | Report claims approved affiliate account, App ID and secret; GraphQL | Out of current campaign scope; retain as future source candidate |
| TikTok Shop Affiliate API | Products, collaborations, conversions and attributed orders | Partner approval and market/category availability reportedly vary | Future source candidate; verify Brazil availability |
| Google Trends | Relative search interest and historical series | Report says official API is alpha with limited access | Research-only until official access is confirmed |
| `pytrends` | Unofficial Google Trends access | Report says library is unofficial, last released in 2023 and affected by discontinued endpoints | Do not use as a production dependency |

**Important:** The supplied Perplexity text did not include the official source URLs or captured API responses. Endpoint behavior, product counts, update frequency, commission percentages, payout thresholds, qualification windows, OAuth scopes, GraphQL operations and API availability are not verified by this document.

## 3. Verification checklist for Mercado Livre

Before building or enabling an adapter, obtain and record:

- [ ] Official API documentation URL and access date.
- [ ] Exact `/trends` endpoint path, HTTP method and supported parameters.
- [ ] OAuth flow, token audience, scopes and expiration behavior.
- [ ] Whether an application approval is required and how to obtain it.
- [ ] Whether the endpoint is available to this account and for Brazil.
- [ ] Actual response schema captured from an authorized test.
- [ ] Meaning of each ranking/trend field.
- [ ] Category coverage and pagination behavior, if any.
- [ ] Rate limits and error responses.
- [ ] Terms governing storage, display, caching and commercial use.
- [ ] Whether trends can be lawfully cross-referenced with affiliate-eligible listings.
- [ ] Whether affiliate commissions are available from a separate official account/report.
- [ ] Whether historical snapshots may be retained by ICS.
- [ ] Cost confirmed as R$0 for the proposed usage.

Do not infer a product's sales volume from a trend rank. A trend rank is a popularity/search signal unless official documentation explicitly defines another measure.

## 4. Verification checklist for Amazon

Before considering Creators API integration, record:

- [ ] Current official Creators API documentation and date.
- [ ] Current Associates program eligibility and account status.
- [ ] Whether the reported 10 qualified sales / 30-day requirement remains current and applies to this account.
- [ ] Required account approval, credentials and scopes.
- [ ] Supported catalog, offer, price, image and rating fields.
- [ ] Rate limits and caching/display rules.
- [ ] Commission data availability and source of truth.
- [ ] Free access conditions and any costs.
- [ ] Whether a test can be run without violating program terms.

Until confirmed, Amazon should not be a dependency of the local MVP.

## 5. Other sources and tools to evaluate later

These are candidates from the supplied report, not approved dependencies:

| Candidate | Potential use | Guardrail |
|---|---|---|
| Official Google Trends API | Relative search-interest context | Access reportedly alpha/limited; verify availability |
| Shopee Affiliate Open API | Affiliate offer and account-attributed data | Requires account approval and credentials |
| TikTok Shop Affiliate API | Partnership/product and attributed conversion data | Confirm Brazil availability and partner access |
| Gemini API | Structured extraction/classification | Free tier and limits vary; validate output deterministically |
| OpenRouter free models | Language-model fallback | Report claims 20 RPM and 50 requests/day under free conditions; recheck current limits |
| httpx | Python HTTP client | Candidate library; not a source of truth |
| Pydantic v2 | Data contracts and validation | Candidate library; check current project dependencies first |
| DuckDB + Parquet | Local historical analytics | Not a replacement for transactional Store/Ledger |
| APScheduler | Local scheduled tasks | Not high availability; isolate from Streamlit session lifecycle |
| Telegram Bot API | Operational alerts | Remains disabled until explicit configuration and test |
| Playwright | UI smoke tests | Use only if consistent with current test architecture |

No candidate is approved for installation solely by being listed here.

## 6. Proposed source adapter contract

Any future adapter should expose a typed, provenance-preserving observation rather than directly changing the product's commercial score.

Minimum logical fields:

- `source_id`
- `source_type` (official_api, authorized_manual_import, public_dataset)
- `source_record_id`
- `observed_at` (UTC timestamp)
- `retrieved_at` (UTC timestamp)
- `marketplace`
- `country`
- `category`
- `product_reference` (when supplied by source)
- `signal_type` (search_trend, ranking, price, availability, rating, owner_attributed_order, owner_attributed_commission)
- `value` and `unit`
- `raw_evidence_hash`
- `source_url_or_reference`
- `authorization_context`
- `confidence_or_quality`
- `limitations`

Do not fabricate missing fields. Preserve UNKNOWN. Do not mix a marketplace's seller orders with affiliate-attributed orders or with market-wide demand.

## 7. Scoring proposal — comparison only, not adoption

The Perplexity report proposed the following 0–100 score. This is a candidate for comparison with the existing ICS scorecard, not a replacement.

| Criterion | Weight | Evidence expected |
|---|---:|---|
| Demand | 20 | Official trend, search history or recent reviews |
| Growth | 15 | 4–12 week time series |
| Competition | 15 | Offer count, listing age, seller reputation and price |
| Margin | 20 | Official approved commission |
| Trust | 10 | Ratings, complaints and warranty |
| Content fit | 10 | Demonstrable content potential without false personal claims |
| Logistics | 10 | Stock, delivery and fragility data |

Formula: `Score = 20D + 15G + 15C + 20M + 10T + 10F + 10L`, where each variable is normalized to the interval [0,1].

Additional proposed controls from the report:
- Unknown commission: cap score at 45 and set status to HOLD.
- Fewer than two independent demand sources: cap score at 60.
- Health, safety or compatibility risks: require human review.
- Store evidence coverage and confidence separately from score.
- Do not invent conversion rates.
- Suggested bands: 75–100 shortlist for experiment; 55–74 collect more evidence; 0–54 reject/archive; critical UNKNOWN means do not select.

**Compatibility gate:** the existing ICS scorecard already contains commercial and risk criteria. Before any adoption, map current fields and weights against this proposal, identify overlap/conflict, add regression tests, and obtain explicit owner approval. Do not implement a parallel score.

## 8. Recommended investigation order

1. Verify Mercado Livre official Trends access and account eligibility.
2. Verify whether trend records can be linked to affiliate-eligible listings under current terms.
3. Verify the owner's affiliate commission/reporting data separately.
4. Verify Amazon Creators API eligibility for the owner's actual account.
5. Evaluate Google Trends access only after official access conditions are known.
6. Keep Shopee and TikTok as future candidates unless owner priorities change.

## 9. LIVE01 acceptance gate for a source

A source is not considered operational merely because code or mocks pass. Require:
- official documentation and authorization evidence;
- approved credentials held outside Git;
- successful authorized request in the target market;
- captured response schema and redacted evidence;
- rate-limit and error handling;
- terms/caching/storage review;
- source provenance persisted in ICS;
- no false claim that demand signals are sales;
- owner approval before ongoing calls or publication.

If access is unavailable or not free, keep the source disabled and use an authorized manual import path already supported by ICS. Do not bypass the platform.

## 10. Open questions

- Does the current Mercado Livre account have an approved application and access to `/trends`?
- Does the official affiliate portal provide a usable report/export for attributed orders and commissions?
- Can the same product be reliably matched between trend results and eligible affiliate listings?
- Does the Amazon Associates account currently meet the Creators API eligibility requirement?
- Which data can be stored and displayed under each marketplace's terms?
- Can the target Streamlit Community Cloud and PostgreSQL arrangement satisfy R$0 incremental cost without unacceptable persistence or availability risk?

No answer should be assumed without evidence.
