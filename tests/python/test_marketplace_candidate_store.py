import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.store import Store
from affiliate_automation.studio.marketplace_registry import MarketplaceCandidate
from affiliate_automation.studio.marketplace_candidate_store import (
    KIND, register_candidate, list_candidates,
)


class MarketplaceCandidateStoreTests(unittest.TestCase):
    def test_persistence_and_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.sqlite3"
            store = Store(path)
            try:
                saved = register_candidate(store, MarketplaceCandidate("shein", "SHEIN"))
                self.assertEqual(saved["version"], 1)
                self.assertEqual(len(store.history(KIND, "shein")), 1)
            finally:
                store.close()
            store = Store(path)
            try:
                rows = list_candidates(store)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["program_id"], "shein")
                self.assertFalse(any(rows[0]["capabilities"].values()))
            finally:
                store.close()

    def test_duplicate_rejected_without_new_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory) / "test.sqlite3")
            try:
                candidate = MarketplaceCandidate("shein", "SHEIN")
                register_candidate(store, candidate)
                with self.assertRaises(ValueError):
                    register_candidate(store, candidate)
                self.assertEqual(len(store.history(KIND, "shein")), 1)
            finally:
                store.close()
