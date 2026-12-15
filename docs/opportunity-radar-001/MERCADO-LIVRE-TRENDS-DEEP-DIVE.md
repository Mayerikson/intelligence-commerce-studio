# Mercado Livre Trends Deep Dive — Opportunity Radar

- **Research received:** 2026-12-15
- **Project:** Intelligence Commerce Studio (ICS)
- **Workstream:** Opportunity Radar 001
- **Status:** technical research captured; source authorization and LIVE01 validation remain pending.
- **Scope:** documentation only. This document does not activate an API, create credentials, change backend code, or authorize deployment.

## 1. Executive decision

The supplied research recommends Mercado Livre Trends as the first external demand-signal source for the Opportunity Radar.

The core distinction is:

> Mercado Livre Trends can indicate what people are searching for. It does not prove what people are buying.

The reported endpoint returns 50 keywords per site or category, updated weekly. It does not directly return product IDs, prices, sellers, listings, commissions, revenue or sales. To turn a keyword into a commercial candidate, ICS must separately search active listings, inspect listing/seller evidence and manually validate affiliate eligibility.

Amazon Creators API is recommended as a later source, not an initial dependency, because the supplied study reports an eligibility requirement of 10 qualified sales in the preceding 30 days.

**Implementation direction proposed by the study:** Mercado Livre Trends in read-only mode, weekly collection, conservative request limits, local snapshots and human validation. This is a proposal for implementation planning, not permission to make live calls.

## 2. Evidence status and source limitations

This document records the technical study supplied by the project owner on 2026-12-15. The supplied text describes the endpoints and requirements as confirmed by official documentation, but it did not include the underlying official documentation URLs, page titles, retrieval timestamps or captured responses.

Accordingly:
- Preserve the technical findings as **reported by the supplied study**.
- Before implementation or LIVE01, attach the exact official documentation URLs and access dates, verify the current API contract, and test only with an authorized application and account.
- Treat quotas, legal/commercial usage terms, affiliate eligibility and API availability as subject to current official terms.
- Do not represent this documentation record as an independent live API test.
- No endpoint was called and no credentials were used in preparing this document.

## 3. Mercado Livre Trends — reported API contract

### 3.1 Endpoints and request

| Item | Specification in supplied study |
|---|---|
| Method | GET |
| National endpoint | `https://api.mercadolibre.com/trends/MLB` |
| Category endpoint | `https://api.mercadolivre.com/trends/MLB/{category_id}` |
| Authentication | `Authorization: Bearer $ACCESS_TOKEN` |
| Format | JSON |
| Expected result | Array of 50 objects |
| Refresh cadence | Weekly |
| Brazil site identifier | `MLB` |

The study states that the official route is `/trends/$SITE_ID`, with optional `/{category_id}`.

Example from the supplied study:

```http
GET https://api.mercadolibre.com/trends/MLB
Authorization: Bearer $ACCESS_TOKEN
```

The hostname and route must be checked against the current official documentation before implementation. Do not silently substitute domains or assume both hosts are interchangeable.

### 3.2 Meaning of the 50 results

The study describes three ordered blocks:

| Positions | Reported interpretation | ICS derived label |
|---|---|---|
| 1–10 | Searches with the greatest growth in the previous week | `growth` |
| 11–30 | Searches with the greatest volume in the previous week | `most_wanted` |
| 31–50 | Popular trends comparing the previous week with the week before | `popular` |

The block label is derived by ICS from array position; it is not a field returned by the API. Position 35 must not be compared directly with position 5 as if both represented the same ranking metric.

### 3.3 Response structure

The study reports two documented fields per object:

```json
{
  "keyword": "detector metal",
  "url": "https://lista.mercadolivre.com.br/detector-metal#trend"
}
```

| Field | Type | ICS use |
|---|---|---|
| `keyword` | string | Demand term and query for listing discovery |
| `url` | string | Source provenance and human verification |

The supplied study says the response does not include `item_id`, `price`, `seller_id`, absolute search volume, sales, revenue or a returned category field. Therefore Trends identifies search terms, not products or offers.

## 4. Brazil categories proposed for the initial pilot

The study reports that root categories can be retrieved using:

