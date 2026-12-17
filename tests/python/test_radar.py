import tempfile
import unittest
from datetime import date
from pathlib import Path

from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.radar import RadarFilters, filter_radar, radar_rows
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


class OpportunityRadarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / 'radar.sqlite3')
        self.studio = Studio(self.store, settings=Settings())

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def _product(self, ident, category, status='candidate'):
        evidence = []
        if status == 'approved':
            evidence = [{'url': f'https://www.amazon.com.br/dp/{ident}',
                         'observed_at': '2026-12-10T09:00:00Z',
                         'fact': 'Informação documentada para fixture de teste',
                         'limitation': 'Fixture sintética de teste, não é evidência comercial'}]
        product = self.studio.product({'id': ident, 'name': ident, 'category': category,
                                    'audience': 'Público declarado no teste',
                                    'historical_segment': None, 'status': 'candidate', 'evidence': evidence})
        if status == 'approved':
            product = self.studio.approve_product({
                'id': product['id'], 'version': product['version'],
                'identity_checked': True, 'evidence_checked': True,
                'category_checked': True, 'rights_checked': True,
                'owner_note': 'Fixture de teste: revisão humana explícita.',
            })
        return product

    def _offer(self, product_id, external_id, *, price=None, commission=None, available=None, evidence=None):
        return self.studio.offer({
            'product_id': product_id, 'marketplace': 'Amazon', 'external_id': external_id,
            'url': f'https://www.amazon.com.br/dp/{external_id}', 'price': price,
            'commission_percent': commission, 'available': available, 'evidence': evidence or [],
            'criteria': {},
        })

    def test_unknown_remains_unknown_and_numeric_filters_do_not_coerce_to_zero(self):
        self._product('BEAUTY-1', 'Beleza e cuidados pessoais')
        offer = self._offer('BEAUTY-1', 'UNKNOWN-1')
        rows = radar_rows(self.studio)
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]['price'])
        self.assertIsNone(rows[0]['commission_percent'])
        self.assertIsNone(rows[0]['available'])
        self.assertEqual(filter_radar(rows, RadarFilters())[0]['offer']['id'], offer['id'])
        self.assertEqual(filter_radar(rows, RadarFilters(min_price=0)), [])
        self.assertEqual(filter_radar(rows, RadarFilters(min_commission=0)), [])

    def test_filters_match_persisted_values_and_source_observation_date(self):
        product = self._product('BEAUTY-2', 'Beleza e cuidados pessoais', status='approved')
        evidence = [{'url': 'https://www.amazon.com.br/dp/KNOWN-2',
                     'observed_at': '2026-12-10T09:30:00Z', 'fact': 'Preço observado em fonte autorizada',
                     'limitation': 'Pode mudar; confirmar antes de usar'}]
        offer = self._offer(product['id'], 'KNOWN-2', price=129.9, commission=8.5,
                            available=True, evidence=evidence)
        rows = radar_rows(self.studio)
        selected = filter_radar(rows, RadarFilters(
            category='Beleza e cuidados pessoais', marketplace='Amazon', min_price=100,
            max_price=150, min_commission=5, offer_state='Disponível',
            observed_after=date(2026, 12, 9), query='known-2'))
        self.assertEqual([r['offer']['id'] for r in selected], [offer['id']])
        self.assertEqual(selected[0]['observed_on'], date(2026, 12, 10))
        self.assertEqual(filter_radar(rows, RadarFilters(observed_after=date(2026, 12, 11))), [])

    def test_radar_projection_attaches_latest_product_intelligence_snapshot(self):
        product = self._product('PI-RADAR-1', 'Beleza e cuidados pessoais')
        offer = self._offer(product['id'], 'PI-RADAR-OFFER', price=49.9,
                            commission=8.5, available=True)
        snapshot = {
            'product_id': product['id'], 'product_version': product['version'],
            'offer_id': offer['id'], 'offer_version': offer['version'],
            'assessment': {'decision': 'shortlist', 'score': '4.5'},
            'requires_owner_approval': True, 'created_at': '2026-12-15T12:00:00Z',
        }
        self.store.put('product_intelligence_assessment', 'PI-RADAR-1', snapshot)
        rows = radar_rows(self.studio)
        self.assertEqual(rows[0]['product_intelligence_assessment']['id'], 'PI-RADAR-1')
        self.assertFalse(rows[0]['product_intelligence_assessment']['stale'])

    def test_beauty_priority_changes_display_order_not_persisted_scores(self):
        house = self._product('HOME-1', 'Casa e organização')
        beauty = self._product('BEAUTY-3', 'Beleza e cuidados pessoais')
        self._offer(house['id'], 'HOME-OFFER')
        self._offer(beauty['id'], 'BEAUTY-OFFER')
        rows = radar_rows(self.studio)
        ordered = filter_radar(rows, RadarFilters())
        self.assertEqual(ordered[0]['category'], 'Beleza e cuidados pessoais')
        self.assertEqual(ordered[1]['category'], 'Casa e organização')
        beauty_offer = next(o for o in self.store.list('offer') if o['product_id'] == beauty['id'])
        self.assertEqual(beauty_offer['score']['version'], 'commercial-v1')
        self.assertEqual(beauty_offer['score']['classification'], 'dados insuficientes')


if __name__ == '__main__':
    unittest.main()
