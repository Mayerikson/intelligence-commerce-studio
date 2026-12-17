"""Service-level tests for the nine-field commercial evidence approval gate."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.product_intelligence_workflow import _evidence_records
from affiliate_automation.studio.product_evidence_ledger import ProductEvidenceLedger
from affiliate_automation.studio.product_evidence_gate import evaluate_source_readiness


class EvidenceStore:
    def __init__(self, observations=None, reviews=None):
        self.products = {}
        self.observations = observations or []
        self.reviews = reviews or []
        self.locked_sources = []

    def get(self, kind, key):
        if kind != "product" or key not in self.products:
            raise ValueError("not_found")
        return dict(self.products[key])

    def list(self, kind):
        if kind == "product":
            return [dict(item) for item in self.products.values()]
        if kind == "product_evidence_observation":
            return [dict(item) for item in self.observations]
        if kind == "product_evidence_review":
            return [dict(item) for item in self.reviews]
        return []

    def put(self, kind, key, body, expected_version, actor=None):
        if kind != "product":
            raise ValueError("unsupported")
        current = self.products.get(key)
        actual = current.get("version", 0) if current else 0
        if actual != expected_version:
            raise ValueError("version_conflict")
        saved = dict(body, id=key, version=actual + 1)
        self.products[key] = saved
        return dict(saved)

    @contextmanager
    def atomic(self):
        yield

    def lock_evidence_source(self, source_id):
        if not isinstance(source_id, str) or not source_id:
            raise ValueError("invalid_evidence_source_id")
        self.locked_sources.append(source_id)


def complete_evidence():
    fields = {
        "product_identity": "official_marketplace_listing",
        "variant": "official_marketplace_listing",
        "resolved_listing_url": "official_marketplace_listing",
        "price_brl": "official_marketplace_listing",
        "seller": "seller_policy_or_profile",
        "commission_percent": "official_affiliate_dashboard",
        "affiliate_program_eligibility": "official_program_terms",
        "channel_eligibility": "official_affiliate_dashboard",
        "media_rights": "rights_holder_permission",
    }
    now = datetime.now(timezone.utc)
    observations, reviews = [], []
    for index, (field, source_type) in enumerate(fields.items(), start=1):
        evidence_id = "PE-" + str(index).zfill(32)
        payload_hash = str(index) * 64
        observations.append({
            "source_id": "ML01",
            "evidence_id": evidence_id,
            "field_name": field,
            "source_type": source_type,
            "source_url": "https://www.mercadolivre.com.br/p/MLB123456",
            "observed_at": (now - timedelta(minutes=10)).isoformat(),
            "valid_until": (now + timedelta(days=7)).isoformat(),
            "fact": "Fato conferido para " + field,
            "limitation": "Limitação documentada.",
            "payload_sha256": payload_hash,
            "verification_status": "VERIFIED",
            "freshness_status": "CURRENT",
            "conflict_status": "NO_CONFLICT_DETECTED",
            "review": {
                "review_id": "PR-" + str(index).zfill(32),
                "source_id": "ML01",
                "evidence_id": evidence_id,
                "evidence_sha256": payload_hash,
                "decision": "VERIFIED",
                "reviewer_ref": "owner:" + ("d" * 20),
                "reviewer_note": "Conferido com a fonte oficial.",
                "reviewed_at": (now - timedelta(minutes=5)).isoformat(),
                "catalog_promotion": False,
            },
        })
        reviews.append({
            "review_id": "PR-" + str(index).zfill(32),
            "source_id": "ML01",
            "evidence_id": evidence_id,
            "evidence_sha256": payload_hash,
            "decision": "VERIFIED",
            "reviewer_ref": "owner:" + ("d" * 20),
            "reviewer_note": "Conferido com a fonte oficial.",
            "reviewed_at": (now - timedelta(minutes=5)).isoformat(),
            "catalog_promotion": False,
        })
    return observations, reviews


class CommercialEvidenceApprovalTests(unittest.TestCase):
    def studio_with_product(self, source_id="ML01", observations=None, reviews=None):
        studio = object.__new__(Studio)
        studio.store = EvidenceStore(observations, reviews)
        studio.store.products["P-001"] = {
            "id": "P-001",
            "version": 1,
            "name": "Produto de teste",
            "category": "Casa e organização",
            "status": "candidate",
            "evidence": [{
                "url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": "2026-12-17T12:00:00Z",
                "fact": "Identidade do produto.",
                "limitation": "Fonte limitada ao anúncio.",
            }],
            "commercial_evidence_source_id": source_id,
        }
        return studio

    def approval_payload(self):
        return {
            "id": "P-001",
            "version": 1,
            "identity_checked": True,
            "evidence_checked": True,
            "category_checked": True,
            "rights_checked": True,
            "owner_note": "Revisão humana concluída.",
        }

    def test_direct_product_approval_is_blocked_when_nine_fields_are_incomplete(self):
        studio = self.studio_with_product()
        with self.assertRaisesRegex(ValueError, "evidências incompletas"):
            studio.approve_product(self.approval_payload())
        self.assertEqual(studio.store.products["P-001"]["status"], "candidate")

    def test_approval_digest_changes_when_exact_evidence_payload_changes(self):
        observations_a, reviews_a = complete_evidence()
        studio_a = self.studio_with_product(observations=observations_a, reviews=reviews_a)
        approved_a = studio_a.approve_product(self.approval_payload())

        observations_b, reviews_b = complete_evidence()
        observations_b[0]["payload_sha256"] = "f" * 64
        observations_b[0]["review"]["evidence_sha256"] = "f" * 64
        reviews_b[0]["evidence_sha256"] = "f" * 64
        studio_b = self.studio_with_product(observations=observations_b, reviews=reviews_b)
        approved_b = studio_b.approve_product(self.approval_payload())

        self.assertNotEqual(approved_a["approval"]["hash"], approved_b["approval"]["hash"])
        self.assertEqual(
            approved_b["approval"]["commercial_evidence_snapshot"]["fields"]["product_identity"]["evidence_sha256"],
            {"PE-" + str(1).zfill(32): "f" * 64},
        )

    def test_product_approval_rejects_evidence_from_another_intake_source(self):
        observations, reviews = complete_evidence()
        for observation in observations:
            observation["source_id"] = "AMZ01"
            observation["review"] = dict(
                observation["review"], source_id="AMZ01"
            )
        for review in reviews:
            review["source_id"] = "AMZ01"
        studio = self.studio_with_product(
            source_id="ML01", observations=observations, reviews=reviews
        )
        # Simulate a contaminated/mixed-source read reaching the approval gate.
        # The gate itself must enforce the product's expected source, even when
        # the ledger query boundary has already been crossed.
        with patch.object(
            ProductEvidenceLedger, "list_for_source", return_value=observations
        ):
            with self.assertRaisesRegex(ValueError, "EVIDENCE_SOURCE_MISMATCH"):
                studio.approve_product(self.approval_payload())
        self.assertEqual(studio.store.products["P-001"]["status"], "candidate")
        self.assertEqual(studio.store.locked_sources, ["ML01"])

    def test_direct_product_approval_rechecks_all_nine_fields_and_succeeds_when_complete(self):
        observations, reviews = complete_evidence()
        studio = self.studio_with_product(observations=observations, reviews=reviews)
        approved = studio.approve_product(self.approval_payload())
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(approved["approval"]["actor"], "owner")
        self.assertEqual(approved["approval"]["decision"], "approved")
        snapshot = approved["approval"]["commercial_evidence_snapshot"]
        self.assertEqual(snapshot["source_id"], "ML01")
        self.assertEqual(snapshot["verified_field_count"], 9)
        self.assertEqual(snapshot["required_field_count"], 9)
        for index, field in enumerate((
            "product_identity", "variant", "resolved_listing_url", "price_brl",
            "seller", "commission_percent", "affiliate_program_eligibility",
            "channel_eligibility", "media_rights",
        ), start=1):
            evidence_id = "PE-" + str(index).zfill(32)
            self.assertEqual(snapshot["fields"][field]["evidence_sha256"],
                             {evidence_id: str(index) * 64})
        self.assertFalse(snapshot["catalog_promotion"])
        self.assertEqual(set(snapshot["fields"]), {
            "product_identity", "variant", "resolved_listing_url", "price_brl",
            "seller", "commission_percent", "affiliate_program_eligibility",
            "channel_eligibility", "media_rights",
        })

    def test_expired_historical_fact_does_not_conflict_with_current_fact(self):
        now = datetime.now(timezone.utc)
        observations = [
            {
                "source_id": "ML01",
                "evidence_id": "PE-" + ("a" * 32),
                "field_name": "price_brl",
                "fact": "Preço anterior: R$ 100,00",
                "valid_until": (now - timedelta(days=1)).isoformat(),
                "observed_at": (now - timedelta(days=8)).isoformat(),
                "payload_sha256": "a" * 64,
            },
            {
                "source_id": "ML01",
                "evidence_id": "PE-" + ("b" * 32),
                "field_name": "price_brl",
                "fact": "Preço atual: R$ 120,00",
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "observed_at": now.isoformat(),
                "payload_sha256": "b" * 64,
            },
        ]
        store = EvidenceStore(observations=observations)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "offers": [{"source_id": "ML01"}],
            }), encoding="utf-8")
            rows = ProductEvidenceLedger(store, intake_path).list_for_source("ML01")

        by_id = {row["evidence_id"]: row for row in rows}
        self.assertEqual(by_id["PE-" + ("a" * 32)]["freshness_status"], "STALE")
        self.assertEqual(by_id["PE-" + ("a" * 32)]["conflict_status"], "NO_CONFLICT_DETECTED")
        self.assertEqual(by_id["PE-" + ("b" * 32)]["freshness_status"], "CURRENT")
        self.assertEqual(by_id["PE-" + ("b" * 32)]["conflict_status"], "NO_CONFLICT_DETECTED")

    def test_rejected_active_fact_does_not_block_replacement_evidence(self):
        now = datetime.now(timezone.utc)
        rejected_id = "PE-" + ("c" * 32)
        replacement_id = "PE-" + ("d" * 32)
        observations = [
            {
                "source_id": "ML01",
                "evidence_id": rejected_id,
                "field_name": "price_brl",
                "fact": "Preço anunciado: R$ 100,00",
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "observed_at": (now - timedelta(minutes=10)).isoformat(),
                "payload_sha256": "c" * 64,
            },
            {
                "source_id": "ML01",
                "evidence_id": replacement_id,
                "field_name": "price_brl",
                "fact": "Preço anunciado: R$ 120,00",
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "observed_at": now.isoformat(),
                "payload_sha256": "d" * 64,
            },
        ]
        reviews = [{
            "source_id": "ML01",
            "evidence_id": rejected_id,
            "evidence_sha256": "c" * 64,
            "decision": "REJECTED",
            "reviewer_ref": "owner:" + ("e" * 20),
            "reviewer_note": "Valor não corresponde à página oficial.",
        }]
        store = EvidenceStore(observations=observations, reviews=reviews)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "offers": [{"source_id": "ML01"}],
            }), encoding="utf-8")
            rows = ProductEvidenceLedger(store, intake_path).list_for_source("ML01")

        by_id = {row["evidence_id"]: row for row in rows}
        self.assertEqual(by_id[rejected_id]["verification_status"], "REJECTED")
        self.assertEqual(by_id[rejected_id]["conflict_status"], "NO_CONFLICT_DETECTED")
        self.assertEqual(by_id[replacement_id]["verification_status"], "SUBMITTED_UNVERIFIED")
        self.assertEqual(by_id[replacement_id]["conflict_status"], "NO_CONFLICT_DETECTED")

    def test_rejection_with_mismatched_hash_does_not_suppress_conflicts(self):
        now = datetime.now(timezone.utc)
        rejected_id = "PE-" + ("e" * 32)
        current_id = "PE-" + ("f" * 32)
        observations = [
            {
                "source_id": "ML01",
                "evidence_id": rejected_id,
                "field_name": "price_brl",
                "fact": "Preço anunciado: R$ 100,00",
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "observed_at": (now - timedelta(minutes=10)).isoformat(),
                "payload_sha256": "e" * 64,
            },
            {
                "source_id": "ML01",
                "evidence_id": current_id,
                "field_name": "price_brl",
                "fact": "Preço anunciado: R$ 120,00",
                "valid_until": (now + timedelta(days=7)).isoformat(),
                "observed_at": now.isoformat(),
                "payload_sha256": "f" * 64,
            },
        ]
        reviews = [{
            "source_id": "ML01",
            "evidence_id": rejected_id,
            "evidence_sha256": "0" * 64,
            "decision": "REJECTED",
            "reviewer_ref": "owner:" + ("e" * 20),
            "reviewer_note": "Rejeição de outro payload não pode alterar esta evidência.",
        }]
        store = EvidenceStore(observations=observations, reviews=reviews)
        with tempfile.TemporaryDirectory() as directory:
            intake_path = Path(directory) / "intake.json"
            intake_path.write_text(json.dumps({
                "schema_version": "ics.product-evidence-intake.v1",
                "offers": [{"source_id": "ML01"}],
            }), encoding="utf-8")
            rows = ProductEvidenceLedger(store, intake_path).list_for_source("ML01")

        by_id = {row["evidence_id"]: row for row in rows}
        self.assertEqual(by_id[rejected_id]["conflict_status"], "CONFLICT")
        self.assertEqual(by_id[current_id]["conflict_status"], "CONFLICT")
        self.assertEqual(by_id[rejected_id]["verification_status"], "SUBMITTED_UNVERIFIED")

    def test_gate_rejects_review_from_different_source_even_with_matching_hash(self):
        observations, reviews = complete_evidence()
        observations[0]["review"] = dict(observations[0]["review"], source_id="AMZ01")
        result = evaluate_source_readiness(observations)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn(
            "product_identity:HUMAN_REVIEW_REQUIRED",
            result["blockers"],
        )
        self.assertFalse(result["approval_granted"])
        self.assertFalse(result["catalog_promotion"])

    def test_gate_rejects_malformed_evidence_identity_and_non_hex_hash(self):
        observations, _ = complete_evidence()
        observations[0]["evidence_id"] = "PE-not-a-valid-id"
        observations[1]["payload_sha256"] = "z" * 64
        result = evaluate_source_readiness(observations)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("product_identity:EVIDENCE_ID_INVALID", result["blockers"])
        self.assertIn("variant:EVIDENCE_HASH_INVALID", result["blockers"])

    def test_catalog_normalizer_preserves_intake_evidence_metadata(self):
        studio = object.__new__(Studio)
        studio.store = EvidenceStore()
        saved = studio.product({
            "id": "EVID-METADATA",
            "name": "Produto com evidência vinculada",
            "category": "Casa e organização",
            "audience": "Público documentado",
            "historical_segment": None,
            "status": "candidate",
            "commercial_evidence_source_id": "ML01",
            "evidence": [{
                "url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": "2026-12-17T12:00:00Z",
                "fact": "Preço observado.",
                "limitation": "Pode mudar.",
                "field_name": "price_brl",
                "evidence_id": "PE-PRICE-METADATA-001",
                "source_type": "official_marketplace_listing",
                "payload_sha256": "a" * 64,
                "valid_until": "2026-12-24T12:00:00Z",
            }],
        })
        item = saved["evidence"][0]
        self.assertEqual(item["evidence_id"], "PE-PRICE-METADATA-001")
        self.assertEqual(item["field_name"], "price_brl")
        self.assertEqual(item["source_type"], "official_marketplace_listing")
        self.assertEqual(item["payload_sha256"], "a" * 64)
        self.assertEqual(item["valid_until"], "2026-12-24T12:00:00Z")

    def test_offer_creation_is_blocked_when_linked_commercial_evidence_is_stale(self):
        studio = self.studio_with_product()

        class EmptyLedger:
            def __init__(self, store, path):
                self.store = store
            def list_for_source(self, source_id):
                self.source_id = source_id
                return []

        with patch(
            "affiliate_automation.studio.product_evidence_ledger.ProductEvidenceLedger",
            EmptyLedger,
        ):
            with self.assertRaisesRegex(
                ValueError, "Oferta bloqueada: evidências comerciais incompletas"
            ):
                studio.offer({
                    "product_id": "P-001",
                    "marketplace": "Mercado Livre",
                    "external_id": "MLB123456",
                    "url": "https://www.mercadolivre.com.br/p/MLB123456",
                })
        self.assertEqual(studio.store.list("offer"), [])

    def test_product_intelligence_preserves_immutable_intake_evidence_ids(self):
        product = {
            "id": "EVID-test",
            "evidence": [{
                "url": "https://www.mercadolivre.com.br/p/MLB123456",
                "observed_at": "2026-12-17T12:00:00Z",
                "fact": "Preço anunciado.",
                "limitation": "Preço sujeito a alteração.",
                "field_name": "price_brl",
                "evidence_id": "PE-PRICE-IMMUTABLE-001",
                "source_type": "official_marketplace_listing",
                "payload_sha256": "a" * 64,
                "valid_until": "2026-12-24T12:00:00Z",
            }],
        }
        offer = {"id": "O-test", "evidence": []}
        records = _evidence_records(product, offer)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].evidence_id, "PE-PRICE-IMMUTABLE-001")
        self.assertEqual(records[0].field_name, "price_brl")

    def test_evidence_source_candidate_creation_fails_closed_before_catalog_write(self):
        studio = object.__new__(Studio)
        studio.store = EvidenceStore()
        with self.assertRaisesRegex(ValueError, "evidências comerciais incompletas"):
            studio.create_product_from_evidence_source({
                "source_id": "ML01",
                "name": "Produto sem evidência",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "confirm": True,
            })
        self.assertEqual(studio.store.products, {})
        self.assertEqual(studio.store.locked_sources, ["ML01"])

    def test_catalog_update_cannot_remove_binding_or_elevate_status_directly(self):
        studio = self.studio_with_product()
        with self.assertRaisesRegex(ValueError, "Vínculo de evidência comercial"):
            studio.product({
                "id": "P-001",
                "version": 1,
                "name": "Produto de teste",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "historical_segment": None,
                "status": "candidate",
                "evidence": [],
            })
        with self.assertRaisesRegex(ValueError, "Use a rota de aprovação"):
            studio.product({
                "id": "P-001",
                "version": 1,
                "name": "Produto de teste",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "historical_segment": None,
                "status": "approved",
                "commercial_evidence_source_id": "ML01",
                "evidence": [],
            })
        self.assertEqual(
            studio.store.products["P-001"]["commercial_evidence_source_id"], "ML01"
        )
        self.assertEqual(studio.store.products["P-001"]["status"], "candidate")
        original_evidence = studio.store.products["P-001"]["evidence"]
        with self.assertRaisesRegex(ValueError, "Identidade, categoria e evidências"):
            studio.product({
                "id": "P-001",
                "version": 1,
                "name": "Produto de teste",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "historical_segment": None,
                "status": "candidate",
                "commercial_evidence_source_id": "ML01",
                "evidence": [{
                    "url": "https://www.mercadolivre.com.br/p/MLB123456",
                    "observed_at": "2026-12-17T12:00:00Z",
                    "fact": "Evidência substituída.",
                    "limitation": "Fonte não vinculada ao ledger.",
                }],
            })
        self.assertEqual(studio.store.products["P-001"]["evidence"], original_evidence)

    def test_generic_product_write_cannot_create_approved_product(self):
        studio = object.__new__(Studio)
        studio.store = EvidenceStore()
        with self.assertRaisesRegex(ValueError, "Aprovação exige a rota dedicada"):
            studio.product({
                "id": "P-DIRECT-APPROVED",
                "name": "Produto sem aprovação",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "historical_segment": None,
                "status": "approved",
                "evidence": [{
                    "url": "https://www.mercadolivre.com.br/p/MLB123456",
                    "observed_at": "2026-12-17T12:00:00Z",
                    "fact": "Evidência declarada pelo solicitante.",
                    "limitation": "Não revisada pelo proprietário.",
                }],
            })
        self.assertEqual(studio.store.products, {})

    def test_evidence_source_candidate_requires_explicit_confirmation(self):
        studio = object.__new__(Studio)
        studio.store = EvidenceStore()
        with self.assertRaisesRegex(ValueError, "Confirmação explícita"):
            studio.create_product_from_evidence_source({
                "source_id": "ML01",
                "name": "Produto",
                "category": "Casa e organização",
                "audience": "Público documentado",
                "confirm": False,
            })
        self.assertEqual(studio.store.products, {})


if __name__ == "__main__":
    unittest.main()
