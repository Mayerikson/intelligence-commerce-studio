"""Provider-neutral narration preflight; deliberately performs no synthesis or I/O."""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import Any

from .studio.store import digest


SCHEMA_VERSION = "ics.narration-request.v1"
EVALUATION_SCHEMA_VERSION = "ics.content-evaluation.v2"


@dataclass(frozen=True, slots=True)
class NarrationRequest:
    """Immutable request bound to an approved package, not to a TTS provider."""

    schema_version: str
    request_id: str
    content_package_id: str
    content_package_version: int
    store_version: int
    content_hash: str
    approval_hash: str
    destination: str
    voice_over_text: str
    voice_over_sha256: str
    scene_count: int
    status: str
    provider_id: str | None
    voice_id: str | None
    audio_status: str
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_narration_request(record: dict[str, Any], *, created_at: str) -> NarrationRequest:
    """Build the exact scene voice-over text from a currently approved package record.

    This is a preflight manifest only. It does not call a model, choose a voice,
    generate audio, or imply that audio has been reviewed or approved.
    """
    if not isinstance(record, dict):
        raise ValueError("Registro do pacote de conteúdo inválido")
    if record.get("status") != "approved_for_manual_export":
        raise ValueError("Pacote sem aprovação vigente para preparar narração")

    package = record.get("package")
    approval = record.get("approval")
    if not isinstance(package, dict) or not isinstance(approval, dict):
        raise ValueError("Pacote ou aprovação ausente")
    content_hash = record.get("content_hash")
    if not isinstance(content_hash, str) or digest(package) != content_hash:
        raise ValueError("Hash do pacote não confere")
    if approval.get("content_hash") != content_hash:
        raise ValueError("Aprovação não corresponde ao hash do pacote")

    destination = (package.get("brief") or {}).get("channel")
    if not isinstance(destination, str) or not destination.strip():
        raise ValueError("Destino do pacote ausente")
    if approval.get("destination") != destination:
        raise ValueError("Destino da aprovação não corresponde ao pacote")
    approval_hash = approval.get("review_hash")
    if not isinstance(approval_hash, str) or len(approval_hash) != 64:
        raise ValueError("Hash da aprovação inválido")

    evaluation = record.get("quality_evaluation")
    if (not isinstance(evaluation, dict)
            or digest(evaluation) != record.get("quality_evaluation_hash")
            or evaluation.get("schema_version") != EVALUATION_SCHEMA_VERSION
            or evaluation.get("status") != "REVIEWABLE"
            or evaluation.get("blockers")):
        raise ValueError("Avaliação estrutural atual ausente, alterada ou bloqueada")

    scenes = package.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Storyboard sem cenas para narração")
    if [scene.get("order") for scene in scenes if isinstance(scene, dict)] != list(range(1, len(scenes) + 1)):
        raise ValueError("Ordem das cenas inválida para narração")
    if any(not isinstance(scene, dict) for scene in scenes):
        raise ValueError("Cena inválida para narração")
    voice_lines = [scene.get("voice_over") for scene in scenes]
    if any(not isinstance(line, str) or not line.strip() for line in voice_lines):
        raise ValueError("Narração contém cena sem fala aprovada")

    # Preserve the exact approved scene text; only the inter-scene separator is added.
    voice_over_text = "\n\n".join(voice_lines)
    voice_over_sha256 = hashlib.sha256(voice_over_text.encode("utf-8")).hexdigest()
    package_id = record.get("id")
    package_version = record.get("package_version")
    store_version = record.get("version")
    if (not isinstance(package_id, str) or type(package_version) is not int
            or type(store_version) is not int or not isinstance(created_at, str)
            or not created_at):
        raise ValueError("Identidade ou versão do pacote inválida")

    identity = {
        "schema_version": SCHEMA_VERSION,
        "content_package_id": package_id,
        "content_package_version": package_version,
        "store_version": store_version,
        "content_hash": content_hash,
        "approval_hash": approval_hash,
        "destination": destination,
        "voice_over_sha256": voice_over_sha256,
    }
    request_id = "NR-" + digest(identity)[:24]
    return NarrationRequest(
        schema_version=SCHEMA_VERSION,
        request_id=request_id,
        content_package_id=package_id,
        content_package_version=package_version,
        store_version=store_version,
        content_hash=content_hash,
        approval_hash=approval_hash,
        destination=destination,
        voice_over_text=voice_over_text,
        voice_over_sha256=voice_over_sha256,
        scene_count=len(scenes),
        status="PREPARED_PROVIDER_UNSELECTED",
        provider_id=None,
        voice_id=None,
        audio_status="NOT_GENERATED",
        created_at=created_at,
    )
