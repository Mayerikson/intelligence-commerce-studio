
# Multi-Account Affiliate Operations — Business & Architecture Proposal 001

**Status:** Proposed; owner selected the hybrid operating model on 2026-12-17.  
**Decision:** The ICS owner is both software/IP owner and central operator/manager. Participants may self-operate with ICS support or delegate agreed production/operations to the owner.  
**Scope:** Internal managed portfolio for the owner's own account and invited participants (initially two sisters and an aunt). This is not approval for public SaaS, unrestricted multi-tenancy, billing infrastructure or a general agency launch.  
**Budget:** R$ 0 incremental.  
**Delivery rule:** Documentation and architecture first; this proposal does not authorize account connection, credential collection, publication, platform enrollment, payment or deployment.

---

## 1. Executive business model

ICS becomes a central operating system for multiple independently owned affiliate presences. The owner controls the software, shared product intelligence, production workflow and agreed management services. Each participant retains ownership and control of her own social/affiliate accounts, payout destination, public identity and content approval rights.

Two participation modes coexist:

1. **Managed by ICS:** the participant authorizes a defined scope of services. The owner researches products, prepares scripts/assets, schedules work and, only where an official platform permission/API supports it, publishes or manages distribution on the participant's behalf. Otherwise the participant posts manually.
2. **Self-operated with ICS:** the participant receives product recommendations, scripts, edited assets, link instructions and a calendar, then chooses and performs publication herself. ICS records the destination and results only with permission.

A participant can switch modes per channel/campaign. Delegation is revocable and explicit.

### 1.1 Portfolio ownership

| Asset / right | Owner |
|---|---|
| ICS source code, architecture, generic workflows and software IP | ICS owner |
| Participant marketplace/social account, identity and payout account | Respective participant |
| Affiliate link and attributed commission | Affiliate account holder, subject to platform rules |
| Original footage, image, voice and likeness | Respective creator/rights holder, subject to written license |
| Generic templates, reusable workflows and non-personal know-how | ICS owner |
| Campaign-specific edited deliverable | Usage rights defined in participant agreement; no automatic transfer of likeness or source footage |

No account is transferred, pooled or treated as an ICS-owned account merely because ICS manages its content.

### 1.2 Revenue model

**Owner's own affiliate accounts:** 100% of commissions credited to the owner's own account belong to the owner, subject to platform rules and applicable taxes.

**Participant-managed accounts:** proposed service fee is **10% of eligible net affiliate commission actually received by that participant**, not 10% of gross product sales, clicks, pending commission, estimated commission or unapproved attribution.

Recommended fee base:
- commission must be approved by the platform and actually credited/paid;
- subtract platform reversals, cancellations, chargebacks and commission corrections attributable to the period;
- exclude bonuses or incentives unless the agreement explicitly includes them;
- show gross commission, reversals, eligible base, 10% fee and participant balance as separate ledger lines;
- no fee is due on the owner's own accounts;
- no unapproved expenses or paid media may be deducted;
- the fee is a service/management fee, not a transfer of affiliate-account ownership.

The exact legal/tax treatment, invoice issuer, tax base and collection method must be validated before charging anyone. The 10% is a commercial proposal, not yet an enforceable contract.

**Important platform-specific exception:** Shopee's published terms describe an official Hub de Afiliados model where a Hub can partner with linked affiliates and agree a percentage split. If the owner qualifies and chooses this route, the platform's own split mechanism may be preferable to an off-platform 10% service invoice. The two mechanisms must never be stacked for the same service/commission base. Shopee's terms also define its own payment, tax-document and media-license rules; obtain current written/account-specific confirmation before onboarding.

### 1.3 Value proposition

- For participants: no need to learn the full research/editing stack; receive ready-to-review content and guidance while retaining their own accounts and earnings.
- For the owner: one reusable software/IP asset, one shared intelligence and production workflow, and recurring service revenue where the participant chooses managed service.
- For ICS: a real multi-account operating use case that validates account isolation, permissions, approvals, content provenance and commission reconciliation before any broader SaaS decision.

