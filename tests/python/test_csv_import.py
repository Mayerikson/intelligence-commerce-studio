import csv
import io
import tempfile
import unittest
from pathlib import Path

from affiliate_automation.studio.csv_import import CSV_FIELDS, TEMPLATE_VERSION, parse_products_csv, template_csv
from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


def csv_bytes(rows, fields=CSV_FIELDS):
    target = io.StringIO(newline='')
    writer = csv.DictWriter(target, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return target.getvalue().encode('utf-8')


def row(**changes):
    value = {
        'template_version': TEMPLATE_VERSION, 'id': 'CSV-P1', 'name': 'Produto importado',
        'category': 'Beleza e cuidados pessoais', 'audience': 'Público informado',
        'historical_segment': '', 'evidence_url': '', 'evidence_observed_at': '',
        'evidence_fact': '', 'evidence_limitation': '',
    }
    value.update(changes)
    return value


class AuthorizedCsvImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / 'csv.sqlite3')
        self.studio = Studio(self.store, settings=Settings())

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def test_template_round_trip_and_existing_import_is_idempotent_candidate(self):
        header = template_csv().decode('utf-8').strip().split(',')
        self.assertEqual(tuple(header), CSV_FIELDS)
        parsed = parse_products_csv(csv_bytes([row()]))
        self.assertEqual(parsed[0]['status'], 'candidate')
        self.assertEqual(parsed[0]['evidence'], [])
        first = self.studio.import_products({'rows': parsed})
        second = self.studio.import_products({'rows': parsed})
        self.assertEqual(first['imported'], 1)
        self.assertEqual(second['imported'], 1)
        stored = self.store.get('product', 'CSV-P1')
        self.assertEqual(stored['status'], 'candidate')
        self.assertEqual(stored['evidence'], [])
        self.assertEqual(len(self.store.history('product', 'CSV-P1')), 1)

    def test_complete_evidence_is_preserved_verbatim_and_empty_date_is_not_invented(self):
        raw = row(evidence_url='https://www.amazon.com.br/dp/CSV-P1',
                  evidence_observed_at='2026-12-12T10:00:00Z', evidence_fact='Preço exibido na fonte',
                  evidence_limitation='Valor pode mudar')
        parsed = parse_products_csv(csv_bytes([raw]))
        self.assertEqual(parsed[0]['evidence'][0]['observed_at'], '2026-12-12T10:00:00Z')
        with self.assertRaises(ValueError):
            parse_products_csv(csv_bytes([row(evidence_url='https://www.amazon.com.br/dp/CSV-P1')]))

    def test_reimport_conflicts_in_audience_or_evidence_are_rejected_without_overwrite(self):
        original = row(evidence_url='https://www.amazon.com.br/dp/CSV-P1',
                       evidence_observed_at='2026-12-12T10:00:00Z', evidence_fact='Fato original',
                       evidence_limitation='Limitação original')
        payload = parse_products_csv(csv_bytes([original]))
        self.studio.import_products({'rows': payload})
        variants = (
            row(audience='Público divergente', evidence_url=original['evidence_url'],
                evidence_observed_at=original['evidence_observed_at'],
                evidence_fact=original['evidence_fact'], evidence_limitation=original['evidence_limitation']),
            row(evidence_url=original['evidence_url'], evidence_observed_at='2026-12-13T10:00:00Z',
                evidence_fact='Fato alterado', evidence_limitation=original['evidence_limitation']),
        )
        for variant in variants:
            with self.subTest(variant=variant):
                with self.assertRaisesRegex(ValueError, 'diverge do histórico'):
                    self.studio.import_products({'rows': parse_products_csv(csv_bytes([variant]))})
                stored = self.store.get('product', 'CSV-P1')
                self.assertEqual(stored['audience'], original['audience'])
                self.assertEqual(stored['evidence'][0]['fact'], original['evidence_fact'])
                self.assertEqual(len(self.store.history('product', 'CSV-P1')), 1)

    def test_partial_reimport_preserves_omitted_optional_fields_and_history(self):
        original_evidence = [{
            'url': 'https://www.amazon.com.br/dp/CSV-P1',
            'observed_at': '2026-12-12T10:00:00Z',
            'fact': 'Fato original',
            'limitation': 'Limitação original',
        }]
        self.studio.product({
            'id': 'CSV-P1',
            'name': 'Produto importado',
            'category': 'Beleza e cuidados pessoais',
            'audience': 'Público persistido',
            'historical_segment': 'A',
            'legacy_status': 'legacy-reviewed',
            'evidence': original_evidence,
            'image': 'https://images.example.com/product.png',
            'status': 'candidate',
        })
        before = self.store.get('product', 'CSV-P1')
        history_before = self.store.history('product', 'CSV-P1')

        # Required identity fields and the historical segment match; optional
        # fields are deliberately absent and must not be reset to defaults.
        partial = {
            'id': 'CSV-P1',
            'name': 'Produto importado',
            'category': 'Beleza e cuidados pessoais',
            'historical_segment': 'A',
        }
        result = self.studio.import_products({'rows': [partial]})
        after = self.store.get('product', 'CSV-P1')

        self.assertEqual(result['imported'], 1)
        self.assertEqual(after, before)
        self.assertEqual(self.store.history('product', 'CSV-P1'), history_before)

    def test_explicit_empty_optional_values_still_conflict_instead_of_clearing_history(self):
        original_evidence = [{
            'url': 'https://www.amazon.com.br/dp/CSV-P1',
            'observed_at': '2026-12-12T10:00:00Z',
            'fact': 'Fato original',
            'limitation': 'Limitação original',
        }]
        self.studio.product({
            'id': 'CSV-P1',
            'name': 'Produto importado',
            'category': 'Beleza e cuidados pessoais',
            'audience': 'Público persistido',
            'historical_segment': 'A',
            'legacy_status': 'legacy-reviewed',
            'evidence': original_evidence,
            'image': 'https://images.example.com/product.png',
            'status': 'candidate',
        })
        before = self.store.get('product', 'CSV-P1')
        history_before = self.store.history('product', 'CSV-P1')
        variants = (
            {'audience': 'Público divergente'},
            {'evidence': []},
            {'legacy_status': None},
            {'image': None},
        )
        for optional in variants:
            with self.subTest(optional=optional):
                row_data = {
                    'id': 'CSV-P1',
                    'name': 'Produto importado',
                    'category': 'Beleza e cuidados pessoais',
                    'historical_segment': 'A',
                }
                row_data.update(optional)
                with self.assertRaisesRegex(ValueError, 'diverge do histórico'):
                    self.studio.import_products({'rows': [row_data]})
                self.assertEqual(self.store.get('product', 'CSV-P1'), before)
                self.assertEqual(self.store.history('product', 'CSV-P1'), history_before)

    def test_wrong_version_duplicate_ids_formulas_and_invalid_header_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_products_csv(csv_bytes([row(template_version='future-v2')]))
        with self.assertRaises(ValueError):
            parse_products_csv(csv_bytes([row(), row()]))
        with self.assertRaises(ValueError):
            parse_products_csv(csv_bytes([row(name='=HYPERLINK("https://bad.invalid")')]))
        with self.assertRaises(ValueError):
            parse_products_csv(b'id,name\nCSV-P1,Produto\n')

    def test_invalid_batch_does_not_write_any_product(self):
        good = row(id='CSV-GOOD')
        bad = row(id='CSV-BAD', historical_segment='UNKNOWN')
        with self.assertRaises(ValueError):
            rows = parse_products_csv(csv_bytes([good, bad]))
            self.studio.import_products({'rows': rows})
        self.assertEqual(self.store.list('product'), [])

    def test_size_limit_and_empty_file_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_products_csv(b'x' * 1_000_001)
        with self.assertRaises(ValueError):
            parse_products_csv(template_csv())


if __name__ == '__main__':
    unittest.main()
