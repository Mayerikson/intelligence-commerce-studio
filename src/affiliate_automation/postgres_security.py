"""Shared transport-security policy for PostgreSQL connections."""
from __future__ import annotations

from urllib.parse import parse_qs, urlsplit


_SECURE_SSLMODES = frozenset({"require", "verify-ca", "verify-full"})
_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def postgres_connect_options(dsn: str) -> dict[str, str]:
    """Require TLS for remote PostgreSQL; allow plaintext only on loopback test links.

    libpq defaults to sslmode=prefer, which can silently downgrade to plaintext.
    Remote cloud DSNs therefore default to require and may not opt out. Localhost
    service-container tests can retain libpq's local development behavior.
    """
    if not isinstance(dsn, str) or not dsn.startswith(("postgresql://", "postgres://")):
        raise ValueError("postgresql_url_required")
    try:
        parsed = urlsplit(dsn)
        host = (parsed.hostname or "").lower()
        values = parse_qs(parsed.query, keep_blank_values=True).get("sslmode", [])
    except ValueError:
        raise ValueError("postgresql_url_invalid") from None
    if not host:
        raise ValueError("postgresql_host_required")
    if len(values) > 1:
        raise ValueError("postgresql_sslmode_invalid")

    loopback = host in _LOOPBACK_HOSTS
    mode = values[0].strip().lower() if values else None
    if loopback:
        return {"sslmode": mode} if mode else {}
    if mode is None:
        mode = "require"
    if mode not in _SECURE_SSLMODES:
        raise ValueError("postgresql_tls_required")
    return {"sslmode": mode}
