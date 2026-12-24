"""Static contract checks for the private Owner Workspace screen.

These checks prove form/handler/API wiring, not browser rendering or live OIDC E2E.
"""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "src" / "affiliate_automation" / "studio" / "web"
HTML = (WEB / "owner.html").read_text(encoding="utf-8")
JS = (WEB / "owner.js").read_text(encoding="utf-8")
SERVER = (ROOT / "src" / "affiliate_automation" / "studio" / "cloud_server.py").read_text(encoding="utf-8")
SERVICE = (ROOT / "src" / "affiliate_automation" / "studio" / "service.py").read_text(encoding="utf-8")
LEDGER = (ROOT / "src" / "affiliate_automation" / "studio" / "product_evidence_ledger.py").read_text(encoding="utf-8")


class OwnerWorkspaceContractTests(unittest.TestCase):
    def test_pilot_economics_wiring(self):
        for element in ("pilot-economics-form", "pilot-economics-result"):
            self.assertIn('id="' + element + '"', HTML)
            self.assertIn('$("' + element + '")', JS)
        self.assertIn("/api/results/pilot-economics", JS)
        handler = JS.split('$("pilot-economics-form").addEventListener', 1)[1].split("const conditionalRules", 1)[0]
        self.assertIn('apiWrite("/api/results/pilot-economics","POST",payload)', handler)
        self.assertIn("ranking_eligible!==false", handler)
        self.assertIn("independently_verified!==false", handler)
        self.assertIn("aria-live", HTML)
        self.assertNotIn("innerHTML", handler)

    def test_conditional_profitability_and_evidence_picker_wiring(self):
        for path in ("/api/profitability/conditional", "/api/profitability/evidence-options"):
            self.assertIn(path, JS)
            self.assertIn(path, SERVER)
        for element in ("conditional-rules", "conditional-add-rule",
                        "conditional-profitability-run", "conditional-profitability-result"):
            self.assertIn('id="' + element + '"', HTML)
            self.assertIn('$("' + element + '")', JS)
        self.assertIn('"ics:profitability:read"', JS)
        self.assertIn('"ics:research:run"', JS)
        self.assertIn("ranking_eligible=False", SERVICE)
        self.assertNotIn('id="conditional-profitability-input"', HTML)

    def test_every_form_has_one_submit_handler_and_all_dom_references_exist(self):
        forms = re.findall(r'<form[^>]*\bid="([^"]+)"', HTML)
        handlers = re.findall(r'\$\("([^"]+)"\)\.addEventListener\("submit"', JS)
        self.assertEqual(len(forms), len(set(forms)), "form IDs must be unique")
        self.assertEqual(set(forms), set(handlers), "every screen form must have a submit handler")
        html_ids = set(re.findall(r'\bid="([^"]+)"', HTML))
        js_ids = set(re.findall(r'\$\("([^"]+)"\)', JS))
        self.assertFalse(js_ids - html_ids, "JavaScript references missing DOM IDs: " + repr(sorted(js_ids - html_ids)))

    def test_affiliate_vertical_slice_screens_are_present(self):
        required = {
            "product-form", "product-import-form", "offer-form", "offer-link-form",
            "product-approve-form", "pi-form", "pi-approve-form",
            "package-form", "package-approve-form",
            "content-form", "content-edit-form", "content-approve-form",
            "campaign-form", "campaign-approve-form", "campaign-source-import-form",
            "result-import-form", "reconciliation-form", "publication-form", "research-request-form",
        }
        forms = set(re.findall(r'<form[^>]*\bid="([^"]+)"', HTML))
        self.assertTrue(required.issubset(forms), "missing forms: " + repr(sorted(required - forms)))

    def test_cloud_batch_import_uses_existing_versioned_parsers_and_service(self):
        self.assertIn('/api/products/import', JS)
        self.assertIn('/api/products/import', SERVER)
        self.assertIn('parse_products_csv', SERVER)
        self.assertIn('parse_products_xlsx', SERVER)
        self.assertIn('studio.import_products({"rows": rows})', SERVER)
        self.assertIn('confirm:false', JS)
        self.assertIn('confirm:true', JS)

    def test_campaign_source_intake_uses_existing_cloud_persistence_route(self):
        self.assertIn('/api/research/requests', JS)
        self.assertIn('research-request-form', HTML)
        self.assertIn('id="research-candidates"', HTML)
        self.assertIn('id="research-history-load"', HTML)
        self.assertIn('id="research-history"', HTML)
        self.assertIn('"/api/research/requests"', JS)
        self.assertIn("loadResearchHistory", JS)
        self.assertIn('"/review"', JS)
        self.assertIn('"/reject"', JS)
        self.assertIn('"/promote"', JS)
        self.assertIn("renderResearchWorkspace", JS)
        self.assertIn('name="promotion_candidate"', JS)
        self.assertIn("Promoção conjunta", JS)
        self.assertIn("candidates});", JS)
        self.assertIn('/api/campaign-import', JS)
        self.assertIn('/api/campaign-import', SERVER)
        self.assertIn('import_campaign_workbook(workbook)', SERVER)
        self.assertIn('catalog_promotions', SERVER)

    def test_campaign_workbook_has_one_explicitly_confirmed_intake_path(self):
        self.assertEqual(HTML.count('id="campaign-source-import-form"'), 1)
        self.assertNotIn('id="campaign-import-form"', HTML)
        self.assertIn('name="source_import_confirm" required', HTML)
        self.assertIn('file.size>2_000_000', JS)
        self.assertIn('form.elements.source_import_confirm.checked', JS)
        self.assertEqual(JS.count('apiWrite("/api/campaign-import","POST"'), 1)
        self.assertIn("nenhum produto é promovido ao catálogo", HTML)
        self.assertIn("UNKNOWN", HTML)

    def test_product_intelligence_readiness_panel_is_wired_to_cloud_api(self):
        self.assertIn('id="pi-readiness"', HTML)
        self.assertIn('/api/product-intelligence/readiness', JS)
        self.assertIn('renderPiReadiness', JS)
        self.assertIn('readiness_only_no_automatic_score_or_approval', SERVER)

    def test_product_intelligence_comparison_is_rendered_in_owner_workspace(self):
        self.assertIn("Contribuição estimada (cenário)", HTML)
        self.assertIn("Posição contribuição", HTML)
        self.assertIn("Cobertura do cenário", HTML)
        self.assertIn("offer.contribution_scenario", JS)
        self.assertIn("group.contribution_comparison_status", JS)
        self.assertIn("Sem cenário atual", JS)

        self.assertIn('id="pi-comparison"', HTML)
        self.assertIn('/api/product-intelligence/comparison', JS)
        self.assertIn("renderPiComparison", JS)
        self.assertIn("delta_vs_lowest_brl", SERVICE)
        self.assertIn("same_product_identity_only_no_profitability_inference", SERVER)

    def test_content_engine_quality_evaluation_is_persisted_and_visible(self):
        self.assertIn("quality_evaluation", SERVICE)
        self.assertIn("quality_evaluation_hash", SERVICE)
        self.assertIn("Avaliação de qualidade ausente, alterada ou bloqueada", SERVICE)
        self.assertIn('item.quality_evaluation?.status', JS)
        self.assertIn('Bloqueios:', JS)
        self.assertIn('Verificações:', JS)

    def test_campaign_approval_snapshot_is_persisted_and_shown_in_workspace(self):
        self.assertIn("campaign_approval_snapshot", SERVICE)
        self.assertIn("Aprovação da campanha ausente, alterada ou desatualizada", SERVICE)
        self.assertIn("campaign_hash", SERVICE)
        self.assertIn("approval.destinations", JS)
        self.assertIn("snapshot vinculado", JS)

    def test_content_engine_packages_are_selectable_in_campaigns(self):
        self.assertIn('approvedPackages', JS)
        self.assertIn('campaignSelect.append(option)', JS)
        self.assertIn('content_package', SERVICE)
        self.assertIn('content-package.json', SERVICE)

    def test_whatsapp_campaign_schedule_is_rendered_from_cloud_source_records(self):
        self.assertIn('id="schedule-list"', HTML)
        self.assertIn('id="schedule-status"', HTML)
        self.assertIn('data.schedule_sources', JS)
        self.assertIn('Responsável principal', JS)
        self.assertIn('Ação das outras duas', JS)
        self.assertIn('scheduleRows.length', JS)
        self.assertIn('não comprova que uma publicação foi realizada', HTML)

    def test_whatsapp_schedule_keeps_simple_semantic_table(self):
        self.assertIn('class="schedule-table"', HTML)
        self.assertIn('aria-label="Calendário operacional da campanha WhatsApp"', HTML)
        self.assertIn('data.schedule_sources', JS)
        self.assertIn('scheduleRows.length', JS)
        css = (WEB / "owner.css").read_text(encoding="utf-8")
        self.assertNotIn('.schedule-table td::before', css)
        self.assertNotIn('schedule-table tr{display:block', css)

    def test_manual_publication_registry_is_owner_scoped_and_non_automating(self):
        self.assertIn('/api/publications', JS)
        self.assertIn('/api/publications', SERVER)
        self.assertIn('ics:publications:read', JS)
        self.assertIn('ics:publications:write', JS)
        self.assertIn('HUMAN_REPORTED', SERVER)
        self.assertIn('campaignHasStaleContent', JS)
        self.assertIn('publication-form', HTML)
        self.assertIn('Registrar publicação realizada', HTML)

    def test_openpost_draft_controls_are_owner_scoped_and_never_publish(self):
        self.assertIn('id="openpost-draft-form"', HTML)
        self.assertIn('id="openpost-campaign"', HTML)
        self.assertIn('id="openpost-content-package"', HTML)
        self.assertIn('id="openpost-draft-list"', HTML)
        self.assertIn('api("/api/openpost/drafts")', JS)
        self.assertIn('apiWrite("/api/openpost/drafts","POST"', JS)
        self.assertIn('openpostRetry', JS)
        self.assertIn('ics:publications:write', JS)
        self.assertIn('/api/openpost/drafts', SERVER)
        self.assertIn('DRAFT_ONLY', SERVER)
        self.assertIn('publish_invoked', SERVER)
        self.assertIn('create_openpost_draft', SERVICE)
        self.assertIn('retry_openpost_draft', SERVICE)
        self.assertIn('approved_for_manual_export', SERVICE)

    def test_llm_governance_panel_displays_provider_capacity_and_deferred_tasks(self):
        self.assertIn('id="llm-governance"', HTML)
        self.assertIn('id="llm-provider-list"', HTML)
        self.assertIn('id="llm-task-list"', HTML)
        self.assertIn('api("/api/llm/overview")', JS)
        self.assertIn('"ics:read"', JS)
        self.assertIn("renderLlmOverview(llmOverview)", JS)
        self.assertIn('/api/llm/overview', SERVER)
        self.assertIn('prompt_storage', SERVER)
        self.assertIn('paid_fallback', SERVER)
        self.assertIn('payload_hash', (ROOT / "src" / "affiliate_automation" / "llm" / "task_queue.py").read_text(encoding="utf-8"))

    def test_market_signals_panel_reads_owner_scoped_cloud_api_without_collection_or_promotion(self):
        self.assertIn('id="market-signals-refresh"', HTML)
        self.assertIn('id="market-signals-list"', HTML)
        self.assertIn('id="market-signals-status"', HTML)
        self.assertIn('/api/market-signals?limit=100', JS)
        self.assertIn('renderMarketSignals', JS)
        self.assertIn('coleta automática: NÃO REALIZADA', JS)
        self.assertIn('aprovação comercial: NÃO REALIZADA', JS)
        self.assertIn('UNVERIFIED', (ROOT / "src" / "affiliate_automation" / "studio" / "market_signals.py").read_text(encoding="utf-8"))

    def test_market_feed_import_form_uses_owner_api_and_explicit_manual_confirmation(self):
        self.assertIn('id="market-feed-import-form"', HTML)
        self.assertIn('name="feed_file"', HTML)
        self.assertIn('name="feed_url"', HTML)
        self.assertIn('name="confirm" required', HTML)
        self.assertIn('id="market-feed-import-status"', HTML)
        self.assertIn('apiWrite("/api/market-feeds/import","POST"', JS)
        self.assertIn('content_base64:await fileToBase64(file)', JS)
        self.assertIn('confirm:form.elements.confirm.checked', JS)
        self.assertIn('observed_at:new Date().toISOString()', JS)
        self.assertIn('file.size>1_000_000', JS)
        self.assertIn('Nenhuma coleta de rede ou promoção foi realizada', JS)

    def test_reported_commerce_dashboard_is_rendered_without_inventing_unknown_values(self):
        self.assertIn('api("/api/dashboard")', JS)
        self.assertIn('renderDashboard(dashboard)', JS)
        self.assertIn('dashboard.unknown_counts', JS)
        self.assertIn('dashboard.data_status==="NO_REPORTS"', JS)
        self.assertIn('ics:dashboard:read', JS)


    def test_campaign_source_rows_expose_original_link_and_field_level_provenance(self):
        self.assertIn('item.original_affiliate_url', JS)
        self.assertIn('item.source_sha256||manifest.source_sha256', JS)
        self.assertIn('manifest.source_filename', JS)
        self.assertIn('item.identity_verification', JS)
        self.assertIn('item.price_brl', JS)
        self.assertIn('item.commission_percent', JS)
        self.assertIn('item.seller', JS)
        self.assertIn('source-provenance-panel', JS)
        self.assertIn('anchor.rel="noopener noreferrer"', JS)
        self.assertIn('anchor.target="_blank"', JS)
        self.assertIn('O ICS não resolve redirecionamentos', JS)
        self.assertIn('id="campaign-source-summary"', HTML)
        self.assertIn('<th>Link original</th>', HTML)
        self.assertIn('Campos sem evidência permanecem UNKNOWN', JS)

    def test_campaign_source_provenance_displays_exact_workbook_row(self):
        self.assertIn('item.source_sheet||"Produtos e links"', JS)
        self.assertIn('item.source_row', JS)
        self.assertIn('Linha de origem (1-based)', JS)
        self.assertIn('"source_sheet": "Produtos e links"', (ROOT / "src" / "affiliate_automation" / "studio" / "campaign_import.py").read_text(encoding="utf-8"))
        self.assertIn('"source_row": source_row', (ROOT / "src" / "affiliate_automation" / "studio" / "campaign_import.py").read_text(encoding="utf-8"))

    def test_product_evidence_intake_is_owner_scoped_and_read_only(self):
        self.assertIn('/api/product-evidence-intake', SERVER)
        self.assertIn('ics:product-intelligence:read', SERVER)
        self.assertIn('principal.subject != self.server.owner_subject', SERVER)
        self.assertIn('PRODUCT-EVIDENCE-INTAKE-001.json', SERVER)
        self.assertIn('self._send(200, intake)', SERVER)
        self.assertIn('self._send(503, {"error": "product_evidence_intake_unavailable"})', SERVER)

    def test_product_evidence_intake_is_visible_without_catalog_promotion(self):
        self.assertIn('id="product-evidence-intake-rows"', HTML)
        self.assertIn('id="product-evidence-intake-summary"', HTML)
        self.assertIn('api("/api/product-evidence-intake")', JS)
        self.assertIn('offer.record_status', JS)
        self.assertIn('sourceRecord?.identity_status==="VERIFIED"', JS)
        self.assertIn('IDENTIDADE_VERIFICADA · EVIDÊNCIAS_COMERCIAIS_PENDENTES', JS)
        self.assertIn('criticalUnknown(offer)', JS)
        self.assertIn('missingCriticalFields(offer)', JS)
        self.assertIn('Ver "+missing.length+" pendências', JS)
        self.assertIn('Elegibilidade do programa', JS)
        self.assertIn('Direitos de mídia', JS)
        self.assertIn('intakeCampaignId="CAMP-"+String(evidenceIntake.source?.sha256||"").slice(0,20)', JS)
        self.assertIn('item.campaign_id===intakeCampaignId && item.source_id===offer.source_id', JS)
        self.assertIn('button.addEventListener("click",()=>openVerification(sourceRecord))', JS)
        self.assertIn('Importe o workbook original para habilitar a conferência.', JS)
        self.assertIn('Identidade já conferida · demais campos exigem evidência própria.', JS)
        self.assertIn('nenhuma promoção automática', JS)
        self.assertIn('with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json"', SERVER)

    def test_owner_evidence_submission_form_is_bound_to_append_only_api(self):
        required_ids = {
            "product-evidence-form", "product-evidence-source",
            "product-evidence-action-status", "product-evidence-observations",
        }
        html_ids = set(re.findall(r'\bid="([^"]+)"', HTML))
        self.assertTrue(required_ids.issubset(html_ids))
        self.assertIn('id="product-evidence-form"', HTML)
        self.assertIn('name="field_name"', HTML)
        self.assertIn('name="source_type"', HTML)
        self.assertIn('name="source_url"', HTML)
        self.assertIn('name="observed_at"', HTML)
        self.assertIn('name="valid_until"', HTML)
        self.assertIn('name="fact"', HTML)
        self.assertIn('name="limitation"', HTML)
        self.assertIn('product-evidence-form', JS)
        self.assertIn('Idempotency-Key', JS)
        self.assertIn('If-Match', JS)
        self.assertIn('productEvidenceIntake.source.sha256', JS)
        self.assertIn('SUBMITTED_UNVERIFIED', JS)
        self.assertIn('/api/product-evidence-intake/', JS)
        self.assertIn('ics:product-intelligence:write', SERVER)
        self.assertIn('product_evidence_ledger', SERVER)
        self.assertIn('verification_status', LEDGER)
        self.assertIn('catalog_promotion', SERVER)

    def test_whatsapp_schedule_exposes_original_sheet_row(self):
        self.assertIn('item.source_row||"UNKNOWN"', JS)
        self.assertIn('<th>Linha na origem</th>', HTML)
        self.assertIn('td.colSpan=11', JS)


    def test_owner_workspace_exposes_hash_bound_inline_human_evidence_review(self):
        self.assertIn('<th>Revisão humana</th>', HTML)
        self.assertIn('id="product-evidence-observations"', HTML)
        self.assertIn('item.review', JS)
        self.assertIn('item.payload_sha256', JS)
        self.assertIn('item.evidence_id', JS)
        self.assertIn('"/review"', JS)
        self.assertIn('decision.value,evidence_sha256:item.payload_sha256', JS)
        self.assertIn('reviewer_note:note.value.trim(),confirm:true', JS)
        self.assertIn('item.freshness_status==="CURRENT"', JS)
        self.assertIn('item.conflict_status==="NO_CONFLICT_DETECTED"', JS)
        self.assertIn('note.required=true', JS)
        self.assertIn('confirm.type="checkbox"', JS)
        self.assertIn('Decisão humana registrada. O catálogo não foi promovido.', JS)
        self.assertIn('promotion', SERVER)
        self.assertIn('[hidden]{display:none!important}', (ROOT / "src" / "affiliate_automation" / "studio" / "web" / "owner.css").read_text(encoding="utf-8"))

    def test_results_show_exclusions_publications_and_received_money(self):
        self.assertIn('id="dashboard-publications"', HTML)
        self.assertIn('<option value="RECEIVED">', HTML)
        self.assertIn('dashboard.rows_excluded', JS)
        self.assertIn('dashboard.overlapping_marketplaces', JS)
        self.assertIn('"data_class","replaces_report_id","publication_id"', JS)


if __name__ == "__main__":
    unittest.main()
