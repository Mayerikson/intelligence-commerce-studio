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
    affiliate_destination_verified: bool = False
    duration_seconds: int = 30

    def __post_init__(self) -> None:
        for field, limit in (
            ("product_id", 100), ("product_name", 240), ("audience", 500),
            ("problem", 1000), ("objective", 500),
        ):
            _required(getattr(self, field), field, limit)
        if self.channel not in _CHANNELS:
            raise ValueError("canal não suportado")
        if type(self.affiliate_destination_verified) is not bool:
            raise ValueError("affiliate_destination_verified deve ser booleano")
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
                  "Avalie se atende à sua necessidade e confira os detalhes. " + _DISCLOSURE,
                  "Publicidade • Link de afiliado"),
        )
        gates = []
        if not brief.evidence:
            gates.append("BLOCKED_NO_PRODUCT_EVIDENCE")
        # A URL alone is not verification. Only the trusted Studio service may
        # set this flag after checking the current owner-approved offer record.
        if not brief.affiliate_url:
            gates.append("BLOCKED_AFFILIATE_URL_MISSING")
        elif not brief.affiliate_destination_verified:
            gates.append("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED")
        gates.extend(("HUMAN_FACT_CHECK_REQUIRED", "MEDIA_RIGHTS_REVIEW_REQUIRED",
                      "DESTINATION_AND_DISCLOSURE_REVIEW_REQUIRED"))
        caption = (
            f"Guia para avaliar {brief.product_name}: confira as informações, compare "
            "as condições atuais e verifique se atende à sua necessidade. "
            "Informações podem mudar; confirme na página do vendedor.\n\n"
            + _DISCLOSURE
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


@dataclass(frozen=True, slots=True)
class ContentEvaluation:
    """Deterministic structural/content-safety checks; not a subjective quality score."""

    schema_version: str
    status: str
    blockers: tuple[str, ...]
    warnings: tuple[str, ...]
    checks: tuple[tuple[str, str], ...]


def evaluate_content_package(package: ContentPackage) -> ContentEvaluation:
    """Evaluate structural integrity and evidence linkage, not subjective truth or quality.

    This evaluator checks that every supplied evidence item survives into the
    script and storyboard, that limitations remain visible, and that the
    storyboard is structurally usable. It cannot establish source truth,
    freshness, authorization, product performance, or originality.
    """
    blockers: list[str] = []
    warnings: list[str] = []
    checks: list[tuple[str, str]] = []

    script = package.script if isinstance(package.script, str) else ""
    caption = package.caption if isinstance(package.caption, str) else ""
    evidence_by_id = {item.evidence_id: item for item in package.brief.evidence}
    if evidence_by_id:
        checks.append(("evidence_present", "PASS"))
        missing_script_evidence = []
        missing_limitations = []
        for evidence_id, item in evidence_by_id.items():
            if item.fact not in script or item.source_url not in script:
                missing_script_evidence.append(evidence_id)
                blockers.append("BLOCKED_EVIDENCE_NOT_RENDERED:" + evidence_id)
            scene_has_limitation = any(
                isinstance(scene.voice_over, str) and item.limitation in scene.voice_over
                for scene in package.scenes
            )
            if item.limitation not in script or not scene_has_limitation:
                missing_limitations.append(evidence_id)
                blockers.append("BLOCKED_EVIDENCE_LIMITATION_NOT_RENDERED:" + evidence_id)
        checks.append((
            "evidence_traceability",
            "FAIL" if missing_script_evidence else "PASS",
        ))
        checks.append((
            "evidence_limitations",
            "FAIL" if missing_limitations else "PASS",
        ))
    else:
        blockers.append("BLOCKED_NO_PRODUCT_EVIDENCE")
        checks.append(("evidence_present", "FAIL"))
        checks.append(("evidence_traceability", "FAIL"))
        checks.append(("evidence_limitations", "FAIL"))

    scene_orders = [scene.order for scene in package.scenes]
    if not package.scenes:
        blockers.append("BLOCKED_SCENES_MISSING")
        checks.append(("scene_order", "FAIL"))
    elif scene_orders != list(range(1, len(package.scenes) + 1)):
        blockers.append("BLOCKED_SCENE_ORDER_INVALID")
        checks.append(("scene_order", "FAIL"))
    else:
        checks.append(("scene_order", "PASS"))

    incomplete_scenes = [
        scene.order for scene in package.scenes
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (scene.visual_direction, scene.voice_over, scene.on_screen_text)
        )
    ]
    if incomplete_scenes:
        blockers.extend(
            "BLOCKED_SCENE_CONTENT_INCOMPLETE:" + str(order)
            for order in incomplete_scenes
        )
        checks.append(("scene_content", "FAIL"))
    else:
        checks.append(("scene_content", "PASS"))

    referenced_ids = {
        evidence_id for scene in package.scenes for evidence_id in scene.evidence_ids
    }
    unknown_ids = sorted(referenced_ids - set(evidence_by_id))
    unassigned_ids = sorted(set(evidence_by_id) - referenced_ids)
    if unknown_ids:
        blockers.append("BLOCKED_UNKNOWN_SCENE_EVIDENCE_REFERENCE")
    for evidence_id in unassigned_ids:
        blockers.append("BLOCKED_EVIDENCE_NOT_ASSIGNED_TO_SCENE:" + evidence_id)

    scene_evidence_missing = []
    for evidence_id, item in evidence_by_id.items():
        linked_scenes = [
            scene for scene in package.scenes
            if evidence_id in (scene.evidence_ids or ())
        ]
        if linked_scenes and not any(
            isinstance(scene.voice_over, str)
            and item.fact in scene.voice_over
            and item.source_url in scene.voice_over
            for scene in linked_scenes
        ):
            scene_evidence_missing.append(evidence_id)
            blockers.append("BLOCKED_EVIDENCE_NOT_RENDERED_IN_SCENE:" + evidence_id)

    if unknown_ids or unassigned_ids or scene_evidence_missing:
        checks.append(("scene_evidence_references", "FAIL"))
    else:
        checks.append(("scene_evidence_references", "PASS"))

    if (
        package.scenes
        and _DISCLOSURE in caption
        and isinstance(package.scenes[-1].voice_over, str)
        and _DISCLOSURE in package.scenes[-1].voice_over
    ):
        checks.append(("affiliate_disclosure", "PASS"))
    else:
        blockers.append("BLOCKED_AFFILIATE_DISCLOSURE_MISSING")
        checks.append(("affiliate_disclosure", "FAIL"))

    if not package.brief.affiliate_url:
        blockers.append("BLOCKED_AFFILIATE_URL_MISSING")
        checks.append(("affiliate_destination", "FAIL"))
    elif package.brief.affiliate_destination_verified:
        checks.append(("affiliate_destination", "PASS"))
    else:
        blockers.append("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED")
        checks.append(("affiliate_destination", "NOT_VERIFIED"))

    if package.status == "draft" and package.requires_human_review:
        checks.append(("human_review_gate", "PASS"))
    else:
        blockers.append("BLOCKED_HUMAN_REVIEW_GATE_MISSING")
        checks.append(("human_review_gate", "FAIL"))

    required_copy = {
        "script": script,
        "caption": caption,
        "call_to_action": package.call_to_action,
        "affiliate_disclosure": package.affiliate_disclosure,
    }
    missing_copy = [
        name for name, value in required_copy.items()
        if not isinstance(value, str) or not value.strip()
    ]
    if missing_copy:
        blockers.extend("BLOCKED_COPY_SECTION_MISSING:" + name for name in missing_copy)
        checks.append(("required_copy_sections", "FAIL"))
    else:
        checks.append(("required_copy_sections", "PASS"))

    if not package.hooks or any(not isinstance(hook, str) or not hook.strip() for hook in package.hooks):
        blockers.append("BLOCKED_HOOKS_MISSING_OR_INCOMPLETE")
        checks.append(("hooks", "FAIL"))
    else:
        checks.append(("hooks", "PASS"))

    voice_over = " ".join(
        scene.voice_over for scene in package.scenes
        if isinstance(scene.voice_over, str)
    )
    voice_over_words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", voice_over))
    target_words = max(1, int(package.brief.duration_seconds * 150 / 60))
    if voice_over_words > target_words:
        warnings.append(
            "WARNING_VOICEOVER_EXCEEDS_ESTIMATED_DURATION:"
            + str(voice_over_words) + "_WORDS_FOR_"
            + str(package.brief.duration_seconds) + "_SECONDS"
        )
        checks.append(("estimated_voiceover_length", "WARN"))
    else:
        checks.append(("estimated_voiceover_length", "PASS"))

    warnings.extend((
        "SOURCE_TRUTH_AND_FRESHNESS_NOT_INDEPENDENTLY_VERIFIED",
        "PRODUCT_USE_OR_PERFORMANCE_NOT_TESTED",
        "MEDIA_RIGHTS_REQUIRE_OWNER_REVIEW",
        "VOICEOVER_DURATION_IS_AN_ESTIMATE_NOT_AUDIO_MEASUREMENT",
    ))
    return ContentEvaluation(
        schema_version="ics.content-evaluation.v2",
        status="BLOCKED" if blockers else "REVIEWABLE",
        blockers=tuple(dict.fromkeys(blockers)),
        warnings=tuple(warnings),
        checks=tuple(checks),
    )


