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
        return SimpleNamespace(subject="test-owner", scopes=frozenset({"ics:read"}))


class FakeStudio:
    def state(self):
        return {"products": [], "offers": []}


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

    def test_mutations_are_not_exposed(self):
        status, body = self.request("POST", "/api/state", {"Authorization": "Bearer valid"})
        self.assertEqual(status, 405)
        self.assertEqual(body["error"], "method_not_allowed")


if __name__ == "__main__":
    unittest.main()
