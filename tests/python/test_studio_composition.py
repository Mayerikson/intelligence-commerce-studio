"""Studio composition tests; cloud requires an actual verifier object."""
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.composition import build_studio_runtime
from affiliate_automation.studio.runtime_factory import RuntimeConfigurationError


class StudioCompositionTests(unittest.TestCase):
    def test_local_composition_uses_sqlite_store_and_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "studio.sqlite3")
            runtime = build_studio_runtime({"ICS_RUNTIME_MODE": "local", "ICS_DATABASE_PATH": path})
            try:
                self.assertEqual(runtime.store.backend, "sqlite")
                self.assertEqual(runtime.ledger.path, Path(path))
                self.assertIs(runtime.studio.store, runtime.store)
                self.assertIs(runtime.studio.intelligence.ledger, runtime.ledger)
            finally:
                runtime.close()

    def test_cloud_composition_requires_verifier_object(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "cloud_oidc_verifier_required"):
            build_studio_runtime({
                "ICS_RUNTIME_MODE": "cloud",
                "ICS_OIDC_ISSUER": "https://issuer.example",
                "ICS_OIDC_AUDIENCE": "ics-api",
                "ICS_OIDC_JWKS_URL": "https://issuer.example/.well-known/jwks.json",
                "DATABASE_URL": "postgresql://user:secret@host/db",
            })


if __name__ == "__main__":
    unittest.main()
