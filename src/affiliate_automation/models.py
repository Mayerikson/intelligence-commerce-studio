"""Tipos de domínio imutáveis para a automação de afiliados."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_timestamp(value: str, field_name: str) -> None:
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} deve ser uma data ISO-8601") from exc


def validate_https_url(value: str, field_name: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"{field_name} deve ser uma URL HTTPS válida")


@dataclass(frozen=True, slots=True)
class SearchRequest:
    terms: tuple[str, ...] = ()
    marketplaces: tuple[str, ...] = ()
    limit: int = 25

    def __post_init__(self) -> None:
        if not 1 <= self.limit <= 50:
            raise ValueError("limit deve ficar entre 1 e 50")
        if len(self.terms) > 8 or any(not term.strip() or len(term) > 100 for term in self.terms):
            raise ValueError("termos de busca inválidos")
        if any(not market.strip() or len(market) > 40 for market in self.marketplaces):
            raise ValueError("marketplaces inválidos")


@dataclass(frozen=True, slots=True)
class SignalEvidence:
    """Uma observação de origem declarada; None representa dado desconhecido."""

    name: str
    value: Optional[float]
    unit: str
    source: str
    observed_at: str
    period: Optional[str] = None
    scope: Optional[str] = None
    evidence_url: Optional[str] = None
    limitation: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.name.strip() or len(self.name) > 80:
            raise ValueError("nome do sinal inválido")
        if not self.source.strip() or len(self.source) > 160:
            raise ValueError("fonte do sinal inválida")
        if self.value is not None and (self.value != self.value or abs(self.value) == float("inf")):
            raise ValueError("valor do sinal deve ser finito ou desconhecido")
        validate_timestamp(self.observed_at, "observed_at")
        if self.evidence_url is not None:
            validate_https_url(self.evidence_url, "evidence_url")


@dataclass(frozen=True, slots=True)
class TrendCandidate:
    candidate_id: str
    title: str
    marketplace: str
    product_url: str
    collected_at: str
    source: str
    signals: tuple[SignalEvidence, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.candidate_id.strip() or len(self.candidate_id) > 120:
            raise ValueError("candidate_id inválido")
        if not self.title.strip() or len(self.title) > 240:
            raise ValueError("título inválido")
        if not self.marketplace.strip() or len(self.marketplace) > 40:
            raise ValueError("marketplace inválido")
        if not self.source.strip() or len(self.source) > 160:
            raise ValueError("fonte inválida")
        validate_https_url(self.product_url, "product_url")
        validate_timestamp(self.collected_at, "collected_at")


@dataclass(frozen=True, slots=True)
class SignalBatch:
    source: str
    collected_at: str
    candidates: tuple[TrendCandidate, ...]

    def __post_init__(self) -> None:
        if not self.source.strip():
            raise ValueError("source é obrigatório")
        validate_timestamp(self.collected_at, "collected_at")


@dataclass(frozen=True, slots=True)
class SignalBreakdown:
    name: str
    normalized_score: float
    weight: float
    observation_count: int
    source_names: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SignalAssessment:
    candidate_id: str
    priority_score: Optional[float]
    coverage: float
    observed_rules: int
    total_rules: int
    breakdown: tuple[SignalBreakdown, ...]
    caveat: str = "Prioridade relativa; não é estimativa de vendas, conversão ou comissão."


@dataclass(frozen=True, slots=True)
class ContentDraft:
    content_id: str
    candidate_id: str
    version: int
    title: str
    hook: str
    caption: str
    call_to_action: str
    affiliate_disclosure: str
    destination: str
    evidence_refs: tuple[str, ...]
    priority_score: Optional[float]
    requires_human_review: bool = True
    status: str = "draft"

    def __post_init__(self) -> None:
        if self.version < 1:
            raise ValueError("version deve ser positiva")
        if self.status != "draft":
            raise ValueError("conteúdo gerado deve iniciar como rascunho")
        if not self.requires_human_review:
            raise ValueError("conteúdo gerado sempre exige revisão humana")
        if not self.destination.strip():
            raise ValueError("destination é obrigatório")

    @property
    def source_text(self) -> str:
        parts = [self.hook, self.caption, self.call_to_action, self.affiliate_disclosure]
        return "\n\n".join(part for part in parts if part.strip())

    @property
    def content_hash(self) -> str:
        import hashlib
        import json

        canonical = json.dumps(
            {
                "content_id": self.content_id,
                "candidate_id": self.candidate_id,
                "version": self.version,
                "title": self.title,
                "hook": self.hook,
                "caption": self.caption,
                "call_to_action": self.call_to_action,
                "affiliate_disclosure": self.affiliate_disclosure,
                "destination": self.destination,
                "evidence_refs": self.evidence_refs,
                "priority_score": self.priority_score,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()


@dataclass(frozen=True, slots=True)
class PublicationApproval:
    """Comprovação fornecida pelo fluxo de aprovação; não é criada pelo gerador."""

    content_hash: str
    destination: str
    approved_by: str
    approved_at: str
    decision: str = "approved"
    note: Optional[str] = None

    def __post_init__(self) -> None:
        if len(self.content_hash) != 64 or any(c not in "0123456789abcdef" for c in self.content_hash):
            raise ValueError("content_hash deve ser SHA-256 hexadecimal")
        if self.decision != "approved":
            raise ValueError("a aprovação deve ser explícita")
        if not self.destination.strip() or not self.approved_by.strip():
            raise ValueError("destino e responsável pela aprovação são obrigatórios")
        validate_timestamp(self.approved_at, "approved_at")

    def authorizes(self, draft: ContentDraft) -> bool:
        return self.content_hash == draft.content_hash and self.destination == draft.destination


@dataclass(frozen=True, slots=True)
class DraftReceipt:
    provider: str
    external_id: str
    status: str
    request_id: Optional[str] = None


@dataclass(frozen=True, slots=True)
class GeneratedItem:
    candidate: TrendCandidate
    assessment: SignalAssessment
    content: ContentDraft


@dataclass(frozen=True, slots=True)
class AutomationRun:
    run_id: str
    source: str
    collected_at: str
    items: tuple[GeneratedItem, ...]
    started_at: str
    completed_at: str
