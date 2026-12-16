"""Unit tests for the cloud OIDC access-token verification boundary."""
import sys
import types
import unittest
from unittest.mock import patch

from affiliate_automation.studio.cloud_auth import OIDCVerifier
from affiliate_automation.studio.runtime_factory import RuntimeConfigurationError


class FakeJWKClient:
    def __init__(self, url, **kwargs):
        self.url = url
        self.kwargs = kwargs

    def get_signing_key_from_jwt(self, token):
        if token == "jwks-invalid":
            raise ValueError("bad token")
        return types.SimpleNamespace(key="public-key")


class FakeJWT(types.ModuleType):
    def __init__(self):
        super().__init__("jwt")
        self.decode_calls = []
        self.PyJWKClient = FakeJWKClient

    def decode(self, token, key, **kwargs):
        self.decode_calls.append((token, key, kwargs))
        if token == "signature-invalid":
            raise ValueError("invalid")
        return {
            "sub": "owner-123",
            "iss": "https://identity.example/",
            "aud": "ics-owner",
            "scope": "ics:products:read ics:offers:read",
        }


class OIDCVerifierTests(unittest.TestCase):
    def test_configuration_requires_issuer_audience_and_jwks(self):
        for values in (
            ("", "aud", "https://identity.example/jwks"),
            ("https://identity.example", "", "https://identity.example/jwks"),
            ("https://identity.example", "aud", ""),
        ):
            with self.subTest(values=values):
                with self.assertRaisesRegex(RuntimeConfigurationError, "oidc_configuration_required"):
                    OIDCVerifier(issuer=values[0], audience=values[1], jwks_url=values[2])

    def test_issuer_must_use_https_without_url_credentials_or_query(self):
        for issuer in (
            "http://identity.example",
            "https:///missing-host",
            "https://user:pass@identity.example",
            "https://identity.example?tenant=unsafe",
            "https://identity.example#fragment",
        ):
            with self.subTest(issuer=issuer):
                with self.assertRaisesRegex(RuntimeConfigurationError, "oidc_issuer_https_required"):
                    OIDCVerifier(issuer=issuer, audience="ics-owner",
                                 jwks_url="https://identity.example/jwks")

    def test_jwks_must_use_https_without_url_credentials_or_fragment(self):
        for jwks_url in (
            "http://identity.example/jwks",
            "https:///missing-host",
            "https://user:pass@identity.example/jwks",
            "https://identity.example/jwks#fragment",
        ):
            with self.subTest(jwks_url=jwks_url):
                with self.assertRaisesRegex(RuntimeConfigurationError, "oidc_jwks_https_required"):
                    OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                                 jwks_url=jwks_url)

    def test_only_rs256_is_allowed(self):
        with self.assertRaisesRegex(RuntimeConfigurationError, "oidc_algorithm_not_allowed"):
            OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                         jwks_url="https://identity.example/jwks", algorithms=("HS256",))

    def test_verification_requires_bearer_header_and_bounded_token(self):
        with patch.dict(sys.modules, {"jwt": FakeJWT()}):
            verifier = OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                                    jwks_url="https://identity.example/jwks")
            for authorization, expected in (
                (None, "bearer_token_required"),
                ("Basic abc", "bearer_token_required"),
                ("Bearer ", "invalid_bearer_token"),
                ("Bearer " + ("x" * 16385), "invalid_bearer_token"),
            ):
                with self.subTest(expected=expected):
                    with self.assertRaisesRegex(RuntimeConfigurationError, expected):
                        verifier.verify(authorization)

    def test_valid_token_returns_subject_and_least_privilege_scopes(self):
        fake_jwt = FakeJWT()
        with patch.dict(sys.modules, {"jwt": fake_jwt}):
            verifier = OIDCVerifier(issuer="https://identity.example/", audience="ics-owner",
                                    jwks_url="https://identity.example/jwks")
            principal = verifier.verify("Bearer valid-token")

        self.assertEqual(principal.subject, "owner-123")
        self.assertEqual(principal.issuer, "https://identity.example/")
        self.assertEqual(principal.audience, "ics-owner")
        self.assertEqual(principal.scopes, frozenset({"ics:products:read", "ics:offers:read"}))
        kwargs = fake_jwt.decode_calls[0][2]
        self.assertEqual(kwargs["algorithms"], ["RS256"])
        self.assertEqual(kwargs["issuer"], "https://identity.example/")
        self.assertEqual(kwargs["audience"], "ics-owner")
        self.assertTrue(kwargs["options"]["verify_signature"])
        self.assertTrue(kwargs["options"]["verify_exp"])
        self.assertEqual(set(kwargs["options"]["require"]), {"exp", "iat", "iss", "aud", "sub"})

    def test_jwks_and_signature_errors_are_sanitized(self):
        for token in ("jwks-invalid", "signature-invalid"):
            fake_jwt = FakeJWT()
            with patch.dict(sys.modules, {"jwt": fake_jwt}):
                verifier = OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                                        jwks_url="https://identity.example/jwks")
                with self.subTest(token=token):
                    with self.assertRaisesRegex(RuntimeConfigurationError, "invalid_oidc_access_token") as error:
                        verifier.verify(f"Bearer {token}")
                    self.assertNotIn("bad token", str(error.exception))

    def test_invalid_subject_is_rejected(self):
        fake_jwt = FakeJWT()
        fake_jwt.decode = lambda *args, **kwargs: {"sub": "", "scope": "ics:read"}
        with patch.dict(sys.modules, {"jwt": fake_jwt}):
            verifier = OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                                    jwks_url="https://identity.example/jwks")
            with self.assertRaisesRegex(RuntimeConfigurationError, "invalid_oidc_subject"):
                verifier.verify("Bearer valid-token")

    def test_non_string_scope_claim_grants_no_scopes(self):
        fake_jwt = FakeJWT()
        fake_jwt.decode = lambda *args, **kwargs: {"sub": "owner-123", "scope": ["ics:admin"]}
        with patch.dict(sys.modules, {"jwt": fake_jwt}):
            verifier = OIDCVerifier(issuer="https://identity.example", audience="ics-owner",
                                    jwks_url="https://identity.example/jwks")
            principal = verifier.verify("Bearer valid-token")
        self.assertEqual(principal.scopes, frozenset())


if __name__ == "__main__":
    unittest.main()
