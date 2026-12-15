"""Shared Studio composition root for explicitly selected runtime modes.

The current Streamlit interface remains local-only. Cloud composition is available
to a future authenticated server entrypoint, but this module does not expose it.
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
                         settings: Settings | None = None) -> StudioRuntime:
    """Construct matching Store + Ledger + Studio; close partial resources on failure."""
    env = os.environ if environ is None else environ
    mode = env.get("ICS_RUNTIME_MODE", "local").strip().lower()
    if mode == "cloud":
        if env.get("ICS_CLOUD_IDENTITY_MODE") != "oidc":
            raise RuntimeConfigurationError("cloud_oidc_identity_required")
        raise RuntimeConfigurationError("cloud_oidc_verifier_not_implemented")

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
