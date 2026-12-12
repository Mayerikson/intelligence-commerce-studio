"""Adaptador OpenPost: cria Publication em rascunho, nunca agenda ou publica."""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from contextlib import suppress
from dataclasses import dataclass, field
from urllib.parse import urlparse

from ..models import ContentDraft, DraftReceipt, PublicationApproval


class OpenPostError(RuntimeError):
    def __init__(self, status_code: int, code: str = "provider_error") -> None:
        self.status_code = status_code
        self.code = code[:80]
        super().__init__(f"OpenPost retornou erro HTTP {status_code} ({self.code})")


class UnknownWriteOutcome(OpenPostError):
    """Timeout/5xx em escrita; reconciliar o rascunho antes de qualquer novo envio."""


@dataclass(frozen=True, slots=True)
class OpenPostConfig:
    base_url: str
    workspace_id: str
    token: str = field(repr=False)
    social_account_ids: tuple[str, ...] = ()
    content_profile: str = "short_text"
    timeout_seconds: float = 10.0
    max_response_bytes: int = 64_000

    def __post_init__(self) -> None:
        parsed = urlparse(self.base_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("OpenPost base_url deve ser HTTPS e não conter credenciais")
        if parsed.query or parsed.fragment:
            raise ValueError("OpenPost base_url não deve conter query ou fragmento")
        if not self.workspace_id.strip() or not self.token.strip():
            raise ValueError("workspace_id e token são obrigatórios")
        if not 0 < self.timeout_seconds <= 30:
            raise ValueError("timeout_seconds deve ficar entre 0 e 30")
        if not 1 <= self.max_response_bytes <= 64_000:
            raise ValueError("max_response_bytes deve ficar entre 1 e 64000")
        if any(not value.strip() or len(value) > 160 for value in self.social_account_ids):
            raise ValueError("social_account_ids inválido")

    @property
    def approval_destination(self) -> str:
        accounts = ",".join(sorted(self.social_account_ids)) or "none"
        return f"openpost:{self.workspace_id}:accounts:{accounts}"

    @classmethod
    def from_env(cls) -> "OpenPostConfig":
        import os

        raw_accounts = os.environ.get("OPENPOST_SOCIAL_ACCOUNT_IDS", "")
        return cls(
            base_url=os.environ.get("OPENPOST_BASE_URL", "https://app.openpo.st").rstrip("/"),
            workspace_id=os.environ.get("OPENPOST_WORKSPACE_ID", ""),
            token=os.environ.get("OPENPOST_TOKEN", ""),
            social_account_ids=tuple(item.strip() for item in raw_accounts.split(",") if item.strip()),
        )


class OpenPostDraftPublisher:
    name = "openpost"

    def __init__(self, config: OpenPostConfig) -> None:
        self._config = config

    def _open(self, request: urllib.request.Request):
        # Never forward credentials to a redirect target.
        opener = urllib.request.build_opener(_RejectRedirects())
        return opener.open(request, timeout=self._config.timeout_seconds)

    def create_draft(self, draft: ContentDraft, approval: PublicationApproval) -> DraftReceipt:
        if not draft.requires_human_review or draft.status != "draft":
            raise PermissionError("somente rascunhos revisáveis podem ser enviados")
        if draft.destination != self._config.approval_destination:
            raise PermissionError("o destino aprovado não corresponde às contas OpenPost configuradas")
        if not approval.authorizes(draft):
            raise PermissionError("aprovação não corresponde à versão e ao destino do conteúdo")

        payload: dict[str, object] = {
            "workspace_id": self._config.workspace_id,
            "title": draft.title,
            "content_profile": self._config.content_profile,
            "source_text": draft.source_text,
        }
        if self._config.social_account_ids:
            payload["social_account_ids"] = list(self._config.social_account_ids)
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        idempotency_key = "ics-draft-" + hashlib.sha256(body).hexdigest()
        request = urllib.request.Request(
            f"{self._config.base_url}/api/v1/publications",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._config.token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Idempotency-Key": idempotency_key,
            },
        )
        try:
            with self._open(request) as response:
                status = response.status
                response_body = response.read(self._config.max_response_bytes + 1)
                request_id = _clean_request_id(response.headers.get("X-Request-ID"))
        except urllib.error.HTTPError as exc:
            # _open raised before the response context was entered. HTTPError
            # owns a file-like response even if the body must not be read.
            try:
                if exc.code == 408 or exc.code >= 500 or exc.code in (301, 302, 303, 307, 308):
                    raise UnknownWriteOutcome(exc.code, "reconcile_before_retry") from None
                raise OpenPostError(exc.code, _safe_error_code(exc)) from None
            finally:
                # A cleanup I/O error must not change the retry classification.
                with suppress(OSError):
                    exc.close()
        except (TimeoutError, OSError, urllib.error.URLError) as exc:
            raise UnknownWriteOutcome(0, "reconcile_before_retry") from None

        if status >= 500:
            raise UnknownWriteOutcome(status, "reconcile_before_retry")
        if status < 200 or status >= 300:
            raise OpenPostError(status)
        if len(response_body) > self._config.max_response_bytes:
            raise UnknownWriteOutcome(status, "response_too_large_reconcile")
        try:
            result = json.loads(response_body.decode("utf-8"))
            external_id = result["id"]
            remote_status = result.get("status", "draft")
            if not isinstance(external_id, str) or not external_id.strip():
                raise ValueError
        except (UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            raise UnknownWriteOutcome(status, "invalid_response_reconcile") from None
        if not isinstance(remote_status, str) or remote_status != "draft":
            raise UnknownWriteOutcome(status, "unexpected_remote_state_reconcile")
        return DraftReceipt(
            provider=self.name,
            external_id=external_id[:160],
            status=remote_status,
            request_id=request_id,
        )


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _clean_request_id(value: str | None) -> str | None:
    if value is None:
        return None
    import re

    cleaned = re.sub(r"[^a-zA-Z0-9_.:@/-]", "_", value[:160])
    return cleaned or None


def _safe_error_code(error: urllib.error.HTTPError) -> str:
    """Lê apenas o código curto padronizado, sem incluir detail/body em exceções ou logs."""
    try:
        raw = error.read(8_192)
        parsed = json.loads(raw.decode("utf-8"))
        code = parsed.get("code", "provider_error") if isinstance(parsed, dict) else "provider_error"
        if isinstance(code, str) and all(char.isalnum() or char in "_.-" for char in code):
            return code[:80]
    except (OSError, UnicodeError, json.JSONDecodeError):
        pass
    return "provider_error"
