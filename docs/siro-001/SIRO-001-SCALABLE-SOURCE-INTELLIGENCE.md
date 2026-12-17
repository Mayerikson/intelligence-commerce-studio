# SIRO-001 — Source Intelligence & Resource Optimization
## Scalable multi-source opportunity radar and source-economics benchmark

**Status:** FUTURE / POST-MVP / P2.  
**Owner decision recorded:** 2026-12-17.  
**Parent:** ICS Opportunity Radar / existing Product Intelligence and Market Intelligence.  
**Current delivery boundary:** ICS-AFFILIATE-001 remains P0; this document expands the post-MVP architecture only. It does not reprioritize or extend the active 15-day delivery.

## 1. Executive decision

SIRO is the scalable source-intelligence layer for the existing ICS Opportunity Radar. It continuously discovers candidate signals across commerce, search, social and international ecosystems; evaluates source quality and economics; schedules collection according to freshness, expected information gain and available quota; and sends normalized evidence into the existing Research, Evidence, Market Signals and Product Intelligence contracts.

SIRO is not a second product catalog, research engine, scoring engine or autonomous product approver. It extends the current system by composing existing components.

The operating policy is **free-tier-first, quota-safe, economically rational and owner-governed**:
- Prefer official free access, permitted public feeds, owner-authorized exports and manual evidence capture.
- Never exceed a provider's published or account-specific free quota, internal safety ceiling, rate limit, concurrency limit or terms.
- Unknown, stale or unverifiable quotas/prices/permissions are treated as unavailable; do not probe by making speculative calls.
- Paid sources may be researched and benchmarked as candidates, but are not activated or purchased under the current R$0 incremental budget.
- A paid source can be proposed for a later investment only when measured evidence shows that its incremental commercial contribution is likely to exceed its full cost by a defensible margin, and the owner separately approves the budget and activation.
- No automatic paid fallback, trial-to-paid conversion, credit-card use, account/key rotation, scraping, proxy evasion or access-control circumvention.

## 2. Outcomes and non-goals

### Outcomes
1. Discover products, categories, needs and emerging opportunities from multiple independent sources.
2. Distinguish attention, search interest, marketplace demand, sales evidence, affiliate eligibility and realized commissions.
3. Measure technical source reliability separately from commercial usefulness.
4. Preserve a history of calls, evidence, costs, quotas, hypotheses, recommendations and outcomes.
5. Spend free quotas deliberately through cache, deduplication, staggered refresh, checkpoints and adaptive scheduling.
6. Compare Brazil with international discovery markets (including China and India) without treating foreign popularity as proof of Brazilian demand.
7. Recommend a small, explainable candidate set for owner review; never approve or publish autonomously.

### Non-goals
- Replacing existing Product Intelligence, Market Intelligence, Research/Evidence, scoring, approval or Commerce Intelligence.
- Integrating every source in the inventory.
- Building a generic social scraper or bypassing platform restrictions.
- Treating views, likes, search interest, “best seller” labels or foreign trends as sales or commission facts.
- Activating paid services during the current R$0 budget period.

## 3. Logical architecture

```text
Official / permitted sources
  ├─ Marketplaces & affiliate surfaces
  ├─ Search & trend signals
  ├─ Social / creator ecosystems
  ├─ News, RSS and public research
  └─ International discovery (China / India / other markets)
          |
          v
Source Registry + SourceGrant / Terms & Quota Policy
          |
          v
Adaptive Scheduler -> Quota Reservation -> Connector Adapter
          |                                |
          |                                v
          |                       Raw observation + provenance
          |                                |
          v                                v
Call history / cache / dedup / checkpoint / retry ledger
                                           |
                                           v
Evidence normalization + entity resolution + source correlation
                                           |
                         Source Benchmark (technical + utility + economics)
                                           |
                                           v
Existing Research / Evidence / Market Signals contracts
                                           |
                                           v
Existing Product Intelligence + deterministic scoring
                                           |
                                           v
Explainable recommendation -> owner review / approval
                                           |
                                           v
Measured pilot outcomes -> source benchmark feedback loop
```

Connectors are replaceable adapters. SIRO stores source observations and provenance, not a parallel canonical product catalog. Product identity, offer identity, affiliate link, commission, sales and approval remain in their existing domain contracts.

## 4. Source Registry

Each candidate source has a versioned registry record:

