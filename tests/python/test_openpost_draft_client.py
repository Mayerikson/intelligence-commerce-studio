import json
import unittest
from urllib.error import URLError
from affiliate_automation.studio.openpost import OpenPostConfig, OpenPostDraftClient, OpenPostError

class FakeResponse:
    def __init__(self, value): self.raw = json.dumps(value).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1): return self.raw[:size]

class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.request, self.timeout = response, error, None, None
    def open(self, req, timeout):
        self.request, self.timeout = req, timeout
        if self.error: raise self.error
        return FakeResponse(self.response)

class OpenPostDraftClientTests(unittest.TestCase):
    def config(self, **changes):
        values = dict(base_url="https://openpost.example", token="test-secret-never-log",
                      workspace_id="ws_test", social_account_ids=("acc_test",))
        values.update(changes)
        return OpenPostConfig(**values)

    def test_create_draft_uses_pinned_api_contract_and_idempotency(self):
        opener = FakeOpener({"id":"pub_123","revision":1,"status":"draft","creation_source":"api"})
        result = OpenPostDraftClient(self.config(), opener=opener).create_draft(
            title="Produto teste", source_text="Roteiro textual sem mídia.",
            idempotency_key="ics-package-12345678")
        self.assertEqual(result["publication_id"], "pub_123")
        self.assertFalse(result["publish_invoked"])
        self.assertEqual(opener.request.full_url, "https://openpost.example/api/v1/publications")
        self.assertEqual(opener.request.get_header("Idempotency-key"), "ics-package-12345678")
        self.assertEqual(opener.request.get_header("Authorization"), "Bearer test-secret-never-log")
        payload = json.loads(opener.request.data)
        self.assertEqual(payload["workspace_id"], "ws_test")
        self.assertEqual(payload["social_account_ids"], ["acc_test"])
        self.assertEqual(payload["content_profile"], "short_text")
        self.assertNotIn("scheduled_at", payload)
        self.assertEqual(opener.timeout, 15)

    def test_uncertain_write_is_marked_ambiguous(self):
        client = OpenPostDraftClient(self.config(), opener=FakeOpener(error=URLError("timeout")))
        with self.assertRaises(OpenPostError) as caught:
            client.create_draft(title="Produto teste", source_text="Texto",
                                idempotency_key="ics-package-12345678")
        self.assertEqual(caught.exception.code, "write_outcome_unknown")
        self.assertTrue(caught.exception.ambiguous)

    def test_rejects_hosted_paid_service_and_non_https(self):
        with self.assertRaisesRegex(ValueError, "hosted_openpost_is_out_of_scope"):
            self.config(base_url="https://app.openpo.st")
        with self.assertRaisesRegex(ValueError, "base_url_must_be_https"):
            self.config(base_url="http://openpost.example")

    def test_rejects_invalid_workspace_and_idempotency_key(self):
        with self.assertRaisesRegex(ValueError, "workspace_id_invalid"):
            self.config(workspace_id="bad id")
        client = OpenPostDraftClient(self.config(), opener=FakeOpener({"revision":1}))
        with self.assertRaisesRegex(OpenPostError, "publication_id_missing"):
            client.create_draft(title="Produto teste", source_text="Texto",
                                idempotency_key="ics-package-12345678")
        with self.assertRaisesRegex(ValueError, "idempotency_key_invalid"):
            client.create_draft(title="x", source_text="Texto", idempotency_key="short")

if __name__ == "__main__":
    unittest.main()