Do not promise earnings, views, conversions or guaranteed commissions.

---

## 2. Operating roles and permissions

| Role | Capabilities | Restrictions |
|---|---|---|
| Workspace Owner / ICS Operator | Configure workspace, onboard profiles, research products, prepare content, manage authorized integrations, view portfolio totals, calculate service fees | Cannot take account ownership, redirect payouts or publish without destination-specific authorization |
| Participant / Account Owner | Own profile, connect/revoke own accounts, approve/reject content, select managed/self-operated mode, view own links and results, export own records | Cannot see another participant's private account, payout or performance data |
| Production Contributor (future) | Access assigned briefs/assets and upload work | No affiliate credentials, financial data, account settings or publication rights by default |
| Auditor / Read-only (future) | Read authorized audit/settlement records | No write, publish or credential access |

For the family pilot, the owner may be the only ICS operator; participants retain approval and revocation controls. Avoid creating staff accounts or a public customer portal until required.

### 2.1 Consent and onboarding

Each participant must:
1. be an adult with legal capacity for the relevant agreement;
2. accept a written service/authorization agreement;
3. identify which accounts/channels may be used and for what purpose;
4. choose managed or self-operated mode per channel;
5. grant access only through the platform's official collaborator/authorized-user/OAuth process where available;
6. approve permitted content use, image/voice use, retention and revocation terms;
7. provide only minimum necessary data.

No passwords, one-time codes, session cookies or personal recovery codes are collected or stored by ICS. If a platform offers no suitable delegated access, use manual handoff: ICS prepares a ready-to-post package and the participant publishes herself.

---

## 3. Platform integration policy

Platform support is capability-based, not assumed to be uniform.

| Platform | Initial ICS approach | Guardrail / unresolved check |
|---|---|---|
| Mercado Livre Afiliados | Use official Collaborators feature for link creation/management and metrics/report access where participant invites the operator with least privilege. | Confirm precise permissions available for the participant's affiliate account and whether any financial data is exposed. Do not share login credentials. |
| Amazon Associados | Participant remains primary account holder. Use authorized secondary-user capabilities if available for the exact account; otherwise participant supplies permitted reports/exports or performs account actions herself. | Creators API onboarding is restricted to the primary account owner; credentials are tied to that account. Do not centralize a participant's API keys in the ICS owner account. Verify current Operating Agreement before integration. |
| Shopee Afiliados | Prefer official Hub de Afiliados relationship and platform-native split only if the owner is eligible/accepted and the participant relationship is supported. Otherwise use manual handoff and documented service agreement, subject to written terms confirmation. | Shopee terms distinguish Affiliates and Hubs, describe linked affiliate percentage splits, payment/tax documentation, and a broad media license. Validate current contract and participant understanding before use. |
| TikTok / TikTok Shop | Use official authorized-user roles where the relevant product/account supports them. For seller accounts, TikTok Shop documents authorized users and role-based User Management. | Seller-account terms do not automatically prove equivalent access for a creator/affiliate profile. Never share passwords or transfer accounts. Validate creator-specific authorization and publishing APIs separately. |

No generic automation fallback: browser automation, scraping, password vault sharing or session-cookie reuse are not substitutes for official delegated access. Where an official API is unavailable or not approved, use manual participant publication.

---

## 4. Target architecture

### 4.1 Architecture decision

Keep the existing ICS modular monolith and current single-owner workspace as the foundation. Add an **internal managed portfolio / multi-profile boundary**, not a public multi-tenant SaaS platform.

This is a deliberate, limited change to the earlier MVP scope: the previous exclusion of operational multi-tenancy and billing remains in force for public SaaS. The new proposal only introduces participant profiles and per-account data isolation inside the owner's private operating workspace. No customer self-signup, subscription billing, tenant provisioning or public SaaS commitments are included.