- Stable source ID, provider, product/API/feed and adapter version.
- Geography, language, platform, category coverage and target use case.
- Official access path, terms URL/version, allowed fields, retention/cache/display restrictions.
- Access classification: `OFFICIAL_FREE`, `OFFICIAL_QUOTA_LIMITED`, `PAID`, `APPROVAL_REQUIRED`, `MANUAL_EXPORT_ONLY`, `UNAVAILABLE` or `PROHIBITED`.
- Account/app eligibility, authentication type and required scopes (never credential values).
- Published quota dimensions: requests/day/month, RPM, tokens, concurrency, reset window and account-specific limits.
- Price model, overage behavior, trial behavior and billing risk.
- Internal safety ceiling, quota reserve and owner authorization state.
- Refresh cadence, freshness window, expected latency and last verified timestamp.
- Known bias, coverage gaps, failure modes and data-quality limitations.
- Status: `CANDIDATE`, `DOC_VERIFIED`, `AUTHORIZED`, `LIVE`, `DEGRADED`, `BLOCKED`, `RETIRED`.

Documentation review is not account authorization. An API existing is not proof that this account can use it, that the required fields are available, or that the plan is free.

## 5. Source Benchmark

Benchmark at least three separate dimensions. Do not collapse them into a single opaque reputation number.

### 5.1 Technical reliability
- Availability/success rate, latency and rate-limit/error frequency.
- Schema stability and parsing success.
- Freshness and update delay.
- Completeness, missingness, duplicate rate and entity-match confidence.
- Reproducibility and traceability of observations.

### 5.2 Evidence quality and coverage
- Country, language, category and audience coverage.
- Directness of evidence (official transaction/offer data versus search or social proxy).
- Independent corroboration and contradiction rate.
- Bias, representativeness and known blind spots.
- Provenance completeness and validity period.

### 5.3 Commercial utility and economics
- Useful signals per 100 calls and per unit of quota.
- Fraction of signals that survive human review and product eligibility checks.
- Fraction of recommended products that become approved candidates.
- Measured downstream outcomes after publication: attributable clicks, orders, approved orders, cancellations, paid commissions and net contribution.
- Cost per useful verified signal and cost per approved candidate.
- Incremental contribution attributable to the source versus the existing free-source baseline.

Technical reliability is not commercial predictive value. Correlation is not causation. A source with high availability but no incremental useful signals should not receive priority.

### 5.4 Confidence and minimum evidence
Every benchmark result records observation window, sample count, category/market, source version, confidence/uncertainty and missing dimensions. Small samples remain `PROVISIONAL`. A source is not promoted solely because a provider advertises popularity or because one product performed well.

## 6. Free-tier-first and hard quota policy

1. Verify current provider terms and the actual account plan before activation.
2. Set internal limits strictly below the verified provider limit, with configurable reserve for operational uncertainty.
3. Reserve quota atomically before every request; reconcile actual usage after response.
4. Apply idempotency, bounded retries with jitter, backoff, cache, request coalescing and deduplication.
5. Use provider reset windows and timezone-aware accounting; never assume reset semantics.
6. Stop dispatch when quota is exhausted, unknown, stale, or the provider responds with a rate limit or billing signal.
7. Use only an explicitly approved free alternative that satisfies the task, data policy and evidence requirements. No silent provider substitution that changes evidence meaning.
8. If no safe free route remains, queue/defer the job or use a clearly labelled manual/local workflow.
9. Never exceed free limits by creating extra accounts, rotating keys, proxies, multiple identities or parallel credentials.
10. Expose quota headroom, reservations, blocked jobs, resets and source status to the owner.

Free-tier limits are operational ceilings, not targets to consume. The scheduler may intentionally leave quota unused.

## 7. Paid-source investment gate

Paid sources are allowed in the **benchmark and business-case registry** as candidates; this is not permission to subscribe, start a trial, add a payment method, make a billable call or enable a paid connector.

A paid source may be proposed for later activation only when all conditions are met:

