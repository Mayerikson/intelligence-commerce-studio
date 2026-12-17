# Campaign source reconciliation 001

**Reviewed:** 2026-12-17  
**Scope:** Preserve the owner's existing WhatsApp affiliate campaign artifacts without merging conflicting plans or inventing commercial facts.

## Source artifacts

1. `ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx`
   - Six selected affiliate links: ML01–ML04 (Mercado Livre), AMZ01–AMZ02 (Amazon).
   - Seventeen daily schedule/result-template rows for 2026-12-15 through 2026-12-31.
   - Six product names, prices, commissions and sellers remain blank/unverified in the source.
   - This is the exact workbook accepted by the cloud `/api/campaign-import` endpoint and its non-destructive parser.
2. `ICS_Plano_Simples_WhatsApp_15-31_Dez_2026.xlsx`
   - A separate simplified schedule: six main posts on 16, 18, 21, 23, 25 and 28 December, plus a 30 December repeat chosen from observed interest.
   - It is not the same 17-row daily calendar and must not be silently merged into it.

## Implementation decision

- The browser Owner Workspace accepts only the exact original campaign workbook filename and sends it to the existing authenticated `/api/campaign-import` route.
- The server's existing parser and canonical Store persistence path remain the only importer. No second parser, local SQLite dependency or parallel data store is introduced.
- Import is idempotent and preserves the source hash, six source-link records, 17 schedule rows, scripts, partner messages and result template.
- Import does not resolve short links, create catalog products, verify eligibility, or mark posts/clicks/sales as completed.
- Product identity, price, seller, commission, channel eligibility, clicks, orders and payout remain UNKNOWN until supported by attributable evidence.
- The simplified plan is retained as a separate planning artifact. The UI must not combine its six post dates with the original 17-row schedule or overwrite either source.
- The 17-row table is a plan/source record, not proof of publication or commerce outcomes.

## Remaining validation

- Exact-HEAD CI on the cloud campaign-intake PR.
- Hosted OIDC authorization with the dedicated `ics:campaigns:import` scope.
- Import the owner's original workbook into the isolated cloud staging database only after the R$ 0 eligibility and staging gates pass.
- Verify idempotent re-import and persistence after hosted service restart.
- Confirm the Owner Workspace displays exactly the 17 source rows and six unresolved links, with zero catalog promotions.

No external publication, messaging, purchase, provider provisioning, production mutation or paid resource is authorized by this change.
