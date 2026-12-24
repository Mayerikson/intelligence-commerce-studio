"""Real local workflow tests. All external transports are mocked or disabled."""
import http.client
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from affiliate_automation.studio.scoring import commercial_score, segment, WEIGHTS
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.service import Studio, CHANNELS
from affiliate_automation.studio.providers import (Settings, ProviderBlocked, OpenRouter,
                                                   BraveSearch, marketplace_url)
from affiliate_automation.studio.web import server

EVIDENCE=[dict(url='https://www.amazon.com.br/dp/EXAMPLE',observed_at='2026-12-13T00:00:00Z',
               fact='Dado sintético exclusivo do teste',limitation='Não é pesquisa comercial')]


def product_data():
    return dict(id='TEST-P',name='Produto de teste',category='Beleza e cuidados pessoais',
                evidence=EVIDENCE,status='candidate')


def editorial_review_payload(**changes):
    return {
        "point_of_view": "Comparar a capacidade documentada antes de escolher o organizador.",
        "original_value": "Explicar como comparar compartimentos e limitações sem simular uso.",
        "editorial_identity": "Linguagem objetiva, educativa e transparente sobre fontes e limites.",
        "series_context": "Conteúdo avulso: guia de comparação sem vínculo com uma série.",
        "demonstration_basis": "source_only",
        "demonstration_note": "Não houve teste próprio; usar somente fatos documentados e declarar limitações.",
        "demonstration_reference": None,
        "point_of_view_checked": True,
        "original_value_checked": True,
        "editorial_identity_checked": True,
        "series_context_checked": True,
        "claim_proportionality_checked": True,
        "no_fabricated_experience_checked": True,
        "no_fabricated_social_proof_checked": True,
        "no_mass_template_checked": True,
    } | changes


from gate_test_support import authorized_settings,synthetic_environment