1. A free-source baseline exists for the same use case and observation window.
2. An experiment demonstrates incremental value that cannot reasonably be obtained from existing free or manual sources.
3. The source improves useful verified signals, approved-candidate quality, or measured commercial outcomes—not merely call volume, views or raw leads.
4. Full cost is known: subscription/API usage, overages, currency/tax, required infrastructure, operational labor and switching/exit costs.
5. Incremental contribution is estimated using attributed, approved/paid outcomes and net of cancellations/returns and variable costs; uncertain attribution is not counted as realized contribution.
6. The conservative scenario shows positive net incremental contribution after full source cost, with an owner-approved safety margin and payback period.
7. Sample size, confidence interval, assumptions, sensitivity and downside scenario are disclosed. If evidence is insufficient, status remains `BUSINESS_CASE_INSUFFICIENT`.
8. The owner explicitly approves a budget ceiling, provider, purpose, term, account and activation window in a separate decision.

Decision formula:

`Incremental Net Value = Incremental Attributable Contribution - Total Incremental Source Cost`

`Incremental ROI = Incremental Net Value / Total Incremental Source Cost`

Do not use gross sales, gross commission estimates, impressions, views or unapproved orders as contribution. If a defensible free baseline or attribution is missing, the paid-source case remains UNKNOWN. Even a positive business case does not override the current R$0 budget; it only supports a future owner decision.

Paid services never become automatic fallbacks when a free quota is exhausted.

## 8. Adaptive, staggered collection

The scheduler selects jobs using:
- Expected information gain for an active approved hypothesis.
- Source freshness and natural update cadence.
- Historical technical reliability and commercial utility.
- Category/market coverage gaps and independent corroboration needs.
- Remaining verified quota and safety reserve.
- Cost class and owner-approved priority.

Initial cadence is a proposal to validate, not a promise of provider refresh rates:

| Source family | Initial cadence | Reason |
|---|---|---|
| Marketplace trends / bestseller rankings | Weekly | Many rankings are periodic; avoid unnecessary polling |
| Google Trends / search signals | Weekly | Compare consistent windows and avoid noisy daily repetition |
| Social trend discovery | Exploratory batches, then weekly only where useful | High volume and platform-specific restrictions |
| China / India discovery | Fortnightly | Hypothesis generation, not local demand proof |
| News / public RSS | Daily only for approved, high-value topics; otherwise weekly | Respect feed cadence and avoid duplicate events |
| Manual owner exports | On owner submission | No automated portal access |

A source's official cadence, quota or terms always overrides this suggested schedule. Scheduler checkpoints make each batch resumable and idempotent. Refresh only when the expected information gain justifies the quota.

## 9. Source universe to audit (15–20 candidates; not integrations approved)

### Brazil and global commerce
- Mercado Livre Trends and permitted catalog/Highlights endpoints.
- Amazon best-seller surfaces and eligible Associates/Creators interfaces.
- Magalu official developer/partner ecosystem.
- Other marketplaces only after official access and terms are evidenced.

### Search, trend and research
- Google Trends / official access route.
- Google Alerts and permitted RSS/email workflows.
- Pinterest Trends/API.
- YouTube Data API.
- Reddit API.
- Public news and RSS feeds.

### Social
- X.
- Instagram / Meta Graph API and eligible research access.
- TikTok official eligible products.
- Threads.

### China discovery
- Xiaohongshu (RED), Douyin, Bilibili, Weibo, Kuaishou and WeChat Channels.

### India discovery
- Meesho, ShareChat, Moj and Flipkart/Shopsy.

Audit 15–20 highest-value candidates and select only 3–5 for the first controlled zero-cost experiment. The list is a research backlog, not a promise that public APIs exist or are available in Brazil.

## 10. Cross-market inference rules

- Every observation carries country, region (when available), language, category, observed period, source and evidence type.
- Foreign-market popularity generates a Brazil hypothesis only.
- Before a foreign signal influences a Brazilian product recommendation, require at least one independent Brazilian demand/availability/offer source and local SKU/commission/affiliate eligibility evidence.
- Normalize translations and synonyms but retain original terms and translation method.
- Do not equate foreign sales volume, currency, pricing, reviews or platform rank with Brazilian commercial outcomes.

## 11. Social and marketplace signal semantics

Keep separate measures:
- Search interest / query growth.
- Marketplace trend/rank.
- Bestseller indicator or cumulative sales band.
- Social reach/views/engagement.
- Seller/listing price and availability.
- Affiliate commission and campaign bonus.
- Attributed clicks/orders and approved/paid commission.

A “bonus commission” is a campaign condition with validity and eligibility, not a standard rate. A product's marketplace popularity is not proof that an affiliate channel will convert. Preserve source-specific semantics and timestamp every observation.

