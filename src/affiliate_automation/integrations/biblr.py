"""ICS to Biblr immutable handoff helpers.

This module only builds a local JSON request. It never contacts Biblr,
creates media jobs, calls providers, or publishes content.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone


_PROFILES = {
    "9:16": "short_vertical_v1",
    "1:1": "square_v1",
    "16:9": "landscape_v1",
}


def _canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      allow_nan=False, separators=(",", ":"))


def _sha256(value: object) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def build_biblr_request(studio, package_id: str, production: dict,
                        submitted_at: str | None = None) -> dict:
    """Build a schema-v1 request from a current, owner-approved persisted package.

    The caller is responsible for writing/transferring the returned JSON.
    No mutation occurs in the ICS store.
    """
    if not isinstance(package_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", package_id):
        raise ValueError("Identificador de pacote inválido")
    if not isinstance(production, dict):
        raise ValueError("Configuração de produção obrigatória")
    aspect_ratio = production.get("aspect_ratio")
    if aspect_ratio not in _PROFILES:
        raise ValueError("aspect_ratio inválido")
    if production.get("profile") != _PROFILES[aspect_ratio]:
        raise ValueError("profile incompatível com aspect_ratio")
    voice_profile = production.get("voice_profile")
    if voice_profile is not None and (
        not isinstance(voice_profile, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", voice_profile)
    ):
        raise ValueError("voice_profile inválido")

    record = studio.store.get("content_package", package_id)
    if record.get("status") != "approved_for_manual_export":
        raise ValueError("Pacote não está aprovado para exportação manual")
    approval = record.get("approval")
    package = record.get("package")
    if not isinstance(approval, dict) or not isinstance(package, dict):
        raise ValueError("Registro de aprovação ou pacote inválido")
    content_hash = record.get("content_hash")
    if not isinstance(content_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", content_hash):
        raise ValueError("Hash do pacote inválido")
    if _sha256(package) != content_hash:
        raise ValueError("Hash do pacote não confere")
    if (approval.get("decision") != "approved_for_manual_export"
            or approval.get("content_hash") != content_hash
            or approval.get("destination") != package.get("brief", {}).get("channel")
            or not approval.get("review_hash")
            or not approval.get("actor")
            or not approval.get("at")):
        raise ValueError("Aprovação comercial ausente, divergente ou inválida")

    product = studio.store.get("product", record["product_id"])
    offer = studio.store.get("offer", record["offer_id"])
    if product.get("version") != record.get("product_version"):
        raise ValueError("Produto mudou após a aprovação; gere novo pacote")
    if offer.get("version") != record.get("offer_version"):
        raise ValueError("Oferta mudou após a aprovação; gere novo pacote")
    if offer.get("product_id") != product.get("id"):
        raise ValueError("Oferta não pertence ao produto do pacote")
    assessments = [
        item for item in studio.product_intelligence_list(product["id"])
        if item.get("offer_id") == offer["id"]
    ]
    if (not assessments or assessments[0].get("stale") is True
            or assessments[0].get("id") != record.get("product_intelligence_id")
            or assessments[0].get("version") != record.get("product_intelligence_version")
            or (assessments[0].get("assessment") or {}).get("decision") != "shortlist"):
        raise ValueError("Product Intelligence mudou; gere novo pacote")

    scenes = package.get("scenes")
    evidence = package.get("brief", {}).get("evidence")
    if not isinstance(scenes, list) or not scenes or not isinstance(evidence, list):
        raise ValueError("Cenas ou evidências do pacote inválidas")
    orders = [scene.get("order") for scene in scenes if isinstance(scene, dict)]
    if len(orders) != len(scenes) or orders != list(range(1, len(scenes) + 1)):
        raise ValueError("Ordem das cenas inválida")
    evidence_ids = {item.get("evidence_id") for item in evidence if isinstance(item, dict)}
    for scene in scenes:
        if not isinstance(scene.get("voice_over"), str) or not scene["voice_over"].strip():
            raise ValueError("Cena sem voice_over")
        if not set(scene.get("evidence_ids", [])) <= evidence_ids:
            raise ValueError("Cena referencia evidência inexistente")

    if submitted_at is None:
        submitted_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        parsed_at = datetime.fromisoformat(submitted_at.replace("Z", "+00:00"))
        if parsed_at.tzinfo is None or parsed_at.utcoffset() is None:
            raise ValueError("timezone ausente")
    except (AttributeError, ValueError) as exc:
        raise ValueError("submitted_at deve ser ISO-8601 com timezone") from exc
    if not re.fullmatch(r"[a-f0-9]{64}", str(approval.get("review_hash", ""))):
        raise ValueError("Hash da revisão comercial inválido")

    source = {
        "system": "intelligence-commerce-studio",
        "package_id": record["id"],
        "record_version": record["version"],
        "product_id": record["product_id"],
        "product_version": record["product_version"],
        "offer_id": record["offer_id"],
        "offer_version": record["offer_version"],
        "product_intelligence_id": record["product_intelligence_id"],
        "product_intelligence_version": record["product_intelligence_version"],
    }
    commercial_approval = {
        "decision": approval["decision"],
        "content_hash": content_hash,
        "destination": approval["destination"],
        "review_hash": approval["review_hash"],
        "actor": approval["actor"],
        "at": approval["at"],
    }
    production_data = {
        "locale": "pt-BR",
        "aspect_ratio": aspect_ratio,
        "profile": production["profile"],
        "voice_profile": voice_profile,
        "publication_enabled": False,
    }
    identity = {
        "source": source,
        "content_hash": content_hash,
        "destination": approval["destination"],
        "production": production_data,
    }
    idempotency_key = _sha256(identity)
    return {
        "schema_version": "ics-biblr.request.v1",
        "request_id": "ICS-" + idempotency_key[:32],
        "idempotency_key": idempotency_key,
        "submitted_at": submitted_at,
        "source": source,
        "content_package": {"content_hash": content_hash, "payload": package},
        "commercial_approval": commercial_approval,
        "production": production_data,
    }


def serialize_biblr_request(request: dict) -> str:
    """Serialize a request deterministically for local handoff."""
    if not isinstance(request, dict) or request.get("schema_version") != "ics-biblr.request.v1":
        raise ValueError("Request ICS-Biblr v1 inválido")
    return _canonical(request) + "\n"