# Explicit opt-in narrative planning; legacy package serialization is unchanged.
_NARRATIVE_REQUIREMENTS = {
    "measured_fit": ("dimensions",),
    "transformation": ("authorized_demo",),
    "practical_comparison": ("comparison",),
    "label_literacy": ("label",),
    "routine_compatibility": ("usage_instructions",),
    "format_comparison": ("comparison",),
    "model_compatibility": ("compatibility",),
    "spec_comparison": ("comparison", "specifications"),
    "setup_tutorial": ("usage_instructions",),
}


def select_narrative(brief: ContentBrief, preferred: str, evidence_tags: dict[str, tuple[str, ...]]) -> str:
    """Select an editorial planning hint, never an approval or proof of product use.

    Tags must be assigned by a trusted reviewer to existing evidence IDs.
    A tag is not independent verification of the underlying claim or media rights.
    Missing or unknown evidence falls back to the existing source-only guide.
    """
    requirements = _NARRATIVE_REQUIREMENTS.get(preferred)
    if requirements is None or not brief.evidence:
        return "source_only_guide"
    known_ids = {item.evidence_id for item in brief.evidence}
    if set(evidence_tags) - known_ids:
        return "source_only_guide"
    available = {tag for tags in evidence_tags.values() for tag in tags}
    return preferred if all(tag in available for tag in requirements) else "source_only_guide"


