"""End-to-end cloud HTTP handler integration against a real temporary Store.

This is a local integration test, not evidence of a hosted PostgreSQL deployment.
"""
import base64
import csv
import io
import json
import sqlite3
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from affiliate_automation.studio.cloud_server import create_server
from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.csv_import import CSV_FIELDS, template_csv
from affiliate_automation.studio.xlsx_import import template_xlsx


EVIDENCE = [{
    "url": "https://www.amazon.com.br/dp/EXAMPLE",
    "observed_at": "2026-12-13T00:00:00Z",
    "field_name": "utility",
    "fact": "Registro sintético para validar preço, comissão, elegibilidade e direitos no teste",
    "limitation": "Fixture local; não constitui evidência comercial nem deve ser usada em produção",
}]


class OwnerVerifier:
    def verify(self, authorization):
        if authorization != "Bearer integration-test":
            raise ValueError("invalid")
        return SimpleNamespace(subject="integration-owner", scopes=frozenset({
            "ics:products:read", "ics:products:write", "ics:products:approve",
            "ics:offers:read", "ics:offers:write",
            "ics:content:read", "ics:content:write",
            "ics:content:generate", "ics:content:approve",
            "ics:campaigns:read", "ics:campaigns:write",
            "ics:campaigns:approve", "ics:campaigns:export",
            "ics:results:read", "ics:results:import", "ics:dashboard:read",
            "ics:reconciliation:read", "ics:reconciliation:write",
            "ics:publications:read", "ics:publications:write",
            "ics:product-intelligence:read", "ics:product-intelligence:write",
            "ics:product-intelligence:approve",
        }))


class CloudStoreIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # The real HTTP server handles requests on worker threads. Allow the
        # temporary SQLite connection to cross that test-only thread boundary.
        real_connect = sqlite3.connect
        with patch("sqlite3.connect", side_effect=lambda *args, **kwargs:
                   real_connect(*args, check_same_thread=False, **kwargs)):
            self.store = Store(Path(self.temp.name) / "studio.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store, settings=Settings())
        runtime = SimpleNamespace(studio=self.studio)
        self.server = create_server(runtime, OwnerVerifier(), "127.0.0.1", 0)
        self.server.owner_subject = "integration-owner"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop_server)
        self.connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        self.addCleanup(self.connection.close)

    def _stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(self, method, path, payload=None, extra_headers=None):
        headers = {"Authorization": "Bearer integration-test"}
        if extra_headers:
            headers.update(extra_headers)
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload)
        self.connection.request(method, path, body=body, headers=headers)
        response = self.connection.getresponse()
        raw = response.read()
        return response.status, json.loads(raw) if raw else {}

    def test_owner_evidence_ledger_is_append_only_idempotent_and_separate_from_catalog(self):
        intake_sha = "d7eaf58ca04f943a868ca55a5b795620e0b310d30bd9af9ec48658cc93a7ac31"
        payload = {
            "field_name": "product_identity",
            "source_type": "official_marketplace_listing",
            "source_url": "https://www.amazon.com.br/dp/EXAMPLE",
            "observed_at": "2026-12-17T10:00:00-03:00",
            "valid_until": "2027-01-01T10:00:00-03:00",
            "fact": "Fixture sintética: identidade de produto demonstrativa.",
            "limitation": "Teste local; não comprova identidade nem constitui evidência comercial.",
        }
        headers = {
            "Idempotency-Key": "integration-evidence-key-0001",
            "If-Match": intake_sha,
        }
        status, created = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", payload, headers,
        )
        self.assertEqual(status, 201)
        self.assertFalse(created["idempotent"])
        evidence = created["evidence"]
        self.assertEqual(evidence["source_id"], "ML01")
        self.assertEqual(evidence["verification_status"], "SUBMITTED_UNVERIFIED")
        self.assertFalse(evidence["catalog_promotion"])
        self.assertTrue(evidence["actor_ref"].startswith("owner:"))
        self.assertEqual(len(self.store.history("product_evidence_observation", evidence["id"])), 1)

        status, replay = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", payload, headers,
        )
        self.assertEqual(status, 200)
        self.assertTrue(replay["idempotent"])
        self.assertEqual(replay["evidence"]["id"], evidence["id"])
        self.assertEqual(len(self.store.list("product_evidence_observation")), 1)

        changed = dict(payload, fact="Payload diferente reutilizando a mesma chave.")
        status, conflict = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", changed, headers,
        )
        self.assertEqual(status, 409)
        self.assertEqual(conflict["error"], "idempotency_key_conflict")

        status, stale = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", payload,
            dict(headers, **{"Idempotency-Key": "integration-evidence-key-0002", "If-Match": "0" * 64}),
        )
        self.assertEqual(status, 409)
        self.assertEqual(stale["error"], "intake_version_conflict")

        invalid_url = dict(payload, source_url="http://127.0.0.1/private")
        status, rejected = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", invalid_url,
            dict(headers, **{"Idempotency-Key": "integration-evidence-key-0003"}),
        )
        self.assertEqual(status, 400)

        status, listing = self.request("GET", "/api/product-evidence-intake/ML01/evidence")
        self.assertEqual(status, 200)
        self.assertEqual(listing["count"], 1)
        self.assertEqual(listing["decision"], "EVIDENCE_SUBMITTED_NOT_VERIFIED")
        self.assertFalse(listing["catalog_promotion"])
        self.assertEqual(self.store.list("product"), [])
        self.assertEqual(self.store.list("offer"), [])

    def test_owner_product_evidence_intake_is_read_only_and_preserves_unknowns(self):
        status, intake = self.request("GET", "/api/product-evidence-intake")
        self.assertEqual(status, 200)
        self.assertEqual(intake["schema_version"], "ics.product-evidence-intake.v1")
        self.assertEqual(intake["status"], "OWNER_EVIDENCE_REQUIRED")
        self.assertEqual(len(intake["offers"]), 6)
        self.assertTrue(all(item["record_status"] == "UNRESOLVED" for item in intake["offers"]))
        self.assertTrue(all(item["catalog_promotion"] is False for item in intake["offers"]))
        self.assertTrue(all(item["product_identity"] is None for item in intake["offers"]))
        self.assertEqual(self.store.list("product"), [])
        self.assertEqual(self.store.list("offer"), [])

    def test_owner_workspace_csv_xlsx_batch_intake_uses_cloud_store_and_confirmation(self):
        status, csv_template = self.request("GET", "/api/products/template?format=csv")
        self.assertEqual(status, 200)
        self.assertEqual(base64.b64decode(csv_template["content_base64"]), template_csv())
        status, xlsx_template = self.request("GET", "/api/products/template?format=xlsx")
        self.assertEqual(status, 200)
        self.assertEqual(xlsx_template["filename"], "ics-products-v1.xlsx")
        self.assertTrue(base64.b64decode(xlsx_template["content_base64"]).startswith(b"PK"))

        def product_row(product_id, name):
            return {
                "template_version": "ics-products-v1", "id": product_id, "name": name,
                "category": "Casa e organização", "audience": "Pessoas que organizam espaços pequenos",
                "historical_segment": "", "evidence_url": "https://www.amazon.com.br/dp/" + product_id,
                "evidence_observed_at": "2026-12-16T12:00:00Z",
                "evidence_fact": "Descrição sintética para validar a importação em lote.",
                "evidence_limitation": "Fixture de integração; não é evidência comercial.",
            }

        csv_buffer = io.StringIO(newline="")
        writer = csv.DictWriter(csv_buffer, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerow(product_row("BATCH-CSV-001", "Produto CSV sintético"))
        csv_payload = csv_buffer.getvalue().encode("utf-8")
        csv_encoded = base64.b64encode(csv_payload).decode("ascii")
        status, preview = self.request("POST", "/api/products/import", {
            "filename": "ics-products-v1.csv", "content_base64": csv_encoded, "confirm": False,
        })
        self.assertEqual(status, 200)
        self.assertFalse(preview["persisted"])
        self.assertEqual(preview["count"], 1)
        self.assertNotIn("BATCH-CSV-001", [item["id"] for item in self.store.list("product")])

        status, imported = self.request("POST", "/api/products/import", {
            "filename": "ics-products-v1.csv", "content_base64": csv_encoded, "confirm": True,
        })
        self.assertEqual(status, 201)
        self.assertEqual(imported["imported"], 1)
        self.assertEqual(self.store.get("product", "BATCH-CSV-001")["status"], "candidate")
        self.assertEqual(len(self.store.history("product", "BATCH-CSV-001")), 1)

        workbook = __import__("openpyxl").load_workbook(io.BytesIO(template_xlsx()))
        try:
            sheet = workbook["Products"]
            row = product_row("BATCH-XLSX-001", "Produto XLSX sintético")
            sheet.append([row[field] for field in CSV_FIELDS])
            xlsx_buffer = io.BytesIO()
            workbook.save(xlsx_buffer)
            xlsx_payload = xlsx_buffer.getvalue()
        finally:
            workbook.close()
        xlsx_encoded = base64.b64encode(xlsx_payload).decode("ascii")
        status, preview = self.request("POST", "/api/products/import", {
            "filename": "ics-products-v1.xlsx", "content_base64": xlsx_encoded, "confirm": False,
        })
        self.assertEqual(status, 200)
        self.assertEqual(preview["items"][0]["id"], "BATCH-XLSX-001")
        self.assertNotIn("BATCH-XLSX-001", [item["id"] for item in self.store.list("product")])
        status, imported = self.request("POST", "/api/products/import", {
            "filename": "ics-products-v1.xlsx", "content_base64": xlsx_encoded, "confirm": True,
        })
        self.assertEqual(status, 201)
        self.assertEqual(imported["imported"], 1)
        self.assertEqual(self.store.get("product", "BATCH-XLSX-001")["status"], "candidate")

        # Replaying an identical batch is idempotent and does not create another revision.
        status, replay = self.request("POST", "/api/products/import", {
            "filename": "ics-products-v1.csv", "content_base64": csv_encoded, "confirm": True,
        })
        self.assertEqual(status, 201)
        self.assertEqual(replay["imported"], 1)
        self.assertEqual(len(self.store.history("product", "BATCH-CSV-001")), 1)

    def test_owner_commercial_vertical_slice_persists_through_real_store(self):
        status, direct_approval = self.request("POST", "/api/products", {
            "id": "BYPASS-P", "name": "Produto sem aprovação explícita",
            "category": "Beleza e cuidados pessoais",
            "audience": "Fixture", "status": "approved", "evidence": EVIDENCE,
        })
        self.assertEqual(status, 403)
        self.assertEqual(direct_approval["error"], "explicit_product_approval_required")

        status, product_response = self.request("POST", "/api/products", {
            "id": "TEST-P", "name": "Produto de teste",
            "category": "Beleza e cuidados pessoais",
            "audience": "Público sintético de teste",
            "status": "candidate", "evidence": EVIDENCE,
        })
        self.assertEqual(status, 201)
        product = product_response["product"]
        self.assertEqual(product["status"], "candidate")
        status, approval_response = self.request("POST", "/api/products/TEST-P/approve", {
            "version": product["version"], "identity_checked": True,
            "evidence_checked": True, "category_checked": True, "rights_checked": True,
            "owner_note": "Fixture de integração; produto sintético.",
        })
        self.assertEqual(status, 200)
        product = approval_response["product"]
        self.assertEqual(product["status"], "approved")
        self.assertEqual(self.store.get("product", "TEST-P")["version"], 2)

        status, offer_response = self.request("POST", "/api/offers", {
            "product_id": product["id"], "marketplace": "Amazon",
            "external_id": "SKU-INTEGRATION",
            "url": "https://www.amazon.com.br/dp/EXAMPLE",
            "price": 40, "commission_percent": 10, "available": True,
            "evidence": EVIDENCE,
        })
        self.assertEqual(status, 201)
        offer = offer_response["offer"]

        status, linked = self.request("PUT", f"/api/offers/{offer['id']}/link", {
            "version": offer["version"],
            "affiliate_url": "https://www.amazon.com.br/dp/EXAMPLE",
            "resolved_url": "https://www.amazon.com.br/dp/EXAMPLE",
            "note": "Fixture sintética; sem validação externa",
            "channels": ["Instagram"], "destination_matches": True,
            "official_generator": True, "tag_preserved": True,
            "channel_allowed": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(linked["offer"]["link_validation"]["method"], "human_manual")

        product_evidence_id = f"P-{product['id']}-1"
        offer_evidence_id = f"O-{offer['id']}-1"
        status, pi_response = self.request("POST", "/api/product-intelligence", {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": linked["offer"]["version"],
            "eligibility": "eligible",
            "eligibility_evidence_ids": [offer_evidence_id],
            "commission_source": "synthetic-fixture",
            "commission_evidence_ids": [offer_evidence_id],
            "media_rights_notes": "Somente roteiro textual sintético; nenhuma mídia de terceiros é utilizada.",
            "media_rights_evidence_ids": [product_evidence_id],
            "price_observed_at": "2026-12-13T00:00:00Z",
            "price_evidence_ids": [offer_evidence_id],
            "review_observed_at": None, "review_evidence_ids": [],
            "criteria": [{
                "name": "utility", "weight": "1", "score": "5",
                "evidence_ids": [product_evidence_id],
                "rationale": "Critério sintético para homologação.",
            }],
            "shortlist_threshold": "4",
        })
        self.assertEqual(status, 201)
        assessment = pi_response["assessment"]
        self.assertEqual(pi_response["decision"], "shortlist")
        status, pi_approval = self.request("POST", f"/api/product-intelligence/{assessment['id']}/approve", {
            "version": assessment["version"], "evidence_checked": True,
            "eligibility_checked": True, "commission_checked": True,
            "media_rights_checked": True, "scoring_checked": True,
            "unknowns_acknowledged": True, "owner_note": "Fixture de aprovação owner.",
        })
        self.assertEqual(status, 200)
        self.assertTrue(pi_approval["assessment"]["owner_approved"])
        status, pi_history = self.request("GET", "/api/product-intelligence")
        self.assertEqual(status, 200)
        self.assertTrue(pi_history["items"][0]["approval_current"])

        status, package_response = self.request("POST", "/api/content-packages", {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": linked["offer"]["version"],
            "problem": "Dificuldade para organizar pequenos espaços",
            "objective": "Apresentar fatos documentados para comparação",
            "channel": "Instagram", "duration_seconds": 30,
        })
        self.assertEqual(status, 201)
        package = package_response["content_package"]
        self.assertEqual(package["quality_evaluation"]["status"], "REVIEWABLE")
        self.assertEqual(package["quality_evaluation"]["blockers"], [])
        self.assertTrue(package["quality_evaluation_hash"])
        status, package_history_before_approval = self.request("GET", "/api/content-packages")
        self.assertEqual(status, 200)
        persisted_draft = next(item for item in package_history_before_approval["items"] if item["id"] == package["id"])
        self.assertEqual(persisted_draft["quality_evaluation"], package["quality_evaluation"])
        self.assertEqual(persisted_draft["quality_evaluation_hash"], package["quality_evaluation_hash"])
        status, package_approval = self.request("POST", f"/api/content-packages/{package['id']}/approve", {
            "version": package["version"], "destination": "Instagram",
            "claims_checked": True, "rights_checked": True,
            "disclosure_checked": True, "destination_checked": True,
            "rights_note": "Direitos e limitações conferidos na fixture.",
            "editorial_review": {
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
            },
        })
        self.assertEqual(status, 200)
        self.assertEqual(package_approval["content_package"]["status"], "approved_for_manual_export")
        status, package_history = self.request("GET", "/api/content-packages")
        self.assertEqual(status, 200)
        self.assertEqual(package_history["items"][0]["id"], package["id"])

        status, package_campaign_response = self.request("POST", "/api/campaigns", {
            "name": "Campanha com Content Engine", "content_ids": [package["id"]],
            "partners": ["parceira-1"],
        })
        self.assertEqual(status, 201)
        package_campaign = package_campaign_response["campaign"]
        self.assertEqual(package_campaign["contents"][0]["kind"], "content_package")
        status, package_campaign_approval = self.request("POST", f"/api/campaigns/{package_campaign['id']}/approve", {
            "version": package_campaign["version"], "destinations_checked": True,
        })
        self.assertEqual(status, 200)
        campaign_approval = package_campaign_approval["campaign"]["approval"]
        self.assertEqual(campaign_approval["decision"], "approved_for_manual_export")
        self.assertEqual(campaign_approval["destinations"], ["Instagram"])
        self.assertTrue(campaign_approval["campaign_hash"])
        self.assertTrue(campaign_approval["review_hash"])
        status, package_campaign_history = self.request("GET", "/api/campaigns")
        self.assertEqual(status, 200)
        persisted_campaign = next(item for item in package_campaign_history["items"] if item["id"] == package_campaign["id"])
        self.assertEqual(persisted_campaign["approval"], campaign_approval)
        status, package_export = self.request("GET", f"/api/campaigns/{package_campaign['id']}/export")
        self.assertEqual(status, 200)
        self.assertEqual(package_export["publication"], "NOT_PUBLISHED")

        publication_payload = {
            "campaign_id": package_campaign["id"], "content_id": package["id"],
            "channel": "Instagram", "published_at": "2026-12-16T12:00:00Z",
            "url": "https://www.instagram.com/p/integration-fixture",
            "responsible": "integration-owner",
            "source_note": "Registro sintético após publicação manual; nenhuma rede foi acessada.",
        }
        status, publication_response = self.request("POST", "/api/publications", publication_payload)
        self.assertEqual(status, 201)
        publication_record = publication_response["publication_record"]
        self.assertEqual(publication_response["publication"], "HUMAN_REPORTED")
        self.assertEqual(publication_record["method"], "human_reported")
        self.assertEqual(publication_record["content_kind"], "content_package")
        status, publication_history = self.request("GET", "/api/publications")
        self.assertEqual(status, 200)
        self.assertEqual(publication_history["count"], 1)
        self.assertEqual(publication_history["items"][0]["id"], publication_record["id"])

        status, content_response = self.request("POST", "/api/content", {
            "product_id": product["id"], "offer_id": offer["id"],
            "channels": ["Instagram"],
        })
        self.assertEqual(status, 201)
        content = content_response["content"]

        status, approved_content = self.request("POST", f"/api/content/{content['id']}/approve", {
            "version": content["version"], "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "link_checked": True, "rights_note": "Fixture sintética.",
        })
        self.assertEqual(status, 200)
        self.assertIsNotNone(approved_content["content"]["approval"])

        status, edited = self.request("PUT", f"/api/content/{content['id']}", {
            "version": approved_content["content"]["version"], "channel": "Instagram",
            "changes": {"title": "Título revisado no teste"},
        })
        self.assertEqual(status, 200)
        self.assertEqual(edited["content"]["version"], 3)
        self.assertIsNone(edited["content"]["approval"])
        self.assertEqual(edited["approval"], "INVALIDATED")

        status, content_list = self.request("GET", "/api/content")
        self.assertEqual(status, 200)
        self.assertEqual(content_list["items"][0]["channels"]["Instagram"]["title"],
                         "Título revisado no teste")

        status, reapproved = self.request("POST", f"/api/content/{content['id']}/approve", {
            "version": edited["content"]["version"], "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "link_checked": True, "rights_note": "Revisão sintética após edição.",
        })
        self.assertEqual(status, 200)
        self.assertIsNotNone(reapproved["content"]["approval"])

        status, campaign_response = self.request("POST", "/api/campaigns", {
            "name": "Campanha de integração", "content_ids": [content["id"]],
            "partners": ["parceira-1"],
        })
        self.assertEqual(status, 201)
        campaign = campaign_response["campaign"]

        status, campaign_approved = self.request("POST", f"/api/campaigns/{campaign['id']}/approve", {
            "version": campaign["version"], "destinations_checked": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(campaign_approved["campaign"]["status"], "approved_for_manual_export")

        status, campaigns = self.request("GET", "/api/campaigns")
        self.assertEqual(status, 200)
        self.assertIn(campaign["id"], {item["id"] for item in campaigns["items"]})

        status, exported = self.request("GET", f"/api/campaigns/{campaign['id']}/export")
        self.assertEqual(status, 200)
        self.assertEqual(exported["publication"], "NOT_PUBLISHED")
        self.assertTrue(exported["content_base64"])

        status, replaced_link = self.request("PUT", f"/api/offers/{offer['id']}/link", {
            "version": linked["offer"]["version"],
            "affiliate_url": "https://link.amazon/integration-fixture-new",
            "resolved_url": offer["url"], "note": "Regressão sintética; sem validação externa",
            "channels": ["Instagram"], "destination_matches": True, "official_generator": True,
            "tag_preserved": True, "channel_allowed": True,
        })
        self.assertEqual(status, 200)
        self.assertNotEqual(replaced_link["offer"]["affiliate_url"], linked["offer"]["affiliate_url"])

        status, imported = self.request("POST", "/api/results", {"rows": [{
            "marketplace": "Amazon", "report_id": "integration-report",
            "row_id": "line-1", "period": "2026-12",
            "source": "https://associados.amazon.com.br/",
            "publication_id": publication_record["id"],
            "native_origin_evidence": "Teste sintético do vínculo histórico; nenhum resultado real.",
            "clicks": 5, "orders_attributed": 1, "orders_approved": 0,
            "cancelled": 0, "commission_pending_cents": 1250,
            "commission_approved_cents": 0, "commission_paid_cents": 0,
        }]})
        self.assertEqual(status, 200)
        self.assertEqual(imported["results"]["imported"], 1)

        status, results = self.request("GET", "/api/results")
        self.assertEqual(status, 200)
        self.assertEqual(results["count"], 1)
        self.assertEqual(results["items"][0]["metrics"]["clicks"], 5)
        status, dashboard = self.request("GET", "/api/dashboard")
        self.assertEqual(status, 200)
        traced = dashboard["by_publication"][0]
        self.assertEqual(traced["content_id"], package["id"])
        self.assertEqual(traced["affiliate_url"], linked["offer"]["affiliate_url"])
        self.assertEqual(traced["offer_version"], linked["offer"]["version"])
        self.assertEqual(traced["trace_status"], "VERSION_BOUND")

        status, settlement = self.request("POST", "/api/reconciliation", {
            "marketplace": "Amazon", "report_id": "integration-report",
            "row_id": "line-1", "status": "PENDING",
            "amount_cents": 1250, "observed_at": "2026-12-16T12:00:00Z",
            "evidence_url": "https://associados.amazon.com.br/reports/integration-report",
            "external_reference": "integration-payment-1",
            "evidence_note": "Registro sintético de homologação",
        })
        self.assertEqual(status, 201)
        self.assertFalse(settlement["reconciliation"]["idempotent"])

        status, reconciliations = self.request("GET", "/api/reconciliation")
        self.assertEqual(status, 200)
        self.assertEqual(reconciliations["count"], 1)
        self.assertEqual(reconciliations["items"][0]["status"], "PENDING")

        self.assertEqual(len(self.store.list("content")), 1)
        persisted_campaigns = self.store.list("campaign")
        self.assertEqual(len(persisted_campaigns), 2)
        self.assertEqual({item["contents"][0]["kind"] for item in persisted_campaigns}, {"content", "content_package"})
        self.assertEqual(len(self.store.list("result")), 1)
        self.assertEqual(len(self.store.list("commission_settlement")), 1)


if __name__ == "__main__":
    unittest.main()
