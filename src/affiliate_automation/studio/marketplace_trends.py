"""Read-only Mercado Livre Trends adapter (discovery signals only).

The adapter calls only the documented /trends endpoint. It never fetches
product listings, prices, stock, commissions, seller data or orders.
It is fail-closed and disabled unless explicit zero-cost/account authorization
is configured outside the repository.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from urllib import error, request
from urllib.parse import urlsplit, urlunsplit

from .market_signals import build_signal, save_signal
from .policy import ProviderBlocked
from .providers import NoRedirect

_API_ROOT = "https://api.mercadolibre.com/trends"
_ALLOWED_RESULT_HOST = "lista.mercadolivre.com.br"
_SITE_ID = re.compile(r"^MLB$")
_CATEGORY_ID = re.compile(r"^MLB[0-9]{1,12}$")
_MAX_RESPONSE_BYTES = 128_000
_MAX_RESULTS = 50


def _endpoint(site_id: str, category_id: str | None) -> str:
    if not isinstance(site_id, str) or not _SITE_ID.fullmatch(site_id):
        raise ValueError("mercado_livre_trends_invalid_site")
    if category_id is not None and (
        not isinstance(category_id, str) or not _CATEGORY_ID.fullmatch(category_id)
    ):
        raise ValueError("mercado_livre_trends_invalid_category")
    suffix = f"/{category_id}" if category_id else ""
    return f"{_API_ROOT}/{site_id}{suffix}"


def _result_url(value: object) -> str:
    if not isinstance(value, str) or any(char.isspace() for char in value):
        raise ValueError("mercado_livre_trends_invalid_result_url")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise ValueError("mercado_livre_trends_invalid_result_url") from None
    if (
        parsed.scheme.lower() != "https"
        or parsed.hostname != _ALLOWED_RESULT_HOST
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.netloc.endswith(":")
        or parsed.fragment not in ("", "trend")
    ):
        raise ValueError("mercado_livre_trends_invalid_result_url")
    # Official examples append #trend; fragments are not part of the HTTP resource.
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, parsed.query, ""))


def parse_trends(
    payload: bytes,
    *,
    source_url: str,
    observed_at: str,
) -> list[dict]:
    """Convert the official 50-keyword response into UNVERIFIED trend signals."""
    if not isinstance(payload, bytes) or not payload or len(payload) > _MAX_RESPONSE_BYTES:
        raise ValueError("mercado_livre_trends_response_size")
    if not isinstance(observed_at, str):
        raise ValueError("mercado_livre_trends_timezone_required")
    try:
        rows = json.loads(payload)
        timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        raise ValueError("mercado_livre_trends_invalid_response") from None
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("mercado_livre_trends_timezone_required")
    if not isinstance(rows, list) or len(rows) > _MAX_RESULTS:
        raise ValueError("mercado_livre_trends_invalid_response")
    try:
        parsed_source = urlsplit(source_url)
        source_port = parsed_source.port
    except ValueError:
        raise ValueError("mercado_livre_trends_invalid_source") from None
    if (
        parsed_source.scheme != "https"
        or parsed_source.hostname != "api.mercadolibre.com"
        or parsed_source.username is not None
        or parsed_source.password is not None
        or source_port not in (None, 443)
        or parsed_source.query
        or parsed_source.fragment
        or not re.fullmatch(r"/trends/MLB(?:/MLB[0-9]{1,12})?", parsed_source.path)
    ):
        raise ValueError("mercado_livre_trends_invalid_source")
    payload_hash = hashlib.sha256(payload).hexdigest()
    signals = []
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError("mercado_livre_trends_invalid_item")
        keyword = row.get("keyword")
        if not isinstance(keyword, str) or not keyword.strip() or len(keyword) > 250:
            raise ValueError("mercado_livre_trends_invalid_keyword")
        canonical_url = _result_url(row.get("url"))
        if index <= 10:
            segment = "growth"
        elif index <= 30:
            segment = "most_wanted"
        else:
            segment = "popular"
        signals.append(build_signal({
            "signal_kind": "trend",
            "provider": "mercado_livre_trends_api",
            "source_id": source_url.rsplit("/", 1)[-1],
            "source_url": source_url,
            "canonical_url": canonical_url,
            "deduplication_key": f"{index}:{keyword.strip().casefold()}",
            "title": keyword.strip(),
            "summary": "Termo retornado pelo endpoint oficial Trends; não representa vendas, preço, estoque ou comissão.",
            "observed_at": observed_at,
            "published_at": None,
            "geo": "BR",
            "locale": "pt-BR",
            "traffic_label": segment,
            "payload_sha256": payload_hash,
        }))
    return signals


def _http_get(url: str, access_token: str, timeout: int = 12) -> bytes:
    req = request.Request(
        url,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
            "User-Agent": "ICS-Market-Intelligence/1.0",
        },
        method="GET",
    )
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=timeout) as response:
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
            if len(raw) > _MAX_RESPONSE_BYTES:
                raise ProviderBlocked("Resposta Mercado Livre excedeu o limite")
            if response.status != 200:
                raise ProviderBlocked(f"Mercado Livre indisponível HTTP {response.status}")
            return raw
    except error.HTTPError as exc:
        status = exc.code
        exc.close()
        raise ProviderBlocked(f"Mercado Livre indisponível HTTP {status}") from None
    except (OSError, error.URLError):
        raise ProviderBlocked("Mercado Livre indisponível; mantenha coleta manual") from None


def collect_trends(
    policy,
    *,
    observed_at: str,
    category_id: str | None = None,
    transport=None,
) -> list[dict]:
    """Fetch trends only after policy authorization; transport is injectable for tests."""
    policy.require_marketplace_trends()
    import os

    token = os.getenv("ICS_MERCADO_LIVRE_ACCESS_TOKEN", "").strip()
    if not token or any(char.isspace() for char in token):
        raise ProviderBlocked("Token OAuth do Mercado Livre ausente; coleta desativada")
    source_url = _endpoint("MLB", category_id)
    fetch = transport or _http_get
    try:
        payload = fetch(source_url, token, 12)
    except ProviderBlocked:
        raise
    except Exception:
        raise ProviderBlocked("Coleta Trends falhou; mantenha coleta manual") from None
    return parse_trends(payload, source_url=source_url, observed_at=observed_at)


def persist_trends(store, signals: list[dict], *, owner_authorized: bool) -> dict:
    """Persist returned discovery signals after explicit owner authorization only."""
    if owner_authorized is not True:
        raise ProviderBlocked("Confirmação do proprietário necessária para persistir sinais")
    if not isinstance(signals, list) or len(signals) > _MAX_RESULTS:
        raise ValueError("mercado_livre_trends_invalid_batch")
    with store.atomic():
        saved = [save_signal(store, signal) for signal in signals]
    return {
        "signals": saved,
        "signal_count": len(saved),
        "inserted_count": sum(row.get("insert_status") == "stored" for row in saved),
        "duplicate_count": sum(row.get("insert_status") == "already_exists" for row in saved),
        "commercial_approval_performed": False,
        "product_promotion_performed": False,
        "publication_performed": False,
    }
