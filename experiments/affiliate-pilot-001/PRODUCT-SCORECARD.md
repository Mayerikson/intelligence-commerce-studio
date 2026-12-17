# Product Scorecard — Template

Create one record per candidate. Do not select a product based only on views, discount or a high rating.

| Field | Value |
|---|---|
| Product ID | |
| Product / variant | |
| Niche / sub-niche | |
| Marketplace | |
| Listing URL | |
| Seller / reputation | |
| Price (BRL) and capture timestamp | |
| Commission % (official panel) | |
| Estimated commission per approved sale (BRL) | |
| Rating / review count / date | |
| Sales or demand signal (source/date) | |
| Stock / delivery estimate | |
| Return/warranty notes | |
| Media asset and rights source | |
| Faceless demo concept | |
| Main customer problem | |
| Differentiation / content angle | |
| Claim or safety risk | |
| Compatibility / fragility / obsolescence risk | |
| Product score (1–5) | |
| Evidence confidence (high/medium/low) | |
| Decision (reject / hold / shortlist) | |
| Reviewer and review date | |

## Deterministic calculations

Estimated gross commission per approved sale:

product price × commission percentage

Use the eligible price base and rate defined by the actual program. If the panel does not show a rate for the specific product, mark **UNKNOWN**; do not assume a category average.

Expected commission per click cannot be calculated reliably until there are attributed clicks and approved orders. Do not use made-up conversion rates.

## Rejection rules

Reject or hold candidates when:
- seller/listing trust is insufficient;
- commission or eligibility is unknown;
- price/stock changes cannot be checked;
- content rights are unclear;
- product requires unverified safety/health claims;
- compatibility or quality complaints dominate recent reviews;
- the only creative angle depends on pretending to have tested the item.


## Evidence-backed scoring contract (commercial-v1)

The deterministic rubric uses fixed weights: demand 25, affordability 25, commission 15, reputation 15, availability 10 and content potential 10. Each observed criterion must carry a numeric score from 0 to 100, a non-empty source reference, a rationale and a timezone-aware ISO-8601 observation timestamp. Missing criteria remain UNKNOWN; they are never converted to zero or filled from category averages.

- **Coverage** is the sum of observed weights divided by 100.
- **Points** are weighted contributions against the full 100-point rubric. Missing criteria contribute no displayed points but remain null/unknown in the evidence breakdown.
- **Observed score** is normalized over observed weights only and must always be read with coverage.
- An incomplete assessment is always classified as **dados insuficientes**, even if the observed subset has a high score. It cannot be shortlisted as a complete opportunity.
- A complete assessment is classified using the configured thresholds (default: priority 80; trial 65). The score is a curation aid, not a sales or earnings forecast.

This rubric does not establish real demand or profitability by itself. Commission eligibility, price base, stock, seller reputation, rights and audience evidence still require their own current source records and review.

Observation timestamps must include an explicit UTC offset or `Z`. Date-only and timezone-naive values are rejected so evidence chronology is not silently interpreted in the runner's local timezone.
