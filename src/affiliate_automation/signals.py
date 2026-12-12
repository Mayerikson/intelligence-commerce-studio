"""Ranking por sinais explicitamente configurados; ausência não vira zero."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

from .models import SignalAssessment, SignalBreakdown, TrendCandidate


@dataclass(frozen=True, slots=True)
class SignalRule:
    """Mapeia um valor de unidade exata para escala 0–100, sem semântica implícita."""

    name: str
    weight: float
    minimum: float
    maximum: float
    unit: str
    higher_is_better: bool = True

    def __post_init__(self) -> None:
        if (
            not self.name.strip()
            or not self.unit.strip()
            or len(self.unit) > 80
            or not all(math.isfinite(value) for value in (self.weight, self.minimum, self.maximum))
            or self.weight <= 0
            or self.maximum <= self.minimum
        ):
            raise ValueError("regra de sinal inválida")


class WeightedSignalProcessor:
    name = "weighted-v1"

    def __init__(self, rules: Iterable[SignalRule]):
        self.rules = tuple(rules)
        if not self.rules:
            raise ValueError("configure ao menos uma regra explícita")
        if len({rule.name for rule in self.rules}) != len(self.rules):
            raise ValueError("cada nome de sinal deve ter uma única regra")

    def process(self, candidate: TrendCandidate) -> SignalAssessment:
        breakdown: list[SignalBreakdown] = []
        weighted_total = 0.0
        observed_weight = 0.0
        for rule in self.rules:
            observations = [
                signal for signal in candidate.signals
                if signal.name == rule.name and signal.unit == rule.unit and signal.value is not None
            ]
            if not observations:
                continue
            normalized_values = []
            for observation in observations:
                bounded = min(rule.maximum, max(rule.minimum, observation.value))
                score = 100.0 * (bounded - rule.minimum) / (rule.maximum - rule.minimum)
                if not rule.higher_is_better:
                    score = 100.0 - score
                normalized_values.append(score)
            normalized = sum(normalized_values) / len(normalized_values)
            weighted_total += normalized * rule.weight
            observed_weight += rule.weight
            breakdown.append(
                SignalBreakdown(
                    name=rule.name,
                    normalized_score=round(normalized, 2),
                    weight=rule.weight,
                    observation_count=len(observations),
                    source_names=tuple(sorted({item.source for item in observations})),
                )
            )
        total_weight = sum(rule.weight for rule in self.rules)
        score = round(weighted_total / observed_weight, 2) if observed_weight else None
        return SignalAssessment(
            candidate_id=candidate.candidate_id,
            priority_score=score,
            coverage=round(observed_weight / total_weight, 4),
            observed_rules=len(breakdown),
            total_rules=len(self.rules),
            breakdown=tuple(breakdown),
        )
