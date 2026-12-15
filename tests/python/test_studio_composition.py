"""Studio composition tests; cloud remains closed until real OIDC verifier exists."""
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.composition import build_studio_runtime
from affiliate_automation.studio.runtime_factory import RuntimeConfigurationError


class StudioCompositionTests(unittest.TestCase):
    def test_local_composition_uses_sqlite_store_and_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "studio.sqlite3")
            runtime = build_studio_runtime({
                "ICS_RUNTIME_MODE": "local",
                "ICS_DATABASE_PATH": path,
            })
            try:
                self.assertEqual(runtime.store.backend, "sqlite")
                self.assertEqual(runtime.ledger.path, Path(path))
                self.assertIs(runtime.studio.store, runtime.store)
                self.assertIs(runtime.studio.intelligence.ledger, runtime.ledger)
            finally:
                runtime.close()

    def test_cloud_composition_never_claims_oidc_from_env_flag(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_oidc_verifier_not_implemented"):
            build_studio_runtime({
                "ICS_RUNTIME_MODE": "cloud",
                "ICS_CLOUD_IDENTITY_MODE": "oidc",
                "DATABASE_URL": "postgresql://user:secret@host/db",
            })

    def test_cloud_composition_requires_identity_mode(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_oidc_identity_required"):
            build_studio_runtime({
                "ICS_RUNTIME_MODE": "cloud",
                "DATABASE_URL": "postgresql://user:secret@host/db",
            })


if __name__ == "__main__":
    unittest.main()
