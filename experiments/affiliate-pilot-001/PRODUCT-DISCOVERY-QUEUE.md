# Affiliate Pilot 001 — product discovery queue (2026-12-22)

**Purpose:** seed a manual, public-surface discovery pass for Issue #8. This is NOT a vetted SKU shortlist, endorsement, commission check or niche decision.
**Budget:** R$ 0. No paid tools, product purchase, login automation, scraping or account-control circumvention.
**Source snapshot:** Mercado Livre trend categories and top searches surfaced via a December 2026 public digest that attributes its monthly read to the marketplace's public API; TikTok Shop's first-year official Brazil category list; November 2026 JoomPulse marketplace digest. These are discovery signals only.

## Discovery seeds — 30 query themes

### Home / Kitchen / Organization (10)

| # | Search seed | Why inspect | Initial guardrail |
|---:|---|---|---|
| 1 | Organizador de cozinha multiuso | Demonstrable before/after utility | Check dimensions, materials and seller |
| 2 | Potes herméticos para mantimentos | Repeatable organization demonstrations | Check seal, capacity and breakage returns |
| 3 | Organizador ajustável de panelas | Clear visual demonstration | Check stability, material and assembly |
| 4 | Escorredor de pratos dobrável | Space-saving demonstration | Check installation and weight limits |
| 5 | Cesto organizador de lavanderia | Simple practical use case | Check dimensions and shipping |
| 6 | Espelho com LED | Strong visual demonstration; current trend signal | Electrical safety, certification and warranty |
| 7 | Mini ventilador portátil | Seasonal Brazil summer signal | Battery, safety, noise and return rate |
| 8 | Garrafa térmica | TikTok Shop reported category bestseller | Capacity, insulation evidence and leakage |
| 9 | Panelas e frigideiras | TikTok Shop reported category bestseller | Coating claims, compatibility and safety |
| 10 | Lençóis e fronhas | TikTok Shop reported category bestseller | Fabric composition, sizes and return risk |

### Beauty / Personal Care (10)

| # | Search seed | Why inspect | Initial guardrail |
|---:|---|---|---|
| 11 | Body splash | TikTok Shop reported category bestseller; seasonal gift demand | Authenticity, seller and fragrance claims |
| 12 | Perfume masculino | Marketplace trend signal | Authenticity, origin and seller reputation |
| 13 | Kit presente de beleza | Seasonal gift demand | Exact contents, expiry and seller |
| 14 | Escova secadora 5 em 1 | Current third-party TikTok Shop sales estimate | Electrical safety, warranty and realistic claims |
| 15 | Escova modeladora de cabelo | Current third-party TikTok Shop sales estimate | Heat safety, voltage and warranty |
| 16 | Kit shampoo e condicionador | Reported platform demand | Authenticity, expiry and cosmetic claims |
| 17 | Máscara para cílios | Reported marketplace/platform category signal | Ingredient/expiry and no efficacy overclaim |
| 18 | Pincéis de maquiagem | Mercado Livre beauty trend query signal | Set contents, material and hygiene |
| 19 | Spray fixador de maquiagem | Third-party TikTok Shop trend signal | Ingredient and claims review |
| 20 | Necessaire organizadora | Mercado Livre beauty trend query signal | Dimensions, compartments and material |

### Simple Technology Accessories (10)

| # | Search seed | Why inspect | Initial guardrail |
|---:|---|---|---|
| 21 | Adaptador Bluetooth | Mercado Livre phone/electronics trend signal | Compatibility and certification |
| 22 | Suporte/organizador de mesa | Mercado Livre electronics trend query signal | Dimensions, stability and material |
| 23 | Cabo USB-C multifuncional | Third-party TikTok Shop trend signal | Power/data specs, safety and compatibility |
| 24 | Película e capa para celular | TikTok Shop reported category bestseller | Exact model fit and material |
| 25 | Fones de ouvido | TikTok Shop reported category bestseller | Battery, sound claims and seller authenticity |
| 26 | Smartwatch básico | TikTok Shop reported category bestseller | App compatibility, battery and health-claim restrictions |
| 27 | Painel de LED | Mercado Livre electronics trend query signal | Electrical safety, brightness specs and warranty |
| 28 | DisplayPort cable | Mercado Livre electronics trend query signal | Version, bandwidth and device compatibility |
| 29 | Organizador de cabos | Generic utility/accessory discovery | Material, dimensions and differentiation |
| 30 | Hub USB | Accessory discovery seed | Ports, power delivery, compatibility and warranty |

## Capture template — one row per actual listing

| Field | Required value |
|---|---|
| Candidate ID | Unique local identifier |
| Niche / seed | One of the three categories and query seed |
| Marketplace / listing URL / SKU ID | Exact public listing; preserve capture date |
| Product / brand / seller | Exact visible listing information |
| Price / shipping / availability | BRL and observation date |
| Rating / review count | Exact visible values; unknown if absent |
| Native demand signal | Exact marketplace signal, metric, window and source |
| Commission rate / qualified base | Owner-account verified; otherwise UNKNOWN |
| Attribution / cancellation / payout | Exact program terms; otherwise UNKNOWN |
| Asset rights / content permission | Confirmed, denied or UNKNOWN |
| Risk notes | Authenticity, safety, compatibility, claims, returns |
| Evidence source and capture date | URL plus dated evidence reference |
| Status | DISCOVERED / VERIFY / REJECTED / OWNER-APPROVED |

## Selection rules

1. Capture 10–20 actual listings per niche from permitted visible marketplace surfaces; the 30 seeds above are queries, not 30 products.
2. Preserve the exact listing URL and seller. Do not merge duplicate SKUs or seller variants without recording the distinction.
3. Do not infer affiliate commission from a public headline rate. Owner-account SKU evidence is mandatory for commission scoring.
4. Do not score an item based on views, ratings or popularity alone. Record metric definitions and dates.
5. Exclude counterfeit/unclear-origin goods, unsafe electrical products, unsupported health/beauty efficacy claims and listings without enough information to verify basic suitability.
6. No niche is selected by this document. The owner must approve the niche and eligible affiliate program before content or publishing work.

## Current source references

- [Mercado Livre December 2026 trend queries](https://emori.com.br/tendencias-mercado-livre), secondary publication attributing monthly trend read to public marketplace API; snapshot 2026-12-02.
- [Mercado Livre December 2026 best sellers](https://emori.com.br/mais-vendidos-mercado-livre), secondary publication attributing listings to public marketplace API; snapshot 2026-12-02.
- [TikTok Newsroom — first year of TikTok Shop Brazil](https://newsroom.tiktok.com/tiktok-shop-cresce-102-vezes-em-seu-primeiro-ano-no-brasil?lang=pt-BR), official platform category list, 2026-06-04.
- [JoomPulse — Brazil Marketplace Digest, November 2026](https://about.joom.com/api/public/blog-page/joompulse-digest-november-2026), third-party marketplace analytics, published 2026-12-16.
- [TokConnect — TikTok Shop Brazil best sellers](https://tokconnect.com/pt/tiktok-shop-brasil/produtos-mais-vendidos/), third-party estimates; not official platform reporting. Use only as a discovery hint, never as audited GMV.

**Next gate:** collect dated listing evidence, verify account-specific commissions and seller/asset eligibility, then apply `NICHE-SCORECARD-METHOD.md`. Until then all criterion scores remain UNKNOWN.