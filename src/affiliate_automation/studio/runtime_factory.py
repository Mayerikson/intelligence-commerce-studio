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

def build_ledger(store: StorePort, environ: Mapping[str, str] | None = None,
                 *, ttl: int = 3600, max_entries: int = 128,
                 max_bytes: int = 1_000_000):
    """Build the matching durable ledger; never derive cloud storage from a file path."""
    env = os.environ if environ is None else environ
    mode = env.get("ICS_RUNTIME_MODE", "local").strip().lower()
    if mode == "cloud":
        if getattr(store, "backend", None) != "postgresql":
            raise RuntimeConfigurationError("cloud_store_required_for_cloud_ledger")
        dsn = env.get("DATABASE_URL", "")
        if not dsn.startswith(("postgresql://", "postgres://")):
            raise RuntimeConfigurationError("cloud_database_url_required")
        try:
            from ..llm.postgres_persistence import PostgresLedger
            return PostgresLedger(dsn, ttl=ttl, max_entries=max_entries,
                                  max_bytes=max_bytes)
        except ImportError:
            raise RuntimeConfigurationError("postgres_driver_unavailable") from None
        except Exception:
            raise RuntimeConfigurationError("cloud_ledger_unavailable") from None

    if mode == "local":
        if getattr(store, "backend", None) != "sqlite":
            raise RuntimeConfigurationError("local_store_required_for_local_ledger")
        path = getattr(store, "path", None)
        if path is None:
            raise RuntimeConfigurationError("local_store_path_required")
        from ..llm.persistence import Ledger
        return Ledger(path, ttl=ttl, max_entries=max_entries, max_bytes=max_bytes)

    raise RuntimeConfigurationError("unsupported_runtime_mode")
