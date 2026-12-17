"""Persisted, approval-bound OpenPost draft workflow.

Creates drafts only. It never schedules or publishes. A retry always reuses
the persisted request body and idempotency key.
"""
from __future__ import annotations
import hashlib
import os
from datetime import datetime, timezone

from .openpost import OpenPostConfig, OpenPostDraftClient, OpenPostError


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _digest(value):
    import json
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _approved_source(studio, payload):
    if not isinstance(payload, dict) or set(payload) != {"campaign_id", "content_package_id"}:
        raise ValueError("openpost_draft_request_invalid")
    campaign_id = payload["campaign_id"]
    package_id = payload["content_package_id"]
    campaign = studio.checked_campaign(campaign_id)
    if not campaign.get("approval") or campaign.get("status") != "approved_for_manual_export":
        raise ValueError("campaign_owner_approval_required")
    ref = next((item for item in campaign.get("contents", [])
                if item.get("kind") == "content_package" and item.get("id") == package_id), None)
    if ref is None:
        raise ValueError("content_package_not_in_approved_campaign")
    package_record = studio.checked_content_package(package_id)
    if package_record.get("version") != ref.get("version"):
        raise ValueError("content_package_revision_changed")
    package = package_record["package"]
    brief = package["brief"]
    destination = brief.get("channel")
    approval = package_record.get("approval") or {}
    if (not destination or approval.get("decision") != "approved_for_manual_export"
            or approval.get("destination") != destination
            or approval.get("content_hash") != package_record.get("content_hash")):
        raise ValueError("content_package_approval_invalid")
    scenes = package.get("scenes") or []
    scene_text = "\n\n".join(
        "Cena " + str(scene.get("order", "")) + "\n"
        + str(scene.get("visual_direction", "")) + "\n"
        + str(scene.get("voice_over", "")) + "\n"
        + "Texto na tela: " + str(scene.get("on_screen_text", ""))
        for scene in scenes
    )
    source_text = "\n\n".join(part for part in (
        "Ganchos:\n" + "\n".join(package.get("hooks") or []),
        "Roteiro:\n" + str(package.get("script") or ""),
        "Cenas:\n" + scene_text,
        "Legenda:\n" + str(package.get("caption") or ""),
        "Chamada para ação:\n" + str(package.get("call_to_action") or ""),
        "Divulgação de afiliado:\n" + str(package.get("affiliate_disclosure") or ""),
        "Destino do link de afiliado:\n" + str(brief.get("affiliate_url") or ""),
    ) if part.strip())
    if not source_text.strip() or len(source_text) > 20_000:
        raise ValueError("openpost_source_text_invalid")
    product_name = str(brief.get("product_name") or "Conteúdo aprovado").strip()
    objective = str(brief.get("objective") or "").strip()
    title = (product_name + (" — " + objective if objective else ""))[:200]
    return campaign, package_record, destination, title, source_text


def _config_for(destination, config=None):
    config = config or OpenPostConfig.from_env()
    configured_channel = os.getenv("ICS_OPENPOST_CHANNEL", "").strip()
    if configured_channel != destination:
        raise ValueError("openpost_destination_not_configured")
    if not config.social_account_ids:
        raise ValueError("openpost_social_accounts_not_configured")
    return config


def _submit(studio, record, config, client_factory):
    client = client_factory(config)
    try:
        remote = client.create_draft(
            title=record["request"]["title"],
            source_text=record["request"]["source_text"],
            idempotency_key=record["idempotency_key"],
        )
    except OpenPostError as exc:
        record["status"] = "OUTCOME_UNKNOWN" if exc.ambiguous else "FAILED"
        record["last_error"] = {"code": exc.code, "http_status": exc.status}
        record["updated_at"] = _now()
        return studio.store.put("openpost_draft", record["id"], record, record["version"])
    record["status"] = "DRAFT_CREATED"
    record["external_publication_id"] = remote["publication_id"]
    record["external_revision"] = remote["revision"]
    record["external_status"] = remote["status"]
    record["creation_source"] = remote["creation_source"]
    record["publish_invoked"] = False
    record["last_error"] = None
    record["updated_at"] = _now()
    return studio.store.put("openpost_draft", record["id"], record, record["version"])


def create_openpost_draft(studio, payload, *, config=None, client_factory=OpenPostDraftClient):
    campaign, package_record, destination, title, source_text = _approved_source(studio, payload)
    config = _config_for(destination, config)
    request_body = {"title": title, "source_text": source_text}
    request_hash = _digest({
        "campaign_id": campaign["id"], "campaign_version": campaign["version"],
        "content_package_id": package_record["id"],
        "content_package_version": package_record["version"],
        "content_hash": package_record["content_hash"],
        "destination": destination, "workspace_id": config.workspace_id,
        "social_account_ids": list(config.social_account_ids), "request": request_body,
    })
    record_id = "OPD-" + request_hash[:24]
    idempotency_key = "ics-" + request_hash
    try:
        existing = studio.store.get("openpost_draft", record_id)
    except ValueError:
        existing = None
    if existing:
        if existing.get("request_hash") != request_hash:
            raise ValueError("openpost_draft_idempotency_conflict")
        # A repeated POST is read-only. Ambiguous/in-flight requests require the
        # explicit retry endpoint, which reuses the same upstream idempotency key.
        return existing
    record = {
        "campaign_id": campaign["id"], "campaign_version": campaign["version"],
        "content_package_id": package_record["id"],
        "content_package_version": package_record["version"],
        "content_hash": package_record["content_hash"],
        "destination": destination, "workspace_id": config.workspace_id,
        "social_account_ids": list(config.social_account_ids),
        "request": request_body, "request_hash": request_hash,
        "idempotency_key": idempotency_key, "status": "SUBMITTING",
        "external_publication_id": None, "external_revision": None,
        "external_status": None, "creation_source": None, "publish_invoked": False,
        "last_error": None, "created_at": _now(), "updated_at": _now(),
    }
    record = studio.store.put("openpost_draft", record_id, record, 0)
    return _submit(studio, record, config, client_factory)


def retry_openpost_draft(studio, draft_id, expected_version, *, config=None, client_factory=OpenPostDraftClient):
    if not isinstance(draft_id, str) or not draft_id.startswith("OPD-") or len(draft_id) > 80:
        raise ValueError("openpost_draft_not_found")
    if type(expected_version) is not int or expected_version < 1:
        raise ValueError("openpost_expected_version_invalid")
    record = studio.store.get("openpost_draft", draft_id)
    if record["version"] != expected_version:
        raise ValueError("openpost_draft_version_conflict")
    if record.get("status") not in ("SUBMITTING", "OUTCOME_UNKNOWN"):
        raise ValueError("openpost_draft_not_retryable")
    config = _config_for(record["destination"], config)
    if (config.workspace_id != record["workspace_id"]
            or list(config.social_account_ids) != record["social_account_ids"]):
        raise ValueError("openpost_configuration_changed")
    record["status"] = "SUBMITTING"
    record["last_error"] = None
    record["updated_at"] = _now()
    record = studio.store.put("openpost_draft", draft_id, record, expected_version)
    return _submit(studio, record, config, client_factory)
