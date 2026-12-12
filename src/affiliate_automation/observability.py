"""Logs operacionais sem payloads e trilha de auditoria separada em JSONL."""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SECRET_KEY = re.compile(r"(authorization|token|secret|password|credential|cookie|code|api[_-]?key)", re.I)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_ASSIGNMENT = re.compile(
    r"(?i)\b(access_token|refresh_token|client_secret|api_key|password)\s*[:=]\s*([^\s,;]+)"
)
_LOGGER = logging.getLogger("affiliate_automation")


def redact(value: Any, *, key: str = "") -> Any:
    if _SECRET_KEY.search(key):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): redact(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value[:50]]
    if isinstance(value, str):
        bounded = value[:500]
        bounded = _BEARER.sub("Bearer [REDACTED]", bounded)
        return _ASSIGNMENT.sub(r"\1=[REDACTED]", bounded)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(type(value).__name__)


class JSONFormatter(logging.Formatter):
    """Emite somente campos estruturados allowlisted; nunca formata mensagem/traceback."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "severity": record.levelname.lower(),
            "event": getattr(record, "event", "application_event"),
            "run_id": getattr(record, "run_id", None),
            "module": getattr(record, "module_name", "core"),
            "status": getattr(record, "status", "ok"),
            "duration_ms": getattr(record, "duration_ms", None),
        }
        return json.dumps(redact(payload), ensure_ascii=False, separators=(",", ":"))


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    _LOGGER.handlers.clear()
    _LOGGER.addHandler(handler)
    _LOGGER.setLevel(getattr(logging, level.upper(), logging.INFO))
    _LOGGER.propagate = False


def log_event(
    event: str,
    *,
    run_id: str,
    module_name: str,
    status: str = "ok",
    duration_ms: int | None = None,
) -> None:
    _LOGGER.info(
        "structured_event",
        extra={
            "event": event,
            "run_id": run_id,
            "module_name": module_name,
            "status": status,
            "duration_ms": duration_ms,
        },
    )


def _clean_identifier(value: str | None) -> str | None:
    if value is None:
        return None
    clean = re.sub(r"[^a-zA-Z0-9_.:@/-]", "_", value[:160])
    return clean or None


class JSONLAuditSink:
    """Append-only audit log; creates the file with owner-only permissions."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)

    def record(
        self,
        *,
        run_id: str,
        event: str,
        status: str,
        actor: str = "system",
        object_id: str | None = None,
        provider: str | None = None,
        details: dict[str, object] | None = None,
    ) -> None:
        safe_details: dict[str, object] = {}
        for key, value in (details or {}).items():
            if _SECRET_KEY.search(str(key)):
                continue
            safe_details[str(key)[:80]] = redact(value, key=str(key))
        event_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "run_id": _clean_identifier(run_id),
            "event": _clean_identifier(event),
            "status": _clean_identifier(status),
            "actor": _clean_identifier(actor),
            "object_id": _clean_identifier(object_id),
            "provider": _clean_identifier(provider),
            "details": safe_details,
        }
        line = (json.dumps(event_record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        fd = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        try:
            os.fchmod(fd, 0o600)
            remaining = memoryview(line)
            while remaining:
                written = os.write(fd, remaining)
                remaining = remaining[written:]
        finally:
            os.close(fd)


class MemoryAuditSink:
    """Audit sink determinístico destinado a testes."""

    def __init__(self) -> None:
        self.events: list[dict[str, object]] = []

    def record(
        self,
        *,
        run_id: str,
        event: str,
        status: str,
        actor: str = "system",
        object_id: str | None = None,
        provider: str | None = None,
        details: dict[str, object] | None = None,
    ) -> None:
        self.events.append(
            {
                "run_id": run_id,
                "event": event,
                "status": status,
                "actor": actor,
                "object_id": object_id,
                "provider": provider,
                "details": redact(details or {}),
            }
        )
