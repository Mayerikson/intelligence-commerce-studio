"""Regression checks for the zero-cost cloud staging deployment manifest."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class DeploymentManifestTests(unittest.TestCase):
    def test_render_blueprint_tracks_canonical_mainline(self):
        manifest = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("branch: main", manifest)
        self.assertNotIn("branch: fix/cloud-container-entrypoint-001", manifest)

    def test_render_blueprint_keeps_staging_fail_safe(self):
        manifest = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("plan: free", manifest)
        self.assertIn("runtime: docker", manifest)
        self.assertIn("autoDeployTrigger: 'off'", manifest)
        self.assertIn("healthCheckPath: /readyz", manifest)
        self.assertIn("key: DATABASE_URL\n        sync: false", manifest)
        self.assertIn("key: ICS_OIDC_ISSUER\n        sync: false", manifest)
        self.assertIn("key: ICS_OIDC_JWKS_URL\n        sync: false", manifest)
        self.assertIn("key: ICS_CLOUD_OWNER_SUBJECT\n        sync: false", manifest)


if __name__ == "__main__":
    unittest.main()
