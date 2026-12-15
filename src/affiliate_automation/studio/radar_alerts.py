"""Durable local review alerts. These are data-quality prompts, not sales claims."""
from __future__ import annotations

import sqlite3
import time

from .store import digest, now

RULE_ID = 'review-data-gaps-v1'


def _review_reasons(product: dict, offer: dict) -> list[str]:
    reasons = []
    if product.get('status') != 'approved':
        reasons.append('produto ainda não aprovado por revisão humana')
    if not product.get('evidence'):
        reasons.append('produto sem evidência registrada')
    if offer.get('price') is None:
        reasons.append('preço UNKNOWN')
    if offer.get('commission_percent') is None:
        reasons.append('comissão UNKNOWN')
    if offer.get('available') is None:
        reasons.append('disponibilidade UNKNOWN')
    if not offer.get('evidence'):
        reasons.append('oferta sem evidência registrada')
    if not offer.get('link_validation'):
        reasons.append('link ainda não validado manualmente')
    return reasons


def _alert_snapshot(product: dict, offer: dict, reasons: list[str]) -> dict:
    return {
        'rule_id': RULE_ID,
        'status': 'ACTIVE',
        'offer_id': offer['id'],
        'product_id': product['id'],
        'reasons': reasons,
        'references': {
            'product_version': product.get('version'),
            'product_hash': digest({k: v for k, v in product.items() if k not in ('id', 'version')}),
            'offer_version': offer.get('version'),
            'offer_hash': digest({k: v for k, v in offer.items() if k not in ('id', 'version')}),
        },
        'created_at': now(),
        'acknowledged_at': None,
        'acknowledgement': None,
        'resolved_at': None,
    }


def _sync_once(studio) -> dict:
    snapshot = studio.state()
    products = {p['id']: p for p in snapshot['products']}
    desired: dict[str, dict] = {}
    for offer in snapshot['offers']:
        product = products.get(offer.get('product_id'))
        if product is None:
            continue
        reasons = _review_reasons(product, offer)
        if not reasons:
            continue
        # Identity follows the durable rule and offer, not evidence timestamps or scan IDs.
        alert_id = 'RA-' + digest([RULE_ID, offer['id']])[:24]
        desired[alert_id] = _alert_snapshot(product, offer, reasons)

    created = 0
    resolved = 0
    with studio.store.atomic():
        existing = {a['id']: a for a in studio.store.list('radar_alert')}
        for alert_id, body in desired.items():
            old = existing.get(alert_id)
            if old is None:
                studio.store.put('radar_alert', alert_id, body, 0)
                created += 1
                continue
            if old.get('status') == 'RESOLVED':
                reopened = old | body | {
                    'status': 'ACTIVE',
                    'created_at': now(),
                    'acknowledged_at': None,
                    'acknowledgement': None,
                    'resolved_at': None,
                }
                studio.store.put('radar_alert', alert_id, reopened, old['version'])
                created += 1
                continue

            changed_fields = ('rule_id', 'offer_id', 'product_id', 'reasons', 'references')
            changed = any(old.get(key) != body.get(key) for key in changed_fields)
            if not changed:
                continue
            updated = old | {key: body[key] for key in changed_fields}
            if old.get('reasons') != body['reasons']:
                updated.update(status='ACTIVE', acknowledged_at=None,
                               acknowledgement=None, resolved_at=None)
            studio.store.put('radar_alert', alert_id, updated, old['version'])

        for alert_id, old in existing.items():
            if alert_id in desired or old.get('status') == 'RESOLVED':
                continue
            updated = old | {'status': 'RESOLVED', 'resolved_at': now()}
            studio.store.put('radar_alert', alert_id, updated, old['version'])
            resolved += 1
    return {'created': created, 'resolved': resolved, 'active': len(desired)}


def sync_review_alerts(studio) -> dict:
    """Create/update/resolve alerts atomically; bounded retries only for SQLite locks."""
    delays = (0.02, 0.05, 0.1)
    for attempt in range(len(delays) + 1):
        try:
            return _sync_once(studio)
        except sqlite3.OperationalError as exc:
            if 'locked' not in str(exc).casefold() or attempt == len(delays):
                raise
            time.sleep(delays[attempt])
    raise AssertionError('unreachable')


def acknowledge_alert(store, alert_id: str, version: int, note: str) -> dict:
    if not isinstance(note, str) or not note.strip() or len(note.strip()) > 1000:
        raise ValueError('Informe um motivo de revisão de até 1000 caracteres.')
    alert = store.get('radar_alert', alert_id)
    if alert['version'] != version:
        raise ValueError('Alerta alterado; atualize antes de confirmar.')
    if alert.get('status') != 'ACTIVE':
        raise ValueError('Somente alertas ativos podem ser reconhecidos.')
    updated = alert | {
        'status': 'ACKNOWLEDGED',
        'acknowledged_at': now(),
        'acknowledgement': note.strip(),
    }
    return store.put('radar_alert', alert_id, updated, version)