class StudioTests(unittest.TestCase):
    def setUp(self):
        env=synthetic_environment();env.start();self.addCleanup(env.stop)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'studio.sqlite3'
        self.store=Store(self.path)
        self.addCleanup(lambda:self.store.db.close())
        self.s=Studio(self.store)

    def setup_offer(self,market='Amazon',channels=None):
        p=self.s.product(product_data())
        p=self.s.approve_product({
            "id": p["id"], "version": p["version"], "identity_checked": True,
            "evidence_checked": True, "category_checked": True, "rights_checked": True,
            "owner_note": "Fixture sintética; aprovação explícita do proprietário.",
        })
        url='https://www.amazon.com.br/dp/EXAMPLE' if market=='Amazon' else 'https://www.mercadolivre.com.br/p/EXAMPLE'
        o=self.s.offer(dict(product_id=p['id'],marketplace=market,external_id='SKU',url=url,
                            price=40,commission_percent=10,available=True,evidence=EVIDENCE))
        o=self.s.link(dict(offer_id=o['id'],version=o['version'],affiliate_url=url,
                          resolved_url=url,note='Somente fixture de teste',channels=channels or list(CHANNELS),
                          destination_matches=True,official_generator=True,tag_preserved=True,channel_allowed=True))
        return p,o

    def setup_content(self,market='Amazon',channels=None):
        p,o=self.setup_offer(market,channels)
        c=self.s.generate(dict(product_id=p['id'],offer_id=o['id'],channels=channels or list(CHANNELS)))
        c=self.s.approve_content(dict(id=c['id'],version=c['version'],claims_checked=True,
                rights_checked=True,disclosure_checked=True,link_checked=True,rights_note='Ativo sintético do teste'))
        return p,o,c

    def _add_product_intelligence_shortlist(self, product, offer, decision="shortlist", approve=True):
        assessment = self.store.put("product_intelligence_assessment", "PI-CONTENT-TEST", {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "assessment": {"decision": decision, "score": "4.5", "blocking_gates": []},
            "requires_owner_approval": True, "created_at": "2026-12-15T12:00:00Z",
        }, 0)
        if approve and decision == "shortlist":
            return self.s.approve_product_intelligence({
                "id": assessment["id"], "version": assessment["version"],
                "evidence_checked": True, "eligibility_checked": True,
                "commission_checked": True, "media_rights_checked": True,
                "scoring_checked": True, "unknowns_acknowledged": True,
                "owner_note": "Shortlist conferida na fixture de teste.",
            })
        return assessment

    def test_content_engine_package_is_persisted_and_human_approved_by_hash(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Dificuldade para organizar pequenos espaços",
            "objective": "Apresentar fatos documentados para comparação",
            "channel": "Instagram", "duration_seconds": 30,
        })
        self.assertEqual(package["status"], "draft")
        self.assertEqual(package["package"]["brief"]["channel"], "Instagram")
        self.assertIn("Dado sintético exclusivo do teste", package["package"]["script"])
        self.assertEqual(package["content_hash"], self.s.store.get("content_package", package["id"])["content_hash"])
        self.assertTrue(package["package"]["quality_gates"])
        self.assertEqual(package["quality_evaluation"]["status"], "REVIEWABLE")
        self.assertEqual(package["quality_evaluation"]["schema_version"], "ics.content-evaluation.v2")
        self.assertEqual(package["quality_evaluation"]["blockers"], [])
        self.assertEqual(
            package["quality_evaluation_hash"],
            __import__("affiliate_automation.studio.store", fromlist=["digest"]).digest(
                package["quality_evaluation"]
            ),
        )
        approved = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Direitos conferidos na fixture.",
        })
        self.assertEqual(approved["status"], "approved_for_manual_export")
        self.assertEqual(approved["approval"]["content_hash"], package["content_hash"])
        self.assertEqual(approved["approval"]["destination"], "Instagram")

    def test_narrative_arc_uses_existing_approved_package_flow(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        payload = {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos", "channel": "Instagram",
        }
        legacy = self.s.generate_content_package(payload)
        self.assertNotIn("narrative_plan", legacy)
        plan = {"preferred": "measured_fit", "evidence_tags": {
            f"P-{product['id']}-1": ["dimensions"]}, "reviewer_attested": True}
        arc = self.s.generate_content_package(dict(payload, narrative=plan))
        self.assertEqual(arc["narrative_plan"]["selected"], "measured_fit")
        self.assertEqual(arc["status"], "draft")
        self.assertIsNone(arc["approval"])
        self.assertEqual(arc["quality_evaluation"]["status"], "REVIEWABLE")
        self.assertEqual(arc["package_version"], legacy["package_version"] + 1)
        fallback = self.s.generate_content_package(dict(payload, narrative=dict(plan, evidence_tags={})))
        self.assertEqual(fallback["narrative_plan"]["selected"], "source_only_guide")
        with self.assertRaisesRegex(ValueError, "Revisão humana"):
            self.s.generate_content_package(dict(payload, narrative=dict(plan, reviewer_attested=False)))

    def test_narration_preflight_requires_currently_approved_content_package(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        with self.assertRaisesRegex(ValueError, "sem aprovação vigente"):
            self.s.prepare_narration_request({
                "id": package["id"], "version": package["version"],
                "destination": "Instagram",
            })

    def test_narration_preflight_is_hash_bound_and_idempotent_without_selecting_voice(self):
        import hashlib
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        approved = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(),
            "rights_note": "Direitos conferidos na fixture.",
        })
        payload = {
            "id": package["id"], "version": approved["version"],
            "destination": "Instagram",
        }
        first = self.s.prepare_narration_request(payload)
        second = self.s.prepare_narration_request(payload)
        expected_text = "\n\n".join(
            scene["voice_over"] for scene in package["package"]["scenes"]
        )
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["version"], second["version"])
        self.assertEqual(first["voice_over_text"], expected_text)
        self.assertEqual(
            first["voice_over_sha256"],
            hashlib.sha256(expected_text.encode("utf-8")).hexdigest(),
        )
        self.assertEqual(first["content_hash"], package["content_hash"])
        self.assertEqual(first["destination"], "Instagram")
        self.assertEqual(first["status"], "PREPARED_PROVIDER_UNSELECTED")
        self.assertIsNone(first["provider_id"])
        self.assertIsNone(first["voice_id"])
        self.assertEqual(first["audio_status"], "NOT_GENERATED")
        self.assertIn(package["package"]["affiliate_disclosure"], first["voice_over_text"])
        self.assertEqual(self.s.checked_narration_request(first["id"]), first)

    def test_narration_preflight_rejects_tampered_request_text(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        approved = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(),
            "rights_note": "Direitos conferidos na fixture.",
        })
        request = self.s.prepare_narration_request({
            "id": package["id"], "version": approved["version"],
            "destination": "Instagram",
        })
        stored = self.store.get("narration_request", request["id"])
        stored["voice_over_text"] += "\nTexto adulterado."
        self.store.put("narration_request", stored["id"], stored, stored["version"])
        with self.assertRaisesRegex(ValueError, "desatualizada ou foi alterada"):
            self.s.checked_narration_request(request["id"])

    def test_narration_preflight_becomes_ineligible_after_offer_revision_changes(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        approved = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(),
            "rights_note": "Direitos conferidos na fixture.",
        })
        request = self.s.prepare_narration_request({
            "id": package["id"], "version": approved["version"],
            "destination": "Instagram",
        })
        self.s.offer(offer | {"version": offer["version"], "price": 45})
        with self.assertRaisesRegex(ValueError, "Produto ou oferta mudou"):
            self.s.checked_narration_request(request["id"])

    def test_content_engine_requires_ce012_review_and_binds_it_to_approval_hash(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        approval = {
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "rights_note": "Direitos e limitações conferidos.",
        }
        with self.assertRaisesRegex(ValueError, "Rubrica editorial CE-012 obrigatória"):
            self.s.approve_content_package(approval)

        incomplete = editorial_review_payload(no_fabricated_experience_checked=False)
        with self.assertRaisesRegex(ValueError, "Atestação editorial CE-012 obrigatória"):
            self.s.approve_content_package(approval | {"editorial_review": incomplete})

        unsupported_test = editorial_review_payload(
            demonstration_basis="owner_tested", demonstration_reference=None
        )
        with self.assertRaisesRegex(ValueError, "Teste próprio exige referência"):
            self.s.approve_content_package(approval | {"editorial_review": unsupported_test})
        malformed_basis = editorial_review_payload(demonstration_basis=[])
        with self.assertRaisesRegex(ValueError, "Base de demonstração CE-012 inválida"):
            self.s.approve_content_package(approval | {"editorial_review": malformed_basis})

        approved = self.s.approve_content_package(
            approval | {"editorial_review": editorial_review_payload()}
        )
        review = approved["approval"]["editorial_review"]
        self.assertEqual(review["schema_version"], "ics.ce012-editorial-review.v1")
        self.assertEqual(review["demonstration_basis"], "source_only")
        self.assertTrue(review["no_fabricated_experience_checked"])

        stored = self.s.store.get("content_package", package["id"])
        stored["approval"]["editorial_review"]["original_value"] = "Valor alterado após aprovação."
        self.s.store.put("content_package", stored["id"], stored, stored["version"])
        with self.assertRaisesRegex(ValueError, "Hash da revisão humana do pacote"):
            self.s.checked_content_package(package["id"])

    def test_legacy_content_engine_approval_without_ce012_remains_compatible(self):
        from affiliate_automation.studio.store import digest
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        rights_note = "Aprovação histórica anterior à rubrica CE-012."
        stored = self.s.store.get("content_package", package["id"])
        stored["status"] = "approved_for_manual_export"
        stored["approval"] = {
            "actor": "owner", "at": "2026-12-16T12:00:00Z",
            "content_hash": stored["content_hash"], "destination": "Instagram",
            "rights_note": rights_note,
            "review_hash": digest({
                "content_hash": stored["content_hash"],
                "destination": "Instagram",
                "rights_note": rights_note,
            }),
            "decision": "approved_for_manual_export",
        }
        self.s.store.put("content_package", stored["id"], stored, stored["version"])
        self.assertEqual(
            self.s.checked_content_package(package["id"])["status"],
            "approved_for_manual_export",
        )

    def test_content_engine_approval_rejects_missing_or_tampered_quality_evaluation(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        stored = self.s.store.get("content_package", package["id"])
        stored["quality_evaluation"]["status"] = "REVIEWABLE"
        stored["quality_evaluation"]["blockers"] = ["BLOCKED_FOR_TEST"]
        stored = self.s.store.put("content_package", stored["id"], stored, stored["version"])
        with self.assertRaisesRegex(ValueError, "Avaliação de qualidade ausente, alterada ou bloqueada"):
            self.s.approve_content_package({
                "id": package["id"], "version": stored["version"],
                "destination": "Instagram", "claims_checked": True,
                "rights_checked": True, "disclosure_checked": True,
                "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Teste.",
            })

    def test_content_engine_export_rejects_blocked_quality_evaluation_after_approval(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        approved = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Teste de exportação.",
        })
        stored = self.s.store.get("content_package", approved["id"])
        stored["quality_evaluation"]["status"] = "BLOCKED"
        stored["quality_evaluation"]["blockers"] = ["BLOCKED_FOR_EXPORT_TEST"]
        stored["quality_evaluation_hash"] = __import__(
            "affiliate_automation.studio.store", fromlist=["digest"]
        ).digest(stored["quality_evaluation"])
        self.s.store.put("content_package", stored["id"], stored, stored["version"])
        with self.assertRaisesRegex(ValueError, "Avaliação de qualidade ausente, alterada ou bloqueada"):
            self.s.checked_content_package(package["id"])

    def test_content_engine_requires_explicit_owner_approved_product_intelligence(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        assessment = self._add_product_intelligence_shortlist(product, offer, approve=False)
        payload = {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        }
        with self.assertRaisesRegex(ValueError, "Aprovação humana do Product Intelligence"):
            self.s.generate_content_package(payload)
        with self.assertRaisesRegex(ValueError, "Todos os itens da revisão humana"):
            self.s.approve_product_intelligence({
                "id": assessment["id"], "version": assessment["version"],
                "evidence_checked": True, "eligibility_checked": True,
                "commission_checked": True, "media_rights_checked": True,
                "scoring_checked": True, "unknowns_acknowledged": False,
                "owner_note": "Revisão incompleta.",
            })
        approved = self.s.approve_product_intelligence({
            "id": assessment["id"], "version": assessment["version"],
            "evidence_checked": True, "eligibility_checked": True,
            "commission_checked": True, "media_rights_checked": True,
            "scoring_checked": True, "unknowns_acknowledged": True,
            "owner_note": "Todos os dados e limitações foram conferidos.",
        })
        self.assertTrue(approved["owner_approved"])
        current = self.s.product_intelligence_list(product["id"])[0]
        self.assertTrue(current["approval_current"])
        package = self.s.generate_content_package(payload)
        self.assertEqual(package["status"], "draft")
        self.assertEqual(package["product_intelligence_version"], approved["version"])

    def test_campaign_accepts_approved_content_engine_package_and_exports_manually(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Dificuldade para organizar pequenos espaços",
            "objective": "Apresentar fatos documentados para comparação",
            "channel": "Instagram", "duration_seconds": 30,
        })
        approved_package = self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Direitos conferidos na fixture.",
        })
        campaign = self.s.campaign({
            "name": "Campanha Content Engine", "content_ids": [package["id"]],
            "partners": ["parceira-1"],
        })
        self.assertEqual(campaign["contents"][0]["kind"], "content_package")
        approved_campaign = self.s.approve_campaign({
            "id": campaign["id"], "version": campaign["version"],
            "destinations_checked": True,
        })
        self.assertEqual(approved_campaign["status"], "approved_for_manual_export")
        archive = self.s.export(campaign["id"])
        with zipfile.ZipFile(io.BytesIO(archive)) as exported:
            names = exported.namelist()
            prefix = "parceira-1/" + package["id"] + "/"
            self.assertIn(prefix + "Instagram.txt", names)
            self.assertIn(prefix + "content-package.json", names)
            script = exported.read(prefix + "Instagram.txt").decode("utf-8")
            self.assertIn(package["package"]["script"], script)
            self.assertIn(package["package"]["affiliate_disclosure"], script)
            manifest = json.loads(exported.read("manifest.json"))
            self.assertEqual(manifest["publication"], "NOT_PUBLISHED")
            self.assertEqual(manifest["content_refs"][0]["kind"], "content_package")

    def test_campaign_export_rejects_changed_approval_snapshot(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        self.s.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Direitos conferidos.",
        })
        campaign = self.s.campaign({
            "name": "Campanha íntegra", "content_ids": [package["id"]],
            "partners": ["parceira-1"],
        })
        approved = self.s.approve_campaign({
            "id": campaign["id"], "version": campaign["version"],
            "destinations_checked": True,
        })
        self.assertEqual(approved["approval"]["decision"], "approved_for_manual_export")
        self.assertEqual(approved["approval"]["destinations"], ["Instagram"])
        self.assertTrue(approved["approval"]["campaign_hash"])
        self.assertTrue(approved["approval"]["review_hash"])
        tampered = self.store.get("campaign", approved["id"])
        tampered["partners"] = ["parceira-2"]
        self.store.put("campaign", tampered["id"], tampered, tampered["version"])
        with self.assertRaisesRegex(ValueError, "Aprovação da campanha ausente, alterada ou desatualizada"):
            self.s.export(campaign["id"])

    def test_content_engine_requires_current_product_intelligence_shortlist(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        payload = {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        }
        with self.assertRaisesRegex(ValueError, "Product Intelligence atual"):
            self.s.generate_content_package(payload)
        self._add_product_intelligence_shortlist(product, offer, decision="hold")
        with self.assertRaisesRegex(ValueError, "não está atual ou não aprovou shortlist"):
            self.s.generate_content_package(payload)

    def test_content_engine_uses_latest_product_intelligence_assessment_not_old_approval(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        self.store.put("product_intelligence_assessment", "PI-CONTENT-TEST-LATEST", {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "assessment": {"decision": "hold", "score": None,
                           "blocking_gates": ["ELIGIBILITY_NOT_CONFIRMED"]},
            "requires_owner_approval": True,
            "created_at": "2026-12-16T12:00:00Z",
        }, 0)
        latest = self.s.product_intelligence_list(product["id"])[0]
        self.assertEqual(latest["id"], "PI-CONTENT-TEST-LATEST")
        self.assertEqual(latest["assessment"]["decision"], "hold")
        with self.assertRaisesRegex(ValueError, "não está atual ou não aprovou shortlist"):
            self.s.generate_content_package({
                "product_id": product["id"], "product_version": product["version"],
                "offer_id": offer["id"], "offer_version": offer["version"],
                "problem": "Necessidade", "objective": "Comparar fatos",
                "channel": "Instagram",
            })

    def test_content_engine_package_approval_rejects_stale_offer_revision(self):
        product, offer = self.setup_offer(channels=["Instagram"])
        self._add_product_intelligence_shortlist(product, offer)
        package = self.s.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Necessidade", "objective": "Comparar fatos",
            "channel": "Instagram",
        })
        self.s.offer(offer | {"version": offer["version"], "price": 45})
        with self.assertRaisesRegex(ValueError, "Produto ou oferta mudou"):
            self.s.approve_content_package({
                "id": package["id"], "version": package["version"],
                "destination": "Instagram", "claims_checked": True,
                "rights_checked": True, "disclosure_checked": True,
                "destination_checked": True, "editorial_review": editorial_review_payload(), "rights_note": "Direitos conferidos.",
            })

    def test_weighted_score_unknowns_and_boundaries(self):
        empty=commercial_score({})
        self.assertIsNone(empty['points'])
        self.assertEqual(empty['coverage'],0)
        criteria={k:dict(value=90,source=EVIDENCE[0]['url'],reason='Teste',observed_at=EVIDENCE[0]['observed_at']) for k in WEIGHTS}
        score=commercial_score(criteria)
        self.assertEqual(score['points'],90)
        self.assertEqual(score['classification'],'oportunidade prioritária')
        partial=commercial_score({'demand':criteria['demand']})
        self.assertEqual(partial['points'],22.5)
        self.assertEqual(partial['coverage'],.25)
        self.assertEqual(partial['classification'],'dados insuficientes')
        self.assertEqual([segment(x) for x in (None,50,50.01,200,200.01)],
                         [None,'Econômico','Custo-benefício','Custo-benefício','Premium'])
        with self.assertRaises(ValueError):
            commercial_score({'demand':{'value':float('nan')}})
        with self.assertRaises(ValueError):
            commercial_score({},priority=60,trial=80)

    def test_two_marketplaces_one_product_history_and_dedup(self):
        p,o=self.setup_offer()
        self.s.offer(dict(product_id=p['id'],marketplace='Mercado Livre',external_id='ML1',
                          url='https://www.mercadolivre.com.br/p/ML1',evidence=[]))
        self.assertEqual(len(self.store.list('product')),1)
        self.assertEqual(len(self.store.list('offer')),2)
        with self.assertRaises(ValueError):
            self.s.product(product_data()|dict(id='OTHER'))
        self.assertEqual(len(self.store.history('offer',o['id'])),2)
        old=o['version']
        updated=self.s.offer(o|dict(version=old,price=55))
        self.assertIsNone(updated['affiliate_url'])
        self.assertEqual(updated['positioning'],'Custo-benefício')
        self.assertEqual(self.store.history('offer',o['id'])[0]['body']['price'],40)

    def test_product_approval_is_explicit_evidence_bound_and_versioned(self):
        product = self.s.product(product_data() | {"status": "candidate"})
        approved = self.s.approve_product({
            "id": product["id"], "version": product["version"],
            "identity_checked": True, "evidence_checked": True,
            "category_checked": True, "rights_checked": True,
            "owner_note": "Identidade e fonte conferidas.",
        })
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(approved["approval"]["decision"], "approved")
        self.assertEqual(approved["approval"]["actor"], "owner")
        self.assertEqual(approved["approval"]["product_version"], approved["version"])
        self.assertEqual(approved["approval"]["checks"], {
            "identity_checked": True, "evidence_checked": True,
            "category_checked": True, "rights_checked": True,
        })
        with self.assertRaisesRegex(ValueError, "Somente produtos candidatos"):
            self.s.approve_product({
                "id": approved["id"], "version": approved["version"],
                "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True,
                "owner_note": "Repetição.",
            })

    def test_product_approval_rejects_missing_evidence_checks_and_stale_version(self):
        product = self.s.product(product_data() | {"id": "TEST-NO-EVIDENCE", "name": "Produto sem evidência", "status": "candidate", "evidence": []})
        with self.assertRaisesRegex(ValueError, "sem evidência"):
            self.s.approve_product({
                "id": product["id"], "version": product["version"],
                "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True,
                "owner_note": "Sem fonte.",
            })
        evidenced = self.s.product(product_data() | {"id": "TEST-EVIDENCED", "name": "Produto com evidência", "status": "candidate"})
        with self.assertRaisesRegex(ValueError, "Justificativa do proprietário"):
            self.s.approve_product({
                "id": evidenced["id"], "version": evidenced["version"],
                "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True,
                "owner_note": "   ",
            })
        with self.assertRaisesRegex(ValueError, "itens da revisão humana"):
            self.s.approve_product({
                "id": evidenced["id"], "version": evidenced["version"],
                "identity_checked": True, "evidence_checked": True,
                "category_checked": False, "rights_checked": True,
                "owner_note": "Revisão incompleta.",
            })
        with self.assertRaisesRegex(ValueError, "Produto mudou"):
            self.s.approve_product({
                "id": evidenced["id"], "version": evidenced["version"] + 1,
                "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True,
                "owner_note": "Versão antiga.",
            })

    def test_rejected_product_cannot_receive_new_offer(self):
        product = self.s.product(product_data())
        self.s.product(product | {"status": "rejected"})
        with self.assertRaisesRegex(ValueError, "Produto rejeitado"):
            self.s.offer({
                "product_id": product["id"], "marketplace": "Amazon",
                "external_id": "REJECTED-SKU",
                "url": "https://www.amazon.com.br/dp/REJECTED",
                "evidence": EVIDENCE,
            })

    def test_historical_classification_cannot_be_silently_replaced(self):
        p=self.s.product(product_data()|dict(historical_segment='B'))
        with self.assertRaises(ValueError):
            self.s.product(p|dict(historical_segment='A'))

    def test_link_safety_and_no_network_validation(self):
        for url in ('http://amazon.com.br/x','https://amazon.com.br.evil.invalid/x',
                    'https://user:secret@www.amazon.com.br/x','https://127.0.0.1/x'):
            with self.assertRaises(ValueError):
                marketplace_url('Amazon',url)
        with patch('urllib.request.build_opener',side_effect=AssertionError('External call')):
            p,o=self.setup_offer()
        self.assertEqual(o['link_validation']['method'],'human_manual')
        with self.assertRaises(ValueError):
            self.s.link(dict(offer_id=o['id'],version=o['version'],affiliate_url=o['url'],resolved_url=o['url']))

    def test_amazon_short_link_is_only_an_affiliate_link(self):
        self.check_short_link('Amazon','https://link.amazon/TESTE','https://meli.la/TESTE')

    def test_mercado_livre_short_link_is_only_an_affiliate_link(self):
        self.check_short_link('Mercado Livre','https://meli.la/TESTE','https://link.amazon/TESTE')

    def check_short_link(self,market,short,other):
        _,o=self.setup_offer(market,['Instagram'])
        data=dict(offer_id=o['id'],version=o['version'],affiliate_url=short,resolved_url=o['url'],
                  note='Somente fixture de teste',channels=['Instagram'],destination_matches=True,
                  official_generator=True,tag_preserved=True,channel_allowed=True)
        host=short.split('/')[2]
        for bad in (other,f'https://{host}',f'https://{host}/',f'https://{host}.evil.invalid/x',
                    f'https://evil{host}/x',f'http://{host}/x',f'https://user@{host}/x'):
            with self.subTest(bad), self.assertRaises(ValueError):
                self.s.link(data|dict(affiliate_url=bad))
        with self.assertRaises(ValueError):
            self.s.link(data|dict(resolved_url=short))
        with self.assertRaises(ValueError):
            self.s.link(data|dict(official_generator=False))
        with self.assertRaises(ValueError):
            self.s.offer(dict(product_id=o['product_id'],marketplace=market,external_id='CURTO',
                              url=short,evidence=EVIDENCE))
        saved=self.s.link(data)
        self.assertEqual(saved['affiliate_url'],short)
        self.assertEqual(saved['link_validation']['resolved_url'],o['url'])

    def test_mercado_livre_whatsapp_blocked(self):
        with self.assertRaises(ValueError):
            self.setup_offer('Mercado Livre')

    def test_export_restart_and_preview_without_network(self):
        with patch('urllib.request.build_opener',side_effect=AssertionError('External network')):
            p,o,c=self.setup_content()
            preview=self.s.preview(dict(id=c['id'],channel='Instagram'))
            self.assertFalse(preview['network_called'])
            self.assertEqual(preview['payload']['workspace_id'],'preview')
            self.assertIn(o['affiliate_url'],preview['payload']['source_text'])
            k=self.s.campaign(dict(name='Campanha teste',content_ids=[c['id']]))
            with self.assertRaises(ValueError):
                self.s.export(k['id'])
            k=self.s.approve_campaign(dict(id=k['id'],version=k['version'],destinations_checked=True))
            one=self.s.export(k['id']);two=self.s.export(k['id'])
            self.assertEqual(one,two)
        with zipfile.ZipFile(io.BytesIO(one)) as z:
            self.assertEqual(len([n for n in z.namelist() if n.endswith('.txt')]),11)
            self.assertIn('NOT_PUBLISHED',z.read('manifest.json').decode())
        recovered=Store(self.path)
        self.addCleanup(recovered.db.close)
        self.assertEqual(Studio(recovered).export(k['id']),one)
        self.assertEqual(len(self.store.list('export')),1)

    def test_edit_invalidates_campaign_and_approval(self):
        p,o,c=self.setup_content()
        k=self.s.campaign(dict(name='Teste',content_ids=[c['id']]))
        self.s.edit_content(dict(id=c['id'],version=c['version'],channel='Instagram',changes={'script':'Alteração revisável'}))
        with self.assertRaises(ValueError):
            self.s.approve_campaign(dict(id=k['id'],version=k['version'],destinations_checked=True))
        self.assertIsNone(self.store.get('content',c['id'])['approval'])

    def test_product_revision_invalidates_content(self):
        p,o,c=self.setup_content()
        self.s.product(p|dict(status='rejected'))
        with self.assertRaises(ValueError):
            self.s.preview(dict(id=c['id'],channel='Instagram'))

    def test_missing_link_and_evidence_prevent_approval(self):
        p=self.s.product(product_data())
        p=self.s.approve_product({
            "id": p["id"], "version": p["version"], "identity_checked": True,
            "evidence_checked": True, "category_checked": True, "rights_checked": True,
            "owner_note": "Fixture sintética; aprovação explícita do proprietário.",
        })
        o=self.s.offer(dict(product_id=p['id'],marketplace='Amazon',external_id='x',url=EVIDENCE[0]['url']))
        c=self.s.generate(dict(product_id=p['id']))
        with self.assertRaises(ValueError):
            self.s.approve_content(dict(id=c['id'],version=c['version'],claims_checked=True,
                rights_checked=True,disclosure_checked=True,link_checked=True,rights_note='Teste'))

    def test_manual_research_and_ai_fallback_persist_limitations(self):
        r=self.s.research(dict(query='Produtos de beleza acessíveis',synthesize=True))
        self.assertEqual(r['status'],'BLOCKED')
        self.assertEqual(r['results'],[])
        self.setup_offer()
        c=self.s.generate(dict(product_id='TEST-P',use_ai=True))
        self.assertIsNone(c['model'])
        self.assertIn('manual',c['ai_limitation'])

    def test_provider_error_closes_response_and_redacts_secrets(self):
        from urllib.error import HTTPError
        exc=HTTPError('https://openrouter.ai',429,'SENSITIVE',{},io.BytesIO(b'SECRET'))
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':'PRIVATE'}),patch('urllib.request.build_opener') as build:
            build.return_value.open.side_effect=exc
            with self.assertRaises(ProviderBlocked) as raised:
                OpenRouter(authorized_settings(model='vendor/model:free'),store=self.store).complete([])
            self.assertNotIn('SENSITIVE',str(raised.exception))
            self.assertTrue(exc.closed)

    def test_provider_contract_model_cost_and_quota(self):
        for model in ('paid/model','auto'):
            with self.assertRaises(ValueError):
                Settings(model=model)
        response=io.BytesIO(json.dumps({'model':'vendor/model:free','choices':[{'message':{'content':'Texto revisável'}}]}).encode())
        response.status=200
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':'PRIVATE'}),patch('urllib.request.build_opener') as build:
            build.return_value.open.return_value=response
            result=OpenRouter(authorized_settings(model='vendor/model:free'),store=self.store).complete([])
            sent=json.loads(build.return_value.open.call_args.args[0].data)
            self.assertEqual(sent['provider']['max_price'],{'prompt':0,'completion':0})
            self.assertEqual(result['model'],'vendor/model:free')
        self.store.reserve('x',1)
        recovered=Store(self.path)
        self.addCleanup(recovered.db.close)
        with self.assertRaises(ValueError):
            recovered.reserve('x',1)

    def test_research_independent_of_model(self):
        class Search:
            name='test-search'
            def search(self,q):
                return [dict(title='Teste',url=EVIDENCE[0]['url'],excerpt='Dados não verificados')]
        class Model:
            def complete(self,m):
                return dict(model='mock-only',text='Síntese com lacunas')
        s=Studio(self.store,settings=authorized_settings(),search=Search(),intelligence=Model())
        r=s.research(dict(query='Pergunta',synthesize=True))
        self.assertEqual(r['provider'],'test-search')
        self.assertEqual(r['model'],'mock-only')
        self.assertEqual(len(r['results']),1)
        self.assertEqual(len(self.store.history('research',r['id'])),1)

    def test_result_import_idempotent_atomic_unknown_and_conflict(self):
        row=dict(marketplace='Amazon',report_id='r',row_id='1',period='2026-12',
                 source='https://associados.amazon.com.br/',clicks=1)
        self.s.results(dict(rows=[row]));self.s.results(dict(rows=[row]))
        result=self.store.list('result')[0]
        self.assertIsNone(result['metrics']['orders_approved'])
        self.assertEqual(result['origin'],'UNKNOWN')
        self.assertEqual(len(self.store.list('result')),1)
        with self.assertRaises(ValueError):
            self.s.results(dict(rows=[row|dict(row_id='2'),row|dict(clicks=2)]))
        self.assertEqual(len(self.store.list('result')),1)
        with self.assertRaises(ValueError):
            self.s.results(dict(rows=[row|dict(origin='parceira-1')]))

    def test_commission_reconciliation_is_idempotent_and_rejects_conflicts(self):
        row=dict(marketplace='Amazon',report_id='commission-report',row_id='line-1',
                 period='2026-12',source='https://associados.amazon.com.br/',clicks=1)
        self.s.results(dict(rows=[row]))
        settlement=dict(marketplace='Amazon',report_id='commission-report',row_id='line-1',
                        status='PAID',amount_cents=1250,observed_at='2026-12-15T12:00:00Z',
                        evidence_url='https://associados.amazon.com.br/reports/commission-report',
                        external_reference='payment-001',evidence_note='Synthetic test evidence')
        first=self.s.reconcile_commission(settlement)
        second=self.s.reconcile_commission(settlement)
        self.assertFalse(first['idempotent'])
        self.assertTrue(second['idempotent'])
        self.assertEqual(first['settlement_id'],second['settlement_id'])
        self.assertEqual(len(self.store.list('commission_settlement')),1)
        with self.assertRaisesRegex(ValueError,'dados diferentes'):
            self.s.reconcile_commission(settlement|dict(amount_cents=1300))
        self.assertEqual(len(self.store.list('commission_settlement')),1)

    def test_commission_reconciliation_requires_imported_result(self):
        settlement=dict(marketplace='Amazon',report_id='missing-report',row_id='missing-line',
                        status='PAID',amount_cents=1250,observed_at='2026-12-15T12:00:00Z',
                        evidence_url='https://associados.amazon.com.br/reports/missing-report',
                        external_reference='payment-missing')
        with self.assertRaisesRegex(ValueError,'Resultado de origem não encontrado'):
            self.s.reconcile_commission(settlement)
        self.assertEqual(self.store.list('commission_settlement'),[])

    def test_sqlite_backup_and_restore(self):
        self.setup_offer()
        connections=[]
        real_connect=sqlite3.connect
        def tracked(*args,**kwargs):
            connection=real_connect(*args,**kwargs)
            connections.append(connection)
            return connection
        with patch('sqlite3.connect',side_effect=tracked):
            backup=self.store.backup()
        with self.assertRaises(sqlite3.ProgrammingError):
            connections[0].execute('SELECT 1')
        restored=Store(backup)
        self.addCleanup(restored.db.close)
        self.assertEqual(restored.list('offer'),self.store.list('offer'))
        self.assertEqual(restored.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')

    def test_product_batch_atomic_and_idempotent(self):
        good=product_data()
        self.s.import_products(dict(rows=[good]))
        self.s.import_products(dict(rows=[good]))
        self.assertEqual(len(self.store.history('product',good['id'])),1)
        with self.assertRaises(ValueError):
            self.s.import_products(dict(rows=[good|dict(id='NEW',name='Outro'),good|dict(id='BAD',category='invalid')]))
        self.assertEqual(len(self.store.list('product')),1)

    def test_model_can_propose_only_bounded_search_queries(self):
        class Search:
            name='test'
            calls=[]
            def search(self,q):
                self.calls.append(q)
                return [dict(url='https://example.org/evidence',title='Fonte',excerpt='Somente teste')]
        class Model:
            def complete(self,m):
                return dict(model='mock',text=json.dumps(dict(queries=['consulta 2','consulta 3','consulta 4'])))
        search=Search()
        r=Studio(self.store,settings=authorized_settings(),search=search,intelligence=Model()).research(dict(query='consulta 1',synthesize=True))
        self.assertEqual(search.calls,['consulta 1','consulta 2'])
        self.assertEqual(len(r['results']),1)
        self.assertEqual(len(r['model_runs']),2)

    def test_publication_registry_has_no_external_action(self):
        _,_,c=self.setup_content()
        k=self.s.campaign(dict(name='Teste',content_ids=[c['id']]))
        k=self.s.approve_campaign(dict(id=k['id'],version=k['version'],destinations_checked=True))
        d=dict(campaign_id=k['id'],content_id=c['id'],channel='Instagram',
               responsible='owner',url='https://www.instagram.com/p/example',
               published_at='2026-12-13T12:00:00Z',source_note='Somente fixture')
        with patch('urllib.request.build_opener',side_effect=AssertionError('network')):
            one=self.s.publication(d);two=self.s.publication(d)
        self.assertEqual(one,two)
        self.assertEqual(len(self.s.state()['publications']),1)

    def test_http_loopback_cookie_csrf_and_xss(self):
        with server(Path(self.temp.name)/'http.db') as srv:
            self.addCleanup(srv.studio.store.db.close)
            self.assertEqual(srv.server_address[0],'127.0.0.1')
            def call(method,path='/',body=None,headers=None):
                conn=http.client.HTTPConnection(srv.authority,timeout=2)
                conn.request(method,path,body,headers or {})
                srv.handle_request()
                r=conn.getresponse();status=r.status;data=r.read();head=dict(r.getheaders());conn.close()
                return status,data,head
            status,html,headers=call('GET')
            self.assertEqual(status,200)
            self.assertIn('HttpOnly',headers['Set-Cookie'])
            self.assertIn(b'Content-Security-Policy',str(headers).encode())
            self.assertNotIn(b'__NONCE__',html)
            self.assertEqual(call('GET','/api/state')[0],403)
            cookie=headers['Set-Cookie'].split(';')[0]
            good={'Cookie':cookie,'Origin':'http://'+srv.authority,'Content-Type':'application/json','X-ICS-Request':srv.nonce}
            for changes in ({'Origin':'http://evil.invalid'},{'Host':'evil.invalid'}, {'X-ICS-Request':'bad'}):
                self.assertEqual(call('POST','/api/action','{}',good|changes)[0],403)
            self.assertEqual(call('POST','/api/action',json.dumps({'op':'publish'}),good)[0],400)
            self.assertEqual(call('POST','/api/action',json.dumps({'op':'product','data':product_data()}),good)[0],200)
            self.assertEqual(call('GET','/api/state',headers={'Cookie':cookie})[0],200)
            # Rendering uses textContent for imported/provider text, not HTML interpolation.
            self.assertNotIn(b'innerHTML',html)
