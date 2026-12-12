"""Geração local e rastreável de rascunhos sociais, sem chamada a modelos pagos."""
from __future__ import annotations

import hashlib
import re

from .models import ContentDraft, SignalAssessment, TrendCandidate


_SLUG = re.compile(r"[^a-zA-Z0-9_-]+")


class TemplateContentGenerator:
    name = "template-content-v1"

    def __init__(self, destination: str = "openpost") -> None:
        if not destination.strip() or len(destination) > 120:
            raise ValueError("destino inválido")
        self.destination = destination

    def generate(self, candidate: TrendCandidate, assessment: SignalAssessment) -> ContentDraft:
        if candidate.candidate_id != assessment.candidate_id:
            raise ValueError("avaliação não corresponde ao candidato")
        safe_id = _SLUG.sub("-", candidate.candidate_id).strip("-")[:60] or "candidate"
        content_id = f"content-{safe_id}-v1"
        title = f"Rascunho: {candidate.title[:180]}"
        hook = f"O que vale verificar sobre {candidate.title}?"
        caption = (
            "Este rascunho foi preparado a partir de sinais registrados, com fonte e período "
            "visíveis para revisão. Disponibilidade, preço e condições podem mudar; confirme "
            "as informações diretamente na plataforma antes de publicar."
        )
        cta = "Confira os detalhes e as condições atuais na página oficial do produto."
        disclosure = (
            "Transparência: se este conteúdo vier a incluir um link de afiliado, isso será "
            "informado ao público; eventual comissão depende das regras do programa."
        )
        evidence_refs = tuple(
            sorted(
                {
                    signal.evidence_url or signal.source
                    for signal in candidate.signals
                }
                | {candidate.source}
            )
        )
        return ContentDraft(
            content_id=content_id,
            candidate_id=candidate.candidate_id,
            version=1,
            title=title,
            hook=hook,
            caption=caption,
            call_to_action=cta,
            affiliate_disclosure=disclosure,
            destination=self.destination,
            evidence_refs=evidence_refs,
            priority_score=assessment.priority_score,
        )
