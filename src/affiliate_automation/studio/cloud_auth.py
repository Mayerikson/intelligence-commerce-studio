"""OIDC JWT validation for cloud API access tokens.

The identity provider performs the interactive login. This service validates
bearer access tokens against the configured issuer and audience; it never trusts
identity headers supplied by a client or an environment flag alone.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit

from .runtime_factory import RuntimeConfigurationError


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
        try:
            issuer_parts = urlsplit(issuer)
            jwks_parts = urlsplit(jwks_url)
            issuer_valid = (
                issuer_parts.scheme == "https" and bool(issuer_parts.hostname)
                and not issuer_parts.username and not issuer_parts.password
                and not issuer_parts.query and not issuer_parts.fragment
            )
            jwks_valid = (
                jwks_parts.scheme == "https" and bool(jwks_parts.hostname)
                and not jwks_parts.username and not jwks_parts.password
                and not jwks_parts.fragment
            )
        except ValueError:
            issuer_valid = jwks_valid = False
        if not issuer_valid:
            raise RuntimeConfigurationError("oidc_issuer_https_required")
        if not jwks_valid:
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
        self.issuer, self.audience = issuer.rstrip("/"), audience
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
