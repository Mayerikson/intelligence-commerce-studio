"""Versioned commercial scoring layered over the existing signal processor."""
from __future__ import annotations

from ..models import SignalEvidence, TrendCandidate
from ..signals import SignalRule, WeightedSignalProcessor

WEIGHTS = dict(demand=25, affordability=25, commission=15, reputation=15,
               availability=10, content=10)


def commercial_score(criteria: dict, *, priority: float = 80, trial: float = 65) -> dict:
    if not 0 <= trial < priority <= 100 or set(criteria) - set(WEIGHTS):
        raise ValueError("Rubrica ou limites inválidos")
    signals = []
    details = {}
    for name, weight in WEIGHTS.items():
        item = criteria.get(name)
        if item is None:
            details[name] = dict(weight=weight, value=None, points=None, source=None)
            continue
        value = item.get('value')
        if type(value) not in (int, float) or not 0 <= value <= 100:
            raise ValueError("Notas devem estar entre 0 e 100")
        if not item.get('source') or not item.get('reason') or not item.get('observed_at'):
            raise ValueError("Cada nota exige fonte, justificativa e data")
        signal = SignalEvidence(name, value, 'score_0_100', item['source'],
                                item['observed_at'], limitation=item['reason'])
        signals.append(signal)
        details[name] = dict(weight=weight, value=value, points=round(value*weight/100, 2),
                             source=item['source'], reason=item['reason'],
                             observed_at=item['observed_at'])
    candidate = TrendCandidate('score', 'Score comercial', 'manual',
                               'https://example.org', '2026-12-13T00:00:00Z',
                               'commercial-v1', tuple(signals))
    result = WeightedSignalProcessor(
        SignalRule(name, weight, 0, 100, 'score_0_100') for name, weight in WEIGHTS.items()
    ).process(candidate)
    # Preserve unknowns and show observed points against the full 100-point rubric.
    points = round(sum(v['points'] or 0 for v in details.values()), 2)
    complete = result.coverage == 1
    label = ('dados insuficientes' if not complete else 'oportunidade prioritária'
             if points >= priority else 'oportunidade para teste' if points >= trial
             else 'baixa prioridade')
    return dict(version='commercial-v1', points=points if signals else None,
                coverage=result.coverage, observed_score=result.priority_score,
                classification=label, complete=complete, criteria=details,
                caveat='Pontuação de curadoria, não previsão de vendas ou renda.')


def segment(price: float | None, economic: float = 50, value: float = 200) -> str | None:
    if not 0 < economic < value:
        raise ValueError('Faixas inválidas')
    if price is None:
        return None
    if type(price) not in (int, float) or not 0 <= price < float('inf'):
        raise ValueError('Preço inválido')
    return 'Econômico' if price <= economic else 'Custo-benefício' if price <= value else 'Premium'
