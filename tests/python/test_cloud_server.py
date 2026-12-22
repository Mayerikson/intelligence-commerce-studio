"""HTTP boundary tests for the authenticated owner-scoped cloud API."""
import base64
import hashlib
import json
import threading
from contextlib import contextmanager
import unittest
from pathlib import Path
from http.client import HTTPConnection
from types import SimpleNamespace
from unittest.mock import patch

from affiliate_automation.studio.cloud_server import create_server, main as cloud_main


class FakeVerifier:
    def verify(self, authorization):
        if authorization != "Bearer valid":
            raise ValueError("invalid")
        return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read", "ics:products:write", "ics:products:approve", "ics:offers:write", "ics:research:run", "ics:content:generate", "ics:content:read", "ics:content:write", "ics:campaigns:write", "ics:campaigns:approve", "ics:content:approve", "ics:campaigns:export", "ics:results:import", "ics:results:read", "ics:dashboard:read", "ics:audit:read", "ics:reconciliation:write", "ics:reconciliation:read", "ics:publications:write", "ics:publications:read", "ics:campaigns:import", "ics:campaigns:read", "ics:campaigns:verify", "ics:products:read", "ics:offers:read", "ics:profitability:read", "ics:profitability:write", "ics:product-intelligence:read", "ics:product-intelligence:write", "ics:product-intelligence:approve", "ics:market-intelligence:read", "ics:market-intelligence:import", "ics:voices:read", "ics:voices:write", "ics:voices:evaluate", "ics:voices:approve", "ics:voices:activate"}))


class FakeStore:
    backend = "postgresql"

    def ping(self):
        return None

    def __init__(self):
        self.rows = []
        self.products = []
        self.offers = []
        self.assessments = []
        self.settlements = []
        self.deferred_tasks = []
        self.voice_profiles = {}
        self.voice_assignments = {}
        self.evidence_observations = {}
        self.evidence_reviews = {}
        self._transaction_lock = threading.RLock()

    @contextmanager
    def atomic(self):
        with self._transaction_lock:
            yield

    def lock_evidence_source(self, source_id):
        if not isinstance(source_id, str) or not source_id:
            raise ValueError("invalid_evidence_source_id")
        # atomic() owns the re-entrant fixture lock for the full operation.

    def get(self, kind, key):
        collection = {
            "voice_profile": self.voice_profiles,
            "voice_assignment": self.voice_assignments,
            "product_evidence_observation": self.evidence_observations,
            "product_evidence_review": self.evidence_reviews,
        }.get(kind)
        if collection is None or key not in collection:
            raise ValueError("not_found")
        return collection[key]

    def put(self, kind, key, body, expected_version, actor=None):
        collection = {
            "voice_profile": self.voice_profiles,
            "voice_assignment": self.voice_assignments,
            "product_evidence_observation": self.evidence_observations,
            "product_evidence_review": self.evidence_reviews,
        }.get(kind)
        if collection is None:
            raise ValueError("unsupported")
        current = collection.get(key)
        actual = current.get("version", 0) if current else 0
        if actual != expected_version:
            raise ValueError("version_conflict")
        result = dict(body)
        result["id"] = key
        result["version"] = actual + 1
        collection[key] = result
        return result

    def list(self, kind):
        return {"result": self.rows, "product": self.products, "offer": self.offers,
                "product_intelligence_assessment": self.assessments,
                "commission_settlement": self.settlements,
                "llm_deferred_task": self.deferred_tasks, "openpost_draft": [], "voice_profile": list(self.voice_profiles.values()), "voice_assignment": list(self.voice_assignments.values()),
                "product_evidence_observation": list(self.evidence_observations.values()),
                "product_evidence_review": list(self.evidence_reviews.values())}.get(kind, [])

    def events(self, limit=50, before_seq=None):
        rows = [{"seq": seq, "action": "product.saved", "hash": "abc"} for seq in range(5, 0, -1) if before_seq is None or seq < before_seq]
        return rows[:limit + 1]


class FakeStudio:
    def __init__(self):
        self.store = FakeStore()
        self.settings = SimpleNamespace(
            free_tier_plans=[], free_tier_max_age_days=7, external_enabled=False
        )


    def market_feed_import(self, payload):
        self.market_feed_payload = payload
        return {"inserted_count": 2, "duplicate_count": 0, "signal_count": 2,
                "network_request_performed": False, "commercial_approval_performed": False}

    def market_signal_list(self, payload=None):
        self.market_signal_query = payload or {}
        return {"schema_version": "ics.market-signal.v1", "count": 1, "total": 1,
                "signals": [{"id": "MS-test", "verification_status": "UNVERIFIED"}],
                "collection_performed": False, "approval_performed": False}

    def state(self):
        return {"products": [], "offers": []}

    def product(self, payload):
        if not isinstance(payload.get("name"), str) or not payload["name"].strip():
            raise ValueError("invalid")
        return {"id": "P-test", "name": payload["name"], "status": "candidate"}

    def approve_product(self, payload):
        return {"id": payload["id"], "status": "approved"}

    def offer(self, payload):
        return {"id": "O-test", "product_id": payload["product_id"]}

    def create_product_from_evidence_source(self, payload):
        if payload.get("confirm") is not True:
            raise ValueError("explicit_confirmation_required")
        self.evidence_candidate_payload = payload
        return {
            "product": {"id": "EVID-test", "status": "candidate"},
            "readiness": {"status": "EVIDENCE_COMPLETE", "verified_field_count": 9},
            "approved": False,
            "catalog_promotion": False,
        }

    def product_intelligence_list(self, product_id=None):
        return self.store.list("product_intelligence_assessment")

    def product_intelligence_assess(self, payload):
        return {
            "id": "PI-test", "product_id": payload["product_id"],
            "offer_id": payload["offer_id"], "product_version": payload["product_version"],
            "offer_version": payload["offer_version"],
            "assessment": {"decision": "hold", "score": None, "coverage": "0.0000",
                           "blocking_gates": ["AFFILIATE_ELIGIBILITY_UNKNOWN"]},
            "requires_owner_approval": True,
        }

    def profitability(self, payload):
        return {"id": "PA-test", "offer_id": payload["offer_id"],
                "estimate": {"estimated_net_contribution_cents": 1899},
                "actual_payout": False}

    def link(self, payload):
        return {"id": payload["offer_id"], "link_validation": {"method": "human_manual"}}

    def research(self, payload):
        return {"id": "R-test", "query": payload["query"]}

    def generate(self, payload):
        return {"id": "C-test", "status": "draft"}

    def campaign(self, payload):
        return {"id": "K-test", "status": "preparing"}

    def approve_campaign(self, payload):
        return {"id": payload["id"], "status": "approved_for_manual_export"}

    def approve_content(self, payload):
        return {"id": payload["id"], "approval": {"decision": "approved"}}

    def export(self, campaign_id):
        return b"PK-test-package"

    def results(self, payload):
        return {"imported": len(payload["rows"]), "attribution": "reported_only"}

    def reconcile_commission(self, payload):
        return {"settlement_id": "SET-test", "status": payload["status"], "amount_cents": payload["amount_cents"]}

    def publication(self, payload):
        return {"id": "PUB-test", "campaign_id": payload["campaign_id"],
                "content_id": payload["content_id"], "channel": payload["channel"],
                "method": "human_reported"}

    def create_openpost_draft(self, payload):
        return {"id": "OPD-test", "status": "DRAFT_CREATED", "publish_invoked": False,
                "campaign_id": payload["campaign_id"]}

    def retry_openpost_draft(self, draft_id, payload):
        return {"id": draft_id, "status": "DRAFT_CREATED", "publish_invoked": False,
                "expected_version": payload["expected_version"]}

    def import_campaign_workbook(self, payload):
        if payload != b"verified-xlsx-bytes":
            raise ValueError("invalid")
        return {"campaign_id": "CAMP-test", "idempotent": False,
                "products": 6, "schedule_rows": 17, "catalog_promotions": 0,
                "reconciliation": {"product_identity_resolved": 0}}

    def verify_campaign_product_source(self, payload):
        return {"source_record_id": payload["source_record_id"],
                "identity_status": "VERIFIED", "catalog_product_created": False,
                "promotion_blocked": True}

    def create_candidate_from_campaign_source(self, payload):
        return {"source_record_id": payload["source_record_id"],
                "product_id": "CAMP-P-test", "product_status": "candidate",
                "approved": False, "offer_created": False}




class FakeLedger:
    def __init__(self):
        self.usage = {}

    def provider_usage(self, project="ics", day=None):
        return self.usage


