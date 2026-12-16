"""Shared Studio composition root for explicitly selected runtime modes.

The Streamlit interface remains a local developer tool. The authenticated cloud
HTTP entrypoint composes this runtime with OIDC and PostgreSQL; this module only
constructs services and adapters and does not expose a network listener.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

from .providers import Settings
from .runtime_factory import build_store, build_ledger, RuntimeConfigurationError
from .service import Studio


@dataclass
class StudioRuntime:
    studio: Studio
    store: object
    ledger: object

    def close(self) -> None:
        close_ledger = getattr(self.ledger, "close", None)
        if callable(close_ledger):
            close_ledger()
        close_store = getattr(self.store, "close", None)
        if callable(close_store):
            close_store()


def build_studio_runtime(environ: Mapping[str, str] | None = None,
                         settings: Settings | None = None, oidc_verifier=None) -> StudioRuntime:
    """Construct matching Store + Ledger + Studio; close partial resources on failure."""
    env = os.environ if environ is None else environ
    mode = env.get("ICS_RUNTIME_MODE", "local").strip().lower()
    if mode == "cloud":
        if oidc_verifier is None or not callable(getattr(oidc_verifier, "verify", None)):
            raise RuntimeConfigurationError("cloud_oidc_verifier_required")

    store = build_store(env)
    ledger = None
    try:
        ledger = build_ledger(store, env)
        studio = Studio(store, settings=settings or Settings(), ledger=ledger)
        return StudioRuntime(studio=studio, store=store, ledger=ledger)
    except Exception:
        close_ledger = getattr(ledger, "close", None)
        if callable(close_ledger):
            close_ledger()
        store.close()
        raise
