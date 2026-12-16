"""Offline tests for the immutable ICS → Biblr request builder."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.service import Studio, CHANNELS
from affiliate_automation.integrations.biblr import build_biblr_request, serialize_biblr_request

EVIDENCE = [dict(
    url="https://www.amazon.com.br/dp/EXAMPLE",
    observed_at="2026-12-16T00:00:00Z",
    fact="Atributo sintético de fixture",
    limitation="Não representa produto real",
)]


class BiblrRequestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "ics.sqlite3")
        self.addCleanup(self.store.close)
        self.studio = Studio(self.store)
        product = self.studio.product(dict(
            id="FIXTURE-P", name="Produto sintético", category="Casa e organização",
            evidence=EVIDENCE, status="approved",
        ))
        offer = self.studio.offer(dict(
            product_id=product["id"], marketplace="Amazon", external_id="FIXTURE-SKU",
            url="https://www.amazon.com.br/dp/EXAMPLE", price=40,
            commission_percent=10, available=True, evidence=EVIDENCE,
        ))
        offer = self.studio.link(dict(
            offer_id=offer["id"], version=offer["version"],
            affiliate_url="https://www.amazon.com.br/dp/EXAMPLE",
            resolved_url="https://www.amazon.com.br/dp/EXAMPLE",
            note="Fixture local", channels=["Instagram"],
            destination_matches=True, official_generator=True,
            tag_preserved=True, channel_allowed=True,
        ))
        self.store.put("product_intelligence_assessment", "PI-FIXTURE", {
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "assessment": {"decision": "shortlist", "score": "4.5"},
            "requires_owner_approval": True, "created_at": "2026-12-16T00:00:00Z",
        }, 0)
        package = self.studio.generate_content_package({
            "product_id": product["id"], "product_version": product["version"],
            "offer_id": offer["id"], "offer_version": offer["version"],
            "problem": "Organizar um pequeno espaço",
            "objective": "Apresentar fatos documentados",
            "channel": "Instagram", "duration_seconds": 30,
        })
        self.package_id = package["id"]
        self.studio.approve_content_package({
            "id": package["id"], "version": package["version"],
            "destination": "Instagram", "claims_checked": True,
            "rights_checked": True, "disclosure_checked": True,
            "destination_checked": True, "rights_note": "Fixture sintética.",
        })

    def production(self):
        return {"aspect_ratio": "9:16", "profile": "short_vertical_v1",
                "voice_profile": None}

    def test_builds_hash_bound_request_without_mutating_store(self):
        before = self.store.get("content_package", self.package_id)
        request = build_biblr_request(
            self.studio, self.package_id, self.production(),
            submitted_at="2026-12-16T12:00:00Z",
        )
        self.assertEqual(request["content_package"]["content_hash"], before["content_hash"])
        self.assertEqual(request["commercial_approval"]["content_hash"], before["content_hash"])
        self.assertFalse(request["production"]["publication_enabled"])
        self.assertEqual(request["production"]["locale"], "pt-BR")
        self.assertEqual(request["source"]["record_version"], before["version"])
        self.assertEqual(self.store.get("content_package", self.package_id), before)

    def test_idempotency_is_stable_for_same_package_and_profile(self):
        a = build_biblr_request(self.studio, self.package_id, self.production(),
                                submitted_at="2026-12-16T12:00:00Z")
        b = build_biblr_request(self.studio, self.package_id, self.production(),
                                submitted_at="2026-12-16T12:01:00Z")
        self.assertEqual(a["idempotency_key"], b["idempotency_key"])
        self.assertEqual(a["request_id"], b["request_id"])

    def test_profile_aspect_ratio_mismatch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "profile incompatível"):
            build_biblr_request(self.studio, self.package_id, {
                "aspect_ratio": "16:9", "profile": "short_vertical_v1",
                "voice_profile": None,
            })

    def test_stale_offer_revision_is_rejected(self):
        offer = self.store.get("offer", self.store.list("offer")[0]["id"])
        self.store.put("offer", offer["id"], dict(
            {k: v for k, v in offer.items() if k not in ("id", "version")},
            seller="Changed after approval",
        ), offer["version"])
        with self.assertRaisesRegex(ValueError, "Oferta mudou"):
            build_biblr_request(self.studio, self.package_id, self.production())

    def test_payload_hash_tampering_is_rejected(self):
        record = self.store.get("content_package", self.package_id)
        body = {k: v for k, v in record.items() if k not in ("id", "version")}
        body["package"] = dict(body["package"])
        body["package"]["script"] += " adulterado"
        self.store.put("content_package", self.package_id, body, record["version"])
        with self.assertRaisesRegex(ValueError, "Hash do pacote não confere"):
            build_biblr_request(self.studio, self.package_id, self.production())

    def test_serialization_is_deterministic_json(self):
        request = build_biblr_request(self.studio, self.package_id, self.production(),
                                      submitted_at="2026-12-16T12:00:00Z")
        first = serialize_biblr_request(request)
        second = serialize_biblr_request(request)
        self.assertEqual(first, second)
        self.assertEqual(json.loads(first)["schema_version"], "ics-biblr.request.v1")


if __name__ == "__main__":
    unittest.main()
