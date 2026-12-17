"""Evidence-backed product intelligence and deterministic offer calculations."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional
from urllib.parse import urlparse
from datetime import datetime


def _nonempty(value: str, name: str, limit: int = 500) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} obrigatório ou inválido")


def _https(value: str, name: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"{name} deve ser uma URL HTTPS válida")


def _timestamp(value: str, name: str) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} deve ser ISO-8601 com fuso horário") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{name} deve informar fuso horário")


def _decimal(value: Decimal, name: str, *, minimum: Decimal | None = None,
             maximum: Decimal | None = None) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{name} deve ser Decimal finito")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} abaixo do mínimo permitido")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} acima do máximo permitido")


class Eligibility(str, Enum):
    UNKNOWN = "unknown"
    ELIGIBLE = "eligible"
    INELIGIBLE = "ineligible"


class Decision(str, Enum):
    REJECT = "reject"
    HOLD = "hold"
    SHORTLIST = "shortlist"


@dataclass(frozen=True, slots=True)
class ProductEvidence:
    evidence_id: str
    field_name: str
    source: str
    source_url: str
    observed_at: str
    excerpt_or_value: str
    limitation: str

    def __post_init__(self) -> None:
        for name in ("evidence_id", "field_name", "source", "source_url",
                     "observed_at", "excerpt_or_value", "limitation"):
            _nonempty(getattr(self, name), name, 2048)
        _https(self.source_url, "source_url")
        _timestamp(self.observed_at, "observed_at")


@dataclass(frozen=True, slots=True)
class ProductCandidate:
    product_id: str
    product_name: str
    marketplace: str
    listing_url: str
    seller: Optional[str] = None
    price_brl: Optional[Decimal] = None
    price_observed_at: Optional[str] = None
    rating: Optional[Decimal] = None
    review_count: Optional[int] = None
    review_observed_at: Optional[str] = None
    commission_percent: Optional[Decimal] = None
    commission_source: Optional[str] = None
    eligibility: Eligibility = Eligibility.UNKNOWN
    shipping_notes: Optional[str] = None
    returns_notes: Optional[str] = None
    media_rights_notes: Optional[str] = None
    demo_concept: Optional[str] = None
    main_customer_problem: Optional[str] = None
    differentiation: Optional[str] = None
    risk_notes: tuple[str, ...] = ()
    evidence: tuple[ProductEvidence, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        for name in ("product_id", "product_name", "marketplace", "listing_url"):
            _nonempty(getattr(self, name), name, 2048)
        _https(self.listing_url, "listing_url")
        if self.price_brl is not None:
            _decimal(self.price_brl, "price_brl", minimum=Decimal("0"))
            if not self.price_observed_at:
                raise ValueError("price_observed_at obrigatório quando preço é informado")
            _timestamp(self.price_observed_at, "price_observed_at")
        if self.rating is not None:
            _decimal(self.rating, "rating", minimum=Decimal("0"), maximum=Decimal("5"))
            if self.review_observed_at is None:
                raise ValueError("review_observed_at obrigatório quando rating é informado")
            _timestamp(self.review_observed_at, "review_observed_at")
        if self.review_count is not None and (type(self.review_count) is not int or self.review_count < 0):
            raise ValueError("review_count deve ser inteiro não negativo")
        if self.commission_percent is not None:
            _decimal(self.commission_percent, "commission_percent",
                     minimum=Decimal("0"), maximum=Decimal("100"))
            if not self.commission_source:
                raise ValueError("commission_source obrigatório quando comissão é informada")
        ids = [item.evidence_id for item in self.evidence]
        if len(ids) != len(set(ids)):
            raise ValueError("evidence_id duplicado")


@dataclass(frozen=True, slots=True)
class ScoreCriterion:
    name: str
    weight: Decimal

    def __post_init__(self) -> None:
        _nonempty(self.name, "name", 100)
        _decimal(self.weight, "weight", minimum=Decimal("0.000001"))


@dataclass(frozen=True, slots=True)
class CriterionObservation:
    criterion_name: str
    score: Optional[Decimal]
    evidence_ids: tuple[str, ...] = ()
    rationale: str = ""

    def __post_init__(self) -> None:
        _nonempty(self.criterion_name, "criterion_name", 100)
        if self.score is not None:
            _decimal(self.score, "score", minimum=Decimal("1"), maximum=Decimal("5"))
            if not self.evidence_ids:
                raise ValueError("score informado exige referências de evidência")
        if self.rationale and len(self.rationale) > 1000:
            raise ValueError("rationale excede o limite")


@dataclass(frozen=True, slots=True)
class ProductAssessment:
    product_id: str
    score: Optional[Decimal]
    coverage: Decimal
    observations: tuple[CriterionObservation, ...]
    missing_criteria: tuple[str, ...]
    blocking_gates: tuple[str, ...]
    decision: Decision


class ProductScorer:
    """Weights and shortlist threshold are explicit caller-supplied policy."""

    def __init__(self, criteria: tuple[ScoreCriterion, ...], *,
                 shortlist_threshold: Decimal):
        if not criteria or len({item.name for item in criteria}) != len(criteria):
            raise ValueError("critérios devem ser não vazios e únicos")
        _decimal(shortlist_threshold, "shortlist_threshold",
                 minimum=Decimal("1"), maximum=Decimal("5"))
        self.criteria = criteria
        self.shortlist_threshold = shortlist_threshold
        self.total_weight = sum((item.weight for item in criteria), Decimal("0"))

    def assess(self, product: ProductCandidate,
               observations: tuple[CriterionObservation, ...]) -> ProductAssessment:
        by_name = {item.criterion_name: item for item in observations}
        if len(by_name) != len(observations):
            raise ValueError("observações de critério duplicadas")
        configured = {item.name for item in self.criteria}
        if set(by_name) - configured:
            raise ValueError("observação para critério não configurado")
        evidence_by_id = {item.evidence_id: item for item in product.evidence}
        for observation in observations:
            referenced = []
            for ref in observation.evidence_ids:
                evidence = evidence_by_id.get(ref)
                if evidence is None:
                    raise ValueError("observação referencia evidência inexistente")
                referenced.append(evidence)
            if observation.score is not None and any(
                    evidence.field_name != observation.criterion_name
                    for evidence in referenced):
                raise ValueError(
                    "observação referencia evidência de outro critério"
                )

        weighted = Decimal("0")
        observed_weight = Decimal("0")
        missing = []
        for criterion in self.criteria:
            observation = by_name.get(criterion.name)
            if observation is None or observation.score is None:
                missing.append(criterion.name)
                continue
            weighted += observation.score * criterion.weight
            observed_weight += criterion.weight

        score = (weighted / observed_weight).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if observed_weight else None
        coverage = (observed_weight / self.total_weight).quantize(Decimal("0.0001"))
        blockers = []
        if product.eligibility is Eligibility.UNKNOWN:
            blockers.append("AFFILIATE_ELIGIBILITY_UNKNOWN")
        elif product.eligibility is Eligibility.INELIGIBLE:
            blockers.append("AFFILIATE_PROGRAM_INELIGIBLE")
        if product.commission_percent is None or product.commission_source is None:
            blockers.append("COMMISSION_UNKNOWN")
        elif product.commission_percent <= 0:
            blockers.append("COMMISSION_NOT_POSITIVE")
        if product.price_brl is None:
            blockers.append("PRICE_UNKNOWN")
        elif product.price_brl <= 0:
            blockers.append("PRICE_NOT_POSITIVE")
        if product.media_rights_notes is None:
            blockers.append("MEDIA_RIGHTS_UNVERIFIED")
        if product.eligibility is Eligibility.INELIGIBLE:
            decision = Decision.REJECT
        elif blockers:
            decision = Decision.HOLD
        elif score is not None and score >= self.shortlist_threshold and not missing:
            decision = Decision.SHORTLIST
        elif score is not None and score < self.shortlist_threshold and not missing:
            decision = Decision.REJECT
        else:
            decision = Decision.HOLD
        return ProductAssessment(
            product_id=product.product_id,
            score=score,
            coverage=coverage,
            observations=tuple(observations),
            missing_criteria=tuple(missing),
            blocking_gates=tuple(blockers),
            decision=decision,
        )


@dataclass(frozen=True, slots=True)
class CommissionEstimate:
    eligible_price_brl: Decimal
    commission_percent: Decimal
    gross_commission_brl: Decimal


def estimate_gross_commission(eligible_price_brl: Decimal,
                              commission_percent: Decimal) -> CommissionEstimate:
    _decimal(eligible_price_brl, "eligible_price_brl", minimum=Decimal("0"))
    _decimal(commission_percent, "commission_percent",
             minimum=Decimal("0"), maximum=Decimal("100"))
    gross = (eligible_price_brl * commission_percent / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return CommissionEstimate(eligible_price_brl, commission_percent, gross)