_NARRATIVE_ANGLES = {
    "measured_fit": "Confira as medidas documentadas antes de escolher",
    "transformation": "Avalie a demonstração disponível e suas limitações",
    "practical_comparison": "Compare os critérios documentados",
    "label_literacy": "Entenda as informações do rótulo",
    "routine_compatibility": "Confira as instruções e a adequação à sua rotina",
    "format_comparison": "Compare os formatos documentados",
    "model_compatibility": "Confira a compatibilidade com seu modelo",
    "spec_comparison": "Compare as especificações documentadas",
    "setup_tutorial": "Confira as instruções de instalação ou uso",
}


def generate_narrative_package(brief: ContentBrief, preferred: str,
                               evidence_tags: dict[str, tuple[str, ...]], *,
                               version: int = 1) -> ContentPackage:
    """Opt-in editorial adaptation; evidence and approval gates remain intact.

    Caller must supply trusted reviewer tags. This does not authorize assets,
    independently verify claims, or simulate product use.
    """
    from dataclasses import replace
    package = ContentEngine().generate(brief, version=version)
    selected = select_narrative(brief, preferred, evidence_tags)
    if selected == "source_only_guide":
        return package
    angle = _NARRATIVE_ANGLES[selected]
    hook = f"{angle}: {brief.product_name}."
    scenes = list(package.scenes)
    scenes[0] = replace(scenes[0], voice_over=hook, on_screen_text=angle)
    scenes[1] = replace(scenes[1], visual_direction=(
        f"Enquadramento editorial: {angle}. Não inventar testes ou resultados. "
        + scenes[1].visual_direction))
    return replace(package, hooks=(hook,) + package.hooks[1:],
                   script=package.script.replace(package.hooks[0], hook, 1),
                   scenes=tuple(scenes))


