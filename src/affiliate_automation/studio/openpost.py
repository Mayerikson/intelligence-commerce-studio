"""Narrow OpenPost HTTP adapter: create drafts only, never publish or schedule.

Contract pinned for the ICS integration baseline:
OpenPost v9.16.0 / 2a7826346741fa3a758ea70364e4bb29f88a0802.
"""
from __future__ import annotations
import json, os, re
from dataclasses import dataclass
from urllib import error, request
from urllib.parse import urlparse

class OpenPostError(RuntimeError):
    def __init__(self, code: str, *, status: int | None = None, ambiguous: bool = False):
        self.code, self.status, self.ambiguous = code, status, ambiguous
        super().__init__(code)

class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

@dataclass(frozen=True)
class OpenPostConfig:
    base_url: str
    token: str
    workspace_id: str
    social_account_ids: tuple[str, ...] = ()
    timeout_seconds: int = 15
    max_response_bytes: int = 256_000

    def __post_init__(self):
        parsed = urlparse(self.base_url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.port not in (None, 443) or parsed.path not in ("", "/")
                or parsed.query or parsed.fragment):
            raise ValueError("openpost_base_url_must_be_https_origin")
        if parsed.hostname.lower() == "app.openpo.st":
            raise ValueError("hosted_openpost_is_out_of_scope_for_zero_budget")
        if not isinstance(self.token, str) or not self.token.strip() or any(c.isspace() for c in self.token):
            raise ValueError("openpost_token_missing_or_invalid")
        if not isinstance(self.workspace_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{2,128}", self.workspace_id):
            raise ValueError("openpost_workspace_id_invalid")
        if (not isinstance(self.social_account_ids, tuple) or len(self.social_account_ids) > 20
                or len(set(self.social_account_ids)) != len(self.social_account_ids)
                or any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{2,128}", x)
                       for x in self.social_account_ids)):
            raise ValueError("openpost_social_account_ids_invalid")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 30:
            raise ValueError("openpost_timeout_invalid")
        if type(self.max_response_bytes) is not int or not 1024 <= self.max_response_bytes <= 1_000_000:
            raise ValueError("openpost_response_limit_invalid")

    @classmethod
    def from_env(cls):
        raw_ids = os.getenv("ICS_OPENPOST_SOCIAL_ACCOUNT_IDS", "")
        try:
            ids = json.loads(raw_ids) if raw_ids else []
        except json.JSONDecodeError:
            raise ValueError("openpost_social_account_ids_invalid") from None
        if not isinstance(ids, list):
            raise ValueError("openpost_social_account_ids_invalid")
        return cls(os.getenv("ICS_OPENPOST_BASE_URL", ""), os.getenv("ICS_OPENPOST_TOKEN", ""),
                   os.getenv("ICS_OPENPOST_WORKSPACE_ID", ""), tuple(ids))

class OpenPostDraftClient:
    """Create one text-only draft. There is deliberately no publish/schedule method."""
    def __init__(self, config: OpenPostConfig, *, opener=None):
        self.config = config
        self.opener = opener or request.build_opener(_NoRedirect())

    def create_draft(self, *, title: str, source_text: str, idempotency_key: str) -> dict:
        if not isinstance(title, str) or not title.strip() or len(title) > 200:
            raise ValueError("openpost_title_invalid")
        if not isinstance(source_text, str) or not source_text.strip() or len(source_text) > 20_000:
            raise ValueError("openpost_source_text_invalid")
        if not isinstance(idempotency_key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{16,200}", idempotency_key):
            raise ValueError("openpost_idempotency_key_invalid")
        payload = {"workspace_id": self.config.workspace_id, "title": title.strip(),
                   "content_profile": "short_text", "source_text": source_text.strip()}
        if self.config.social_account_ids:
            payload["social_account_ids"] = list(self.config.social_account_ids)
        req = request.Request(self.config.base_url.rstrip("/") + "/api/v1/publications",
            data=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8"), method="POST",
            headers={"Authorization": "Bearer " + self.config.token, "Content-Type": "application/json",
                     "Accept": "application/json", "Idempotency-Key": idempotency_key})
        try:
            with self.opener.open(req, timeout=self.config.timeout_seconds) as response:
                raw = response.read(self.config.max_response_bytes + 1)
                if len(raw) > self.config.max_response_bytes:
                    raise OpenPostError("response_too_large")
                result = json.loads(raw)
        except error.HTTPError as exc:
            status = exc.code
            exc.close()
            raise OpenPostError("http_error", status=status, ambiguous=status >= 500) from None
        except (TimeoutError, error.URLError, OSError):
            raise OpenPostError("write_outcome_unknown", ambiguous=True) from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise OpenPostError("invalid_response", ambiguous=True) from None
        if not isinstance(result, dict) or not isinstance(result.get("id"), str) or not result["id"]:
            raise OpenPostError("publication_id_missing", ambiguous=True)
        revision = result.get("revision")
        if type(revision) is not int or revision < 1:
            raise OpenPostError("publication_revision_missing", ambiguous=True)
        return {"publication_id": result["id"], "revision": revision,
                "status": str(result.get("status") or "UNKNOWN"),
                "creation_source": result.get("creation_source") or "UNKNOWN",
                "publication": "DRAFT_CREATED", "publish_invoked": False}
