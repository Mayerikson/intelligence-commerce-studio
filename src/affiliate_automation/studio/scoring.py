"""Versioned commercial scoring using only supplied, attributable evidence."""
from __future__ import annotations

import math
from datetime import datetime

WEIGHTS = dict(demand=25, affordability=25, commission=15, reputation=15,
               availability=10, content=10)


def commercial_score(criteria: dict, *, priority: float = 80, trial: float = 65) -> dict:
    """Score candidates without manufacturing source metadata for missing signals.

    points is contribution against the full 100-point rubric; unknown criteria
    remain unknown. observed_score is normalized over observed weights only and
    must never be interpreted without coverage.
    """
    if (type(priority) not in (int, float) or type(trial) not in (int, float)
            or not math.isfinite(priority) or not math.isfinite(trial)
            or not 0 <= trial < priority <= 100):
        raise ValueError("Rubrica ou limites inválidos")
    if not isinstance(criteria, dict) or set(criteria) - set(WEIGHTS):
        raise ValueError("Rubrica ou critérios inválidos")

    details = {}
    weighted_points = 0.0
    observed_weight = 0
    observed_weighted_score = 0.0
    for name, weight in WEIGHTS.items():
        item = criteria.get(name)
        if item is None:
            details[name] = dict(weight=weight, value=None, points=None,
                                 source=None, reason=None, observed_at=None)
            continue
        if not isinstance(item, dict) or set(item) - {"value", "source", "reason", "observed_at"}:
            raise ValueError(f"Evidência inválida para {name}")
        value = item.get("value")
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError("Notas devem estar entre 0 e 100")
        source, reason, observed_at = (item.get("source"), item.get("reason"),
                                       item.get("observed_at"))
        if any(not isinstance(field, str) or not field.strip()
               for field in (source, reason, observed_at)):
            raise ValueError("Cada nota exige fonte, justificativa e data")
        try:
            timestamp = datetime.fromisoformat(observed_at.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("observed_at deve ser timestamp ISO-8601") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("observed_at deve incluir fuso horário")
        points = round(value * weight / 100, 2)
        weighted_points += points
        observed_weight += weight
        observed_weighted_score += value * weight
        details[name] = dict(weight=weight, value=value, points=points,
                             source=source.strip(), reason=reason.strip(),
                             observed_at=observed_at.strip())

    coverage = round(observed_weight / 100, 4)
    complete = observed_weight == 100
    observed_score = (round(observed_weighted_score / observed_weight, 2)
                      if observed_weight else None)
    label = ("dados insuficientes" if not complete else
             "oportunidade prioritária" if weighted_points >= priority else
             "oportunidade para teste" if weighted_points >= trial else
             "baixa prioridade")
    return dict(version="commercial-v1",
                points=round(weighted_points, 2) if observed_weight else None,
                coverage=coverage, observed_score=observed_score,
                classification=label, complete=complete, criteria=details,
                caveat=("Pontuação de curadoria, não previsão de vendas ou renda. "
                        "Pontuação parcial não é comparável a uma avaliação completa."))


def segment(price: float | None, economic: float = 50, value: float = 200) -> str | None:
    if (type(economic) not in (int, float) or type(value) not in (int, float)
            or not math.isfinite(economic) or not math.isfinite(value)
            or not 0 < economic < value):
        raise ValueError("Faixas inválidas")
    if price is None:
        return None
    if type(price) not in (int, float) or not math.isfinite(price) or price < 0:
        raise ValueError("Preço inválido")
    return "Econômico" if price <= economic else "Custo-benefício" if price <= value else "Premium"
