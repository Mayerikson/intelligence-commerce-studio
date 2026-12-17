"""OIDC JWT validation and browser-client configuration for cloud ICS.

The identity provider performs interactive authorization-code login. This
service validates bearer access tokens against the configured issuer and
audience; it never trusts identity headers supplied by a client or an
environment flag alone.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit

from .runtime_factory import RuntimeConfigurationError


def _is_https_url(value: str, *, allow_query: bool = False) -> bool:
    """Validate an absolute HTTPS URL without userinfo or fragments.

    Accessing parts.port forces urllib to reject malformed/out-of-range ports
    instead of accepting a URL that fails later during network use.
    """
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 2048
        or any(char.isspace() or ord(char) < 32 for char in value)
    ):
        return False
    try:
        parts = urlsplit(value)
        _ = parts.port
        return (
            parts.scheme == "https"
            and bool(parts.hostname)
            and not parts.username
            and not parts.password
            and (allow_query or not parts.query)
            and not parts.fragment
        )
    except ValueError:
        return False


@dataclass(frozen=True)
class OwnerOIDCClientConfig:
    """Public OIDC browser-client settings; contains no client secret."""

    client_id: str
    issuer: str
    audience: str
    redirect_uri: str

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None):
        env = os.environ if environ is None else environ
        client_id = env.get("ICS_OIDC_CLIENT_ID", "").strip()
        issuer = env.get("ICS_OIDC_ISSUER", "").strip()
        audience = env.get("ICS_OIDC_AUDIENCE", "").strip()
        redirect_uri = env.get("ICS_OIDC_REDIRECT_URI", "").strip()

        if (
            not client_id
            or len(client_id) > 512
            or any(char.isspace() or ord(char) < 32 for char in client_id)
            or not audience
            or len(audience) > 2048
            or any(char.isspace() or ord(char) < 32 for char in audience)
        ):
            raise RuntimeConfigurationError("owner_oidc_client_configuration_required")

        if not _is_https_url(issuer):
            raise RuntimeConfigurationError("oidc_issuer_https_required")

        if not _is_https_url(redirect_uri):
            raise RuntimeConfigurationError("oidc_redirect_https_required")

        redirect = urlsplit(redirect_uri)
        if redirect.path != "/app":
            raise RuntimeConfigurationError("oidc_redirect_path_invalid")

        return cls(
            client_id=client_id,
            issuer=issuer,
            audience=audience,
            redirect_uri=redirect_uri,
        )

    def public_payload(self) -> dict[str, str]:
        """Return only the browser-public client settings."""
        return {
            "client_id": self.client_id,
            "issuer": self.issuer,
            "audience": self.audience,
            "redirect_uri": self.redirect_uri,
        }


@dataclass(frozen=True)
class Principal:
    subject: str
    issuer: str
    audience: str
    scopes: frozenset[str]


class OIDCVerifier:
    def __init__(self, *, issuer: str, audience: str, jwks_url: str,
                 algorithms: tuple[str, ...] = ("RS256",)):
        if not all(isinstance(v, str) and v.strip() for v in (issuer, audience, jwks_url)):
            raise RuntimeConfigurationError("oidc_configuration_required")
        if not _is_https_url(issuer):
            raise RuntimeConfigurationError("oidc_issuer_https_required")
        if not _is_https_url(jwks_url, allow_query=True):
            raise RuntimeConfigurationError("oidc_jwks_https_required")
        if not algorithms or any(a != "RS256" for a in algorithms):
            raise RuntimeConfigurationError("oidc_algorithm_not_allowed")
        try:
            import jwt
            from jwt import PyJWKClient
        except ImportError:
            raise RuntimeConfigurationError("oidc_dependency_unavailable") from None
        self._jwt = jwt
        self._client = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=300)
        self.issuer, self.audience = issuer, audience
        self.algorithms = list(algorithms)

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None):
        env = os.environ if environ is None else environ
        if env.get("ICS_RUNTIME_MODE", "").strip().lower() != "cloud":
            raise RuntimeConfigurationError("cloud_runtime_required")
        return cls(
            issuer=env.get("ICS_OIDC_ISSUER", ""),
            audience=env.get("ICS_OIDC_AUDIENCE", ""),
            jwks_url=env.get("ICS_OIDC_JWKS_URL", ""),
        )

    def verify(self, authorization: str | None) -> Principal:
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            raise RuntimeConfigurationError("bearer_token_required")
        token = authorization[7:].strip()
        if not token or len(token) > 16384:
            raise RuntimeConfigurationError("invalid_bearer_token")
        try:
            key = self._client.get_signing_key_from_jwt(token)
            claims = self._jwt.decode(
                token, key.key, algorithms=self.algorithms,
                audience=self.audience, issuer=self.issuer,
                options={"require": ["exp", "iat", "iss", "aud", "sub"],
                         "verify_signature": True, "verify_exp": True,
                         "verify_iat": True, "verify_aud": True,
                         "verify_iss": True},
                leeway=30,
            )
        except Exception:
            raise RuntimeConfigurationError("invalid_oidc_access_token") from None
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject or len(subject) > 255:
            raise RuntimeConfigurationError("invalid_oidc_subject")
        raw_scopes = claims.get("scope", "")
        scopes = frozenset(raw_scopes.split()) if isinstance(raw_scopes, str) else frozenset()
        return Principal(subject=subject, issuer=self.issuer,
                         audience=self.audience, scopes=scopes)
