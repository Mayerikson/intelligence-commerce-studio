# SHEIN affiliate and marketplace coupling audit — 2026-12-22

## Static dependency findings (partial inventory)
- providers.py: static MARKETPLACES and exact host allowlist.
- service.py: lines 428, 892–896, 1273, 1311, 1511–1514, 1618: registry checks, URL validation, platform-specific link/evidence rules and dashboard projection.
- research/contracts.py: lines 54–57 restrict research to Amazon and Mercado Livre.
- web/owner.html: lines 385–387 hardcoded two research checkboxes.
- web/owner.js: lines 761–762 platform-specific direct destination checks.
- store.py, postgres_store.py, web.py, cloud_server.py, campaign_import.py, csv_import.py: no matches for initial marketplace-name/registry pattern; not proof of no dependency. Full tree scan exceeded tool call limit; complete inventory pending.

## Official SHEIN public evidence
Consulted 2026-12-22: https://m.shein.com/br/ark/6424 (affiliate FAQ); https://br.shein.com/campus--a-1500.html (historical transition FAQ). Official program exists; registration and social verification required; current FAQ says individuals only; category and new/existing customer affect rates. Product links must originate in affiliate center to track. FAQ describes 45-day commission verification. Historical transition FAQ describes 24-hour last-click attribution, ceilings 20% new/2% existing, R$100 withdrawal; reconfirm current account rules, do not encode historical ceilings as actual rates. API, export format, current thresholds, account eligibility, media rights and cost remain unverified. No external activation.

## Design implications
Separate discovery, eligible product links, campaign/referral codes and payout capabilities. Version conditional commission scenarios by customer segment, category, campaign, effective dates and evidence; preserve unknowns and existing profitability contracts. Do not assume customer mix or conversion. Keep current four platforms compatible; SHEIN candidate only. Next: finish dependency inventory, audit existing conditional profitability/commission schema and PRs before runtime patch. R$0; no tests executed.