```http
GET https://api.mercadolibre.com/sites/MLB/categories
```

It lists these category IDs for consideration:

| Category ID | Category | Role in the proposed pilot |
|---|---|---|
| `MLB1574` | Casa, Móveis e Decoração | Initial home/organization focus |
| `MLB5726` | Eletrodomésticos | Initial home/kitchen focus |
| `MLB263532` | Ferramentas | Initial utility focus |
| `MLB1246` | Beleza e Cuidado Pessoal | Comparison niche and existing ICS priority |
| `MLB1051` | Celulares e Telefones | Accessories and utilities |

The project must verify these IDs and their current category names through the official categories endpoint before configuring collection. Do not hard-code the category list as permanently valid.

A national Trends call plus five category calls would mean six calls per weekly collection cycle, based on the supplied study.

## 5. OAuth and least privilege

The study describes a server-side OAuth 2.0 Authorization Code Grant with PKCE:

1. Create an application in Mercado Livre DevCenter.
2. Obtain Client ID and Client Secret.
3. Configure a static HTTPS Redirect URI.
4. Redirect the owner to authorization with `response_type=code`, `client_id`, `redirect_uri`, `state` and PKCE parameters.
5. Receive the authorization code at the registered redirect URI.
6. Exchange the code at `POST https://api.mercadolibre.com/oauth/token`.
7. Use the access token as a Bearer token.
8. Refresh the token before expiration.

Authorization URL shown in the supplied study:

```text
https://auth.mercadolivre.com.br/authorization?response_type=code&client_id=$APP_ID&redirect_uri=$YOUR_URL&code_challenge=$CODE_CHALLENGE&code_challenge_method=$CODE_METHOD
```

The study reports a token response containing `access_token`, `token_type`, `expires_in`, `scope`, `user_id` and `refresh_token`, with an access-token lifetime of six hours.

### Least-privilege requirements

- Prefer read-only access for the Opportunity Radar.
- Do not request `write` unless a separately approved feature demonstrably requires it.
- The study identifies `read` and `offline_access` as the intended scopes.
- Store secrets and tokens outside GitHub.
- Use a protected local secret store or protected environment variables.
- Refresh at least five minutes before expiration, as proposed by the study.
- If refresh fails, stop and require human reauthorization.
- Never log tokens, client secrets, authorization codes or PKCE verifiers.
- The Redirect URI must match the registered value exactly; the supplied study says it must be static HTTPS and must not contain variable query parameters.

The exact current OAuth scopes, PKCE requirements, token lifetime, redirect rules and approval process must be verified from official documentation before implementation.

## 6. Application creation and approval

The supplied study reports that application creation in “Minhas aplicações” requires:
- short name and application name;
- description of intended use;
- HTTPS Redirect URI;
- notification topics when applicable.

It also reports that a newly created application may remain pending validation and that no public approval SLA was found.

Do not promise a specific approval duration. Record the actual application status and date when the owner performs this step.

## 7. Rate limits and collection policy

The study says the official documentation it consulted did not publish one fixed requests-per-minute value for Trends. It identifies `429 local_rate_limited` as a possible response. Third-party figures such as 1,500 requests per minute or 500 per second were not confirmed by a single official source and must not be used to size the ICS integration.

Proposed conservative policy:

| Control | Proposed value |
|---|---|
| Request rate | Maximum 1 request/second |
| Concurrency | 1 |
| Cache | 7 days, national and per category |
| Collection | Weekly, staggered |
| Initial backoff on 429 | 60 seconds |
| Retry count | Maximum 2 retries per call |
| Retry behavior | Exponential backoff with jitter |
| Server hint | Respect `Retry-After`, if present |

Since the study reports weekly Trends refresh, multiple daily calls would add load without an established information benefit.

Treat rate limits as UNKNOWN until official documentation or observed authorized behavior establishes them. The conservative values above are proposed ICS guardrails, not Mercado Livre-published limits.

## 8. Cost, licensing and commercial use

The supplied study reports that Mercado Livre describes its API as free for developers, while its terms impose a limited, personal, revocable, non-sublicensable license intended to improve use of Mercado Livre services.

