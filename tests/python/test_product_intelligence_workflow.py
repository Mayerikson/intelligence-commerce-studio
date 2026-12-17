import tempfile
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path

from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.product_intelligence_workflow import approve_product_intelligence
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.product_evidence_gate import evaluate_source_readiness


EVIDENCE = [
    {"url": "https://seller.example.org/product", "observed_at": "2026-12-14T12:00:00Z",
     "field_name": "price",
     "fact": "Preço observado R$ 49,90", "limitation": "Preço pode mudar"},
    {"url": "https://affiliate.example.org/panel", "observed_at": "2026-12-14T12:05:00Z",
     "field_name": "commission",
     "fact": "Painel informa elegibilidade aprovada e comissão de 8,5%", "limitation": "Fixture sintética; validar no programa real"},
    {"url": "https://seller.example.org/media-terms", "observed_at": "2026-12-14T12:10:00Z",
     "field_name": "media_rights",
     "fact": "Termos de mídia consultados", "limitation": "Confirmar licença para cada canal"},
    {"url": "https://seller.example.org/seller-profile", "observed_at": "2026-12-14T12:15:00Z",
     "field_name": "seller_identity",
     "fact": "Identidade do vendedor exibida na página oficial", "limitation": "Não prova histórico de desempenho"},
    {"url": "https://seller.example.org/shipping", "observed_at": "2026-12-14T12:20:00Z",
     "field_name": "fulfillment_shipping",
     "fact": "Condições de entrega e frete publicadas", "limitation": "Prazo e custo podem variar por CEP"},
    {"url": "https://seller.example.org/returns", "observed_at": "2026-12-14T12:25:00Z",
     "field_name": "return_policy",
     "fact": "Política de devolução consultada", "limitation": "Confirmar exceções por categoria"},
    {"url": "https://seller.example.org/specifications", "observed_at": "2026-12-14T12:30:00Z",
     "field_name": "product_quality",
     "fact": "Especificações do produto consultadas", "limitation": "Não constitui teste independente de qualidade"},
    {"url": "https://affiliate.example.org/fees", "observed_at": "2026-12-14T12:35:00Z",
     "field_name": "marketplace_fees",
     "fact": "Tabela de taxas do marketplace consultada", "limitation": "Verificar alterações e condições por categoria"},
    {"url": "https://seller.example.org/customer-context", "observed_at": "2026-12-14T12:40:00Z",
     "field_name": "demonstrability",
     "fact": "Página descreve uso e contexto do produto", "limitation": "Não demonstra demanda ou conversão"},
]


def assessment_data(product, offer):
    return {
        "product_id": product["id"], "product_version": product["version"],
        "offer_id": offer["id"], "offer_version": offer["version"],
        "eligibility": "eligible",
        "eligibility_evidence_ids": ["O-" + offer["id"] + "-2"],
        "commission_source": "Painel oficial do programa",
        "commission_evidence_ids": ["O-" + offer["id"] + "-2"],
        "media_rights_notes": "Termos consultados; validar uso por canal.",
        "media_rights_evidence_ids": ["O-" + offer["id"] + "-3"],
        "audience_fit": {
            "status": "documented",
            "target_segment": "Pessoas interessadas em organização doméstica",
            "main_customer_problem": "Dificuldade para organizar pequenos espaços",
            "purchase_context": "Busca por solução prática para uso doméstico",
            "demo_concept": "Demonstrar organização antes/depois sem alegar resultado não medido",
            "differentiation": "Característica específica descrita na página do produto",
            "evidence_ids": ["O-" + offer["id"] + "-9"],
            "note": "Descrição baseada na página consultada; não comprova tamanho de mercado.",
        },
        "risk_review": {
            "seller_identity": {"status": "documented", "evidence_ids": ["O-" + offer["id"] + "-4"], "note": "Identidade apresentada na página oficial."},
            "fulfillment_shipping": {"status": "documented", "evidence_ids": ["O-" + offer["id"] + "-5"], "note": "Condições de entrega e frete registradas."},
            "return_policy": {"status": "documented", "evidence_ids": ["O-" + offer["id"] + "-6"], "note": "Política de devolução registrada."},
            "product_quality": {"status": "documented", "evidence_ids": ["O-" + offer["id"] + "-7"], "note": "Especificações documentadas; sem teste independente."},
            "marketplace_fees": {"status": "documented", "evidence_ids": ["O-" + offer["id"] + "-8"], "note": "Tabela de taxas consultada."},
        },
        "price_observed_at": "2026-12-14T12:00:00Z",
        "price_evidence_ids": ["O-" + offer["id"] + "-1"],
        "criteria": [
            {"name": "utility", "weight": "3", "score": "5",
             "evidence_ids": ["P-" + product["id"] + "-1"], "rationale": "Evidência observada"},
            {"name": "demonstrability", "weight": "2", "score": "4",
             "evidence_ids": ["O-" + offer["id"] + "-9"], "rationale": "Contexto de demonstração documentado"},
            {"name": "price", "weight": "1", "score": "3",
             "evidence_ids": ["O-" + offer["id"] + "-1"], "rationale": "Preço observado"},
        ],
        "shortlist_threshold": "4",
    }


class ProductIntelligenceWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "studio.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store)
        product = self.studio.product({
            "id": "PI-P1", "name": "Produto PI teste",
            "category": "Casa e organização", "status": "candidate",
            "evidence": [EVIDENCE[0] | {"field_name": "utility"}],
        })
        offer = self.studio.offer({
            "product_id": product["id"], "marketplace": "Amazon",
            "external_id": "PI-SKU-1", "url": "https://www.amazon.com.br/dp/PI-SKU-1",
            "price": 49.90, "commission_percent": 8.5, "available": True,
            "evidence": EVIDENCE,
        })
        self.product = product
        self.offer = offer

    def test_source_bound_assessment_rechecks_live_commercial_evidence(self):
        product = self.studio.product({
            "id": "PI-BOUND",
            "name": "Produto vinculado ao intake",
            "category": "Casa e organização",
            "status": "candidate",
            "evidence": [{
                "url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": "2026-12-17T12:00:00Z",
                "fact": "Identidade declarada.",
                "limitation": "Aguardando verificação.",
            }],
        })
        offer = self.studio.offer({
            "product_id": product["id"],
            "marketplace": "Mercado Livre",
            "external_id": "PI-BOUND-1",
            "url": "https://www.mercadolivre.com.br/p/MLB123456",
            "price": 49.90,
            "commission_percent": 8.5,
            "available": True,
            "evidence": EVIDENCE,
        })

        # Model an already-existing offer that becomes source-bound through a
        # separately versioned intake reconciliation. New source-bound offers are
        # correctly blocked earlier unless the nine-field ledger is complete.
        product = self.store.put("product", product["id"], {
            **product, "commercial_evidence_source_id": "ML01",
        }, product["version"])

        class EmptyLedger:
            def __init__(self, store, path):
                self.store = store
            def list_for_source(self, source_id):
                self.source_id = source_id
                return []

        source_lock = MagicMock(wraps=self.store.lock_evidence_source)
        self.store.lock_evidence_source = source_lock
        with patch(
            "affiliate_automation.studio.product_evidence_ledger.ProductEvidenceLedger",
            EmptyLedger,
        ), patch(
            "affiliate_automation.studio.product_intelligence_workflow.evaluate_source_readiness",
            wraps=evaluate_source_readiness,
        ) as readiness_gate:
            with self.assertRaisesRegex(
                ValueError, "Product Intelligence bloqueado: evidências comerciais"
            ):
                self.studio.product_intelligence_assess(
                    assessment_data(product, offer)
                )
        source_lock.assert_any_call("ML01")
        self.assertEqual(readiness_gate.call_args.kwargs["expected_source_id"], "ML01")
        self.assertGreaterEqual(source_lock.call_count, 1)

    def test_final_owner_approval_rechecks_live_commercial_evidence(self):
        product = self.studio.product({
            "id": "PI-APPROVAL-BOUND",
            "name": "Produto para teste de aprovação",
            "category": "Casa e organização",
            "status": "candidate",
            "evidence": [EVIDENCE[0] | {"field_name": "utility"}],
        })
        offer = self.studio.offer({
            "product_id": product["id"], "marketplace": "Amazon",
            "external_id": "PI-APPROVAL-BOUND-1",
            "url": "https://www.amazon.com.br/dp/PI-APPROVAL-BOUND-1",
            "price": 49.90, "commission_percent": 8.5, "available": True,
            "evidence": EVIDENCE,
        })
        product = self.store.put("product", product["id"], {
            **product,
            "status": "approved",
            "commercial_evidence_source_id": "ML01",
        }, product["version"])
        offer = self.store.put("offer", offer["id"], {
            **offer,
            "affiliate_url": "https://affiliate.example.org/link",
            "link_validation": {"status": "valid"},
        }, offer["version"])
        record = {
            "product_id": product["id"],
            "product_version": product["version"],
            "offer_id": offer["id"],
            "offer_version": offer["version"],
            "requires_owner_approval": True,
            "assessment": {"decision": "shortlist", "blocking_gates": []},
        }
        saved = self.store.put(
            "product_intelligence_assessment", "PI-STALE-APPROVAL", record, 0
        )

        class EmptyLedger:
            def __init__(self, store, path):
                self.store = store
            def list_for_source(self, source_id):
                self.source_id = source_id
                return []

        atomic = MagicMock(wraps=self.store.atomic)
        self.store.atomic = atomic
        with patch(
            "affiliate_automation.studio.product_evidence_ledger.ProductEvidenceLedger",
            EmptyLedger,
        ), patch(
            "affiliate_automation.studio.product_intelligence_workflow.evaluate_source_readiness",
            wraps=evaluate_source_readiness,
        ) as readiness_gate:
            with self.assertRaisesRegex(
                ValueError, "Aprovação Product Intelligence bloqueada: evidências comerciais"
            ):
                approve_product_intelligence(self.studio, {
                    "id": saved["id"],
                    "version": saved["version"],
                    "evidence_checked": True,
                    "eligibility_checked": True,
                    "commission_checked": True,
                    "media_rights_checked": True,
                    "scoring_checked": True,
                    "unknowns_acknowledged": True,
                    "owner_note": "Teste de bloqueio por ledger desatualizado.",
                })
        self.assertEqual(readiness_gate.call_args.kwargs["expected_source_id"], "ML01")
        atomic.assert_called_once()
        persisted = self.store.get("product_intelligence_assessment", saved["id"])
        self.assertIsNone(persisted.get("approval"))

    def test_assessment_persists_owner_rubric_and_source_links(self):
        result = self.studio.product_intelligence_assess(
            assessment_data(self.product, self.offer)
        )
        self.assertEqual(result["assessment"]["decision"], "shortlist")
        self.assertEqual(result["assessment"]["score"], "4.33")
        self.assertTrue(result["requires_owner_approval"])
        self.assertEqual(len(result["evidence"]), 10)
        self.assertEqual(result["inputs"]["commission_evidence_ids"],
                         ["O-" + self.offer["id"] + "-2"])
        self.assertFalse(self.studio.product_intelligence_list()[0]["stale"])

    def test_identical_assessment_is_idempotent(self):
        data = assessment_data(self.product, self.offer)
        first = self.studio.product_intelligence_assess(data)
        second = self.studio.product_intelligence_assess(data)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(len(self.store.list("product_intelligence_assessment")), 1)

    def test_stale_product_or_offer_revision_is_rejected(self):
        data = assessment_data(self.product, self.offer)
        self.studio.product(self.product | {"audience": "Público atualizado"})
        with self.assertRaisesRegex(ValueError, "Produto mudou"):
            self.studio.product_intelligence_assess(data)
        refreshed_product = self.store.get("product", self.product["id"])
        data = assessment_data(refreshed_product, self.offer)
        self.studio.offer(self.offer | {"price": 59.90})
        with self.assertRaisesRegex(ValueError, "Oferta mudou"):
            self.studio.product_intelligence_assess(data)

    def test_unknown_eligibility_holds_even_with_complete_numeric_score(self):
        data = assessment_data(self.product, self.offer)
        data["eligibility"] = "unknown"
        data["eligibility_evidence_ids"] = []
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["assessment"]["decision"], "hold")
        self.assertIn("AFFILIATE_ELIGIBILITY_UNKNOWN",
                      result["assessment"]["blocking_gates"])

    def test_unlinked_or_missing_price_evidence_is_rejected(self):
        data = assessment_data(self.product, self.offer)
        data["price_evidence_ids"] = ["O-NOT-FOUND-1"]
        with self.assertRaisesRegex(ValueError, "inexistente"):
            self.studio.product_intelligence_assess(data)
        data = assessment_data(self.product, self.offer)
        data["price_evidence_ids"] = ["O-" + self.offer["id"] + "-2"]
        with self.assertRaisesRegex(ValueError, "corresponder"):
            self.studio.product_intelligence_assess(data)

    def test_unknown_or_unavailable_offer_cannot_be_shortlisted(self):
        data = assessment_data(self.product, self.offer)
        self.studio.offer(self.offer | {"available": None})
        current_offer = self.store.get("offer", self.offer["id"])
        data = assessment_data(self.product, current_offer)
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["assessment"]["decision"], "hold")
        self.assertIn("OFFER_AVAILABILITY_UNKNOWN", result["assessment"]["blocking_gates"])

    def test_rejected_catalog_product_cannot_be_shortlisted(self):
        self.studio.product(self.product | {"status": "rejected"})
        refreshed = self.store.get("product", self.product["id"])
        with self.assertRaisesRegex(ValueError, "Produto rejeitado"):
            self.studio.product_intelligence_assess(assessment_data(refreshed, self.offer))

    def test_source_bound_readiness_rechecks_expected_source_and_blocks_incomplete_ledger(self):
        product = self.store.get("product", self.product["id"])
        self.store.put("product", product["id"], {
            **product, "commercial_evidence_source_id": "ML01",
        }, product["version"])

        class EmptyLedger:
            def __init__(self, store, path):
                self.store = store
            def list_for_source(self, source_id):
                self.source_id = source_id
                return []

        source_lock = MagicMock(wraps=self.store.lock_evidence_source)
        self.store.lock_evidence_source = source_lock
        with patch(
            "affiliate_automation.studio.product_evidence_ledger.ProductEvidenceLedger",
            EmptyLedger,
        ), patch(
            "affiliate_automation.studio.product_intelligence_workflow.evaluate_source_readiness",
            wraps=evaluate_source_readiness,
        ) as readiness_gate:
            rows = self.studio.product_intelligence_readiness()

        self.assertEqual(readiness_gate.call_args.kwargs["expected_source_id"], "ML01")
        row = next(item for item in rows if item["product_id"] == product["id"])
        self.assertEqual(row["readiness"], "ACTION_REQUIRED")
        self.assertTrue(any(
            gap.startswith("COMMERCIAL_EVIDENCE:")
            for gap in row["gaps"]
        ))
        source_lock.assert_any_call("ML01")

    def test_readiness_report_lists_missing_inputs_without_inventing_score(self):
        rows = self.studio.product_intelligence_readiness()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["product_id"], self.product["id"])
        self.assertEqual(row["offer_id"], self.offer["id"])
        self.assertEqual(row["readiness"], "ACTION_REQUIRED")
        self.assertIn("PI_ASSESSMENT_NOT_CREATED", row["gaps"])
        self.assertIn("AFFILIATE_LINK_NOT_VALIDATED", row["gaps"])
        self.assertIsNone(row["assessment_decision"])
        self.assertNotIn("score", row)

    def test_readiness_report_tracks_assessment_and_current_versions(self):
        self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        rows = self.studio.product_intelligence_readiness()
        self.assertEqual(rows[0]["assessment_decision"], "shortlist")
        self.assertFalse(rows[0]["assessment_stale"])
        self.assertFalse(rows[0]["approval_current"])
        self.assertIn("PI_OWNER_APPROVAL_REQUIRED", rows[0]["gaps"])
        self.studio.offer(self.offer | {"price": 51.0})
        refreshed = self.studio.product_intelligence_readiness()[0]
        self.assertTrue(refreshed["assessment_stale"])
        self.assertIn("PI_ASSESSMENT_STALE", refreshed["gaps"])

    def test_readiness_checks_claim_specific_evidence_and_reports_latest_observation(self):
        data = assessment_data(self.product, self.offer)
        data["eligibility"] = "unknown"
        data["eligibility_evidence_ids"] = []
        data["media_rights_notes"] = None
        data["media_rights_evidence_ids"] = []
        result = self.studio.product_intelligence_assess(data)
        row = self.studio.product_intelligence_readiness()[0]
        self.assertEqual(row["assessment_id"], result["id"])
        self.assertEqual(row["assessment_count"], 1)
        self.assertEqual(row["latest_evidence_observed_at"], "2026-12-14T12:40:00Z")
        self.assertIn("AFFILIATE_ELIGIBILITY_NOT_CONFIRMED", row["gaps"])
        self.assertIn("ELIGIBILITY_EVIDENCE_MISSING", row["gaps"])
        self.assertIn("MEDIA_RIGHTS_UNKNOWN", row["gaps"])
        self.assertIn("MEDIA_RIGHTS_EVIDENCE_MISSING", row["gaps"])

    def test_documented_audience_fit_is_evidence_linked_and_not_auto_scored(self):
        result = self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        audience = result["inputs"]["audience_fit"]
        self.assertEqual(audience["status"], "documented")
        self.assertEqual(audience["target_segment"], "Pessoas interessadas em organização doméstica")
        self.assertEqual(audience["evidence_ids"], ["O-" + self.offer["id"] + "-9"])
        self.assertEqual(result["assessment"]["decision"], "shortlist")
        self.assertNotIn("audience_score", result["assessment"])

    def test_audience_and_risk_register_metadata_do_not_change_rubric_score(self):
        documented = assessment_data(self.product, self.offer)
        unknown = assessment_data(self.product, self.offer)
        unknown["audience_fit"] = {
            "status": "unknown",
            "target_segment": "",
            "main_customer_problem": "",
            "purchase_context": "",
            "demo_concept": "",
            "differentiation": "",
            "evidence_ids": [],
            "note": "",
        }
        unknown["risk_review"] = {
            factor: {"status": "unknown", "evidence_ids": [], "note": ""}
            for factor in (
                "seller_identity", "fulfillment_shipping", "return_policy",
                "product_quality", "marketplace_fees",
            )
        }
        documented_result = self.studio.product_intelligence_assess(documented)
        unknown_result = self.studio.product_intelligence_assess(unknown)
        self.assertEqual(
            documented_result["assessment"]["score"],
            unknown_result["assessment"]["score"],
        )
        self.assertEqual(
            documented_result["assessment"]["blocking_gates"],
            unknown_result["assessment"]["blocking_gates"],
        )
        self.assertEqual(documented_result["assessment"]["decision"], "shortlist")
        self.assertEqual(unknown_result["assessment"]["decision"], "shortlist")
        self.assertNotIn("audience_score", documented_result["assessment"])
        self.assertNotIn("risk_score", documented_result["assessment"])

    def test_missing_audience_fit_defaults_unknown_and_readiness_reports_gap(self):
        data = assessment_data(self.product, self.offer)
        data.pop("audience_fit")
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["inputs"]["audience_fit"]["status"], "unknown")
        row = self.studio.product_intelligence_readiness()[0]
        self.assertEqual(row["audience_fit_status"], "UNKNOWN")
        self.assertIn("AUDIENCE_FIT_EVIDENCE_UNKNOWN", row["gaps"])

    def test_documented_audience_fit_requires_segment_problem_evidence_and_note(self):
        data = assessment_data(self.product, self.offer)
        data["audience_fit"]["evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "exige ao menos uma evidência"):
            self.studio.product_intelligence_assess(data)
        data = assessment_data(self.product, self.offer)
        data["audience_fit"]["target_segment"] = ""
        with self.assertRaisesRegex(ValueError, "exige segmento, problema e nota"):
            self.studio.product_intelligence_assess(data)
        data = assessment_data(self.product, self.offer)
        data["audience_fit"]["note"] = ""
        with self.assertRaisesRegex(ValueError, "exige segmento, problema e nota"):
            self.studio.product_intelligence_assess(data)

    def test_unknown_audience_fit_cannot_contain_unverified_hypotheses(self):
        data = assessment_data(self.product, self.offer)
        data["audience_fit"] = {
            "status": "unknown", "target_segment": "Público presumido",
            "evidence_ids": [], "note": ""
        }
        with self.assertRaisesRegex(ValueError, "UNKNOWN não pode conter hipóteses"):
            self.studio.product_intelligence_assess(data)

    def test_complete_risk_register_is_evidence_linked_and_not_a_numeric_score(self):
        result = self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        risk = result["inputs"]["risk_review"]
        self.assertEqual(result["inputs"]["risk_review_status"], "COMPLETE")
        self.assertEqual(risk["seller_identity"]["evidence_ids"], ["O-" + self.offer["id"] + "-4"])
        self.assertEqual(result["assessment"]["decision"], "shortlist")
        self.assertNotIn("risk_score", result["assessment"])

    def test_missing_risk_register_defaults_to_unknown_and_readiness_reports_gaps(self):
        data = assessment_data(self.product, self.offer)
        data.pop("risk_review")
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["inputs"]["risk_review_status"], "INCOMPLETE")
        row = self.studio.product_intelligence_readiness()[0]
        self.assertEqual(row["risk_review_status"], "INCOMPLETE")
        for gap in (
            "SELLER_IDENTITY_EVIDENCE_UNKNOWN",
            "FULFILLMENT_SHIPPING_EVIDENCE_UNKNOWN",
            "RETURN_POLICY_EVIDENCE_UNKNOWN",
            "PRODUCT_QUALITY_EVIDENCE_UNKNOWN",
            "MARKETPLACE_FEES_EVIDENCE_UNKNOWN",
        ):
            self.assertIn(gap, row["gaps"])

    def test_documented_risk_factor_requires_owned_evidence_and_note(self):
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["seller_identity"]["evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "exige ao menos uma evidência"):
            self.studio.product_intelligence_assess(data)
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["seller_identity"]["note"] = ""
        with self.assertRaisesRegex(ValueError, "note é obrigatório"):
            self.studio.product_intelligence_assess(data)

    def test_not_applicable_risk_factor_requires_reason_and_cannot_attach_evidence(self):
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["fulfillment_shipping"] = {
            "status": "not_applicable", "evidence_ids": [], "note": ""
        }
        with self.assertRaisesRegex(ValueError, "note é obrigatório"):
            self.studio.product_intelligence_assess(data)
        data["risk_review"]["fulfillment_shipping"]["note"] = "Não aplicável a este canal."
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["inputs"]["risk_review"]["fulfillment_shipping"]["status"], "not_applicable")

    def test_unknown_risk_factor_remains_unranked_and_does_not_invent_a_blocking_score(self):
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["return_policy"] = {"status": "unknown", "evidence_ids": [], "note": ""}
        result = self.studio.product_intelligence_assess(data)
        self.assertEqual(result["assessment"]["decision"], "shortlist")
        self.assertEqual(result["inputs"]["risk_review_status"], "INCOMPLETE")
        row = self.studio.product_intelligence_readiness()[0]
        self.assertIn("RETURN_POLICY_EVIDENCE_UNKNOWN", row["gaps"])

    def test_assessment_rejects_known_commission_without_source_evidence(self):
        data = assessment_data(self.product, self.offer)
        data["commission_evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "commission_evidence_ids exige ao menos uma evidência"):
            self.studio.product_intelligence_assess(data)

    def test_readiness_assessment_is_scoped_to_each_offer_not_only_product(self):
        other_offer = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-2", "url": "https://www.mercadolivre.com.br/PI-SKU-2",
            "price": 59.90, "commission_percent": 6.0, "available": True,
            "evidence": EVIDENCE,
        })
        self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        rows = {row["offer_id"]: row for row in self.studio.product_intelligence_readiness()}
        self.assertEqual(rows[self.offer["id"]]["assessment_decision"], "shortlist")
        self.assertEqual(rows[self.offer["id"]]["assessment_count"], 1)
        self.assertIsNone(rows[other_offer["id"]]["assessment_id"])
        self.assertIn("PI_ASSESSMENT_NOT_CREATED", rows[other_offer["id"]]["gaps"])

    def test_marketplace_comparison_ranks_only_offers_for_same_product(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-LOWER", "url": "https://www.mercadolivre.com.br/PI-SKU-LOWER",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["comparison_status"], "COMPARABLE_OFFERS")
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertEqual(rows[self.offer["id"]]["price_rank"], 2)
        self.assertEqual(rows[second["id"]]["price_rank"], 1)
        self.assertEqual(rows[self.offer["id"]]["commission_rank"], 1)
        self.assertEqual(rows[second["id"]]["commission_rank"], 2)
        self.assertEqual(rows[second["id"]]["delta_vs_lowest_brl"], 0.0)
        self.assertIn("Frete, taxas, devoluções", groups[0]["limitations"][2])

    def test_marketplace_comparison_assigns_equal_values_equal_ranks(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-TIE-1", "url": "https://www.mercadolivre.com.br/PI-SKU-TIE-1",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        third = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Shopee",
            "external_id": "PI-SKU-TIE-2", "url": "https://shopee.com.br/PI-SKU-TIE-2",
            "price": 39.90, "commission_percent": 5.0, "available": True,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertEqual(rows[second["id"]]["price_rank"], 1)
        self.assertEqual(rows[third["id"]]["price_rank"], 1)
        self.assertEqual(rows[second["id"]]["commission_rank"], 2)
        self.assertEqual(rows[third["id"]]["commission_rank"], 2)

    def test_marketplace_comparison_keeps_unknown_values_unranked(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Shopee",
            "external_id": "PI-SKU-UNKNOWN", "url": "https://shopee.com.br/PI-SKU-UNKNOWN",
            "price": None, "commission_percent": None, "available": None,
            "evidence": EVIDENCE,
        })
        groups = self.studio.product_intelligence_comparison()
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertIsNone(rows[second["id"]]["price_rank"])
        self.assertIsNone(rows[second["id"]]["commission_rank"])
        self.assertIsNone(rows[second["id"]]["price_brl"])

    def test_contribution_comparison_ranks_only_when_every_offer_has_current_complete_scenario(self):
        second = self.studio.offer({
            "product_id": self.product["id"], "marketplace": "Mercado Livre",
            "external_id": "PI-SKU-CONTRIBUTION-2",
            "url": "https://www.mercadolivre.com.br/PI-SKU-CONTRIBUTION-2",
            "price": 59.90, "commission_percent": 6.0, "available": True,
            "evidence": EVIDENCE,
        })
        base_costs = {
            "production_cost_cents": 100, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        }
        self.studio.profitability({"offer_id": self.offer["id"],
                                   "offer_version": self.offer["version"], **base_costs})
        groups = self.studio.product_intelligence_comparison()
        self.assertEqual(groups[0]["contribution_comparison_status"], "INCOMPLETE_SCENARIO_COVERAGE")
        self.assertTrue(all(row["contribution_rank"] is None for row in groups[0]["offers"]))
        self.studio.profitability({"offer_id": second["id"],
                                   "offer_version": second["version"], **base_costs})
        groups = self.studio.product_intelligence_comparison()
        self.assertEqual(groups[0]["contribution_comparison_status"], "SCENARIO_COMPARABLE")
        rows = {row["offer_id"]: row for row in groups[0]["offers"]}
        self.assertIsNotNone(rows[self.offer["id"]]["contribution_scenario"])
        self.assertEqual(rows[self.offer["id"]]["contribution_scenario"]["basis"], "owner_supplied_scenario")
        self.assertFalse(rows[self.offer["id"]]["contribution_scenario"]["actual_payout"])
        self.assertEqual(rows[self.offer["id"]]["contribution_rank"], 1)
        self.assertEqual(rows[second["id"]]["contribution_rank"], 2)

    def test_profitability_scenario_is_versioned_per_offer_and_latest_cost_inputs_replace_prior_scenario(self):
        first = self.studio.profitability({
            "offer_id": self.offer["id"], "offer_version": self.offer["version"],
            "production_cost_cents": 100, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        })
        second = self.studio.profitability({
            "offer_id": self.offer["id"], "offer_version": self.offer["version"],
            "production_cost_cents": 500, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        })
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(second["version"], first["version"] + 1)
        groups = self.studio.product_intelligence_comparison()
        row = groups[0]["offers"][0]
        self.assertEqual(row["contribution_scenario"]["analysis_id"], second["id"])
        self.assertEqual(row["contribution_scenario"]["analysis_version"], second["version"])
        self.assertEqual(row["contribution_scenario"]["estimated_operating_costs_cents"], 500)

    def test_contribution_comparison_ignores_scenarios_from_stale_offer_versions(self):
        self.studio.profitability({
            "offer_id": self.offer["id"], "offer_version": self.offer["version"],
            "production_cost_cents": 0, "promotion_cost_cents": 0,
            "marketplace_fee_cents": 0, "payment_processing_cost_cents": 0,
            "shipping_cost_cents": 0, "return_reserve_cents": 0,
            "tax_cost_cents": 0, "other_operating_cost_cents": 0,
        })
        self.studio.offer(self.offer | {"price": 55})
        groups = self.studio.product_intelligence_comparison()
        self.assertEqual(groups[0]["contribution_comparison_status"], "INCOMPLETE_SCENARIO_COVERAGE")
        self.assertIsNone(groups[0]["offers"][0]["contribution_scenario"])
        self.assertIsNone(groups[0]["offers"][0]["contribution_rank"])

    def test_assessment_is_marked_stale_after_product_or_offer_changes(self):
        result = self.studio.product_intelligence_assess(assessment_data(self.product, self.offer))
        self.studio.offer(self.offer | {"price": 55})
        rows = self.studio.product_intelligence_list()
        self.assertEqual(rows[0]["id"], result["id"])
        self.assertTrue(rows[0]["stale"])

    def test_product_evidence_requires_safe_https_url_at_ingest(self):
        invalid_urls = (
            "http://seller.example.org/product",
            "javascript:alert(1)",
            "https:///missing-host",
            "https://user:pass@seller.example.org/product",
            "https://seller.example.org/product#fragment",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    self.studio.product(self.product | {
                        "evidence": [EVIDENCE[0] | {"url": url}]
                    })

    def test_product_evidence_rejects_malformed_port_at_ingest(self):
        with self.assertRaisesRegex(ValueError, "porta válida"):
            self.studio.product(self.product | {
                "evidence": [EVIDENCE[0] | {
                    "url": "https://seller.example.org:bad/product"
                }]
            })

    def test_offer_evidence_requires_safe_https_url_at_ingest(self):
        with self.assertRaises(ValueError):
            self.studio.offer(self.offer | {
                "evidence": [EVIDENCE[0] | {
                    "url": "http://seller.example.org/product"
                }]
            })

    def test_risk_review_rejects_unrecognized_nested_fields(self):
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["seller_identity"]["reliability_score"] = 5
        with self.assertRaisesRegex(ValueError, "risk_review.seller_identity contém campos inválidos"):
            self.studio.product_intelligence_assess(data)

    def test_risk_review_rejects_unknown_top_level_factors(self):
        data = assessment_data(self.product, self.offer)
        data["risk_review"]["seller_rating"] = {
            "status": "documented",
            "evidence_ids": ["O-" + self.offer["id"] + "-4"],
            "note": "Fonte",
        }
        with self.assertRaisesRegex(ValueError, "risk_review contém fatores inválidos"):
            self.studio.product_intelligence_assess(data)


if __name__ == "__main__":
    unittest.main()
