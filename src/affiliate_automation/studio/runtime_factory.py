"""Fail-closed persistence composition for local and hosted ICS runtimes.

This module selects adapters only. It does not expose an HTTP listener, configure
identity, or perform a production cutover.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

from .ports import StorePort


class RuntimeConfigurationError(RuntimeError):
    pass


def build_store(environ: Mapping[str, str] | None = None) -> StorePort:
    """Select exactly one backend; cloud mode can never fall back to SQLite."""
    env = os.environ if environ is None else environ
    mode = env.get("ICS_RUNTIME_MODE", "local").strip().lower()

    if mode == "cloud":
        dsn = env.get("DATABASE_URL", "")
        if not dsn.startswith(("postgresql://", "postgres://")):
            raise RuntimeConfigurationError("cloud_database_url_required")
        try:
            from .postgres_store import PostgresStore
        except ImportError as exc:
            raise RuntimeConfigurationError("postgres_driver_unavailable") from exc
        try:
            store = PostgresStore(dsn)
        except Exception as exc:
            # Do not leak credentials, hostnames, or provider error payloads.
            raise RuntimeConfigurationError("cloud_database_unavailable") from None
        if store.backend != "postgresql":
            store.close()
            raise RuntimeConfigurationError("cloud_backend_mismatch")
        return store

    if mode == "local":
        path = env.get("ICS_DATABASE_PATH", "var/ics.sqlite3")
        if not path.strip():
            raise RuntimeConfigurationError("local_database_path_required")
        from .store import Store
        return Store(Path(path))

    raise RuntimeConfigurationError("unsupported_runtime_mode")
