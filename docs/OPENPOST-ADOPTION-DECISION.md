# OpenPost Adoption — MVP 001 Decision

**Decision date:** 2026-12-10  
**Status:** APPROVED FOR BOUNDED MVP ADOPTION; deployment not started.  
**Role:** separate self-hosted distribution/content-operations service.  
**Condition:** R$ 0 incremental budget; Oracle Always Free capacity must be verified; no paid fallback without explicit approval.

## 1. Decision

Use [getopenpost/openpost](https://github.com/getopenpost/openpost) as the distribution layer for ICS MVP 001. Do not copy, merge or embed OpenPost's source code into the ICS repository. Keep its application, database, media storage, secrets and release lifecycle separate.

ICS owns product intelligence, evidence, content briefs, approvals, affiliate links and business outcomes. OpenPost owns supported channel publishing operations, media handling, calendar and social metrics.

## 2. Preconditions before deployment

- Re-check current upstream release, deployment docs, security advisories and API/SDK contracts.
- Pin a reviewed release; do not deploy a floating latest tag.
- Review AGPL-3.0 obligations for the intended self-hosted/network use, modifications and distribution model. Do not assume a separate service removes all license obligations; obtain legal review if modifying or offering a network service.
- Verify Oracle account, region and actual Always Free compute availability. Only provision resources explicitly marked free.
- If free capacity is unavailable, stop and present alternatives; never enable paid usage without owner approval.
- Deploy with HTTPS, persistent database/media storage, strong unique secrets, least privilege, firewall, updates, backups and a tested restore.
- Do not connect social accounts until deployment security and exact provider permissions are checked.

## 3. Integration boundary

- Use documented OpenPost HTTP API/SDK; MCP may support operator workflows but is not a runtime dependency for ICS.
- Never share databases or depend on OpenPost internal schema.
- First integration milestone is create/update draft only.
- Schedule/publish requires explicit human approval bound to content version, destination and intended time.
- Use idempotency and reconcile asynchronous job/result status before retries.
- Keep manual native-platform publishing as fallback.
- Affiliate clicks, attributed orders and commissions remain sourced from marketplace affiliate dashboards/authorized exports, not OpenPost analytics.

## 4. Platform constraints

Capability must be verified on the exact account and current provider rules:
- TikTok Direct Post may require app review and is not automatically available to apps only publishing to an operator's own/team accounts; inbox/manual path may be required.
- TikTok Shop product tagging is not implied by social post publishing.
- Instagram professional account type and permissions may be required; Shopping tags are separate.
- YouTube public upload may require OAuth verification/audit.
- Do not mark a channel as integrated until a real test is completed.

## 5. MVP deployment gates

1. Oracle free VM and networking verified.
2. OpenPost pinned release deployed separately.
3. HTTPS, persistent storage and media URL verified.
4. Backup and restore test passed.
5. Admin/workspace protected with MFA/strong auth where available.
6. Social account connected only after explicit owner approval.
7. ICS creates a draft without publishing.
8. Approval and idempotent publication workflow verified before public posts.

## 6. Upstream references

- https://github.com/getopenpost/openpost
- https://github.com/getopenpost/openpost/releases
- https://openpo.st/docs/self-hosting
- https://openpo.st/docs/automate/api
- https://openpo.st/docs/mcp/chatgpt

## 7. Status vocabulary

This decision approves bounded adoption as the target architecture. It does not mean OpenPost is deployed, accounts are connected, APIs are approved, or any post has been published.

## 8. AGPL-3.0-only compliance boundary — 2026-12-17

The selected integration is an HTTP API boundary between two separately deployed applications. ICS does not vendor, link, embed or copy OpenPost source code into this repository. The pinned OpenPost release remains a separate service and release lifecycle.

Engineering policy for the first private owner deployment:

1. Use the exact pinned upstream release (v9.16.0, commit 2a7826346741fa3a758ea70364e4bb29f88a0802) without source modifications.
2. Preserve the upstream LICENSE, copyright notices and THIRD-PARTY-NOTICES with the deployment source/image records.
3. Do not copy OpenPost source files into ICS, combine the two applications into one executable, or publish a modified/forked image.
4. Keep the instance private to the single authorized owner. Do not expose public registration, provide third-party accounts, or operate it as a service for customers.
5. If a future requirement needs source modifications, a fork, redistribution of images/copies, or third-party network users, stop and perform a fresh AGPL review before proceeding. In particular, AGPL-3.0 section 13 imposes a corresponding-source offer for users remotely interacting with a modified version; conveying copies also invokes the applicable source and notice conditions.
6. Keep the ICS adapter as an independent API client. Do not make changes to OpenPost internals to satisfy ICS-specific behavior; implement those changes in the ICS adapter where possible.

**Assessment status:** the engineering boundary is defined and is designed to use unmodified upstream software privately. This is not a legal opinion and does not certify every transitive dependency or deployment arrangement. No OpenPost source has been modified or deployed by ICS. A legal review is required before any modification, redistribution or expansion beyond the private single-owner use case.