The study highlights:
- API access must not be resold or sublicensed as a standalone product.
- Mercado Livre may restrict or interrupt access.
- Free access does not imply SLA or permanent endpoint availability.
- Internal use to support the owner's operation is the proposed use case, subject to the current license.

Before activation, legal/terms review must confirm that the intended ICS internal use, retention of snapshots, display of derived recommendations and any commercial activity are permitted. The R$0 budget remains mandatory. If a cost or incompatible term appears, keep the integration disabled.

## 9. Enriching keywords with active listings

Trends returns a keyword. The supplied study proposes using the public item-search API to discover active listings:

```http
GET https://api.mercadolibre.com/sites/MLB/search?q={keyword}
Authorization: Bearer $ACCESS_TOKEN
```

The study reports that the search response can provide:
- item ID;
- title;
- price;
- category ID;
- seller ID;
- available quantity;
- sold quantity;
- permalink.

Seller reputation can be queried using `/users/{seller_id}`.

### Interpretation constraints

- `sold_quantity` is reported as units sold for that listing, not total marketplace sales.
- It must not be presented as total demand, market share or total product sales.
- Seller reputation is an evidence field, not a guarantee of affiliate commission.
- Listing availability and price are time-sensitive snapshots.
- The study proposes filtering to active, new listings with available prices.
- It suggests prioritizing sellers with yellow or green reputation because the affiliate program may permit links to those listings. This eligibility rule must be verified against current official affiliate rules.
- Affiliate eligibility and commission must remain UNKNOWN until checked in the owner's official affiliate panel or other authorized source.

### Proposed keyword-to-offer workflow

1. Collect the keyword and source URL from Trends.
2. Normalize the keyword and remove noise without discarding the original.
3. Search active listings using the official item-search endpoint.
4. Capture listing fields and timestamp.
5. Retrieve seller reputation where permitted.
6. Filter and rank candidates for human review.
7. Check affiliate eligibility in the official affiliate interface.
8. Generate the affiliate link manually unless an official permitted API is confirmed.
9. Record link, product, seller, date, source evidence and approving operator.

The link-generation step remains manual or semi-assisted. The supplied study did not confirm an official affiliate-link generation API.

### Facts versus hypotheses

| Statement | Classification in the supplied study |
|---|---|
| Trends returns 50 weekly keywords | Documented fact reported by the study |
| Trends does not return product, price or seller fields | Documented by the reported response schema |
| Active listings can be searched by keyword | Documented API capability reported by the study |
| Seller reputation can be retrieved | Documented API capability reported by the study |
| Keyword-to-listing matching creates a valid commercial opportunity | Hypothesis; validate through clicks and approved sales |
| `sold_quantity` represents total marketplace sales | False |
| ICS can automatically generate affiliate links using an official API | Not confirmed |
| Yellow/green seller reputation guarantees commission | False; at most a potential eligibility signal subject to program rules |

## 10. Proposed Python request examples

The study supplies these minimal examples, assuming a valid token has already been obtained. They are design references only and have not been executed.

```python
import httpx

BASE_URL = "https://api.mercadolibre.com"

def fetch_trends(
    access_token: str,
    site_id: str = "MLB",
    category_id: str | None = None,
):
    url = f"{BASE_URL}/trends/{site_id}"
    if category_id:
        url = f"{url}/{category_id}"

    response = httpx.get(
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()


def search_listings(
    access_token: str,
    query: str,
    limit: int = 20,
):
    response = httpx.get(
        f"{BASE_URL}/sites/MLB/search",
        params={"q": query, "limit": limit},
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()
```

The parser must validate the response schema and fail closed on unexpected data. It must not assume every returned trend belongs to the same analytical block.

## 11. Proposed ICS data contracts

The supplied study proposes three core records.

### 11.1 TrendSnapshot

```json
{
  "snapshot_id": "uuid",
  "source": "mercadolivre_trends",
  "site_id": "MLB",
  "category_id": "MLB1574",
  "collected_at": "2026-12-15T12:00:00Z",
  "source_updated_at": null,
  "request_url": "https://api.mercadolibre.com/trends/MLB/MLB1574",
  "http_status": 200,
  "content_hash": "sha256",
  "items": []
}
```