### 4.2 Logical components

1. **Portfolio & Participant Registry** — participant profile, consent, service mode, agreement version/status, account ownership and revocation state.
2. **Identity & Authorization** — workspace owner, participant, delegated operator; least privilege and resource-scoped authorization.
3. **Platform Connection Registry** — platform, account owner, external account reference, granted scopes, authorization method, expiry, revocation and capability status. Secret material stays in a dedicated secret store, never source control or ordinary logs.
4. **Market & Product Intelligence** — shared product research may be reused, but offers, affiliate links, eligibility and commissions remain account-specific.
5. **Content Operations** — briefs, scripts, edits, disclosure, rights, destination profile, version/hash and approval.
6. **Distribution Adapters** — official API/OAuth or platform collaborator integration only; otherwise export/download/manual posting. Publish remains disabled until explicit destination approval.
7. **Performance & Commission Ledger** — per-account imports/observations for clicks, attributed orders, approved/cancelled orders, pending/approved/paid commission and reversals.
8. **Service Fee Ledger** — contract version, fee mode, percentage, eligible commission base, calculation, statement, invoice reference and settlement status. This is a calculation/recording feature, not a payment processor.
9. **Audit & Evidence Registry** — actor, action, target profile/account, timestamp, source, authorization, content hash and outcome.

### 4.3 Data model (conceptual)

Every private operational record is scoped by **workspace_id** and, where relevant, **participant_id** and **platform_account_id**.

- **workspace:** owner's private ICS workspace.
- **participant_profile:** participant identity reference, status, consent and agreement version.
- **service_engagement:** managed/self-operated mode, scope, start/end dates, fee model and revocation.
- **platform_account:** platform, account holder, external account reference, status and ownership verification state.
- **platform_grant:** official authorization type, granted scopes, expiry, revocation and capability evidence.
- **product_offer:** marketplace/program-specific offer; never assume the same link or commission applies to every participant.
- **affiliate_link:** account-specific tracking URL, owner account, product, channel and status.
- **content_asset:** asset version/hash, creator/rights holder, license, permitted channels, claims and disclosure.
- **content_destination:** participant account/channel, publication mode, platform capability and schedule intent.
- **content_approval:** participant decision bound to content hash + destination + disclosure version.
- **performance_import:** source file/API, period, import hash and reconciliation state.
- **commission_entry:** account-specific status, amount, currency, reversals and evidence source.
- **service_fee_rule:** signed agreement version, percentage, base definition, exclusions and effective dates.
- **service_fee_statement:** immutable calculation snapshot, dispute state and settlement reference.
- **audit_event:** actor, profile, resource, action, authorization basis and timestamp.

No platform credential, bank data or tax document is stored in these domain tables. Store only opaque references to secret storage and masked metadata needed for reconciliation.

### 4.4 Isolation and security invariants

- A participant can only read their own profile, connected accounts, content destinations, commission records and statements.
- The operator can access only profiles covered by an active service engagement and explicit authorization scope.
- Portfolio aggregation is owner-only and must not expose one participant's private details to another.
- Every query and command must enforce participant/account scope server-side; UI hiding is not authorization.
- Content approval is bound to immutable content hash, destination account, disclosure and publication mode. Any material edit invalidates approval.
- Revoking a platform grant disables future actions immediately, preserves audit history and triggers secret/token revocation where supported.
- A failed or uncertain publication is reconciled before retry; idempotency keys prevent duplicate posting.
- Commission imports are idempotent and preserve source evidence; no commission is treated as paid without platform evidence.
- Service fee calculations are deterministic, explainable and reproducible from immutable ledger entries.
- Export and deletion workflows respect legal retention requirements and do not erase records required for accounting/audit.

---

## 5. End-to-end workflows

### 5.1 Managed mode

