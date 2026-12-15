"""Evidence-first, deterministic content package builder.

This foundation intentionally does not call an LLM, publish content, or claim
product experience. It turns verified product facts into a reviewable draft.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from typing import Optional

from .models import validate_https_url, validate_timestamp


_CHANNELS = {
    "Instagram": "Vídeo vertical com legenda e CTA compatível com o caminho de clique autorizado.",
    "Facebook": "Vídeo ou publicação com contexto suficiente e link autorizado.",
    "TikTok": "Vídeo vertical; não presumir link clicável ou elegibilidade para Shop.",
    "YouTube": "Roteiro narrado; inserir a divulgação também na descrição quando aplicável.",
    "WhatsApp": "Mensagem direta e curta; usar somente com destinatários e programa autorizados.",
}
_DISCLOSURE = (
    "Publicidade: este conteúdo pode conter link de afiliado. Posso receber comissão "
    "por compras qualificadas, sem custo adicional para você."
)


def _required(value: str, field: str, limit: int = 500) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} obrigatório ou inválido")
    return value.strip()


@dataclass(frozen=True, slots=True)
class ClaimEvidence:
    evidence_id: str
    fact: str
    source_url: str
    observed_at: str
    limitation: str

    def __post_init__(self) -> None:
        _required(self.evidence_id, "evidence_id", 100)
        _required(self.fact, "fact", 2000)
        _required(self.source_url, "source_url", 2048)
        validate_https_url(self.source_url, "source_url")
        validate_timestamp(self.observed_at, "observed_at")
        _required(self.limitation, "limitation", 1000)


@dataclass(frozen=True, slots=True)
class ContentBrief:
    product_id: str
    product_name: str
    audience: str
    problem: str
    objective: str
    channel: str
    evidence: tuple[ClaimEvidence, ...] = ()
    affiliate_url: Optional[str] = None
    duration_seconds: int = 30

    def __post_init__(self) -> None:
        for field, limit in (
            ("product_id", 100), ("product_name", 240), ("audience", 500),
            ("problem", 1000), ("objective", 500),
        ):
            _required(getattr(self, field), field, limit)
        if self.channel not in _CHANNELS:
            raise ValueError("canal não suportado")
        if not 10 <= self.duration_seconds <= 180:
            raise ValueError("duration_seconds deve ficar entre 10 e 180")
        if len(self.evidence) > 30:
            raise ValueError("máximo de 30 evidências por briefing")
        ids = [item.evidence_id for item in self.evidence]
        if len(ids) != len(set(ids)):
            raise ValueError("evidence_id duplicado")
        if self.affiliate_url is not None:
            validate_https_url(self.affiliate_url, "affiliate_url")


@dataclass(frozen=True, slots=True)
class Scene:
    order: int
    visual_direction: str
    voice_over: str
    on_screen_text: str
    evidence_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ContentPackage:
    content_id: str
    version: int
    brief: ContentBrief
    hooks: tuple[str, ...]
    script: str
    scenes: tuple[Scene, ...]
    caption: str
    call_to_action: str
    affiliate_disclosure: str
    quality_gates: tuple[str, ...]
    requires_human_review: bool = True
    status: str = "draft"

    def __post_init__(self) -> None:
        if self.version < 1 or self.status != "draft" or not self.requires_human_review:
            raise ValueError("pacote deve ser versão positiva, draft e exigir revisão humana")

    @property
    def content_hash(self) -> str:
        payload = json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ContentEngine:
    """Build a deterministic first draft from a validated brief and sourced facts."""

    name = "content-engine-evidence-first-v1"

    def generate(self, brief: ContentBrief, *, version: int = 1) -> ContentPackage:
        if version < 1:
            raise ValueError("version deve ser positiva")

        hooks = (
            f"Antes de escolher {brief.product_name}, vale conferir estes pontos.",
            f"Você está procurando uma forma de lidar com: {brief.problem}?",
            f"Um guia rápido para avaliar {brief.product_name} sem comprar no impulso.",
        )
        evidence_lines = [
            f"Fato informado: {item.fact} (fonte: {item.source_url}; observado em: {item.observed_at})."
            for item in brief.evidence
        ]
        limitation_lines = [
            f"Limitação da fonte: {item.limitation}" for item in brief.evidence if item.limitation
        ]

        script_parts = [
            hooks[0],
            f"Este conteúdo é para {brief.audience}. O objetivo é {brief.objective}.",
            "Confira as informações disponíveis antes de decidir.",
        ]
        if evidence_lines:
            script_parts.extend(evidence_lines)
        else:
            script_parts.append(
                "As características, condições e benefícios ainda precisam ser confirmados "
                "em fontes verificáveis. Este rascunho não apresenta alegações sobre o produto."
            )
        if limitation_lines:
            script_parts.extend(limitation_lines)
        script_parts.append(
            "Compare as condições atuais, confirme se o produto atende à sua necessidade "
            "e considere as limitações apresentadas."
        )
        script = "\n\n".join(script_parts)

        scenes = (
            Scene(1, "Abertura com texto legível; não simular uso do produto.", hooks[0],
                  "O que conferir antes de escolher?"),
            Scene(2, "Contextualizar a necessidade sem prometer resultado.", brief.problem,
                  "Necessidade e contexto"),
            Scene(3, "Exibir somente informação documentada; identificar a fonte na tela.",
                  "\n".join(evidence_lines) if evidence_lines else
                  "Informações do produto ainda não verificadas.",
                  "Dados confirmados" if evidence_lines else "Verificação pendente",
                  tuple(item.evidence_id for item in brief.evidence)),
            Scene(4, "Apresentar limitações e orientar comparação.", 
                  "\n".join(limitation_lines) if limitation_lines else
                  "Confirme preço, disponibilidade e condições diretamente na plataforma.",
                  "Confira as condições atuais"),
            Scene(5, "Encerrar com CTA e divulgação de afiliado visível.",
                  "Avalie se atende à sua necessidade e confira os detalhes.",
                  "Publicidade • Link de afiliado"),
        )
        gates = []
        if not brief.evidence:
            gates.append("BLOCKED_NO_PRODUCT_EVIDENCE")
        if not brief.affiliate_url:
            gates.append("BLOCKED_AFFILIATE_URL_NOT_VALIDATED")
        gates.extend(("HUMAN_FACT_CHECK_REQUIRED", "MEDIA_RIGHTS_REVIEW_REQUIRED",
                      "DESTINATION_AND_DISCLOSURE_REVIEW_REQUIRED"))
        caption = (
            f"Guia para avaliar {brief.product_name}: confira as informações, compare "
            "as condições atuais e verifique se atende à sua necessidade. "
            "Informações podem mudar; confirme na página do vendedor."
        )
        cta = (
            "Confira os detalhes, o vendedor, o preço e as condições atuais na página "
            "do produto antes de decidir."
        )
        return ContentPackage(
            content_id=f"CE-{re.sub(r'[^A-Za-z0-9_-]+', '-', brief.product_id)[:60]}-v{version}",
            version=version,
            brief=brief,
            hooks=hooks,
            script=script,
            scenes=scenes,
            caption=caption,
            call_to_action=cta,
            affiliate_disclosure=_DISCLOSURE,
            quality_gates=tuple(gates),
        )