class CloudServerTests(unittest.TestCase):
    def setUp(self):
        runtime = SimpleNamespace(studio=FakeStudio(), ledger=FakeLedger())
        self.server = create_server(runtime, FakeVerifier(), "127.0.0.1", 0)
        self.server.owner_subject = "test-owner"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)

    def tearDown(self):
        self.connection.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, method, path, headers=None, payload=None):
        body = json.dumps(payload) if payload is not None else None
        self.connection.request(method, path, body=body, headers=headers or {})
        response = self.connection.getresponse()
        body = response.read()
        return response.status, json.loads(body) if body else {}

    def test_conditional_evidence_options_owner_and_dual_scope(self):
        path = "/api/profitability/evidence-options"
        headers = {"Authorization": "Bearer valid"}
        calls = []
        self.server.runtime.studio.conditional_evidence_options = lambda: calls.append(True) or []
        self.assertEqual(self.request("GET", path, {})[0], 401)

        class Verifier:
            def __init__(self, subject, scopes):
                self.subject, self.scopes = subject, frozenset(scopes)
            def verify(self, authorization):
                return SimpleNamespace(subject=self.subject, scopes=self.scopes)

        scopes = {"ics:profitability:read", "ics:research:run"}
        for scope in scopes:
            self.server.verifier = Verifier("test-owner", {scope})
            status, body = self.request("GET", path, headers)
            self.assertEqual((status, body["error"]), (403, "insufficient_scope"))
        self.server.verifier = Verifier("other-owner", scopes)
        status, body = self.request("GET", path, headers)
        self.assertEqual((status, body["error"]), (403, "owner_access_required"))
        self.assertEqual(calls, [])
        self.server.verifier = Verifier("test-owner", scopes)
        status, body = self.request("GET", path, headers)
        self.assertEqual(status, 200)
        self.assertEqual(body["options"], [])
        self.assertEqual(calls, [True])

    def test_offer_demand_review_route(self):
        path = "/api/products/demand-review"
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        calls = []
        self.server.runtime.studio.offer_demand_review = lambda payload: calls.append(payload) or {"ranking_eligible": False}
        self.assertEqual(self.request("POST", path, {}, {})[0], 401)

        class Verifier:
            subject = "test-owner"
            scopes = frozenset({"ics:products:read"})
            def verify(self, authorization):
                return SimpleNamespace(subject=self.subject, scopes=self.scopes)

        verifier = Verifier()
        self.server.verifier = verifier
        self.assertEqual(self.request("POST", path, headers, {})[0], 403)
        verifier.scopes = frozenset({"ics:products:read", "ics:research:run"})
        verifier.subject = "other-owner"
        self.assertEqual(self.request("POST", path, headers, {})[0], 403)
        verifier.subject = "test-owner"
        self.assertEqual(self.request("POST", path, dict(headers, **{"Content-Type": "text/plain"}), {})[0], 415)
        self.assertEqual(self.request("POST", path, headers, {"large": "x" * 8192})[0], 413)
        self.assertEqual(calls, [])
        status, body = self.request("POST", path, headers, {"fixture": True})
        self.assertEqual(status, 200)
        self.assertFalse(body["review"]["ranking_eligible"])
        self.assertEqual(calls, [{"fixture": True}])

    def test_conditional_profitability_requires_owner_and_scope(self):
        path = "/api/profitability/conditional"
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        calls = []
        self.server.runtime.studio.conditional_profitability = lambda payload: calls.append(payload)
        self.assertEqual(self.request("POST", path, {}, {})[0], 401)

        class NoScope:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset())

        self.server.verifier = NoScope()
        status, body = self.request("POST", path, headers, {})
        self.assertEqual((status, body["error"]), (403, "insufficient_scope"))

        class OtherOwner:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner",
                                       scopes=frozenset({"ics:profitability:read"}))

        self.server.verifier = OtherOwner()
        status, body = self.request("POST", path, headers, {})
        self.assertEqual((status, body["error"]), (403, "owner_access_required"))
        self.assertEqual(calls, [])

    def test_conditional_profitability_delegation_and_invalid_input(self):
        class OwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner",
                                       scopes=frozenset({"ics:profitability:read"}))

        self.server.verifier = OwnerVerifier()
        calls = []
        def evaluate(payload):
            calls.append(payload)
            if payload != {"fixture": True}:
                raise ValueError("invalid")
            return {"ranking_eligible": False, "commercial_approval": False}
        self.server.runtime.studio.conditional_profitability = evaluate
        path = "/api/profitability/conditional"
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        self.assertEqual(self.request("POST", path, dict(headers, **{"Content-Type": "text/plain"}), {})[0], 415)
        self.assertEqual(self.request("POST", path, headers, {"large": "x" * 65536})[0], 413)
        self.assertEqual(calls, [])
        self.assertEqual(self.request("POST", path, headers, {})[0], 400)
        status, body = self.request("POST", path, headers, {"fixture": True})
        self.assertEqual(status, 200)
        self.assertFalse(body["analysis"]["ranking_eligible"])
        self.assertFalse(body["analysis"]["commercial_approval"])

    def test_marketplace_candidate_routes_require_auth_scope_and_owner(self):
        path = "/api/marketplace-candidates"
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        payload = {"program_id": "shein", "display_name": "SHEIN", "confirm": True}
        for method in ("GET", "POST"):
            data = payload if method == "POST" else None
            self.assertEqual(self.request(method, path, {}, data)[0], 401)
            status, body = self.request(method, path, headers, data)
            self.assertEqual((status, body["error"]), (403, "insufficient_scope"))

        class OtherOwner:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({
                    "ics:marketplaces:read", "ics:marketplaces:write"}))

        self.server.verifier = OtherOwner()
        for method in ("GET", "POST"):
            status, body = self.request(method, path, headers, payload if method == "POST" else None)
            self.assertEqual((status, body["error"]), (403, "owner_access_required"))

    def test_marketplace_candidate_routes_confirm_and_delegate(self):
        class OwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({
                    "ics:marketplaces:read", "ics:marketplaces:write"}))

        self.server.verifier = OwnerVerifier()
        studio = self.server.runtime.studio
        from affiliate_automation.studio.service import Studio
        from affiliate_automation.studio.store import Store
        import tempfile
        path = "/api/marketplace-candidates"
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "candidate.sqlite3")
            # SQLite connections are thread-bound; create the service store in
            # the request thread through the test delegates below.
            store.close()
            def register(payload):
                db = Store(Path(directory) / "candidate.sqlite3")
                try:
                    return Studio(db).marketplace_candidate_register(payload)
                finally:
                    db.close()
            def listing():
                db = Store(Path(directory) / "candidate.sqlite3")
                try:
                    return Studio(db).marketplace_candidate_list()
                finally:
                    db.close()
            studio.marketplace_candidate_register = register
            studio.marketplace_candidate_list = listing
            payload = {"program_id": "shein", "display_name": "SHEIN"}
            self.assertEqual(self.request("POST", path, headers, payload)[0], 400)
            self.assertEqual(self.request("POST", path, headers,
                dict(payload, confirm=True, capabilities={"catalog": True}))[0], 400)
            status, body = self.request("POST", path, headers, dict(payload, confirm=True))
            self.assertEqual(status, 201)
            self.assertEqual(body["activation"], "NOT_GRANTED")
            self.assertFalse(any(body["candidate"]["capabilities"].values()))
            self.assertEqual(self.request("POST", path, headers, dict(payload, confirm=True))[0], 400)
            status, body = self.request("GET", path, headers)
            self.assertEqual(status, 200)
            self.assertEqual(len(body["candidates"]), 1)
            self.assertEqual(body["candidates"][0]["program_id"], "shein")

    def test_market_feed_import_and_signal_read_are_owner_scoped_and_offline(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        raw = b"<rss><channel><item><title>Signal</title><link>https://example.org/item</link></item></channel></rss>"
        payload = {
            "feeds": [{"feed_url": "https://example.org/rss.xml", "provider": "curated_rss",
                       "source_id": "example", "enabled": True, "geo": "BR", "locale": "pt-BR"}],
            "feed_url": "https://example.org/rss.xml",
            "content_base64": base64.b64encode(raw).decode("ascii"),
            "observed_at": "2026-12-17T04:00:00Z",
            "confirm": True,
        }
        status, body = self.request("POST", "/api/market-feeds/import", headers, payload)
        self.assertEqual(status, 201)
        imported = self.server.runtime.studio.market_feed_payload
        self.assertEqual(imported["payload"], raw)
        self.assertIs(imported["owner_authorized"], True)
        self.assertFalse(body["network_request_performed"])
        self.assertEqual(body["approval"], "UNVERIFIED")
        status, body = self.request("GET", "/api/market-signals?signal_kind=alert&limit=10",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertFalse(body["collection_performed"])
        self.assertFalse(body["commercial_approval_performed"])
        self.assertEqual(self.server.runtime.studio.market_signal_query,
                         {"signal_kind": "alert", "limit": 10})

        unconfirmed = payload | {"confirm": False}
        status, body = self.request("POST", "/api/market-feeds/import", headers, unconfirmed)
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "explicit_market_feed_confirmation_required")

    def test_market_feed_routes_require_dedicated_scope_and_owner(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/market-signals", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        status, body = self.request("POST", "/api/market-feeds/import",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            {"feeds": [], "feed_url": "https://example.org/rss.xml", "content_base64": "eA==",
             "observed_at": "2026-12-17T04:00:00Z", "confirm": True})
        self.assertEqual(status, 403)

        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:market-intelligence:read",
                                                                                "ics:market-intelligence:import"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request("GET", "/api/market-signals", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_cloud_research_routes_expose_existing_versioned_workflow(self):
        studio = self.server.runtime.studio
        calls = []
        studio.research_brief = lambda payload: calls.append(("request", payload)) or {"run": {"status": "DRAFT"}}
        studio.research_list = lambda payload: [{"request_id": "R-1", "status": "REVIEW_REQUIRED"}]
        studio.research_run = lambda payload: calls.append(("run", payload)) or {"run": {"status": "BLOCKED"}}
        studio.research_detail = lambda payload: calls.append(("detail", payload)) or {"run": {"status": "REVIEW_REQUIRED"}}
        studio.research_material = lambda payload: calls.append(("material", payload)) or {"run": {"mode": "AUTHORIZED_IMPORT"}}
        studio.research_review = lambda payload: calls.append(("review", payload)) or {"reviewed": True}
        studio.research_reject = lambda payload: calls.append(("reject", payload)) or {"rejected": True}
        studio.research_promote = lambda payload: calls.append(("promote", payload)) or {"status": "COMPLETED"}

        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        status, body = self.request("POST", "/api/research/requests", headers, {"request_id": "R-1"})
        self.assertEqual(status, 201)
        status, body = self.request("POST", "/api/research/R-1/run", headers, {})
        self.assertEqual(status, 200)
        self.assertEqual(calls[-1], ("run", {"request_id": "R-1"}))
        status, body = self.request("POST", "/api/research/R-1/material", headers,
                                    {"authorized": True, "sources": [], "extraction": {}})
        self.assertEqual(status, 201)
        self.assertEqual(body["mode"], "AUTHORIZED_IMPORT")
        status, history = self.request("GET", "/api/research/requests", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(history["requests"][0]["request_id"], "R-1")
        status, body = self.request("GET", "/api/research/R-1", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["source_of_truth"], "versioned_research_store")
        status, body = self.request("POST", "/api/research/R-1/review", headers, {"id": "C-1"})
        self.assertEqual(status, 200)
        status, body = self.request("POST", "/api/research/R-1/reject", headers, {"id": "C-1"})
        self.assertEqual(status, 200)
        status, body = self.request("POST", "/api/research/R-1/promote", headers, {
            "approved": True, "candidates": [{"id": "C-1", "version": 1, "hash": "abc"}]
        })
        self.assertEqual(status, 201)
        self.assertEqual(calls[-1][0], "promote")
        self.assertEqual(calls[-1][1]["approved"], True)
        self.assertEqual(calls[-1][1]["candidates"][0]["id"], "C-1")

    def test_cloud_research_routes_require_research_scope_and_owner(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/research/requests", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
        status, body = self.request("POST", "/api/research/requests",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, {"request_id": "R-1"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:research:run"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request("GET", "/api/research/R-1", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_manual_publication_endpoint_is_owner_scoped_and_human_reported(self):
        payload = {
            "campaign_id": "K-test", "content_id": "C-test", "channel": "Instagram",
            "published_at": "2026-12-16T12:00:00Z",
            "url": "https://www.instagram.com/p/example",
            "responsible": "owner", "source_note": "Registro informado após publicação manual",
        }
        status, body = self.request("POST", "/api/publications",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["publication"], "HUMAN_REPORTED")
        self.assertEqual(body["publication_record"]["method"], "human_reported")

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:reconciliation:write"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/publications",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        self.server.verifier = FakeVerifier()
        status, body = self.request("GET", "/api/publications",
            {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["source_of_truth"], "versioned_studio_store")

    def test_openpost_draft_routes_are_owner_scoped_and_never_publish(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        status, body = self.request("POST", "/api/openpost/drafts", headers,
                                    {"campaign_id": "K-approved", "content_package_id": "PKG-1"})
        self.assertEqual(status, 201)
        self.assertEqual(body["publication"], "DRAFT_ONLY")
        self.assertFalse(body["publish_invoked"])
        self.assertEqual(body["draft"]["status"], "DRAFT_CREATED")

        status, body = self.request("POST", "/api/openpost/drafts/OPD-test/retry", headers,
                                    {"expected_version": 2})
        self.assertEqual(status, 200)
        self.assertEqual(body["publication"], "DRAFT_ONLY")
        self.assertEqual(body["draft"]["expected_version"], 2)

        status, body = self.request("GET", "/api/openpost/drafts",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["source_of_truth"], "versioned_studio_store")

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:publications:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/openpost/drafts", headers,
                                    {"campaign_id": "K-approved", "content_package_id": "PKG-1"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_cloud_voice_registry_is_owner_scoped_and_metadata_only(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        payload = {
            "id": "helena-test", "provider_id": "piper_local",
            "model_id": "pt_BR-helena-medium", "voice_id": "pt_BR-helena-medium",
            "language": "pt-BR", "intended_role": "seller",
            "configuration": {"length_scale": 1.0}, "notes": "Experimental candidate only.",
        }
        status, body = self.request("POST", "/api/voices", headers, payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["profile"]["status"], "candidate")
        self.assertEqual(body["generation"], "DISABLED")
        self.assertEqual(body["provider_dispatch"], "NOT_PERFORMED")
        status, body = self.request("GET", "/api/voices", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["items"][0]["id"], "helena-test")
        status, body = self.request("GET", "/api/voices/helena-test", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["provider_id"], "piper_local")

    def test_cloud_voice_candidate_lifecycle_enforces_evidence_before_activation(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        profile = {
            "id": "piper-seller", "provider_id": "piper_local", "model_id": "pinned-model",
            "voice_id": "pt_BR-helena-medium", "language": "pt-BR",
            "intended_role": "seller", "configuration": {}, "notes": "candidate",
        }
        status, body = self.request("POST", "/api/voices", headers, profile)
        self.assertEqual(status, 201)
        profile_id = body["profile"]["id"]
        status, body = self.request("POST", f"/api/voices/{profile_id}/approve", headers, {"confirm": True})
        self.assertEqual(status, 400)
        self.assertIn("not_ready", body["error"])

        evaluation = {
            "reviewer": "owner", "sample_sha256": hashlib.sha256(b"sample").hexdigest(),
            "text_sha256": hashlib.sha256(b"approved text").hexdigest(),
            "notes": "human listening review",
            "pronunciation": 4, "naturalness": 4, "prosody": 4,
            "clarity": 4, "warmth": 4, "brand_fit": 4,
        }
        status, body = self.request("POST", f"/api/voices/{profile_id}/evaluation", headers, evaluation)
        self.assertEqual(status, 200)
        rights = {"evidence_ref": "license-evidence", "reviewer": "owner", "confirmed": True}
        status, body = self.request("POST", f"/api/voices/{profile_id}/rights", headers, rights)
        self.assertEqual(status, 200)
        provenance = {
            "model_sha256": hashlib.sha256(b"model").hexdigest(),
            "config_sha256": hashlib.sha256(b"config").hexdigest(),
            "source_ref": "verified-model-source", "license_evidence_ref": "commercial-license",
            "reviewer": "owner", "commercial_use_confirmed": True,
        }
        status, body = self.request("POST", f"/api/voices/{profile_id}/model-provenance", headers, provenance)
        self.assertEqual(status, 200)
        status, body = self.request("POST", f"/api/voices/{profile_id}/approve", headers, {"confirm": True})
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["status"], "approved")
        status, body = self.request("POST", f"/api/voices/{profile_id}/activate", headers, {"confirm": True})
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["status"], "active")
        self.assertEqual(body["generation"], "DISABLED")
        status, body = self.request("POST", "/api/voice-assignments", headers, {
            "role": "seller", "profile_id": profile_id, "confirm": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["assignment"]["profile_id"], profile_id)
        status, body = self.request("GET", "/api/voice-assignments", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["items"][0]["assignment_state"], "ACTIVE")
        status, body = self.request("POST", f"/api/voices/{profile_id}/revoke", headers,
                                    {"reason": "test completed", "confirm": True})
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["status"], "revoked")
        status, body = self.request("GET", "/api/voice-assignments", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["items"][0]["assignment_state"], "STALE_OR_INELIGIBLE")

    def test_owner_workspace_exposes_cloud_voice_governance_controls(self):
        root = Path(__file__).resolve().parents[2]
        html = (root / "src/affiliate_automation/studio/web/owner.html").read_text(encoding="utf-8")
        script = (root / "src/affiliate_automation/studio/web/owner.js").read_text(encoding="utf-8")
        for element_id in (
            "voice-intelligence", "voice-register-form", "voice-profile-list", "voice-selected",
            "voice-evaluation-form", "voice-rights-form", "voice-provenance-form",
            "voice-data-form", "voice-approve", "voice-activate", "voice-revoke",
            "voice-role-assignments", "voice-assignment-role", "voice-assign", "voice-assignment-list",
            "voice-candidate-comparison", "voice-compare-a", "voice-compare-b", "voice-compare-results",
        ):
            with self.subTest(element_id=element_id):
                self.assertIn(f'id="{element_id}"', html)
        for visible_text in (
            "Evidência de direitos", "Processamento remoto", "Proveniência do modelo",
            "Licença / uso comercial", "const joined=", "rightsState=", "rightsReviewer=", "processing=", "license=",
        ):
            with self.subTest(visible_text=visible_text):
                self.assertIn(visible_text, html+script)
        for required in (
            "ics:voices:read", "ics:voices:write", "ics:voices:evaluate",
            "ics:voices:approve", "ics:voices:activate", "/api/voices",
            "provider_dispatch", "NOT_PERFORMED", "/api/voice-assignments", "renderVoiceAssignments", "renderVoiceComparison",
        ):
            with self.subTest(required=required):
                self.assertIn(required, script+html)

    def test_cloud_voice_role_assignment_requires_owner_scope_and_explicit_confirmation(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        status, body = self.request("GET", "/api/voice-assignments", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["items"], [])
        status, body = self.request("POST", "/api/voice-assignments", headers, {
            "role": "seller", "profile_id": "missing", "confirm": True,
        })
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "not_found")

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:voices:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/voice-assignments", headers, {
            "role": "seller", "profile_id": "missing", "confirm": True,
        })
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
        self.server.verifier = FakeVerifier()

    def test_cloud_voice_registry_rejects_missing_scope_other_owner_and_secret_fields(self):
        headers = {"Authorization": "Bearer valid", "Content-Type": "application/json"}
        payload = {
            "id": "unsafe-voice", "provider_id": "piper_local", "model_id": "m",
            "voice_id": "v", "language": "pt-BR", "intended_role": "seller",
            "configuration": {"api_key": "must-not-persist"},
        }
        status, body = self.request("POST", "/api/voices", headers, payload)
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "voice_registry_must_not_store_credentials")

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:voices:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/voices", headers, payload | {
            "id": "candidate-2", "configuration": {}
        })
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:voices:read"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request("GET", "/api/voices", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_health_is_process_liveness_only(self):
        status, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_readyz_requires_postgresql_and_successful_database_ping(self):
        status, body = self.request("GET", "/readyz")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ready"})

        class UnavailableStore(FakeStore):
            def ping(self):
                raise OSError("private database connection detail")

        self.server.runtime.studio.store = UnavailableStore()
        status, body = self.request("GET", "/readyz")
        self.assertEqual(status, 503)
        self.assertEqual(body, {"status": "not_ready"})
        self.assertNotIn("private", json.dumps(body))

    def test_readyz_rejects_non_postgresql_backend(self):
        class LocalStore(FakeStore):
            backend = "sqlite"

        self.server.runtime.studio.store = LocalStore()
        status, body = self.request("GET", "/readyz")
        self.assertEqual(status, 503)
        self.assertEqual(body, {"status": "not_ready"})

    def test_owner_workspace_serves_oidc_authorization_code_callback(self):
        self.connection.request("GET", "/app?code=authorization-code&state=csrf-state")
        response = self.connection.getresponse()
        body = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("<title>ICS", body)
        self.assertEqual(response.getheader("Content-Type"), "text/html; charset=utf-8")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")

    def test_owner_workspace_is_served_with_restrictive_content_security_policy(self):
        self.connection.request("GET", "/app")
        response = self.connection.getresponse()
        body = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn('lang="pt-BR"', body)
        for field in (
            "point_of_view", "original_value", "editorial_identity", "series_context",
            "demonstration_basis", "demonstration_note", "demonstration_reference",
            "point_of_view_checked", "original_value_checked", "editorial_identity_checked",
            "series_context_checked", "claim_proportionality_checked",
            "no_fabricated_experience_checked", "no_fabricated_social_proof_checked",
            "no_mass_template_checked",
        ):
            self.assertIn(f'name="{field}"', body)
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
        self.assertIn("script-src 'self'", response.getheader("Content-Security-Policy"))

    def test_owner_workspace_asset_is_allowlisted(self):
        self.connection.request("GET", "/assets/owner.js")
        response = self.connection.getresponse()
        body = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("code_verifier", body)
        self.assertIn('"openid"', body)
        self.assertIn("audience:config.audience", body)
        self.assertIn('token_type||"").toLowerCase()!=="bearer', body)
        self.assertIn("sessionStorage", body)
        self.assertIn('endpoint.protocol!=="https:"', body)
        self.assertIn('endpoint.username || endpoint.password', body)
        self.assertIn("syncPackageDemonstrationReference", body)
        self.assertIn("editorial_review:{", body)
        self.assertIn("no_mass_template_checked", body)
        self.assertNotIn("localStorage", body)

    def test_owner_oidc_configuration_fails_closed_when_missing(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"ICS_OIDC_CLIENT_ID": "", "ICS_OIDC_ISSUER": "", "ICS_OIDC_AUDIENCE": "", "ICS_OIDC_REDIRECT_URI": ""}):
            status, body = self.request("GET", "/app-config")
        self.assertEqual(status, 503)
        self.assertEqual(body["error"], "owner_oidc_client_not_configured")

    def test_owner_oidc_configuration_preserves_exact_issuer_and_requires_https_redirect(self):
        from unittest.mock import patch
        valid = {
            "ICS_OIDC_CLIENT_ID": "ics-owner-public-client",
            "ICS_OIDC_ISSUER": "https://identity.example/",
            "ICS_OIDC_AUDIENCE": "https://ics.example/api",
            "ICS_OIDC_REDIRECT_URI": "https://ics.example/app",
        }
        with patch.dict("os.environ", valid):
            status, body = self.request("GET", "/app-config")
        self.assertEqual(status, 200)
        self.assertEqual(body["issuer"], "https://identity.example/")
        self.assertEqual(body["audience"], "https://ics.example/api")
        self.assertEqual(body["redirect_uri"], "https://ics.example/app")

        invalid = valid | {"ICS_OIDC_REDIRECT_URI": "http://ics.example/app"}
        with patch.dict("os.environ", invalid):
            status, body = self.request("GET", "/app-config")
        self.assertEqual(status, 503)
        self.assertEqual(body["error"], "owner_oidc_client_not_configured")

    def test_product_evidence_capture_is_owner_scoped_idempotent_and_never_promotes(self):
        intake_path = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "data" / "PRODUCT-EVIDENCE-INTAKE-001.json"
        intake = json.loads(intake_path.read_text(encoding="utf-8"))
        headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
            "Idempotency-Key": "test-evidence-key-0001",
            "If-Match": intake["source"]["sha256"],
        }
        status, body = self.request("GET", "/api/product-evidence-intake", {
            "Authorization": "Bearer valid",
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["source"]["sha256"], intake["source"]["sha256"])

        payload = {
            "field_name": "product_identity",
            "source_type": "official_marketplace_listing",
            "source_url": "https://www.amazon.com.br/dp/B0ABC12345",
            "observed_at": "2026-12-17T12:00:00Z",
            "valid_until": "2027-01-17T12:00:00Z",
            "fact": "Nome exibido no anúncio oficial.",
            "limitation": "A identidade ainda depende de conferência humana.",
        }
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", headers, payload
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["verification"], "SUBMITTED_UNVERIFIED")
        self.assertFalse(body["catalog_promotion"])
        evidence_id = body["evidence"]["evidence_id"]

        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", headers, payload
        )
        self.assertEqual(status, 200)
        self.assertTrue(body["idempotent"])
        self.assertEqual(body["evidence"]["evidence_id"], evidence_id)

        status, body = self.request(
            "GET", "/api/product-evidence-intake/ML01/evidence",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["observations"][0]["verification_status"], "SUBMITTED_UNVERIFIED")
        self.assertFalse(body["catalog_promotion"])

        changed = dict(payload, fact="Fato alterado para testar conflito.")
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", headers, changed
        )
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "idempotency_key_conflict")

        stale_headers = dict(headers)
        stale_headers["If-Match"] = "0" * 64
        stale_headers["Idempotency-Key"] = "test-evidence-key-0002"
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", stale_headers, payload
        )
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "intake_version_conflict")

        self.server.owner_subject = "different-owner"
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", headers, payload
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_product_evidence_readiness_passes_expected_source_to_gate(self):
        blocked = {
            "status": "BLOCKED",
            "required_field_count": 9,
            "verified_field_count": 0,
            "blockers": ["product_identity:EVIDENCE_SOURCE_MISMATCH"],
        }
        with patch(
            "affiliate_automation.studio.cloud_server.evaluate_source_readiness",
            return_value=blocked,
        ) as evaluate:
            status, body = self.request(
                "GET", "/api/product-evidence-intake/ML01/readiness",
                {"Authorization": "Bearer valid"},
            )
        self.assertEqual(status, 200)
        self.assertEqual(body["readiness"]["blockers"], blocked["blockers"])
        evaluate.assert_called_once()
        self.assertEqual(evaluate.call_args.kwargs["expected_source_id"], "ML01")

    def test_product_evidence_list_endpoint_acquires_source_lock(self):
        source_lock = self.server.runtime.studio.store.lock_evidence_source
        locked_sources = []
        def record_source_lock(source_id):
            locked_sources.append(source_id)
            return source_lock(source_id)
        self.server.runtime.studio.store.lock_evidence_source = record_source_lock
        status, body = self.request(
            "GET", "/api/product-evidence-intake/ML01/evidence",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["source_id"], "ML01")
        self.assertEqual(locked_sources, ["ML01"])

    def test_product_evidence_readiness_endpoint_is_owner_scoped_and_fail_closed(self):
        source_lock = self.server.runtime.studio.store.lock_evidence_source
        locked_sources = []
        def record_source_lock(source_id):
            locked_sources.append(source_id)
            return source_lock(source_id)
        self.server.runtime.studio.store.lock_evidence_source = record_source_lock
        status, body = self.request(
            "GET", "/api/product-evidence-intake/ML01/readiness",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["source_id"], "ML01")
        self.assertEqual(locked_sources, ["ML01"])
        readiness = body["readiness"]
        self.assertEqual(readiness["status"], "BLOCKED")
        self.assertEqual(readiness["required_field_count"], 9)
        self.assertEqual(readiness["verified_field_count"], 0)
        self.assertIn("product_identity:EVIDENCE_MISSING", readiness["blockers"])
        self.assertFalse(body["catalog_promotion"])
        self.assertFalse(body["approval_granted"])

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(
                    subject="test-owner",
                    scopes=frozenset({"ics:product-intelligence:approve"}),
                )
        self.server.verifier = LimitedVerifier()
        status, body = self.request(
            "GET", "/api/product-evidence-intake/ML01/readiness",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(
                    subject="other-owner",
                    scopes=frozenset({"ics:product-intelligence:read"}),
                )
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request(
            "GET", "/api/product-evidence-intake/ML01/readiness",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

        self.server.verifier = FakeVerifier()
        status, body = self.request(
            "GET", "/api/product-evidence-intake/UNKNOWN/readiness",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 404)

    def test_evidence_gated_candidate_creation_is_owner_scoped_and_never_approves(self):
        headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
        }
        payload = {
            "name": "Produto validado",
            "category": "Casa e organização",
            "audience": "Público documentado",
            "confirm": True,
        }
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/candidate", headers, payload
        )
        self.assertEqual(status, 201)
        self.assertEqual(body["candidate"]["product"]["status"], "candidate")
        self.assertEqual(body["candidate"]["readiness"]["verified_field_count"], 9)
        self.assertEqual(body["approval"], "NOT_GRANTED")
        self.assertFalse(body["catalog_promotion"])
        self.assertEqual(
            self.server.runtime.studio.evidence_candidate_payload["source_id"], "ML01"
        )

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(
                    subject="test-owner", scopes=frozenset({"ics:product-intelligence:read"})
                )
        self.server.verifier = LimitedVerifier()
        status, body = self.request(
            "POST", "/api/product-evidence-intake/ML01/candidate", headers, payload
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        self.server.verifier = FakeVerifier()
        status, body = self.request(
            "POST", "/api/product-evidence-intake/UNKNOWN/candidate", headers, payload
        )
        self.assertEqual(status, 404)

    def test_product_evidence_review_is_owner_only_immutable_and_hash_bound(self):
        intake_path = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "data" / "PRODUCT-EVIDENCE-INTAKE-001.json"
        intake = json.loads(intake_path.read_text(encoding="utf-8"))
        write_headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
            "Idempotency-Key": "review-flow-evidence-0001",
            "If-Match": intake["source"]["sha256"],
        }
        observation = {
            "field_name": "product_identity",
            "source_type": "official_marketplace_listing",
            "source_url": "https://www.amazon.com.br/dp/B0ABC12345",
            "observed_at": "2026-12-17T12:00:00Z",
            "valid_until": "2027-01-17T12:00:00Z",
            "fact": "Nome exibido no anúncio oficial.",
            "limitation": "Identidade conferida apenas nesta página.",
        }
        status, created = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence",
            write_headers, observation,
        )
        self.assertEqual(status, 201)
        evidence = created["evidence"]
        review_path = (
            "/api/product-evidence-intake/ML01/evidence/"
            + evidence["evidence_id"] + "/review"
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Fonte oficial conferida manualmente.",
            "confirm": True,
        }
        review_headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
        }
        status, body = self.request("POST", review_path, review_headers, review_payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["verification"], "VERIFIED")
        self.assertFalse(body["catalog_promotion"])

        status, body = self.request("POST", review_path, review_headers, review_payload)
        self.assertEqual(status, 200)
        self.assertTrue(body["idempotent"])

        status, observations = self.request(
            "GET", "/api/product-evidence-intake/ML01/evidence",
            {"Authorization": "Bearer valid"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(observations["observations"][0]["verification_status"], "VERIFIED")

        stale = dict(review_payload, evidence_sha256="0" * 64)
        status, body = self.request("POST", review_path, review_headers, stale)
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "evidence_revision_conflict")

        changed = dict(review_payload, decision="REJECTED")
        status, body = self.request("POST", review_path, review_headers, changed)
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "evidence_review_immutable")

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:product-intelligence:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", review_path, review_headers, review_payload)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:product-intelligence:approve"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request("POST", review_path, review_headers, review_payload)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_evidence_review_rejects_future_observations(self):
        intake_path = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "data" / "PRODUCT-EVIDENCE-INTAKE-001.json"
        intake = json.loads(intake_path.read_text(encoding="utf-8"))
        headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
            "Idempotency-Key": "future-review-evidence-0001",
            "If-Match": intake["source"]["sha256"],
        }
        payload = {
            "field_name": "product_identity",
            "source_type": "official_marketplace_listing",
            "source_url": "https://www.amazon.com.br/dp/B0ABC12345",
            "observed_at": "2099-01-01T12:00:00Z",
            "valid_until": "2099-02-01T12:00:00Z",
            "fact": "Observação sintética com data futura.",
            "limitation": "Fixture de teste; não é evidência comercial real.",
        }
        status, created = self.request(
            "POST", "/api/product-evidence-intake/ML01/evidence", headers, payload
        )
        self.assertEqual(status, 201)
        evidence = created["evidence"]
        review_path = (
            "/api/product-evidence-intake/ML01/evidence/"
            + evidence["evidence_id"] + "/review"
        )
        review_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": evidence["payload_sha256"],
            "reviewer_note": "Não verificar observação futura.",
            "confirm": True,
        }
        status, body = self.request(
            "POST", review_path,
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            review_payload,
        )
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "future_evidence_cannot_be_verified")

    def test_evidence_review_fails_closed_for_stale_and_conflicting_observations(self):
        intake_path = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "data" / "PRODUCT-EVIDENCE-INTAKE-001.json"
        intake = json.loads(intake_path.read_text(encoding="utf-8"))
        headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
            "If-Match": intake["source"]["sha256"],
        }

        def submit(key, fact, observed, valid_until):
            payload = {
                "field_name": "product_identity",
                "source_type": "official_marketplace_listing",
                "source_url": "https://www.amazon.com.br/dp/B0ABC12345",
                "observed_at": observed,
                "valid_until": valid_until,
                "fact": fact,
                "limitation": "Apenas o fato declarado foi observado.",
            }
            status, body = self.request(
                "POST", "/api/product-evidence-intake/ML01/evidence",
                dict(headers, **{"Idempotency-Key": key}), payload,
            )
            self.assertEqual(status, 201)
            return body["evidence"]

        stale = submit(
            "stale-review-evidence-0001", "Anúncio histórico.",
            "2026-11-01T12:00:00Z", "2026-11-02T12:00:00Z",
        )
        stale_path = (
            "/api/product-evidence-intake/ML01/evidence/"
            + stale["evidence_id"] + "/review"
        )
        review_headers = {
            "Authorization": "Bearer valid",
            "Content-Type": "application/json",
        }
        stale_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": stale["payload_sha256"],
            "reviewer_note": "Tentativa de revisão de evidência expirada.",
            "confirm": True,
        }
        status, body = self.request("POST", stale_path, review_headers, stale_payload)
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "stale_evidence_cannot_be_verified")

        rejected_stale = dict(stale_payload, decision="REJECTED",
                              reviewer_note="Evidência expirada; rejeitada pelo proprietário.")
        status, body = self.request("POST", stale_path, review_headers, rejected_stale)
        self.assertEqual(status, 201)
        self.assertEqual(body["verification"], "REJECTED")

        first = submit(
            "conflict-review-evidence-0001", "Produto identificado como modelo A.",
            "2026-12-17T12:00:00Z", "2027-01-17T12:00:00Z",
        )
        second = submit(
            "conflict-review-evidence-0002", "Produto identificado como modelo B.",
            "2026-12-17T12:01:00Z", "2027-01-17T12:00:00Z",
        )
        conflict_path = (
            "/api/product-evidence-intake/ML01/evidence/"
            + first["evidence_id"] + "/review"
        )
        conflict_payload = {
            "decision": "VERIFIED",
            "evidence_sha256": first["payload_sha256"],
            "reviewer_note": "Não deve aprovar observação conflitante.",
            "confirm": True,
        }
        status, body = self.request("POST", conflict_path, review_headers, conflict_payload)
        self.assertEqual(status, 409)
        self.assertEqual(body["error"], "conflicting_evidence_cannot_be_verified")

        rejected_conflict = dict(conflict_payload, decision="REJECTED",
                                 reviewer_note="Conflito entre fatos; rejeitado.")
        status, body = self.request("POST", conflict_path, review_headers, rejected_conflict)
        self.assertEqual(status, 201)
        self.assertEqual(body["verification"], "REJECTED")

        invalid_confirmation = dict(conflict_payload, confirm=False)
        status, body = self.request("POST", conflict_path, review_headers, invalid_confirmation)
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "explicit_review_confirmation_required")

    def test_owner_workspace_includes_human_evidence_verification_flow(self):
        from pathlib import Path
        web = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "web"
        html = (web / "owner.html").read_text(encoding="utf-8")
        js = (web / "owner.js").read_text(encoding="utf-8")
        self.assertIn('id="verify-form"', html)
        self.assertIn('name="observed_at"', html)
        self.assertIn('/verify', js)
        self.assertIn('/candidate', js)
        self.assertIn('payload.version=selectedSource.version', js)
        self.assertIn('ics:products:write', js)
        self.assertIn('identity_status', js)
        self.assertIn('/readiness', js)
        self.assertIn('verified_field_count', js)
        self.assertIn('PRONTIDÃO INDISPONÍVEL', js)
        self.assertIn('product-evidence-binding', html)
        self.assertIn('commercial_evidence_source_id', js)
        self.assertIn('/candidate', js)
        self.assertNotIn("localStorage", js)
        self.assertIn('product-evidence-intake/', js)
        self.assertIn('Registrar decisão', js)
        self.assertIn('evidence_sha256:item.payload_sha256', js)
        self.assertIn('Marque a confirmação e informe a justificativa da revisão.', js)
        self.assertIn('REJECTED', js)
        self.assertIn("item.review.reviewer_note", js)
        self.assertIn("item.review.reviewer_ref", js)
        self.assertIn('Conferir evidência original', js)
        self.assertIn('item.source_url', js)
        self.assertIn('item.fact', js)
        self.assertIn('item.limitation', js)
        self.assertIn('item.payload_sha256', js)
        self.assertIn('item.conflict_status==="NO_CONFLICT_DETECTED"', js)
        self.assertIn('item.freshness_status==="CURRENT"', js)
        self.assertIn('const choices=canVerify', js)

    def test_product_intelligence_comparison_is_owner_scoped_and_returns_catalog_groups(self):
        self.server.runtime.studio.product_intelligence_comparison = lambda: [{
            "product_id": "P-1", "offer_count": 2,
            "comparison_status": "COMPARABLE_OFFERS", "offers": [],
        }]
        status, body = self.request("GET", "/api/product-intelligence/comparison",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["items"][0]["offer_count"], 2)
        self.assertEqual(body["comparison_policy"], "same_product_identity_only_no_profitability_inference")

    def test_product_intelligence_comparison_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:offers:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/product-intelligence/comparison",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_product_intelligence_readiness_is_owner_scoped_and_reports_gaps(self):
        self.server.runtime.studio.product_intelligence_readiness = lambda: [{
            "product_id": "P-1", "offer_id": "O-1", "gaps": ["PRICE_UNKNOWN"],
            "readiness": "ACTION_REQUIRED",
        }]
        status, body = self.request("GET", "/api/product-intelligence/readiness",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["items"][0]["gaps"], ["PRICE_UNKNOWN"])
        self.assertEqual(body["decision_policy"], "readiness_only_no_automatic_score_or_approval")

    def test_product_intelligence_readiness_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:offers:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/product-intelligence/readiness",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_product_intelligence_read_returns_persisted_assessments(self):
        self.server.runtime.studio.store.assessments = [{
            "id": "PI-1", "product_id": "P-1", "offer_id": "O-1",
            "assessment": {"decision": "hold", "score": None}, "stale": False,
        }]
        status, body = self.request("GET", "/api/product-intelligence",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["items"][0]["id"], "PI-1")
        self.assertEqual(body["source_of_truth"], "versioned_product_intelligence_assessments")

    def test_product_intelligence_read_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:offers:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/product-intelligence",
                                    {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_product_intelligence_assessment_is_owner_scoped_and_non_publishing(self):
        payload = {
            "product_id": "P-test", "product_version": 1,
            "offer_id": "O-test", "offer_version": 1,
            "eligibility": "unknown", "eligibility_evidence_ids": [],
            "commission_source": None, "commission_evidence_ids": [],
            "media_rights_notes": None, "media_rights_evidence_ids": [],
            "price_observed_at": None, "price_evidence_ids": [],
            "review_observed_at": None, "review_evidence_ids": [],
            "criteria": [{"name": "utility", "weight": "1", "score": None,
                          "evidence_ids": [], "rationale": ""}],
            "shortlist_threshold": "4",
        }
        status, body = self.request("POST", "/api/product-intelligence",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["assessment"]["id"], "PI-test")
        self.assertEqual(body["decision"], "hold")
        self.assertEqual(body["publication"], "DISABLED")

    def test_product_intelligence_assessment_requires_dedicated_write_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:write"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/product-intelligence",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            {"product_id": "P-test"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_owner_workspace_exposes_product_intelligence_assessment_flow(self):
        from pathlib import Path
        web = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "web"
        html = (web / "owner.html").read_text(encoding="utf-8")
        js = (web / "owner.js").read_text(encoding="utf-8")
        self.assertIn('id="pi-form"', html)
        self.assertIn('id="pi-history"', html)
        self.assertIn('api("/api/product-intelligence")', js)
        self.assertIn('"/api/product-intelligence"', js)
        self.assertIn("ics:product-intelligence:write", js)
        self.assertIn("eligibility_evidence_ids", js)
        self.assertIn('id="campaign-source-import-form"', html)
        self.assertIn('id="campaign-source-file"', html)
        self.assertIn('name="source_import_confirm" required', html)
        self.assertNotIn('id="campaign-import-form"', html)
        self.assertIn('"/api/campaign-import"', js)
        self.assertIn("ics:campaigns:import", js)
        self.assertIn("content_base64", js)
        self.assertIn("schedule_rows", js)
        self.assertNotIn("localStorage", js)
        self.assertIn('id="pi-risk-seller-evidence"', html)
        self.assertIn('name="risk_fulfillment_status"', html)
        self.assertIn('id="pi-audience-evidence"', html)
        self.assertIn('name="audience_fit_status"', html)
        self.assertIn("risk_review", js)
        self.assertIn("audience_fit", js)
        self.assertIn("AUDIENCE_FIT_EVIDENCE_UNKNOWN", js)
        self.assertIn("SELLER_IDENTITY_EVIDENCE_UNKNOWN", js)
        self.assertNotIn("risk_score", js)



    def test_products_and_offers_read_apis_are_owner_scoped(self):
        self.server.runtime.studio.store.products = [{"id": "P-1", "name": "Produto teste", "status": "candidate"}]
        self.server.runtime.studio.store.offers = [{"id": "O-1", "product_id": "P-1", "score": {"points": 82.5, "coverage": 1.0, "classification": "prioritaria"}}]
        status, products = self.request("GET", "/api/products", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(products["items"][0]["id"], "P-1")
        status, offers = self.request("GET", "/api/offers", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(offers["items"][0]["score"]["points"], 82.5)

    def test_products_read_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:offers:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/products", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_offers_read_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/offers", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_owner_workspace_displays_evidence_based_commercial_ranking(self):
        from pathlib import Path
        web = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "web"
        html = (web / "owner.html").read_text(encoding="utf-8")
        js = (web / "owner.js").read_text(encoding="utf-8")
        self.assertIn('id="ranking"', html)
        self.assertIn('api("/api/offers")', js)
        self.assertIn('api("/api/products")', js)
        self.assertIn("score.coverage", js)
        self.assertIn("ics:offers:read", js)

    def test_profitability_scenario_requires_dedicated_write_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:offers:write"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("POST", "/api/profitability", body=json.dumps({"offer_id": "O-test"}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_profitability_scenario_is_owner_scoped_and_not_a_payout(self):
        payload = {"offer_id": "O-test", "offer_version": 1, "production_cost_cents": 100, "promotion_cost_cents": 200, "marketplace_fee_cents": 30, "payment_processing_cost_cents": 20, "shipping_cost_cents": 40, "return_reserve_cents": 10, "tax_cost_cents": 15, "other_operating_cost_cents": 50}
        self.connection.request("POST", "/api/profitability", body=json.dumps(payload), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["analysis"]["id"], "PA-test")
        self.assertEqual(body["basis"], "owner_scenario_estimates")
        self.assertFalse(body["analysis"]["actual_payout"])

    def test_profitability_history_requires_dedicated_read_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:profitability:write"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("GET", "/api/profitability", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
    def test_profitability_history_returns_owner_scenario_records(self):
        self.connection.request("GET", "/api/profitability", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["basis"], "owner_scenario_estimates")
        self.assertEqual(body["items"], [])

    def test_owner_workspace_exposes_profitability_scenario_controls(self):
        from pathlib import Path
        web = Path(__file__).parents[2] / "src" / "affiliate_automation" / "studio" / "web"
        html = (web / "owner.html").read_text(encoding="utf-8")
        js = (web / "owner.js").read_text(encoding="utf-8")
        self.assertIn('id="profitability-form"', html)
        self.assertIn('api("/api/profitability")', js)
        self.assertIn("ics:profitability:write", js)
        self.assertIn("ics:profitability:read", js)
        self.assertIn("estimated_net_contribution_cents", js)
        for field in ("marketplace_fee", "payment_processing_cost", "shipping_cost", "return_reserve", "tax_cost"):
            self.assertIn('name="'+field+'"', html)
            self.assertIn(field+"_cents", js)
    def test_health_is_public_and_contains_no_application_data(self):
        status, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_state_requires_bearer_token(self):
        status, _ = self.request("GET", "/api/state")
        self.assertEqual(status, 401)

    def test_state_returns_only_after_verifier_accepts_token(self):
        status, body = self.request("GET", "/api/state", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["principal"], "test-owner")
        self.assertEqual(body["state"]["products"], [])

    def test_authenticated_non_owner_is_denied(self):
        class OtherVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-user", scopes=frozenset({"ics:read"}))
        self.server.verifier = OtherVerifier()
        status, body = self.request("GET", "/api/state", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_product_creation_requires_json_and_owner_scope(self):
        status, body = self.request("POST", "/api/products", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 415)
        self.assertEqual(body["error"], "application_json_required")

    def test_product_creation_is_scoped_and_owner_only(self):
        self.connection.request("POST", "/api/products", body=json.dumps({"name": "Produto"}), headers={
            "Authorization": "Bearer valid", "Content-Type": "application/json"
        })
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["product"]["name"], "Produto")

    def test_non_owner_cannot_create_product(self):
        class OtherVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-user", scopes=frozenset({"ics:products:write"}))
        self.server.verifier = OtherVerifier()
        self.connection.request("POST", "/api/products", body=json.dumps({"name": "Produto"}), headers={
            "Authorization": "Bearer valid", "Content-Type": "application/json"
        })
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_offer_creation_and_link_validation(self):
        self.connection.request("POST", "/api/offers", body=json.dumps({"product_id": "P-test", "marketplace": "Amazon"}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["offer"]["id"], "O-test")
        self.connection.request("PUT", "/api/offers/O-test/link", body=json.dumps({"version": 1}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["offer"]["id"], "O-test")

    def test_research_endpoint_requires_its_own_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("POST", "/api/research", body=json.dumps({"query": "tendências"}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_research_and_content_generation_are_non_publishing(self):
        self.connection.request("POST", "/api/research", body=json.dumps({"query": "tendências"}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["research"]["id"], "R-test")
        self.connection.request("POST", "/api/content", body=json.dumps({"product_id": "P-test"}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["publication"], "DISABLED")

    def test_campaign_creation_and_approval_are_owner_scoped(self):
        self.connection.request("POST", "/api/campaigns", body=json.dumps({"name": "Campanha", "content_ids": ["C-test"]}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 201)
        self.assertEqual(body["campaign"]["status"], "preparing")
        self.connection.request("POST", "/api/campaigns/K-test/approve", body=json.dumps({"version": 1, "destinations_checked": True}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["campaign"]["status"], "approved_for_manual_export")
        self.assertEqual(body["publication"], "DISABLED")

    def test_campaign_approval_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:campaigns:write"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("POST", "/api/campaigns/K-test/approve", body=json.dumps({"version": 1, "destinations_checked": True}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_campaign_export_requires_dedicated_scope_and_returns_zip_bytes(self):
        self.connection.request("GET", "/api/campaigns/K-test/export", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        archive = base64.b64decode(body["content_base64"])
        self.assertEqual(archive, b"PK-test-package")
        self.assertEqual(body["content_type"], "application/zip")
        self.assertEqual(body["publication"], "NOT_PUBLISHED")
        self.assertEqual(body["sha256"], hashlib.sha256(archive).hexdigest())

    def test_campaign_export_denies_missing_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:campaigns:approve"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("GET", "/api/campaigns/K-test/export", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
    def test_results_import_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("POST", "/api/results", body=json.dumps({"rows": []}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_results_import_is_reported_only(self):
        self.connection.request("POST", "/api/results", body=json.dumps({"rows": [{"row_id": "1"}]}), headers={"Authorization": "Bearer valid", "Content-Type": "application/json"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["results"]["imported"], 1)
        self.assertEqual(body["attribution"], "reported_only")
    def test_llm_overview_is_owner_scoped_and_requires_read_scope(self):
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["providers"], [])
        self.assertEqual(body["prompt_storage"], "NOT_STORED")
        self.assertEqual(body["paid_fallback"], "DISABLED")
        self.assertEqual(body["quota_window_hours"], 24)
        self.assertEqual(
            body["evidence_verification"],
            "OWNER_ATTESTED_NOT_INDEPENDENTLY_VERIFIED",
        )

        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")

    def test_llm_overview_preserves_disabled_gate_when_provider_configuration_is_invalid(self):
        settings = self.server.runtime.studio.settings
        settings.free_tier_plans = [{
            "provider": "openrouter", "model": "vendor/model:free",
            "billing_mode": "invalid_mode", "verified_on": "2026-12-16",
            "evidence_url": "https://openrouter.ai/docs/limits",
            "evidence_kind": "official_limits", "account_region": "BR",
            "eligibility_verified": True, "max_daily_calls": 100,
            "max_daily_tokens": 100000, "reserve_percent": 20,
            "api_key_env": "ICS_OPENROUTER_KEY",
        }]
        settings.external_enabled = False
        settings.inference_external_authorized = False
        settings.model = "vendor/model:free"
        self.server.runtime.ledger.usage = {}
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["providers"][0]["status"], "DISABLED")

    def test_llm_overview_keeps_unreconciled_provider_tokens_unknown(self):
        self.server.runtime.studio.settings.free_tier_plans = [{
            "provider": "openrouter", "model": "vendor/model:free",
            "billing_mode": "free_tier", "verified_on": "2026-12-16",
            "evidence_url": "https://openrouter.ai/docs/limits",
            "evidence_kind": "official_limits", "account_region": "BR",
            "eligibility_verified": True, "max_daily_calls": 100,
            "max_daily_tokens": 100000, "reserve_percent": 20,
            "api_key_env": "ICS_OPENROUTER_KEY",
        }]
        self.server.runtime.studio.settings.external_enabled = True
        self.server.runtime.studio.settings.inference_external_authorized = True
        self.server.runtime.studio.settings.model = "vendor/model:free"
        self.server.runtime.ledger.usage = {
            "openrouter": {"calls": 3, "tokens_est": None}
        }
        self.server.runtime.studio.store.deferred_tasks = [{
            "id": "deferred-1", "purpose": "market_analysis",
            "payload_hash": "a" * 64, "status": "DEFERRED",
            "attempt_count": 0, "created_at": "2026-12-16T12:00:00Z",
            "reason": "quota_usage_unknown",
        }]
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        provider = body["providers"][0]
        self.assertEqual(provider["status"], "USAGE_UNKNOWN")
        self.assertIsNone(provider["tokens_est_used"])
        self.assertIsNone(provider["remaining_tokens"])
        self.assertEqual(body["deferred_count"], 1)
        self.assertNotIn("prompt", str(body["deferred_tasks"][0]))

        # A provider missing from the reconciliation snapshot is unknown, not zero.
        self.server.runtime.ledger.usage = {}
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        provider = body["providers"][0]
        self.assertEqual(provider["status"], "USAGE_UNKNOWN")
        self.assertIsNone(provider["calls_used"])
        self.assertIsNone(provider["remaining_calls"])
        self.assertIsNone(provider["tokens_est_used"])
        self.assertIsNone(provider["remaining_tokens"])

    def test_llm_overview_never_reports_ready_without_runtime_authorization_or_matching_model(self):
        settings = self.server.runtime.studio.settings
        settings.free_tier_plans = [{
            "provider": "openrouter", "model": "vendor/model:free",
            "billing_mode": "free_tier", "verified_on": "2026-12-16",
            "evidence_url": "https://openrouter.ai/docs/limits",
            "evidence_kind": "official_limits", "account_region": "BR",
            "eligibility_verified": True, "max_daily_calls": 100,
            "max_daily_tokens": 100000, "reserve_percent": 20,
            "api_key_env": "ICS_OPENROUTER_KEY",
        }]
        settings.external_enabled = True
        settings.model = "vendor/model:free"
        settings.inference_external_authorized = False
        self.server.runtime.ledger.usage = {
            "openrouter": {"calls": 0, "tokens_est": 0}
        }
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["providers"][0]["status"], "AUTHORIZATION_REQUIRED")

        settings.inference_external_authorized = True
        settings.model = "different/model:free"
        status, body = self.request(
            "GET", "/api/llm/overview", {"Authorization": "Bearer valid"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["providers"][0]["status"], "INVALID_CONFIGURATION")

    def test_dashboard_without_reports_returns_unknown_not_zero(self):
        self.server.runtime.studio.store.rows = []
        self.connection.request("GET", "/api/dashboard", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["data_status"], "NO_REPORTS")
        self.assertEqual(body["rows"], 0)
        self.assertIsNone(body["totals"]["clicks"])
        self.assertIsNone(body["totals"]["orders_attributed"])
        self.assertEqual(body["by_marketplace"], {})

    def test_dashboard_aggregates_reported_metrics_only(self):
        self.server.runtime.studio.store.rows = [
            {"marketplace": "Amazon", "metrics": {"clicks": 12, "orders_attributed": 3, "orders_approved": 2, "cancelled": 1, "commission_pending_cents": 100, "commission_approved_cents": 200, "commission_paid_cents": 300}},
            {"marketplace": "Amazon", "metrics": {"clicks": 8, "orders_attributed": 2, "orders_approved": 1, "cancelled": 0, "commission_pending_cents": 50, "commission_approved_cents": 100, "commission_paid_cents": 150}},
        ]
        self.connection.request("GET", "/api/dashboard", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["totals"]["clicks"], 20)
        self.assertEqual(body["totals"]["commission_paid_cents"], 450)
        self.assertEqual(body["by_marketplace"]["Amazon"]["orders_approved"], 3)
        self.assertEqual(body["attribution"], "reported_only")
        self.assertFalse(body["independently_verified"])

    def test_dashboard_preserves_unknown_metrics_instead_of_coercing_to_zero(self):
        self.server.runtime.studio.store.rows = [
            {"marketplace": "Amazon", "metrics": {
                "clicks": 10, "orders_attributed": None, "orders_approved": 1,
                "cancelled": 0, "commission_pending_cents": None,
                "commission_approved_cents": 0, "commission_paid_cents": 0,
            }},
            {"marketplace": "Mercado Livre", "metrics": {
                "clicks": 5, "orders_attributed": 2, "orders_approved": None,
                "cancelled": 0, "commission_pending_cents": 0,
                "commission_approved_cents": 0, "commission_paid_cents": None,
            }},
        ]
        self.connection.request("GET", "/api/dashboard", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        self.assertEqual(body["totals"]["clicks"], 15)
        self.assertIsNone(body["totals"]["orders_attributed"])
        self.assertEqual(body["unknown_counts"]["orders_attributed"], 1)
        self.assertIsNone(body["totals"]["orders_approved"])
        self.assertEqual(body["unknown_counts"]["orders_approved"], 1)
        self.assertIsNone(body["by_marketplace"]["Amazon"]["orders_attributed"])
        self.assertEqual(body["unknown_counts_by_marketplace"]["Amazon"]["orders_attributed"], 1)
        self.assertIsNone(body["by_marketplace"]["Mercado Livre"]["commission_paid_cents"])

    def test_dashboard_keeps_unobserved_commission_statuses_unknown(self):
        self.server.runtime.studio.store.rows = []
        self.server.runtime.studio.store.settlements = [
            {"status": "PAID", "amount_cents": 500},
        ]
        self.connection.request("GET", "/api/dashboard", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 200)
        amounts = body["reconciliation"]["amounts_cents_by_status"]
        observations = body["reconciliation"]["observations_by_status"]
        self.assertEqual(amounts["PAID"], 500)
        self.assertEqual(observations["PAID"], 1)
        self.assertIsNone(amounts["PENDING"])
        self.assertEqual(observations["PENDING"], 0)
        self.assertIsNone(amounts["APPROVED"])

    def test_dashboard_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        self.connection.request("GET", "/api/dashboard", headers={"Authorization": "Bearer valid"})
        response = self.connection.getresponse()
        body = json.loads(response.read())
        self.assertEqual(response.status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_audit_endpoint_returns_cursor_paginated_events(self):
        status, body = self.request("GET", "/api/audit?limit=2", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["count"], 2)
        self.assertTrue(body["has_more"])
        self.assertEqual(body["next_before_seq"], 4)
        status, next_body = self.request("GET", "/api/audit?limit=2&before_seq=4", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual([e["seq"] for e in next_body["events"]], [3, 2])
        self.assertTrue(next_body["has_more"])
        status, last_body = self.request("GET", "/api/audit?limit=2&before_seq=2", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual([e["seq"] for e in last_body["events"]], [1])
        self.assertFalse(last_body["has_more"])

    def test_audit_endpoint_rejects_invalid_pagination(self):
        status, body = self.request("GET", "/api/audit?limit=1000", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "invalid_audit_query")

    def test_audit_endpoint_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/audit", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
    def test_reconciliation_endpoint_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:results:import"}))
        self.server.verifier = LimitedVerifier()
        payload = {"marketplace": "Amazon", "report_id": "r1", "row_id": "x1", "status": "PAID", "amount_cents": 1250, "observed_at": "2026-12-15T12:00:00Z", "evidence_url": "https://amazon.com.br/report/1", "external_reference": "payment-1"}
        status, body = self.request("POST", "/api/reconciliation", {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_reconciliation_endpoint_returns_operator_evidence_only(self):
        payload = {"marketplace": "Amazon", "report_id": "r1", "row_id": "x1", "status": "PAID", "amount_cents": 1250, "observed_at": "2026-12-15T12:00:00Z", "evidence_url": "https://amazon.com.br/report/1", "external_reference": "payment-1"}
        status, body = self.request("POST", "/api/reconciliation", {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["reconciliation"]["status"], "PAID")
        self.assertEqual(body["verification"], "operator_evidence_only")

    def test_campaign_workbook_import_is_owner_scoped_and_non_promoting(self):
        import base64
        payload = {"filename": "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx",
                   "content_base64": base64.b64encode(b"verified-xlsx-bytes").decode("ascii")}
        status, body = self.request("POST", "/api/campaign-import",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 201)
        self.assertEqual(body["campaign_import"]["products"], 6)
        self.assertEqual(body["campaign_import"]["schedule_rows"], 17)
        self.assertEqual(body["catalog_promotions"], 0)
        self.assertEqual(body["identity_resolution"], "MANUAL_EVIDENCE_REQUIRED")

    def test_campaign_workbook_import_rejects_server_side_payload_over_two_megabytes(self):
        import base64
        calls = []
        self.server.runtime.studio.import_campaign_workbook = lambda workbook: calls.append(workbook)
        payload = {
            "filename": "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx",
            "content_base64": base64.b64encode(b"x" * 2_000_001).decode("ascii"),
        }
        status, body = self.request(
            "POST", "/api/campaign-import",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            payload,
        )
        self.assertEqual(status, 413)
        self.assertEqual(body["error"], "invalid_campaign_workbook_size")
        self.assertEqual(calls, [])

    def test_campaign_workbook_import_rejects_oversized_declared_json_transport_before_read_or_persistence(self):
        calls = []
        self.server.runtime.studio.import_campaign_workbook = lambda workbook: calls.append(workbook)
        self.connection.request(
            "POST",
            "/api/campaign-import",
            body=None,
            headers={
                "Authorization": "Bearer valid",
                "Content-Type": "application/json",
                "Content-Length": "2800001",
            },
        )
        response = self.connection.getresponse()
        raw = response.read()
        self.assertEqual(response.status, 413)
        self.assertEqual(json.loads(raw)["error"], "invalid_body_size")
        self.assertEqual(calls, [])

    def test_campaign_workbook_import_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/campaign-import",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            {"filename": "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx", "content_base64": "eA=="})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_campaign_workbook_import_rejects_wrong_filename_and_invalid_base64(self):
        for payload in (
            {"filename": "other.xlsx", "content_base64": "eA=="},
            {"filename": "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx", "content_base64": "%%%"},
        ):
            status, body = self.request("POST", "/api/campaign-import",
                {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
            self.assertEqual(status, 400)
            self.assertEqual(body["error"], "invalid_campaign_workbook")

    def test_campaign_source_verification_is_owner_scoped_and_never_creates_catalog_product(self):
        payload = {"version": 1, "product_name": "Produto confirmado",
                   "category": "Beleza e cuidados pessoais",
                   "destination_url": "https://www.amazon.com.br/dp/B012345678",
                   "observed_at": "2026-12-15T12:00:00Z",
                   "fact": "Anúncio direto conferido", "limitation": "Preço não conferido"}
        status, body = self.request("POST", "/api/campaign-sources/CAMP-test-ML01/verify",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 200)
        self.assertEqual(body["campaign_source"]["identity_status"], "VERIFIED")
        self.assertFalse(body["catalog_product_created"])

    def test_campaign_source_verification_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:write"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/campaign-sources/CAMP-test-ML01/verify",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            {"version": 1})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_campaign_source_candidate_creation_is_not_approval_or_publication(self):
        status, body = self.request("POST", "/api/campaign-sources/CAMP-test-ML01/candidate",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"},
            {"version": 2, "audience": "Público interessado"})
        self.assertEqual(status, 201)
        self.assertFalse(body["candidate"]["approved"])
        self.assertFalse(body["candidate"]["offer_created"])

    def test_campaign_sources_endpoint_returns_source_only_records(self):
        status, body = self.request("GET", "/api/campaign-sources",
            {"Authorization": "Bearer valid"})
        self.assertEqual(status, 200)
        self.assertEqual(body["catalog_promotions"], 0)
        self.assertEqual(body["identity_unresolved"], 0)
        self.assertEqual(body["source_of_truth"], "imported_workbook_records")

    def test_campaign_sources_endpoint_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("GET", "/api/campaign-sources",
            {"Authorization": "Bearer valid"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")

    def test_product_approval_is_owner_scoped_and_explicit(self):
        payload = {
            "version": 1, "identity_checked": True, "evidence_checked": True,
            "category_checked": True, "rights_checked": True, "owner_note": "Produto conferido.",
        }
        status, body = self.request("POST", "/api/products/P-test/approve",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, payload)
        self.assertEqual(status, 200)
        self.assertEqual(body["product"]["status"], "approved")
        self.assertEqual(body["approval"], "owner_evidence_bound")

    def test_product_approval_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:products:write"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/products/P-test/approve",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, {
                "version": 1, "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True, "owner_note": "Fixture.",
            })
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
        self.server.verifier = FakeVerifier()

    def test_product_approval_rejects_wrong_owner(self):
        class OtherOwnerVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="other-owner", scopes=frozenset({"ics:products:approve"}))
        self.server.verifier = OtherOwnerVerifier()
        status, body = self.request("POST", "/api/products/P-test/approve",
            {"Authorization": "Bearer valid", "Content-Type": "application/json"}, {
                "version": 1, "identity_checked": True, "evidence_checked": True,
                "category_checked": True, "rights_checked": True, "owner_note": "Fixture.",
            })
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "owner_access_required")
        self.server.verifier = FakeVerifier()

    def test_product_intelligence_approval_requires_dedicated_scope(self):
        class LimitedVerifier:
            def verify(self, authorization):
                return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:product-intelligence:read"}))
        self.server.verifier = LimitedVerifier()
        status, body = self.request("POST", "/api/product-intelligence/PI-TEST/approve",
            {"Authorization": "Bearer valid"}, {
                "version": 1, "evidence_checked": True, "eligibility_checked": True,
                "commission_checked": True, "media_rights_checked": True,
                "scoring_checked": True, "unknowns_acknowledged": True,
                "owner_note": "Fixture.",
            })
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "insufficient_scope")
        self.server.verifier = FakeVerifier()

    def test_owner_collection_reads_are_scoped_and_persisted(self):
        for path in ("/api/content", "/api/campaigns", "/api/results", "/api/reconciliation"):
            with self.subTest(path=path):
                status, body = self.request("GET", path, {"Authorization": "Bearer valid"})
                self.assertEqual(status, 200)
                self.assertEqual(body["items"], [])
                self.assertEqual(body["source_of_truth"], "versioned_studio_store")

    def test_owner_collection_reads_require_dedicated_scopes(self):
        cases = (
            ("/api/content", "ics:campaigns:read"),
            ("/api/campaigns", "ics:content:read"),
            ("/api/results", "ics:reconciliation:read"),
            ("/api/reconciliation", "ics:results:read"),
        )
        for path, wrong_scope in cases:
            class LimitedVerifier:
                def verify(self, authorization):
                    return SimpleNamespace(subject="test-owner", scopes=frozenset({wrong_scope}))
            self.server.verifier = LimitedVerifier()
            status, body = self.request("GET", path, {"Authorization": "Bearer valid"})
            self.assertEqual(status, 403)
            self.assertEqual(body["error"], "insufficient_scope")
        self.server.verifier = FakeVerifier()

    def test_owner_workspace_exposes_catalog_authoring_and_approval_controls(self):
        root = Path(__file__).resolve().parents[2]
        html = (root / "src/affiliate_automation/studio/web/owner.html").read_text(encoding="utf-8")
        script = (root / "src/affiliate_automation/studio/web/owner.js").read_text(encoding="utf-8")
        for element_id in (
            "product-form", "product-list", "product-approve-dialog", "product-approve-evidence",
            "offer-form", "offer-list", "offer-link-form", "link-offer",
        ):
            with self.subTest(element_id=element_id):
                self.assertIn(f'id="{element_id}"', html)
        for required in (
            "ics:products:approve", "evidenceList", "evidence.url", "evidence.fact", "evidence.limitation",
            "/api/products",
            "/api/products/\"+encodeURIComponent(selectedProduct.id)+\"/approve",
            "/api/offers",
            "/api/offers/\"+encodeURIComponent(offer.id)+\"/link",
        ):
            with self.subTest(required=required):
                self.assertIn(required, script)

    def test_owner_workspace_uses_current_product_intelligence_and_valid_selection_state(self):
        root = Path(__file__).resolve().parents[2]
        script = (root / "src/affiliate_automation/studio/web/owner.js").read_text(encoding="utf-8")
        self.assertIn(
            'fillOptions($("content-product"),approvedProducts,item=>item.name+" · v"+item.version,previousProduct);',
            script,
        )
        self.assertNotIn(
            'fillOptions($("content-product"),approvedProducts,item=>item.name+" · v"+item.version,previous);',
            script,
        )
        self.assertIn(
            "ownerOffers.filter(item=>Boolean(currentPiForPackage(item.product_id,item.id)))",
            script,
        )

    def test_unimplemented_mutations_remain_blocked(self):
        status, body = self.request("POST", "/api/state", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 404)
        self.assertEqual(body["error"], "not_found")


    def test_cloud_startup_rejects_missing_browser_oidc_before_database_initialization(self):
        from unittest.mock import patch

        env = {
            "ICS_RUNTIME_MODE": "cloud",
            "ICS_CLOUD_BIND": "127.0.0.1",
            "ICS_OIDC_ISSUER": "https://identity.example/",
            "ICS_OIDC_AUDIENCE": "https://ics.example/api",
            "ICS_OIDC_JWKS_URL": "https://identity.example/jwks",
            "ICS_CLOUD_OWNER_SUBJECT": "owner-123",
            # Deliberately omit client ID and redirect URI.
        }
        with patch.dict("os.environ", env, clear=True):
            with patch("affiliate_automation.studio.cloud_server.OIDCVerifier.from_environment", return_value=object()):
                with patch("affiliate_automation.studio.cloud_server.build_studio_runtime") as build_runtime:
                    with self.assertRaises(SystemExit):
                        cloud_main([])
        build_runtime.assert_not_called()


if __name__ == "__main__":
    unittest.main()
