# OCI Always Free staging feasibility plan 001

Status: DEFERRED — not selected for ICS hosting. The educational Oracle offer discussed by the owner prohibits business use and closes the account after 30 days; it is not an eligible ICS deployment path. No OCI tenancy, resource, DNS record, paid service or account setting has been changed.
Decision owner: ICS owner.
Evaluation date: 2026-12-16.
Target operating model: private, single-owner browser workspace; recurring spend target R$ 0.

## Executive decision

OCI is **not an active hosting candidate for this workstream**. The owner does not currently have a conventional OCI tenancy, and the available 30-day ONE/Alura educational benefit is prohibited for business use and cannot convert to Always Free. This document is retained only as historical technical research. Reconsider OCI only if the owner independently obtains a separate, eligible conventional tenancy and explicitly asks to reopen the evaluation. The public Oracle documentation currently describes Always Free compute in the tenancy home region, including up to 2 OCPUs and 12 GB RAM total for Ampere A1, and up to two AMD E2.1.Micro instances. The documentation also warns that Always Free compute capacity may be unavailable in a home region and that idle Always Free compute instances may be reclaimed.

The candidate should be evaluated as a single small VM hosting the ICS container, a private PostgreSQL service, and an HTTPS reverse proxy, with encrypted backups stored separately. This is a feasibility design only. It is not yet proven that the owner’s tenancy has eligible capacity, that the exact networking/certificate/storage topology has zero cost, or that the database backup/restore requirements can be met within the free allowance.

**No resource may be provisioned until the owner confirms the tenancy’s home region, eligibility, quotas and exact resource labels in the OCI Console. Do not upgrade to Pay As You Go or choose a paid SKU to bypass capacity errors.**

## Evidence from official Oracle documentation

Checked 2026-12-16:

- Always Free compute resources are available in the tenancy home region. The documented A1 allowance is 1,500 OCPU-hours and 9,000 GB-hours per month, described as 2 OCPUs and 12 GB RAM; the E2.1.Micro allowance is up to two instances. [Oracle: Always Free resources](https://docs.oracle.com/pt-br/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- Oracle explicitly warns that an "out of host capacity" error means Always Free capacity is temporarily unavailable in the home region; retrying later or another availability domain may be possible. The documentation mentions paid upgrade as an alternative, but this project does not authorize that path. [Oracle: Always Free resources](https://docs.oracle.com/pt-br/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- Oracle may reclaim idle Always Free compute when CPU/network (and for A1, memory) utilization remains below the documented thresholds over seven days. This creates an availability risk for a low-traffic private app. [Oracle: Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)
- The public Free Tier page lists up to 10 TB/month outbound transfer, monitoring allowances, certificates and block-volume resources; service labels and regional availability must still be checked in the actual tenancy before use. [Oracle: Free Tier](https://www.oracle.com/cloud/free/)
- The Free Tier sign-up documentation says a mobile phone number and credit card are generally required, and states the card is not charged unless the account is upgraded. This is a signup requirement, not a guarantee that every subsequent configuration is free. [Oracle: Free Tier FAQ](https://www.oracle.com/br/cloud/free/faq/)

## Candidate topology — subject to console verification

1. One Always Free-eligible Ampere A1 VM, initially sized conservatively within the published 2 OCPU / 12 GB total allowance.
2. OCI container runtime or Docker Engine running the exact reviewed ICS image digest.
3. PostgreSQL on the VM for the first staging proof only, bound to private/local networking and never exposed publicly.
4. HTTPS reverse proxy (for example, Caddy) on the VM; only 80/443 ingress as required for certificate issuance and browser access. The application container port remains private.
5. OIDC provider configured with an exact HTTPS redirect URI, expected issuer/audience/JWKS, single owner subject and least-privilege scopes.
6. Encrypted, versioned database backups copied to an eligible object-storage target only after its quota, retention, request and egress costs are checked.
7. Monitoring and alerting using only resources explicitly marked Always Free in the tenancy.

This topology is not yet a provider-managed PostgreSQL service. It therefore does not satisfy the production backup gate until the backup/restore mechanism is independently tested and the owner contract is explicitly reconciled. Do not represent local pg_dump files or a VM boot-volume snapshot as a successful database restore drill.

## Pre-provisioning checklist

- [ ] Confirm that an OCI tenancy already exists and identify its home region.
- [ ] Confirm the region is eligible for Free Tier and the required Always Free services are available there.
- [ ] Confirm A1/E2 compute capacity and that the exact selected shape is labelled Always Free-eligible.
- [ ] Confirm the VM, boot volume, attached block volumes, public IP, VCN, subnet, gateways, load balancer/reverse proxy, certificates, object storage, monitoring and backup resources individually show zero-cost Always Free eligibility.
- [ ] Confirm quotas and available capacity; do not infer capacity from published maximums.
- [ ] Confirm no trial-only resource, paid SKU, paid load balancer, paid database, paid egress, or upgrade is needed.
- [ ] Confirm the owner accepts the operational risk of idle-instance reclamation and the recovery procedure.
- [ ] Confirm a domain/subdomain is available and DNS changes are authorized.
- [ ] Define a data classification and backup retention period before placing any non-test data.
- [ ] Record the exact resource IDs, labels, region, shape, OCPU/RAM, storage allocation and estimated monthly charge shown by the console before creating anything.

## Hard stop conditions

Stop and report a blocker if:
- Always Free capacity is unavailable;
- any required resource is not explicitly Always Free-eligible;
- a paid upgrade, paid service, or payment commitment is required;
- free-tier limits cannot support the approved security/backup topology;
- the only available configuration exposes PostgreSQL or the app container directly to the public internet;
- backups cannot be encrypted, retained and restored independently;
- the deployment requires production data before a successful isolated restore.

Billing alerts are not a hard spending cap unless OCI technically enforces them. Do not claim otherwise.

## Staging acceptance gates

Before any production data or external integration is used:

1. Build and identify the image by immutable digest and source SHA.
2. Deploy only a disposable test environment.
3. Verify HTTPS certificate and redirect behavior.
4. Verify OIDC login with a test identity and exact issuer/audience/JWKS/redirect.
5. Verify missing token, invalid token, wrong owner subject and missing scope are rejected.
6. Verify PostgreSQL is private, durable across restart and used by cloud mode with no SQLite fallback.
7. Verify owner browser workflows for product/evidence, content draft, approval and results import.
8. Verify publication remains disabled and no external account is mutated.
9. Execute an encrypted backup and isolated restore drill; record database version, schema/revision, audit events and LLM ledger checks.
10. Record monitoring, recovery steps, cost evidence and the exact resource classes.

## Current status

- [x] Public Oracle Always Free documentation reviewed.
- [x] Candidate architecture and hard-stop rules documented.
- [ ] Owner tenancy/home-region eligibility verified.
- [ ] Resource-level zero-cost classification verified in Console.
- [ ] DNS/domain authorization confirmed.
- [ ] Staging resources provisioned.
- [ ] PostgreSQL durability and isolated restore proven.
- [ ] OIDC and HTTPS browser acceptance proven.
- [ ] Production readiness reviewed.

**Current conclusion:** OCI evaluation is deferred. Do not create or use the educational account for ICS, and do not treat this document as an instruction to provision resources. The current workstream must remain provider-neutral until an eligible hosting option is selected.
