"""Read-only Opportunity Radar projection over the existing Studio domain."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any


BEAUTY_CATEGORY = 'Beleza e cuidados pessoais'


@dataclass(frozen=True)
class RadarFilters:
    category: str | None = None
    marketplace: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    min_commission: float | None = None
    offer_state: str = 'Todas'
    observed_after: date | None = None
    query: str = ''


def _observation_date(offer: dict[str, Any]) -> date | None:
    """Use source observation time, never the UI save/check timestamp."""
    stamps = []
    for item in offer.get('evidence') or []:
        raw = item.get('observed_at')
        if not isinstance(raw, str):
            continue
        try:
            parsed = datetime.fromisoformat(raw.replace('Z', '+00:00'))
            if parsed.tzinfo is None:
                continue
            stamps.append(parsed.astimezone(timezone.utc).date())
        except ValueError:
            continue
    return max(stamps) if stamps else None


def radar_rows(studio) -> list[dict[str, Any]]:
    """Join persisted offers to their persisted products; no scoring or writes."""
    state = studio.state()
    products = {p['id']: p for p in state['products']}
    assessments_by_offer = {}
    for assessment in state.get('product_intelligence_assessments', []):
        offer_id = assessment.get('offer_id')
        if offer_id and offer_id not in assessments_by_offer:
            assessments_by_offer[offer_id] = assessment
    rows = []
    for offer in state['offers']:
        product = products.get(offer.get('product_id'))
        if product is None:
            # Do not manufacture a product record to complete a broken relationship.
            continue
        rows.append({
            'product': product,
            'offer': offer,
            'category': product.get('category'),
            'product_status': product.get('status'),
            'marketplace': offer.get('marketplace'),
            'price': offer.get('price'),
            'commission_percent': offer.get('commission_percent'),
            'available': offer.get('available'),
            'link_validated': bool(offer.get('link_validation')),
            'commercial_score': offer.get('score'),
            'product_intelligence_assessment': assessments_by_offer.get(offer.get('id')),
            'observed_on': _observation_date(offer),
        })
    return rows


def filter_radar(rows: list[dict[str, Any]], filters: RadarFilters) -> list[dict[str, Any]]:
    """Apply presentation filters; UNKNOWN values never satisfy numeric filters."""
    needle = filters.query.strip().casefold()

    def matches(row: dict[str, Any]) -> bool:
        if filters.category and row.get('category') != filters.category:
            return False
        if filters.marketplace and row.get('marketplace') != filters.marketplace:
            return False
        price = row.get('price')
        if filters.min_price is not None and (price is None or price < filters.min_price):
            return False
        if filters.max_price is not None and (price is None or price > filters.max_price):
            return False
        commission = row.get('commission_percent')
        if filters.min_commission is not None and (commission is None or commission < filters.min_commission):
            return False
        state = filters.offer_state
        product_status = row.get('product_status')
        available = row.get('available')
        if state == 'Produto aprovado' and product_status != 'approved':
            return False
        if state == 'Produto candidato' and product_status != 'candidate':
            return False
        if state == 'Produto rejeitado' and product_status != 'rejected':
            return False
        if state == 'Disponível' and available is not True:
            return False
        if state == 'Indisponível' and available is not False:
            return False
        if state == 'Disponibilidade desconhecida' and available is not None:
            return False
        if state == 'Link validado manualmente' and not row.get('link_validated'):
            return False
        if state == 'Link pendente' and row.get('link_validated'):
            return False
        if filters.observed_after is not None:
            observed = row.get('observed_on')
            if observed is None or observed < filters.observed_after:
                return False
        if needle:
            product = row.get('product') or {}
            offer = row.get('offer') or {}
            haystack = ' '.join(str(v or '') for v in (
                product.get('id'), product.get('name'), product.get('category'),
                offer.get('id'), offer.get('marketplace'), offer.get('external_id'),
            )).casefold()
            if needle not in haystack:
                return False
        return True

    # Beauty is a display priority only. Existing scores/rubrics remain unchanged.
    return sorted(
        (row for row in rows if matches(row)),
        key=lambda row: (
            row.get('category') != BEAUTY_CATEGORY,
            str(row.get('category') or 'UNKNOWN').casefold(),
            str((row.get('product') or {}).get('id') or ''),
            str((row.get('offer') or {}).get('id') or ''),
        ),
    )
