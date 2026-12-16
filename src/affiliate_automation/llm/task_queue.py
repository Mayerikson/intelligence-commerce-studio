"""Durable deferred inference task metadata; prompts and credentials are never stored."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from .persistence import label


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DeferredTaskQueue:
    """Persist only task identity and a payload hash, never the prompt itself."""

    KIND = "llm_deferred_task"
    STATUSES = {"DEFERRED", "RUNNING", "COMPLETED", "UNKNOWN"}
    REASONS = {"no_verified_free_capacity", "quota_usage_unknown", "global_limit_reached"}

    def __init__(self, store, *, running_timeout_seconds=120):
        if not callable(getattr(store, "get", None)) or not callable(getattr(store, "put", None)):
            raise ValueError("durable_task_store_required")
        if type(running_timeout_seconds) is not int or not 30 <= running_timeout_seconds <= 900:
            raise ValueError("invalid_running_timeout")
        self.store = store
        self.running_timeout_seconds = running_timeout_seconds

    @staticmethod
    def _validate(task_id, purpose, payload_hash, reason=None):
        label(task_id)
        label(purpose)
        if not isinstance(payload_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", payload_hash):
            raise ValueError("invalid_task_payload_hash")
        if reason is not None and reason not in DeferredTaskQueue.REASONS:
            raise ValueError("invalid_task_defer_reason")

    def _read(self, task_id):
        try:
            return self.store.get(self.KIND, task_id)
        except ValueError as exc:
            # Only the store's explicit not-found sentinel is absence. Corrupt
            # JSON or malformed persisted metadata must fail closed, not look new.
            if str(exc) == "Registro não encontrado":
                return None
            raise

    def get(self, task_id):
        label(task_id)
        existing = self._read(task_id)
        if existing is None or existing.get("status") != "RUNNING":
            return existing
        # A process may have died after claiming a task. Never leave RUNNING
        # indefinitely and never turn a stale/ambiguous attempt back into DEFERRED.
        try:
            started = datetime.fromisoformat(existing["started_at"])
            if started.tzinfo is None:
                raise ValueError("timezone_required")
            stale = datetime.now(timezone.utc) - started.astimezone(timezone.utc) >= timedelta(
                seconds=self.running_timeout_seconds
            )
        except (KeyError, TypeError, ValueError, OverflowError):
            stale = True
        if not stale:
            return existing
        body = {
            key: value for key, value in existing.items()
            if key not in ("id", "version")
        }
        body.update(
            status="UNKNOWN", reason="stale_running_recovered",
            updated_at=utc(), completed_at=None,
        )
        try:
            return self.store.put(self.KIND, task_id, body, existing["version"])
        except ValueError:
            # Another worker won the state transition; return its authoritative row.
            return self._read(task_id)

    def defer(self, *, task_id, purpose, payload_hash, reason,
              requested_model=None):
        self._validate(task_id, purpose, payload_hash, reason)
        if requested_model is not None and (
            not isinstance(requested_model, str) or len(requested_model) > 120
        ):
            raise ValueError("invalid_requested_model")
        existing = self.get(task_id)
        now = utc()
        if existing is not None:
            if existing.get("payload_hash") != payload_hash or existing.get("purpose") != purpose:
                raise ValueError("deferred_task_conflict")
            if existing.get("status") in ("COMPLETED", "UNKNOWN"):
                raise ValueError("deferred_task_not_replayable")
            body = {
                "purpose": purpose, "payload_hash": payload_hash,
                "requested_model": requested_model or existing.get("requested_model"),
                "status": "DEFERRED", "reason": reason,
                "attempt_count": existing.get("attempt_count", 0),
                "created_at": existing.get("created_at", now),
                "updated_at": now, "started_at": existing.get("started_at"),
                "completed_at": None,
            }
            return self.store.put(self.KIND, task_id, body, existing["version"])
        body = {
            "purpose": purpose, "payload_hash": payload_hash,
            "requested_model": requested_model, "status": "DEFERRED",
            "reason": reason, "attempt_count": 0, "created_at": now,
            "updated_at": now, "started_at": None, "completed_at": None,
        }
        return self.store.put(self.KIND, task_id, body, 0)

    def start(self, task_id, payload_hash):
        existing = self.get(task_id)
        if existing is None or existing.get("payload_hash") != payload_hash:
            raise ValueError("deferred_task_not_found")
        if existing.get("status") != "DEFERRED":
            raise ValueError("deferred_task_not_ready")
        now = utc()
        body = {
            key: value for key, value in existing.items()
            if key not in ("id", "version")
        }
        body.update(status="RUNNING", attempt_count=existing["attempt_count"] + 1,
                    started_at=now, updated_at=now, reason=None)
        return self.store.put(self.KIND, task_id, body, existing["version"])

    def complete(self, task_id, payload_hash):
        return self._finish(task_id, payload_hash, "COMPLETED")

    def mark_unknown(self, task_id, payload_hash):
        return self._finish(task_id, payload_hash, "UNKNOWN")

    def _finish(self, task_id, payload_hash, status):
        existing = self.get(task_id)
        if existing is None or existing.get("payload_hash") != payload_hash:
            raise ValueError("deferred_task_not_found")
        if existing.get("status") != "RUNNING":
            raise ValueError("deferred_task_not_running")
        body = {
            key: value for key, value in existing.items()
            if key not in ("id", "version")
        }
        now = utc()
        body.update(status=status, updated_at=now,
                    completed_at=now if status == "COMPLETED" else None)
        return self.store.put(self.KIND, task_id, body, existing["version"])

    def list(self, limit=50):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid_task_page_size")
        items = self.store.list(self.KIND)
        # Reading through get() also recovers abandoned RUNNING tasks for the owner view.
        refreshed = [self.get(item["id"]) for item in items]
        items = [item for item in refreshed if item is not None]
        items.sort(key=lambda item: (item.get("created_at", ""), item.get("id", "")), reverse=True)
        return items[:limit]
