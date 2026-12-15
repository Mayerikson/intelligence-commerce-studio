import io
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.csv_import import CSV_FIELDS, TEMPLATE_VERSION
from affiliate_automation.studio.xlsx_import import parse_products_xlsx, template_xlsx
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


class XlsxImportTests(unittest.TestCase):
    def setUp(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest('openpyxl extra not installed')
        self.openpyxl = openpyxl

    def workbook(self, rows):
        book = self.openpyxl.Workbook()
        sheet = book.active
        sheet.title = 'Products'
        sheet.append(list(CSV_FIELDS))
        for row in rows:
            sheet.append([row.get(field, '') for field in CSV_FIELDS])
        import io
        output = io.BytesIO()
        book.save(output)
        return output.getvalue()

    def row(self, **changes):
        row = dict(template_version=TEMPLATE_VERSION, id='XLS-P1', name='Produto de teste',
                   category='Beleza e cuidados pessoais', audience='Público teste',
                   historical_segment='', evidence_url='', evidence_observed_at='',
                   evidence_fact='', evidence_limitation='')
        row.update(changes)
        return row

    def test_template_is_valid_empty_intake_contract(self):
        payload = template_xlsx()
        book = self.openpyxl.load_workbook(__import__('io').BytesIO(payload), read_only=True)
        self.assertEqual(tuple(cell.value for cell in next(book['Products'].iter_rows())), CSV_FIELDS)
        book.close()

    def test_valid_row_is_candidate_with_unknown_evidence(self):
        result = parse_products_xlsx(self.workbook([self.row()]))
        self.assertEqual(result[0]['id'], 'XLS-P1')
        self.assertEqual(result[0]['status'], 'candidate')
        self.assertEqual(result[0]['evidence'], [])

    def test_complete_evidence_is_preserved(self):
        row = self.row(evidence_url='https://example.com/product',
                       evidence_observed_at='2026-12-15T10:00:00Z',
                       evidence_fact='Preço exibido', evidence_limitation='Pode mudar')
        result = parse_products_xlsx(self.workbook([row]))
        self.assertEqual(result[0]['evidence'][0]['fact'], 'Preço exibido')

    def test_duplicate_ids_and_formula_cells_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_products_xlsx(self.workbook([self.row(), self.row()]))
        book = self.openpyxl.Workbook()
        sheet = book.active
        sheet.title = 'Products'
        sheet.append(list(CSV_FIELDS))
        row = self.row(name='=1+1')
        sheet.append([row.get(field, '') for field in CSV_FIELDS])
        import io
        output = io.BytesIO()
        book.save(output)
        with self.assertRaises(ValueError):
            parse_products_xlsx(output.getvalue())

    def test_formula_like_text_with_leading_whitespace_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'prefixo de fórmula'):
            parse_products_xlsx(self.workbook([self.row(name='  =1+1')]))

    def test_non_text_cells_and_corrupt_archives_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'todos os campos devem ser texto'):
            parse_products_xlsx(self.workbook([self.row(evidence_observed_at=20261215)]))
        with self.assertRaisesRegex(ValueError, 'inválido ou corrompido'):
            parse_products_xlsx(b'not-an-xlsx-archive')

    def test_xlsx_import_uses_existing_service_and_remains_candidate(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'xlsx.sqlite3')
            try:
                studio = Studio(store)
                parsed = parse_products_xlsx(self.workbook([self.row()]))
                result = studio.import_products({'rows': parsed})
                saved = store.get('product', 'XLS-P1')
                self.assertEqual(result['imported'], 1)
                self.assertEqual(saved['status'], 'candidate')
                self.assertEqual(saved['evidence'], [])
                self.assertEqual(len(store.history('product', 'XLS-P1')), 1)
            finally:
                store.db.close()

    def test_partial_evidence_and_wrong_headers_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_products_xlsx(self.workbook([self.row(evidence_url='https://example.com')]))
        book = self.openpyxl.Workbook()
        book.active.append(['wrong', 'header'])
        import io
        output = io.BytesIO()
        book.save(output)
        with self.assertRaises(ValueError):
            parse_products_xlsx(output.getvalue())


if __name__ == '__main__':
    unittest.main()
