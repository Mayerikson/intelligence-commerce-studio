import shutil
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.radar_alerts import acknowledge_alert, sync_review_alerts
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


class RadarAlertTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'alerts.sqlite3'
        self.store = Store(self.path)
        self.studio = Studio(self.store, settings=Settings())

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def _add_incomplete_offer(self):
        product = self.studio.product({'id': 'ALERT-P1', 'name': 'Teste local',
            'category': 'Beleza e cuidados pessoais', 'audience': 'Público informado',
            'status': 'candidate', 'evidence': []})
        offer = self.studio.offer({'product_id': product['id'], 'marketplace': 'Amazon',
            'external_id': 'ALERT-1', 'url': 'https://www.amazon.com.br/dp/ALERT-1',
            'price': None, 'commission_percent': None, 'available': None,
            'evidence': [], 'criteria': {}})
        return product, offer

    def test_alert_creation_is_persisted_idempotent_and_acknowledgement_versioned(self):
        self._add_incomplete_offer()
        first = sync_review_alerts(self.studio)
        alerts = self.store.list('radar_alert')
        self.assertEqual(first, {'created': 1, 'resolved': 0, 'active': 1})
        self.assertEqual(alerts[0]['status'], 'ACTIVE')
        alert_id = alerts[0]['id']
        versions = len(self.store.history('radar_alert', alert_id))

        second = sync_review_alerts(self.studio)
        self.assertEqual(second, {'created': 0, 'resolved': 0, 'active': 1})
        self.assertEqual(len(self.store.history('radar_alert', alert_id)), versions)

        ack = acknowledge_alert(self.store, alert_id, alerts[0]['version'], 'Revisar dados no canal oficial')
        self.assertEqual(ack['status'], 'ACKNOWLEDGED')
        self.assertEqual(len(self.store.history('radar_alert', alert_id)), versions + 1)
        self.store.db.close()

        reopened = Store(self.path)
        try:
            recovered = reopened.get('radar_alert', alert_id)
            self.assertEqual(recovered['status'], 'ACKNOWLEDGED')
            self.assertEqual(recovered['acknowledgement'], 'Revisar dados no canal oficial')
        finally:
            reopened.db.close()

    def test_resolved_data_gaps_mark_old_alert_resolved_without_delete(self):
        url = 'https://www.amazon.com.br/dp/ALERT-2'
        evidence = [{'url': url, 'observed_at': '2026-12-10T09:00:00Z',
                     'fact': 'Fato observado', 'limitation': 'Revalidar antes de usar'}]
        product = self.studio.product({'id': 'ALERT-P2', 'name': 'Teste completo',
            'category': 'Beleza e cuidados pessoais', 'audience': 'Público informado',
            'status': 'candidate', 'evidence': evidence})
        product = self.studio.approve_product({
            'id': product['id'], 'version': product['version'],
            'identity_checked': True, 'evidence_checked': True,
            'category_checked': True, 'rights_checked': True,
            'owner_note': 'Fixture de teste: revisão humana explícita.',
        })
        offer = self.studio.offer({'product_id': product['id'], 'marketplace': 'Amazon',
            'external_id': 'ALERT-2', 'url': url, 'price': 50, 'commission_percent': 5,
            'available': True, 'evidence': evidence, 'criteria': {}})
        sync_review_alerts(self.studio)
        old = self.store.list('radar_alert')[0]
        linked = self.studio.link({'offer_id': offer['id'], 'version': offer['version'],
            'affiliate_url': url + '?tag=manual', 'resolved_url': url,
            'note': 'Conferência humana usada apenas no teste offline',
            'channels': ['Instagram'], 'destination_matches': True,
            'official_generator': True, 'tag_preserved': True, 'channel_allowed': True})
        self.assertIsNotNone(linked['link_validation'])
        result = sync_review_alerts(self.studio)
        self.assertEqual(result, {'created': 0, 'resolved': 1, 'active': 0})
        resolved = self.store.get('radar_alert', old['id'])
        self.assertEqual(resolved['status'], 'RESOLVED')
        self.assertTrue(resolved['resolved_at'])
        self.assertEqual(len(self.store.history('radar_alert', old['id'])), 2)

    def test_stale_acknowledgement_version_is_refused(self):
        self._add_incomplete_offer()
        sync_review_alerts(self.studio)
        alert = self.store.list('radar_alert')[0]
        with self.assertRaises(ValueError):
            acknowledge_alert(self.store, alert['id'], alert['version'] - 1, 'Revisar')

    def test_observation_refresh_keeps_identity_and_restore_does_not_duplicate(self):
        url = 'https://www.amazon.com.br/dp/ALERT-REFRESH'
        initial_evidence = [{'url': url, 'observed_at': '2026-12-10T09:00:00Z',
                             'fact': 'Registro observado', 'limitation': 'Revalidar'}]
        product = self.studio.product({'id': 'ALERT-REFRESH-P', 'name': 'Refresh local',
            'category': 'Beleza e cuidados pessoais', 'audience': 'Público informado',
            'status': 'candidate', 'evidence': initial_evidence})
        offer = self.studio.offer({'product_id': product['id'], 'marketplace': 'Amazon',
            'external_id': 'ALERT-REFRESH', 'url': url, 'price': None,
            'commission_percent': None, 'available': None, 'evidence': [], 'criteria': {}})

        first = sync_review_alerts(self.studio)
        alert = self.store.list('radar_alert')[0]
        alert_id = alert['id']
        old_product_hash = alert['references']['product_hash']
        self.assertEqual(first['created'], 1)

        renewed = [initial_evidence[0] | {'observed_at': '2026-12-15T09:00:00Z'}]
        self.studio.product(product | {'evidence': renewed})
        second = sync_review_alerts(self.studio)
        updated = self.store.get('radar_alert', alert_id)
        self.assertEqual(second, {'created': 0, 'resolved': 0, 'active': 1})
        self.assertEqual(updated['id'], alert_id)
        self.assertNotEqual(updated['references']['product_hash'], old_product_hash)
        self.assertEqual(len(self.store.history('radar_alert', alert_id)), 2)

        repeated = sync_review_alerts(self.studio)
        self.assertEqual(repeated, {'created': 0, 'resolved': 0, 'active': 1})
        self.assertEqual(len(self.store.history('radar_alert', alert_id)), 2)

        backup = Path(self.store.backup())
        restored_path = Path(self.tmp.name) / 'restored.sqlite3'
        shutil.copyfile(backup, restored_path)
        restored_store = Store(restored_path)
        try:
            restored_studio = Studio(restored_store, settings=Settings())
            result = sync_review_alerts(restored_studio)
            restored_alerts = restored_store.list('radar_alert')
            self.assertEqual(result, {'created': 0, 'resolved': 0, 'active': 1})
            self.assertEqual([item['id'] for item in restored_alerts], [alert_id])
            self.assertEqual(len(restored_store.history('radar_alert', alert_id)), 2)
        finally:
            restored_store.db.close()

    def test_concurrent_scans_create_one_durable_alert(self):
        self._add_incomplete_offer()
        self.store.db.close()
        barrier = threading.Barrier(2)

        def scan():
            local_store = Store(self.path)
            try:
                local_studio = Studio(local_store, settings=Settings())
                barrier.wait(timeout=5)
                return sync_review_alerts(local_studio)
            finally:
                local_store.db.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: scan(), range(2)))
        self.store = Store(self.path)
        self.assertEqual(sum(item['created'] for item in results), 1)
        self.assertEqual(len(self.store.list('radar_alert')), 1)
        self.assertEqual(len(self.store.history('radar_alert', self.store.list('radar_alert')[0]['id'])), 1)


if __name__ == '__main__':
    unittest.main()
