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

    def test_ci_base_image_override_preserves_production_default(self):
        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/cloud-container.yml").read_text(encoding="utf-8")
        self.assertIn("ARG PYTHON_BASE_IMAGE=public.ecr.aws/docker/library/python:3.12-slim\nFROM ${PYTHON_BASE_IMAGE}", dockerfile)
        self.assertIn("docker build --pull --build-arg PYTHON_BASE_IMAGE=docker.io/library/python:3.12-slim --tag ics-cloud-api:ci .", workflow)


if __name__ == "__main__":
    unittest.main()
