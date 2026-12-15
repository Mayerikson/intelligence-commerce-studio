"""Strict, versioned CSV contingency mapper to Studio.import_products."""
from __future__ import annotations

import csv
import io
import re

from .service import CATEGORIES

TEMPLATE_VERSION = 'ics-products-v1'
CSV_FIELDS = (
    'template_version', 'id', 'name', 'category', 'audience', 'historical_segment',
    'evidence_url', 'evidence_observed_at', 'evidence_fact', 'evidence_limitation',
)
MAX_BYTES = 1_000_000
MAX_ROWS = 50
_FORMULA_PREFIX = re.compile(r'^\s*[=+\-@]')


def template_csv() -> bytes:
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, lineterminator='\n')
    writer.writeheader()
    return output.getvalue().encode('utf-8')


def parse_products_csv(payload: bytes | str) -> list[dict]:
    if isinstance(payload, bytes):
        if len(payload) > MAX_BYTES:
            raise ValueError('CSV excede o limite de 1 MB.')
        try:
            text = payload.decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise ValueError('CSV deve estar em UTF-8.') from exc
    elif isinstance(payload, str):
        if len(payload.encode('utf-8')) > MAX_BYTES:
            raise ValueError('CSV excede o limite de 1 MB.')
        text = payload.lstrip('\ufeff')
    else:
        raise ValueError('Conteúdo CSV inválido.')

    try:
        reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
        if reader.fieldnames is None or tuple(reader.fieldnames) != CSV_FIELDS:
            raise ValueError('Cabeçalho incompatível; baixe o template ics-products-v1.')
        rows = list(reader)
    except csv.Error as exc:
        raise ValueError('CSV malformado.') from exc
    if not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError('O arquivo deve conter de 1 a 50 linhas de candidatos.')

    output = []
    seen_ids = set()
    for number, row in enumerate(rows, start=2):
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f'Linha {number}: quantidade de colunas inválida.')
        values = {k: (v or '').strip() for k, v in row.items()}
        if values['template_version'] != TEMPLATE_VERSION:
            raise ValueError(f'Linha {number}: versão de template incompatível.')
        if not all(values[k] for k in ('id', 'name', 'category', 'audience')):
            raise ValueError(f'Linha {number}: ID, nome, categoria e público são obrigatórios.')
        if values['category'] not in CATEGORIES:
            raise ValueError(f'Linha {number}: categoria não reconhecida pelo Studio.')
        if values['historical_segment'] and values['historical_segment'] not in ('A', 'B', 'C', 'A/B', 'B/C'):
            raise ValueError(f'Linha {number}: segmento histórico inválido.')
        if values['id'] in seen_ids:
            raise ValueError(f'Linha {number}: ID repetido no mesmo arquivo.')
        seen_ids.add(values['id'])
        # Reject formula-like text rather than evaluating or silently rewriting it.
        for field in ('name', 'audience', 'evidence_fact', 'evidence_limitation'):
            if _FORMULA_PREFIX.match(values[field]):
                raise ValueError(f'Linha {number}: texto com prefixo de fórmula não permitido em {field}.')

        evidence_values = [values[k] for k in (
            'evidence_url', 'evidence_observed_at', 'evidence_fact', 'evidence_limitation')]
        evidence = []
        if any(evidence_values):
            if not all(evidence_values):
                raise ValueError(f'Linha {number}: evidência parcial; preencha os quatro campos ou deixe todos vazios.')
            evidence.append({
                'url': values['evidence_url'],
                'observed_at': values['evidence_observed_at'],
                'fact': values['evidence_fact'],
                'limitation': values['evidence_limitation'],
            })
        output.append({
            'id': values['id'],
            'name': values['name'],
            'category': values['category'],
            'audience': values['audience'],
            'historical_segment': values['historical_segment'] or None,
            'status': 'candidate',
            'evidence': evidence,
        })
    return output
