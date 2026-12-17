# Mercado Livre Trends Adapter — ICS read-only discovery source

**Status:** implemented behind a fail-closed authorization gate; not activated or LIVE-homologated.

## Official source verified

The Mercado Livre developer documentation describes:

- `GET https://api.mercadolibre.com/trends/MLB` for Brazil.
- Optional category path: `/trends/MLB/{CATEGORY_ID}`.
- A maximum of 50 keyword records: first 10 growth, next 20 most wanted, final 20 popular.
- Each result contains `keyword` and a search-results `url`.
- The endpoint requires a Bearer access token in the documented request example.
- The functional permission matrix groups `trends` under Business Metrics.

Official references:
- https://developers.mercadolivre.com.br/pt_br/publicacao-de-produtos/tendencias
- https://developers.mercadolivre.com.br/pt_br/permissoes-funcionais
- https://developers.mercadolivre.com.br/pt_br/publicacao-de-produtos/gestao-de-identidades-e-acessos-oauth-e-tokens

The documentation does **not** make Trends a product catalog or affiliate API. This adapter therefore collects only discovery keywords and their search URLs. It does not infer SKU identity, sales, price, stock, commission, seller or affiliate eligibility.

## Implementation

- `marketplace_trends.py` calls only the fixed official Trends endpoint.
- HTTPS, fixed host, bounded response, no redirects, bounded timeout and strict response validation.
- API result links are restricted to the documented Mercado Livre search host. The documented `#trend` fragment is stripped before the canonical URL enters the signal contract; other fragments are rejected.
- Signals use the existing `market_signal.v1` contract and remain `UNVERIFIED`.
- Persistence requires a separate explicit owner confirmation and never approves/promotes products or publishes content.
- Tests use injected transport fixtures; no live API request is made by CI.

## Activation gates

The connector remains unavailable unless all are true:
1. `Settings.external_enabled=true`.
2. `Settings.mercado_livre_trends_authorized=true` (persisted explicit opt-in; defaults to false).
3. Environment variable `ICS_MERCADO_LIVRE_ACCESS_TOKEN` contains a valid owner-authorized OAuth token.
4. Environment variable `ICS_MERCADO_LIVRE_TRENDS_ZERO_COST_CONFIRMED=1` records verified zero-cost use.
5. The token has the official Business Metrics permission and account/application approval.

No token, OAuth client, account access, paid request, or external call is included in this PR. A current account-specific grant and zero-cost confirmation have not been evidenced; therefore source status remains `BLOCKED_NOT_ACTIVATED`.

## Interpretation boundary

Trend rank is a search/popularity signal only. It is not a sales rank, commission signal or proof of purchase intent. Match a keyword to product candidates only through separate, attributable evidence and the existing scoring/review workflow.
