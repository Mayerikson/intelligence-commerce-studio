"""Strict XLSX adapter for the versioned ICS product intake contract.

The workbook is data-only: formulas and non-text cell values are rejected.
Parsed rows are passed to the same Studio.import_products service as CSV.
"""
from __future__ import annotations

import io
import re
from zipfile import BadZipFile

from .csv_import import CSV_FIELDS, MAX_ROWS, TEMPLATE_VERSION
from .service import CATEGORIES

MAX_BYTES = 2_000_000
_FORMULA_PREFIX = re.compile(r'^\s*[=+\-@]')


def template_xlsx() -> bytes:
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError('Instale o extra de planilhas do ICS para usar XLSX.') from exc
    book = Workbook()
    try:
        sheet = book.active
        sheet.title = 'Products'
        sheet.append(list(CSV_FIELDS))
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = f'A1:{chr(64 + len(CSV_FIELDS))}1'
        output = io.BytesIO()
        book.save(output)
        return output.getvalue()
    finally:
        book.close()


def parse_products_xlsx(payload: bytes) -> list[dict]:
    if not isinstance(payload, bytes) or not payload or len(payload) > MAX_BYTES:
        raise ValueError('Arquivo XLSX vazio, inválido ou maior que 2 MB.')
    try:
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
    except ImportError as exc:
        raise RuntimeError('Instale o extra de planilhas do ICS para usar XLSX.') from exc

    book = None
    try:
        book = load_workbook(io.BytesIO(payload), read_only=True, data_only=False)
        if book.sheetnames != ['Products']:
            raise ValueError('A planilha deve conter somente a aba Products.')
        rows = book['Products'].iter_rows(values_only=False)
        header_cells = next(rows, None)
        if header_cells is None or tuple(cell.value for cell in header_cells) != CSV_FIELDS:
            raise ValueError('Cabeçalho incompatível; use o template ICS ics-products-v1.')

        output = []
        seen_ids = set()
        for number, cells in enumerate(rows, start=2):
            if all(cell.value is None for cell in cells):
                continue
            if len(cells) != len(CSV_FIELDS):
                raise ValueError(f'Linha {number}: quantidade de colunas inválida.')
            if any(cell.data_type == 'f' for cell in cells):
                raise ValueError(f'Linha {number}: fórmulas não são permitidas.')
            if any(cell.value is not None and not isinstance(cell.value, str) for cell in cells):
                raise ValueError(f'Linha {number}: todos os campos devem ser texto; datas e números precisam seguir o template como texto.')

            values = {key: (cell.value or '').strip() for key, cell in zip(CSV_FIELDS, cells)}
            if values['template_version'] != TEMPLATE_VERSION:
                raise ValueError(f'Linha {number}: versão de template incompatível.')
            if not all(values[key] for key in ('id', 'name', 'category', 'audience')):
                raise ValueError(f'Linha {number}: ID, nome, categoria e público são obrigatórios.')
            if values['category'] not in CATEGORIES:
                raise ValueError(f'Linha {number}: categoria não reconhecida pelo Studio.')
            if values['historical_segment'] and values['historical_segment'] not in ('A', 'B', 'C', 'A/B', 'B/C'):
                raise ValueError(f'Linha {number}: segmento histórico inválido.')
            if values['id'] in seen_ids:
                raise ValueError(f'Linha {number}: ID repetido no arquivo.')
            seen_ids.add(values['id'])

            for field in ('name', 'audience', 'evidence_fact', 'evidence_limitation'):
                if _FORMULA_PREFIX.match(values[field]):
                    raise ValueError(f'Linha {number}: texto com prefixo de fórmula não permitido em {field}.')

            evidence_values = [values[key] for key in (
                'evidence_url', 'evidence_observed_at', 'evidence_fact', 'evidence_limitation')]
            evidence = []
            if any(evidence_values):
                if not all(evidence_values):
                    raise ValueError(f'Linha {number}: evidência parcial; preencha os quatro campos ou deixe todos vazios.')
                evidence.append(dict(
                    url=values['evidence_url'],
                    observed_at=values['evidence_observed_at'],
                    fact=values['evidence_fact'],
                    limitation=values['evidence_limitation'],
                ))

            output.append(dict(
                id=values['id'],
                name=values['name'],
                category=values['category'],
                audience=values['audience'],
                historical_segment=values['historical_segment'] or None,
                status='candidate',
                evidence=evidence,
            ))
            if len(output) > MAX_ROWS:
                raise ValueError('O arquivo deve conter no máximo 50 candidatos.')

        if not output:
            raise ValueError('O arquivo deve conter de 1 a 50 candidatos.')
        return output
    except (BadZipFile, InvalidFileException, OSError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError('Arquivo XLSX inválido ou corrompido.') from exc
    finally:
        if book is not None:
            book.close()
