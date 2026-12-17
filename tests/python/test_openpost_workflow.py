import tempfile
import unittest
import unittest.mock
from pathlib import Path

from affiliate_automation.studio.openpost import OpenPostConfig, OpenPostError
from affiliate_automation.studio.openpost_workflow import create_openpost_draft, retry_openpost_draft
from affiliate_automation.studio.store import Store


class StudioFixture:
    def __init__(self, store):
        self.store = store
        self.campaign = {
            "id": "CAMP-1", "version": 2, "status": "approved_for_manual_export",
            "approval": {"decision": "approved_for_manual_export"},
            "contents": [{"id": "PKG-1", "version": 3, "kind": "content_package"}],
        }
        self.package = {
            "id": "PKG-1", "version": 3, "content_hash": "hash-123",
            "approval": {"decision": "approved_for_manual_export",
                         "destination": "Instagram", "content_hash": "hash-123"},
            "package": {
                "brief": {"channel": "Instagram", "product_name": "Produto A",
                          "objective": "Demonstrar uso", "affiliate_url": "https://shop.example/a"},
                "hooks": ["Gancho"], "script": "Roteiro original",
                "scenes": [{"order": 1, "visual_direction": "Close", "voice_over": "Narrar",
                            "on_screen_text": "Veja"}],
                "caption": "Legenda", "call_to_action": "Confira",
                "affiliate_disclosure": "Link afiliado",
            },
        }

    def checked_campaign(self, campaign_id):
        if campaign_id != "CAMP-1":
            raise ValueError("campaign_not_found")
        return self.campaign

    def checked_content_package(self, package_id):
        if package_id != "PKG-1":
            raise ValueError("package_not_found")
        return self.package


class FakeClient:
    calls = []
    outcomes = []
    def __init__(self, config):
        self.config = config
    def create_draft(self, *, title, source_text, idempotency_key):
        self.calls.append((title, source_text, idempotency_key))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class OpenPostWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "test.sqlite")
        self.studio = StudioFixture(self.store)
        self.config = OpenPostConfig("https://openpost.example", "secret", "ws_test",
                                     ("acc_test",))
        FakeClient.calls = []
        FakeClient.outcomes = [{"publication_id": "remote-1", "revision": 1,
                                "status": "draft", "creation_source": "api"}]

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def env(self):
        import os
        return unittest.mock.patch.dict(os.environ, {"ICS_OPENPOST_CHANNEL": "Instagram"})

    def test_creates_one_draft_and_repeat_is_idempotent(self):
        with self.env():
            first = create_openpost_draft(self.studio,
                {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                config=self.config, client_factory=FakeClient)
            second = create_openpost_draft(self.studio,
                {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                config=self.config, client_factory=FakeClient)
        self.assertEqual(first["status"], "DRAFT_CREATED")
        self.assertEqual(second["id"], first["id"])
        self.assertEqual(len(FakeClient.calls), 1)
        self.assertFalse(first["publish_invoked"])
        self.assertIn("Divulgação de afiliado", FakeClient.calls[0][1])

    def test_ambiguous_result_requires_explicit_retry_with_same_key(self):
        FakeClient.outcomes = [OpenPostError("write_outcome_unknown", ambiguous=True),
                               {"publication_id": "remote-1", "revision": 1,
                                "status": "draft", "creation_source": "api"}]
        with self.env():
            pending = create_openpost_draft(self.studio,
                {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                config=self.config, client_factory=FakeClient)
            self.assertEqual(pending["status"], "OUTCOME_UNKNOWN")
            retried = retry_openpost_draft(self.studio, pending["id"], pending["version"],
                                           config=self.config, client_factory=FakeClient)
        self.assertEqual(retried["status"], "DRAFT_CREATED")
        self.assertEqual(FakeClient.calls[0][2], FakeClient.calls[1][2])
        self.assertEqual(FakeClient.calls[0][1], FakeClient.calls[1][1])

    def test_unapproved_campaign_or_package_is_blocked_before_network(self):
        self.studio.campaign["approval"] = None
        with self.env():
            with self.assertRaisesRegex(ValueError, "campaign_owner_approval_required"):
                create_openpost_draft(self.studio,
                    {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                    config=self.config, client_factory=FakeClient)
        self.assertEqual(FakeClient.calls, [])

    def test_destination_and_account_must_be_configured(self):
        import os
        with unittest.mock.patch.dict(os.environ, {"ICS_OPENPOST_CHANNEL": "TikTok"}):
            with self.assertRaisesRegex(ValueError, "destination_not_configured"):
                create_openpost_draft(self.studio,
                    {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                    config=self.config, client_factory=FakeClient)
        self.assertEqual(FakeClient.calls, [])

    def test_retry_requires_expected_version_and_known_remote_identity(self):
        with self.env():
            pending = create_openpost_draft(self.studio,
                {"campaign_id": "CAMP-1", "content_package_id": "PKG-1"},
                config=self.config, client_factory=FakeClient)
            with self.assertRaisesRegex(ValueError, "not_retryable"):
                retry_openpost_draft(self.studio, pending["id"], pending["version"],
                                     config=self.config, client_factory=FakeClient)


if __name__ == "__main__":
    unittest.main()