### 11.2 TrendItem

```json
{
  "position": 1,
  "trend_block": "growth",
  "keyword": "detector metal",
  "search_url": "https://lista.mercadolivre.com.br/detector-metal#trend",
  "normalized_keyword": "detector metal",
  "provenance": "mercadolivre_trends"
}
```

The block is derived from position:
- 1–10: `growth`;
- 11–30: `most_wanted`;
- 31–50: `popular`.

### 11.3 ListingEvidence

```json
{
  "item_id": "MLB123456789",
  "title": "Detector de Metal",
  "price_brl": 299.90,
  "currency_id": "BRL",
  "category_id": "MLB...",
  "seller_id": 123456,
  "seller_reputation": "green",
  "available_quantity": 12,
  "sold_quantity": 34,
  "permalink": "https://...",
  "captured_at": "2026-12-15T12:05:00Z",
  "evidence_confidence": "medium"
}
```

### 11.4 OpportunityCandidate

```json
{
  "candidate_id": "uuid",
  "trend_snapshot_id": "uuid",
  "keyword": "detector metal",
  "listing_ids": ["MLB123456789"],
  "score": 72,
  "score_coverage": 0.78,
  "score_status": "HOLD",
  "commission_status": "UNKNOWN",
  "affiliate_eligibility": "manual_review",
  "human_decision": null,
  "created_at": "2026-12-15T12:10:00Z"
}
```

These are proposed logical contracts, not approved database migrations. The actual schema must be mapped to existing ICS models and persistence before any implementation. Do not introduce a parallel score or duplicate catalog.

**Critical invariant:** `commission_status` remains `UNKNOWN` until an official commission rate is obtained from the owner's authorized affiliate panel or another approved source.

## 12. Error handling

The supplied study proposes the following behavior:

| Response/error | Proposed ICS behavior |
|---|---|
| 400 | Do not retry; record safe diagnostic details and correct request |
| 401 | Attempt token refresh once; if it fails, stop and require reauthorization |
| 403 | Stop; record permission/access failure and review scopes |
| 404 | Mark category/resource invalid |
| 429 | Exponential backoff with jitter; pause collection |
| 500–599 | Up to 2 retries, then fail |
| Timeout | Bounded retry for idempotent request |
| Invalid JSON/schema | Fail closed and quarantine snapshot |

Never convert an API failure into an empty trend list. A failed collection must be recorded as `FAILED`, not as zero trends.

Do not log authorization headers, access tokens, refresh tokens, client secrets or personally identifying account details.

## 13. Cache and provenance

Proposed cache policy:
- national Trends cache: 7 days;
- per-category cache: 7 days;
- collection staggered through the week;
- maximum 1 request/second and concurrency 1;
- initial 429 backoff of 60 seconds;
- maximum 2 retries.

Every persisted observation should include:
- source identifier;
- exact request URL;
- collection timestamp;
- HTTP status;
- raw-content SHA-256;
- parser version;
- site and category;
- distinction between raw and derived fields;
- original source keyword and URL.

No ICS report may present a keyword without a link to the snapshot from which it originated.

Snapshots must be durable across restart and must not overwrite earlier evidence. Retention and caching must comply with current API terms.

## 14. Amazon Creators API — separate evaluation

The supplied study reports that Amazon Creators API access requires:
1. enrollment in Amazon Associates for the destination marketplace;
2. at least 10 qualified sales in the preceding 30 days;
3. API access registration in Associates Central and generated credentials.

It describes:
- `SearchItems`: up to 10 items per request;
- `GetItems`: up to 10 ASINs per request;
- `OffersV2`: price, availability and condition, with one-hour offer cache recommended;
- `BrowseNodeInfo`: category/navigation information, with one-hour cache recommended.

The study says the API supplies catalog and offer data, not third-party sales reports. It reports an initial quota of 1 TPS and 8,640 requests/day, with later quota tied to shipped-item revenue and possible temporary access loss if sales requirements are not maintained.

These requirements and quotas must be rechecked against current official Amazon documentation and the owner's account. They are not independently verified by this document.

### Recommendation