# Each arc defines context, evidence framing, decision guidance and CTA.
_NARRATIVE_ARCS = {
    "measured_fit": ("Espaço disponível", "Medidas documentadas", "Compare com seu espaço", "Confira as dimensões"),
    "transformation": ("Estado inicial documentado", "Demonstração autorizada", "Avalie os limites da demonstração", "Confira as condições demonstradas"),
    "practical_comparison": ("Necessidade de escolha", "Alternativas documentadas", "Compare diferenças relevantes", "Confira as alternativas"),
    "label_literacy": ("Dúvida sobre o rótulo", "Informações do rótulo", "Confira advertências e limites", "Consulte o rótulo completo"),
    "routine_compatibility": ("Contexto da rotina", "Instruções de uso", "Avalie adequação à rotina", "Confira as instruções"),
    "format_comparison": ("Escolha de formato", "Características dos formatos", "Compare aplicações documentadas", "Confira os formatos"),
    "model_compatibility": ("Modelo e requisitos", "Compatibilidade documentada", "Confirme seu modelo exato", "Confira a compatibilidade"),
    "spec_comparison": ("Critérios técnicos", "Especificações documentadas", "Compare critérios equivalentes", "Confira as especificações"),
    "setup_tutorial": ("Objetivo da instalação", "Instruções documentadas", "Confira cuidados e pré-requisitos", "Consulte o manual"),
}


def generate_narrative_arc(brief: ContentBrief, preferred: str,
                           evidence_tags: dict[str, tuple[str, ...]], *,
                           version: int = 1) -> ContentPackage:
    """Opt-in full editorial arc; no invented demonstration or product claim."""
    from dataclasses import replace
    selected = select_narrative(brief, preferred, evidence_tags)
    base = ContentEngine().generate(brief, version=version)
    if selected == "source_only_guide":
        return base
    context, framing, decision, action = _NARRATIVE_ARCS[selected]
    hook = f"{_NARRATIVE_ANGLES[selected]}: {brief.product_name}."
    cta = action + " na fonte e confirme as condições atuais antes de decidir."
    scenes = (
        replace(base.scenes[0], voice_over=hook, on_screen_text=_NARRATIVE_ANGLES[selected]),
        replace(base.scenes[1], visual_direction=context + "; não simular uso.",
                voice_over=context + ": " + brief.problem, on_screen_text=context),
        replace(base.scenes[2], visual_direction=framing + "; exibir fontes, sem inventar imagens ou resultados.",
                on_screen_text=framing),
        replace(base.scenes[3], voice_over=base.scenes[3].voice_over + "\n" + decision + ".",
                visual_direction=decision + "; manter limitações visíveis.", on_screen_text=decision),
        replace(base.scenes[4], voice_over=cta + " " + _DISCLOSURE),
    )
    return replace(base, hooks=(hook,) + base.hooks[1:],
                   script="\n\n".join(scene.voice_over for scene in scenes),
                   scenes=scenes, call_to_action=cta)
