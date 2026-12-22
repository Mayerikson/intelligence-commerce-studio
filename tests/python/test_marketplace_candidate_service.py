import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


class MarketplaceCandidateServiceTests(unittest.TestCase):
    def test_internal_registration_and_listing(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite3")
            try:
                studio = Studio(store)
                self.assertEqual(studio.marketplace_candidate_list(), [])
                saved = studio.marketplace_candidate_register(
                    {"program_id": "shein", "display_name": "SHEIN"})
                self.assertEqual(saved["state"], "UNVERIFIED")
                self.assertEqual(studio.marketplace_candidate_list()[0]["program_id"], "shein")
                self.assertFalse(any(studio.marketplace_candidate_list()[0]["capabilities"].values()))
            finally:
                store.close()

    def test_rejects_permission_injection(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite3")
            try:
                studio = Studio(store)
                with self.assertRaises(ValueError):
                    studio.marketplace_candidate_register(
                        {"program_id": "shein", "display_name": "SHEIN",
                         "capabilities": {"catalog": True}})
                self.assertEqual(studio.marketplace_candidate_list(), [])
            finally:
                store.close()