## 12. Continuous-improvement loop

1. Store the hypothesis and its intended market/category.
2. Collect only permitted evidence under the source grant and quota reservation.
3. Normalize, deduplicate, resolve entities and correlate independent sources.
4. Produce a recommendation with supporting evidence, contradictions, freshness and UNKNOWN fields.
5. Owner accepts, rejects or defers; preserve the decision and reason.
6. After an approved publication, ingest measured results through the existing hardened results-import path.
7. Attribute outcomes cautiously and compare source contribution against a free-source baseline.
8. Recalculate technical reliability, evidence quality and commercial utility on a versioned schedule.
9. Promote, downgrade, pause or retire sources based on evidence; never delete failed/rejected history.
10. Review source registry and quotas periodically, recording verification date and change history.

## 13. Governance and safety

- Existing owner authorization, Research/Evidence provenance, deterministic scoring and approval workflow remain authoritative.
- No autonomous product approval, purchase, account change, affiliate-link publication, social post or financial action.
- No scraping of authenticated affiliate dashboards, session/cookie extraction, access-control bypass, proxy rotation or undocumented endpoint circumvention.
- Use official APIs, documented public endpoints where permitted, permitted RSS/public feeds, owner-authorized exports and manual review.
- Keep credentials in approved secret storage; never write secrets, cookies, personal identifiers or unredacted account screenshots to GitHub.
- Unknown values remain `UNKNOWN`; stale evidence expires according to its source-specific validity.
- Source calls are disabled by default until a versioned SourceGrant records owner authorization, account/program, country, scopes, allowed fields, terms, verified quota, zero-cost proof, retention rules and expiry.
- No Biblr runtime dependency is introduced by SIRO. Reuse patterns only where separately reviewed.

## 14. Delivery phases and gates

### Phase 0 — current (documentation only)
- Preserve this architecture and the candidate-source audit list.
- Do not alter the active 15-day ICS-AFFILIATE-001 critical path.
- No paid trials, live external calls, deployment or account changes.

### Phase 1 — post-MVP source benchmark
- Audit 15–20 candidate hubs using current official evidence.
- Shortlist 3–5 sources with verified zero-cost access and relevant coverage.
- Define source registry schema, benchmark methodology and offline fixtures.
- Owner approves source grants before any live call.

### Phase 2 — controlled free-source experiment
- Integrate one or two sources at a time through existing connector/evidence contracts.
- Enforce quota ledger, cache, staggered scheduling and stop conditions.
- Compare usefulness to manual/free baseline and record owner decisions.

### Phase 3 — adaptive global radar
- Add social, China and India sources only after legal/technical access and data quality are verified.
- Expand source coverage based on measured marginal utility, not number of integrations.

### Phase 4 — paid-source business case (optional)
- Produce a measured cost-versus-incremental-contribution dossier.
- No activation unless a separate explicit owner budget approval is recorded.
- Paid source remains disabled if the conservative case is non-positive or uncertain.

## 15. Acceptance criteria

- Versioned registry for 15–20 researched candidates with official access, country coverage, terms, eligibility, quota, price, refresh cadence and evidence timestamp.
- A first shortlist of 3–5 sources with verified free access and owner grants.
- Technical reliability, evidence quality and commercial utility reported separately with confidence and sample counts.
- Hard quota reservation and no-overrun tests, including concurrent workers, unknown/stale quota, 429, retries, reset windows, outage and resume.
- Tests prove paid providers cannot dispatch without explicit budget authorization; exhausted free routes never trigger paid fallback.
- Cross-market observations cannot become Brazil recommendations without independent Brazilian validation.
- Duplicate and contradictory observations retain lineage and are not silently collapsed.
- Existing Research/Evidence/Market Signals/Product Intelligence flows are reused; no parallel scoring or approval engine.
- Owner review remains mandatory before product approval and any publication.
- Measured outcomes can update source benchmarks without rewriting historical decisions.

## 16. Current decision and next action

**Approved as post-MVP architecture direction; not approved for implementation or spend during the active 15-day delivery.**

The immediate P0 remains Issue #51 and its commercial sequence. SIRO stays P2 until the 2027-01-02 readiness review unless the owner explicitly reprioritizes.

The next SIRO action, after the MVP gate, is a documentary benchmark of candidate sources and a free-first shortlist—not a live integration sprint.