Participant invitation → agreement/consent → official delegated access → account capability check → account-specific product/link selection → content brief → asset production → rights/disclosure validation → participant approval → official publish API if permitted (otherwise participant posts manually) → capture post URL/ID → import metrics/commission report → reconcile reversals → calculate 10% fee only on eligible commission actually received → participant statement.

### 5.2 Self-operated mode

Participant invitation → agreement/consent → account profile → product recommendation and account-specific affiliate link → script/asset package → participant downloads and posts → participant submits public post URL and permitted report/export → ICS attributes results only where supported → no management fee unless the signed service agreement explicitly includes the service provided.

### 5.3 Owner's own account

Same content, evidence and analytics pipeline, but beneficiary = workspace_owner; no 10% internal service fee is calculated. Keep owner revenue separate from participant service-fee revenue in analytics.

### 5.4 Fee calculation example

If a participant receives R$1,000 in eligible commission after platform approval and reversals, a 10% fee would be R$100 and the participant's pre-tax remainder would be R$900. This is illustrative only. If a platform-native Hub split already transfers the agreed share, the external fee calculation must be disabled for that commission to avoid double charging.

---

## 6. Content, identity and rights policy

- A participant's account is not an ICS-owned media property.
- Obtain explicit permission for face, voice, name, likeness and original footage. Define channels, territory, term, editing rights, paid promotion rights and withdrawal procedure.
- Separate software IP from participant content and campaign deliverables.
- Use only licensed or public-domain music/media, or assets with documented commercial rights.
- Preserve platform-specific affiliate disclosures and advertising transparency.
- Participant approves each destination-specific asset before publication; initial pilot is manual publication only.
- No synthetic voice/likeness cloning of a participant without separate explicit, informed authorization and a rights review.
- Participant may reject content and revoke future management authorization without losing ownership of her account or previously earned commissions.

---

## 7. Legal, tax and privacy gates

This proposal is a product/technical design, not legal or tax advice. Before charging the 10%:
1. review each affiliate program's current terms and whether third-party management is permitted;
2. determine whether the Shopee Hub de Afiliados model is available and more appropriate than a separate service fee;
3. define service provider, invoice issuer, tax treatment and accounting records with a qualified Brazilian accountant;
4. have a Brazilian lawyer review the service agreement, authorization, IP/content license, liability, termination and dispute clauses;
5. document LGPD roles (controller/operator or independent controllers as applicable), purposes, legal bases, retention, access, data-subject requests and incident response;
6. ensure each participant understands that the platform may hold the account holder responsible for authorized-user actions.

No commission sharing or service fee should be charged until these checks are complete and the participant signs the agreement.

---

## 8. Delivery roadmap

### Phase 0 — Policy and commercial validation (no code)
- Confirm official access and management capabilities for each target platform/account type.
- Confirm whether Shopee Hub can be used by the owner and what contractual/tax registration it requires.
- Draft and review participant agreement, content license and LGPD notice.
- Validate the 10% base and fee method with accounting/legal support.
- Select one participant and one eligible platform for a controlled pilot.

### Phase 1 — Internal profile and authorization foundation
- Add participant profiles and engagement states.
- Add resource-scoped permissions and isolation tests.
- Add platform-account registry and manual authorization/capability records.
- Add consent, agreement version and revocation audit.
- No live token integration yet.

### Phase 2 — Content operations
- Account-specific briefs, links, scripts and assets.
- Destination-specific disclosure and rights checks.
- Hash-bound participant approval.
- Downloadable/manual handoff package.

### Phase 3 — Results and fee ledger
- CSV/manual report import first.
- Per-account attribution reconciliation and reversals.
- Immutable service-fee statements and participant exports.
- No money movement or payment automation.

### Phase 4 — Official integrations
- Add only platform adapters with documented API/role support, approval and zero-cost feasibility.
- OAuth/official delegated roles; least privilege; revocation and token rotation.
- Automatic publication remains off by default and must be enabled per account, platform and destination.

