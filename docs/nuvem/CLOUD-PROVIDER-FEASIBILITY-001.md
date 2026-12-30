# Cloud provider feasibility 001 — 2026-12-17

Status: research complete; no provider selected or provisioned.
Scope: private, browser-only ICS owner workspace; Python cloud container; PostgreSQL; OIDC; target recurring cash spend R$ 0; no card or paid fallback; recoverable persistent state.

## Executive decision

No reviewed provider combination currently satisfies all production acceptance gates at R$ 0 with durable PostgreSQL, private browser access, OIDC, scheduled/managed backup, isolated restore, and predictable no-overage behavior.

**Railway Free is the strongest candidate for a disposable synthetic staging experiment only**, subject to explicit owner approval to provision. It is not approved for production: the services sleep, the usage allowance is capped, the free database is single-node, storage is small, and the Free plan does not include scheduled backup schedules. No account eligibility or workspace status has been verified.

Do not provision any resource as a result of this document.

## Provider comparison

| Provider / tier | Compute and persistence | Cost / billing boundary | Recovery | Decision |
|---|---|---|---|---|
| Railway Free | Up to 3 services; each up to 1 vCPU / 0.5 GB RAM; single-node PostgreSQL; one 0.5 GB volume. Services and DB sleep after 5–10 minutes without outbound activity; data remains on the volume. | $0 subscription; $5 monthly usage credit; no card required. Services stop when credit is exhausted until next cycle or upgrade. | Manual volume backup/restore exists. Scheduled backup defaults apply to Pro/Enterprise; other plans start with no schedule. Backups are billed as incremental volume usage. | Synthetic staging candidate only; not production-approved. |
| Koyeb Free | One free web service, 512 MB RAM, 0.1 vCPU, 2 GB SSD; no attached volumes; scales to zero after 1 hour idle. Free PostgreSQL is limited to 5 active hours and 1 GB. | Free web instance is not billed, but resource/feature limits apply. | No durable attached volume for the free web service; PostgreSQL active-time limit is unsuitable for a dependable production data tier. | Rejected for production and not selected for staging. |
| Cloudflare Workers Free / Python | Python runs on Pyodide in a V8 isolate. Existing ICS uses a threaded HTTP server; Python Workers document threading as non-functional and the filesystem as ephemeral. Free limit includes 10 ms CPU per invocation and 128 MB memory. | Free allowance is 100,000 requests/day; paid plan starts at $5/month. | Durable state would require redesign around Cloudflare storage bindings; not a drop-in PostgreSQL/container host or the existing BackupPort provider. | Not compatible with the current ICS cloud container without a substantial rewrite; not selected. |
| Google Cloud Run free usage tier | Can host a container and scale to zero. | Requires an active Cloud Billing account even for services within no-cost quotas. Usage beyond the monthly free tier and related services can be charged. | PostgreSQL and backups would be separate products and billing surfaces. | Rejected under strict R$ 0 / no-billing-account constraint. |
| Render Free | Web service sleeps after inactivity and uses ephemeral filesystem; Free PostgreSQL expires after 30 days. | $0 plan, but operational limits remain. | No production-grade free database backup/restore path. | Rejected for production. |
| Neon Free | PostgreSQL only; 1 GB/project, 100 CU-hours, 5 GB transfer, 6-hour PITR history, no scheduled backup schedules. | $0 tier, but manual snapshot storage may be billable. | Six-hour PITR does not meet the proposed recovery objective by itself. | Synthetic database candidate only; not a complete host. |

## Evidence and official documentation

- Railway Free plan: https://docs.railway.com/pricing/free-plan
- Railway backup behavior and billing: https://docs.railway.com/volumes/backups
- Railway plan limits: https://docs.railway.com/pricing/plans
- Koyeb free tier and instance lifecycle: https://www.koyeb.com/docs/reference/instances and https://www.koyeb.com/docs/faqs/pricing
- Cloudflare Python Workers runtime: https://developers.cloudflare.com/workers/languages/python/how-python-workers-work/
- Cloudflare Python standard library: https://developers.cloudflare.com/workers/languages/python/stdlib/
- Cloudflare Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Google Cloud Run pricing: https://cloud.google.com/run/pricing
- Google Cloud billing requirement: https://docs.cloud.google.com/docs/starter-tier
- Render Free limits: https://render.com/docs/free
- Neon plans: https://neon.com/docs/introduction/plans

## Railway Free — staging-only assessment

Railway is worth keeping as the next disposable staging candidate because its Free plan does not require a credit card, provides a monthly usage credit, supports a container service and a single-node PostgreSQL service, and stops workloads when the included credit is exhausted. It is not a no-limit or always-on host.

Conditions before any staging provisioning:
1. Owner explicitly approves creation of a disposable synthetic-only Railway workspace/project.
2. Confirm the workspace is on Free, not Trial/Hobby/Pro; do not add a card or upgrade.
3. Confirm the $5 monthly usage credit and hard stop behavior in the actual workspace.
4. Confirm whether the required app and database can fit in the one 0.5 GB volume and per-service memory limits.
5. Confirm outbound HTTPS access to the selected OIDC issuer and the browser redirect domain.
6. Do not use real affiliate credentials, production data, social account tokens or voice assets.
7. Do not rely on scheduled provider backups on Free. No manual backup operation is authorized if it may consume paid usage.
8. If the limits or account state differ from official documentation, stop and delete any disposable resources before further work.

A future synthetic staging experiment would still need to prove startup, browser login, owner-only access, PostgreSQL persistence across sleep/restart, teardown, and a separate backup/restore method that does not incur cost. Passing staging tests would not authorize production cutover.

## Rejected shortcuts

- Do not use periodic traffic or WebSocket pings to defeat sleep.
- Do not use multiple accounts, trial resets, or quota circumvention.
- Do not assume a budget alert is a hard cap.
- Do not enable a paid backup schedule or paid storage.
- Do not treat a sleeping service or single-node free database as production-ready.
- Do not provision Oracle Cloud; it was explicitly declined by the owner.
- Do not deploy Cloud Run merely because some compute seconds are free; an active billing account and over-quota exposure remain.

## Next decision

Keep production undeployed. If the owner wants a synthetic staging exercise, Railway Free is the first candidate to consider, but provisioning requires a separate explicit approval. If the owner does not approve a staging resource, continue with offline CI and synthetic fixtures only.