| Criterion | Study assessment |
|---|---|
| Viability for a new affiliate operation | Low |
| Direct cost | Low, conditional on program |
| Entry barrier | High: reported 10 qualified sales / 30 days |
| Catalog/offer data quality | High |
| Recommended phase | Phase 2, after the ICS has sales history |
| Dependency in initial MVP | None |

Do not make Amazon Creators API a dependency of the first local MVP. This does not prevent manual Amazon affiliate operations or manual product imports where already authorized.

## 15. LIVE01 acceptance criteria

The integration is not homologated merely because mocks or offline tests pass.

The supplied study proposes these criteria:
- Four consecutive weekly collections complete for MLB and at least two categories.
- Each valid response contains exactly 50 objects, each with `keyword` and `url`.
- Block classification is correct: 10 growth, 20 most wanted, 20 popular.
- Token refresh works for 30 days without manual intervention.
- No unhandled 401, 403 or 429 remains in logs.
- Every snapshot has hash, timestamp and source URL.
- Listing search returns results for at least 80% of tested keywords.
- Seller reputation is retrieved for at least 95% of selected listings.
- Ten affiliate links are generated manually and recorded with product, seller and date.
- No revenue is declared before approved and paid commission exists.

These are proposed project acceptance thresholds. They must be reviewed against actual API terms, operational cadence and the scope of the first MVP before being adopted as binding acceptance criteria.

## 16. Suspension/rejection criteria

Suspend the source if:
- the endpoint repeatedly stops returning the expected 50 items;
- the JSON contract changes without safe parser handling;
- access is blocked due to misuse;
- manual affiliate-link generation becomes the primary bottleneck;
- human operating cost exceeds the commercial benefit;
- API terms or account eligibility no longer support the use case;
- a nonzero cost is introduced or cannot be ruled out.

## 17. Final decision proposed by the study

| Question | Study conclusion |
|---|---|
| Can Mercado Livre Trends feed Opportunity Radar? | Yes, as a demand signal |
| Does it provide actual sales? | No |
| Does it directly provide products, prices or sellers? | No |
| Can it be enriched with active listings? | Yes, through official item search |
| Can affiliate links be generated automatically? | Not confirmed; treat as manual |
| Is the cost compatible with R$0? | Reported as yes within API terms; verify before activation |
| Should Amazon be the first source? | No, due to reported 10-sales/30-day eligibility barrier |
| Should integration begin now? | The study recommends read-only weekly collection with human validation |

The final operating rule is:

> Treat each keyword as a demand hypothesis and each listing as a candidate for validation. Never treat either as a verified sale.

## 18. Open verification tasks

- [ ] Attach exact official Mercado Livre Trends documentation URL and access date.
- [ ] Verify the national and category endpoint hostnames and paths.
- [ ] Verify response shape, ordering and weekly refresh behavior.
- [ ] Verify the category IDs against the current MLB category endpoint.
- [ ] Verify OAuth, PKCE, scopes, redirect requirements and token lifetime.
- [ ] Verify current API license and whether the intended internal commercial use is permitted.
- [ ] Verify current rate-limit behavior and any `Retry-After` semantics.
- [ ] Verify item-search fields and seller reputation access.
- [ ] Verify affiliate seller eligibility and commission rules in the owner's account.
- [ ] Confirm whether any official affiliate-link API exists; otherwise keep link creation manual.
- [ ] Recheck Amazon Creators API eligibility and quotas against current official documentation.
- [ ] Map the proposed contracts to the existing ICS backend before designing migrations.
- [ ] Obtain explicit owner approval before live API calls, credential setup or external activation.

## 19. Governance and non-authorization

This document is a technical research artifact only.

It does not authorize:
- API credentials or live API calls;
- new scopes or permission expansion;
- scraping or bypassing platform controls;
- paid services or nonzero spending;
- automatic affiliate-link generation;
- automatic publishing or purchasing;
- Telegram activation;
- schema migrations or changes to existing quotas, ledger, cache or authorization gates;
- changes to the existing ICS scorecard;
- deployment or merge.

Any implementation must occur in a separate reviewed PR, preserve the current backend and gate-hardening controls, and report offline tests, CI, native platform checks and LIVE01 independently.