### Phase 5 — Family pilot and measured expansion
- Pilot with one consenting adult participant, one account and one channel.
- Run for a defined measurement window.
- Measure production hours, approval latency, content output, clicks, approved orders, net paid commission, returns/reversals and operator cost.
- Expand to the other family participants only after privacy, permissions, workflow and economics pass.
- External customers/public SaaS require a separate product, security, legal, billing and multi-tenant architecture decision.

---

## 9. Acceptance criteria for first usable release

1. Create at least three participant profiles without duplicating the workspace or mixing account ownership.
2. Store a distinct affiliate account/link per participant and marketplace.
3. Demonstrate server-side access isolation with negative tests across profiles.
4. Participant can approve/reject an exact content hash and destination.
5. Participant can revoke management authorization; future operations are blocked.
6. Managed and self-operated modes can be selected per channel.
7. Manual handoff works without platform credentials being stored.
8. Import commission reports separately per account and reconcile paid, pending, cancelled and reversed states.
9. Calculate the 10% fee only for an active signed engagement and eligible paid commission; exclude owner account and any platform-native split already applied.
10. Generate an auditable participant statement and export.
11. No publication, payment, account change or provider spend occurs without the relevant explicit authorization.
12. All existing single-owner MVP and commercial evidence-gate tests remain passing.

---

## 10. Decisions recorded / not yet authorized

**Recorded from owner decision (2026-12-17):**
- Participation model: hybrid (both) — participant may self-operate or delegate full agreed management.
- Owner role: both software/IP owner and central commercial operator.
- Initial intended participants: two sisters and an aunt; names and personal data are not required in design.
- Proposed participant service fee: 10%, subject to platform/legal/accounting validation.
- Owner's own affiliate links remain the owner's own revenue.
- Incremental budget remains R$ 0.

**Not authorized by this proposal:**
- creating or modifying family marketplace/social accounts;
- accepting platform terms or applying to affiliate/Hub programs on anyone's behalf;
- collecting passwords, OTPs, cookies or API secrets;
- publishing or scheduling content;
- charging or collecting the 10% fee;
- opening paid hosting, APIs or services;
- enabling public SaaS or external client onboarding.

---

## 11. Official references reviewed

- Shopee Brasil — [Programa de Afiliados: Termos e Condições](https://help.shopee.com.br/portal/10/article/124094-Programa-de-Afiliados-Shopee-Termos-e-Condi%C3%A7%C3%B5es): defines Affiliates and Hubs, linked-affiliate percentage split, payment/tax obligations and media license.
- Mercado Livre Brasil — [Afiliados colaboradores](https://www.mercadolivre.com.br/l/afiliados-colaboradores): account holder can invite collaborators and configure permissions for link management and metrics/reports.
- TikTok Shop Brasil — [Termos de Serviço do Vendedor](https://seller-br.tiktok.com/university/essay?identity=1&knowledge_id=3268441302615809): permits authorized users for seller accounts while keeping account holder responsible.
- TikTok Shop Brasil — [Gerenciamento de Usuários](https://seller-br.tiktok.com/university/essay?knowledge_id=6806023781435152&lang=pt-BR): role-based user permissions and revocation for seller accounts.
- TikTok Shop LATAM — [Política de Negociação de Contas](https://seller-br.tiktok.com/university/essay?knowledge_id=3039191651075856&lang=en): account ownership and credential/security constraints.
- Amazon Associados Brasil — [Creators API onboarding](https://associados.amazon.com.br/creatorsapi/docs/en-us/onboarding/register-for-creators-api): Creators API application is limited to the primary account owner.
- Amazon Associados Brasil — [Creators API credentials](https://associados.amazon.com.br/help/node/topic/GBRCD467W33NMWLD): primary/secondary user credential capabilities.
- ANPD — [Guia Orientativo sobre Agentes de Tratamento](https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/Segunda_Versao_do_Guia_de_Agentes_de_Tratamento_retificada.pdf): controller/operator roles and formal authorization.
