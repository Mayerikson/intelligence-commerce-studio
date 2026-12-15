"""HTTP boundary tests for the authenticated read-only cloud API."""
import json
import threading
import unittest
from http.client import HTTPConnection
from types import SimpleNamespace

from affiliate_automation.studio.cloud_server import create_server


class FakeVerifier:
    def verify(self, authorization):
        if authorization != "Bearer valid":
            raise ValueError("invalid")
        return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read", "ics:products:write"}))


class FakeStudio:
    def state(self):
        return {"products": [], "offers": []}

    def product(self, payload):
        if not isinstance(payload.get("name"), str) or not payload["name"].strip():
            raise ValueError("invalid")
        return {"id": "P-test", "name": payload["name"]}


class CloudServerTests(unittest.TestCase):
    def setUp(self):
        runtime = SimpleNamespace(studio=FakeStudio())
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

    def request(self, method, path, headers=None):
        self.connection.request(method, path, headers=headers or {})
        response = self.connection.getresponse()
        body = response.read()
        return response.status, json.loads(body) if body else {}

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

    def test_unimplemented_mutations_remain_blocked(self):
        status, body = self.request("POST", "/api/state", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 404)
        self.assertEqual(body["error"], "not_found")


if __name__ == "__main__":
    unittest.main()
