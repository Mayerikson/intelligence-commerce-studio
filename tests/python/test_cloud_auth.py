"""Unit tests for the cloud OIDC access-token verification boundary."""
import sys
import types
import unittest
from unittest.mock import patch

from affiliate_automation.studio.cloud_auth import OIDCVerifier, OwnerOIDCClientConfig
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


class OwnerOIDCClientConfigTests(unittest.TestCase):
    VALID = {
        "ICS_OIDC_CLIENT_ID": "ics-owner-public-client",
        "ICS_OIDC_ISSUER": "https://identity.example/",
        "ICS_OIDC_AUDIENCE": "https://ics.example/api",
        "ICS_OIDC_REDIRECT_URI": "https://ics.example/app",
    }

    def test_complete_public_client_configuration_is_returned_without_secrets(self):
        config = OwnerOIDCClientConfig.from_environment(self.VALID)
        self.assertEqual(config.public_payload(), {
            "client_id": "ics-owner-public-client",
            "issuer": "https://identity.example/",
            "audience": "https://ics.example/api",
            "redirect_uri": "https://ics.example/app",
        })
        self.assertNotIn("secret", str(config.public_payload()).lower())

    def test_each_required_browser_client_value_is_required(self):
        for key in self.VALID:
            with self.subTest(key=key):
                invalid = self.VALID | {key: ""}
                with self.assertRaises(RuntimeConfigurationError):
                    OwnerOIDCClientConfig.from_environment(invalid)

    def test_client_id_and_audience_reject_whitespace_and_control_characters(self):
        for key, value in (
            ("ICS_OIDC_CLIENT_ID", "client id"),
            ("ICS_OIDC_CLIENT_ID", "client\n-id"),
            ("ICS_OIDC_AUDIENCE", "api audience"),
        ):
            with self.subTest(key=key, value=value):
                invalid = self.VALID | {key: value}
                with self.assertRaisesRegex(
                    RuntimeConfigurationError, "owner_oidc_client_configuration_required"
                ):
                    OwnerOIDCClientConfig.from_environment(invalid)

    def test_issuer_requires_valid_https_url_without_credentials_query_or_fragment(self):
        for issuer in (
            "http://identity.example/",
            "https:///missing-host",
            "https://user:pass@identity.example/",
            "https://identity.example/?tenant=unsafe",
            "https://identity.example/#fragment",
            "https://identity.example:99999/",
            "https://identity.example/\npath",
        ):
            with self.subTest(issuer=issuer):
                invalid = self.VALID | {"ICS_OIDC_ISSUER": issuer}
                with self.assertRaisesRegex(RuntimeConfigurationError, "oidc_issuer_https_required"):
                    OwnerOIDCClientConfig.from_environment(invalid)

    def test_redirect_requires_valid_https_app_uri_without_credentials_query_or_fragment(self):
        for redirect_uri in (
            "http://ics.example/app",
            "https:///missing-host/app",
            "https://user:pass@ics.example/app",
            "https://ics.example/",
            "https://ics.example/other",
            "https://ics.example/app?next=https://attacker.example",
            "https://ics.example/app#fragment",
            "https://ics.example:99999/app",
            "https://ics.example/\napp",
        ):
            with self.subTest(redirect_uri=redirect_uri):
                invalid = self.VALID | {"ICS_OIDC_REDIRECT_URI": redirect_uri}
                with self.assertRaises(RuntimeConfigurationError):
                    OwnerOIDCClientConfig.from_environment(invalid)

    def test_issuer_and_jwks_reject_invalid_ports(self):
        for field, value, expected in (
            ("issuer", "https://identity.example:99999", "oidc_issuer_https_required"),
            ("jwks_url", "https://identity.example:99999/jwks", "oidc_jwks_https_required"),
            ("jwks_url", "https://identity.example/jwks\n", "oidc_jwks_https_required"),
        ):
            with self.subTest(field=field):
                kwargs = {
                    "issuer": "https://identity.example",
                    "audience": "ics-owner",
                    "jwks_url": "https://identity.example/jwks",
                }
                kwargs[field] = value
                with self.assertRaisesRegex(RuntimeConfigurationError, expected):
                    OIDCVerifier(**kwargs)


if __name__ == "__main__":
    unittest.main()
