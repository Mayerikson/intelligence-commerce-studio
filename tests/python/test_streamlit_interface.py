import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from affiliate_automation.studio.local_access import SESSION_KEY, open_private_store
from affiliate_automation.studio.csv_import import MAX_BYTES
from affiliate_automation.studio.providers import Settings
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.streamlit_app import (
    _STYLE, _coverage_label, _merge_evidence, _optional_float, _read_upload,
)

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'streamlit_app.py'
TEST_TOKEN = 'local-test-operator-token-with-32-plus-chars'


class StreamlitInterfaceTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        # Streamlit AppTest owns a module-global TemporaryDirectory but does not
        # clean it at interpreter shutdown; release it after all AppTests finish.
        from streamlit.testing.v1 import app_test

        app_test.TMP_DIR.cleanup()
        super().tearDownClass()

    def test_unknown_coverage_is_not_rendered_as_zero(self):
        self.assertEqual(_coverage_label({}), 'UNKNOWN')
        self.assertEqual(_coverage_label({'coverage': None}), 'UNKNOWN')
        self.assertEqual(_coverage_label({'coverage': 0}), '0%')

    def test_motion_graphics_respect_reduced_motion_preference(self):
        self.assertIn('@media (prefers-reduced-motion: reduce)', _STYLE)
        self.assertIn('animation:none !important', _STYLE)
        self.assertIn('transition:none !important', _STYLE)

    def test_nonfinite_filter_values_are_rejected(self):
        for value in ('NaN', 'inf', '-inf'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'finito'):
                _optional_float(value, 'Preço mínimo')

    def test_offer_evidence_edit_is_append_only(self):
        previous = [{'url': 'https://www.amazon.com.br/dp/OLD', 'fact': 'prova antiga'}]
        added = [{'url': 'https://www.amazon.com.br/dp/NEW', 'fact': 'prova nova'}]
        self.assertEqual(_merge_evidence(previous, []), previous)
        self.assertEqual(_merge_evidence(previous, added), previous + added)

    def test_oversized_upload_is_rejected_before_materializing_payload(self):
        class Upload:
            def __init__(self, size, payload):
                self.size = size
                self.payload = payload
                self.read_called = False

            def getvalue(self):
                self.read_called = True
                return self.payload

        reported_oversize = Upload(MAX_BYTES + 1, b'')
        with self.assertRaisesRegex(ValueError, 'excede o limite'):
            _read_upload(reported_oversize)
        self.assertFalse(reported_oversize.read_called)

        payload_oversize = Upload(1, b'x' * (MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, 'excede o limite'):
            _read_upload(payload_oversize)
        self.assertTrue(payload_oversize.read_called)

    def test_failed_login_clears_password_from_session_and_keeps_gate_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / 'must-not-exist.sqlite3'
            env = {
                'ICS_LOCAL_OPERATOR_TOKEN': TEST_TOKEN,
                'ICS_STUDIO_DB': str(database),
            }
            with patch.dict(os.environ, env, clear=False):
                app = AppTest.from_file(str(APP), default_timeout=20).run()
                app.text_input(key='ics_login_token').set_value('wrong-local-token')
                app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['ics_login_token'], '')
            self.assertNotIn(SESSION_KEY, app.session_state)
            self.assertNotIn('wrong-local-token', repr(app.session_state))
            self.assertFalse(database.exists())

    def test_missing_token_keeps_gate_closed_before_database_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / 'must-not-exist.sqlite3'
            env = {'ICS_STUDIO_DB': str(database)}
            with patch.dict(os.environ, env, clear=False):
                os.environ.pop('ICS_LOCAL_OPERATOR_TOKEN', None)
                app = AppTest.from_file(str(APP), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Acesso local fechado' in item.value for item in app.title))
            self.assertFalse(database.exists())

    def test_login_and_all_eight_pages_render_without_external_calls(self):
        with tempfile.TemporaryDirectory() as folder:
            local_app_data = Path(folder)
            database = local_app_data / 'ICS-Studio' / 'local.sqlite3'
            env = {
                'LOCALAPPDATA': str(local_app_data),
                'ICS_LOCAL_OPERATOR_TOKEN': TEST_TOKEN,
                'ICS_STUDIO_DB': str(database),
                # These values must not open providers: Streamlit always constructs Settings().
                'ICS_SEARCH_KEY': 'TEST_ONLY_NOT_A_REAL_KEY',
                'ICS_OPENROUTER_KEY': 'TEST_ONLY_NOT_A_REAL_KEY',
                'ICS_SEARCH_ZERO_COST_CONFIRMED': '1',
            }
            with patch.dict(os.environ, env, clear=False):
                app = AppTest.from_file(str(APP), default_timeout=20).run()
                self.assertFalse(app.exception)
                app.text_input(key='ics_login_token').set_value(TEST_TOKEN)
                app.button[0].click().run()
                self.assertFalse(app.exception)
                self.assertTrue(database.exists())
                self.assertEqual(app.session_state['ics_login_token'], '')
                self.assertEqual(tuple(app.radio(key='ics_page').options), (
                    'Visão Geral', 'Opportunity Radar', 'Produtos', 'Ofertas', 'Inteligência de Produto', 'Conteúdo',
                    'Pesquisa', 'Alertas', 'Histórico', 'Configurações'))
                for page in ('Opportunity Radar', 'Produtos', 'Ofertas', 'Inteligência de Produto', 'Conteúdo', 'Pesquisa',
                             'Alertas', 'Histórico', 'Configurações', 'Visão Geral'):
                    app.radio(key='ics_page').set_value(page).run()
                    self.assertFalse(app.exception, f'Erro ao renderizar página {page}: {app.exception}')
                self.assertTrue(any('providers OFF' in item.value for item in app.caption))

    def test_offer_page_records_manual_link_through_existing_service(self):
        with tempfile.TemporaryDirectory() as folder:
            local_app_data = Path(folder)
            database = local_app_data / 'ICS-Studio' / 'offers.sqlite3'
            with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                secure_store = open_private_store(database)
                secure_store.db.close()
            store = Store(database)
            studio = Studio(store, settings=Settings())
            product = studio.product({'id': 'UI-LINK-P1', 'name': 'Produto de teste',
                'category': 'Beleza e cuidados pessoais', 'audience': 'Público informado',
                'status': 'candidate', 'evidence': []})
            evidence = [{'url': 'https://www.amazon.com.br/dp/UI-LINK-1',
                'observed_at': '2026-12-14T09:00:00Z', 'fact': 'Oferta observada',
                'limitation': 'Revalidar no programa oficial'}]
            offer = studio.offer({'product_id': product['id'], 'marketplace': 'Amazon',
                'external_id': 'UI-LINK-1', 'url': 'https://www.amazon.com.br/dp/UI-LINK-1',
                'price': None, 'commission_percent': None, 'available': None,
                'evidence': evidence, 'criteria': {}})
            store.db.close()

            env = {'LOCALAPPDATA': str(local_app_data), 'ICS_LOCAL_OPERATOR_TOKEN': TEST_TOKEN, 'ICS_STUDIO_DB': str(database)}
            with patch.dict(os.environ, env, clear=False):
                app = AppTest.from_file(str(APP), default_timeout=20).run()
                app.text_input(key='ics_login_token').set_value(TEST_TOKEN)
                app.button[0].click().run()
                app.radio(key='ics_page').set_value('Ofertas').run()
                app.selectbox(key='offer_edit_select').set_value(offer['id']).run()
                self.assertFalse(app.exception)
                next(item for item in app.button if item.label == 'Salvar oferta e rubrica').click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any(item.label == 'Registrar validação humana' for item in app.button))
                app.multiselect(key=f'link_channels_{offer["id"]}').set_value(['Instagram'])
                for key in (
                    f'link_destination_{offer["id"]}', f'link_generator_{offer["id"]}',
                    f'link_tag_{offer["id"]}', f'link_channels_allowed_{offer["id"]}',
                ):
                    app.checkbox(key=key).set_value(True)
                app.text_input(key=f'link_affiliate_url_{offer["id"]}').set_value(
                    'https://www.amazon.com.br/dp/UI-LINK-1?tag=example-20')
                app.text_input(key=f'link_resolved_url_{offer["id"]}').set_value(
                    'https://www.amazon.com.br/dp/UI-LINK-1')
                app.text_input(key=f'link_note_{offer["id"]}').set_value('Conferido manualmente em teste offline')
                next(item for item in app.button if item.label == 'Registrar validação humana').click().run()
                self.assertFalse(app.exception)

            verified = Store(database)
            try:
                saved = verified.get('offer', offer['id'])
                self.assertEqual(saved['evidence'], evidence)
                self.assertEqual(saved['link_validation']['method'], 'human_manual')
                self.assertEqual(saved['link_validation']['channels'], ['Instagram'])
                self.assertTrue(saved['affiliate_url'].endswith('tag=example-20'))
            finally:
                verified.db.close()


    def test_content_page_generates_local_draft_without_approval_or_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            local_app_data = Path(folder)
            database = local_app_data / 'ICS-Studio' / 'content-ui.sqlite3'
            with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                secure_store = open_private_store(database)
                secure_store.db.close()

            store = Store(database)
            try:
                studio = Studio(store, settings=Settings())
                product = studio.product({
                    'id': 'UI-CONTENT-P1',
                    'name': 'Organizador de teste',
                    'category': 'Casa e organização',
                    'audience': 'Pessoas que organizam espaços pequenos',
                    'status': 'candidate',
                    'evidence': [],
                })
                offer = studio.offer({
                    'product_id': product['id'],
                    'marketplace': 'Amazon',
                    'external_id': 'UI-CONTENT-ASIN',
                    'url': 'https://www.amazon.com.br/dp/B0TEST1234',
                    'price': None,
                    'commission_percent': None,
                    'available': None,
                    'evidence': [],
                    'criteria': {},
                })
            finally:
                store.db.close()

            env = {
                'LOCALAPPDATA': str(local_app_data),
                'ICS_LOCAL_OPERATOR_TOKEN': TEST_TOKEN,
                'ICS_STUDIO_DB': str(database),
            }
            with patch.dict(os.environ, env, clear=False):
                app = AppTest.from_file(str(APP), default_timeout=20).run()
                app.text_input(key='ics_login_token').set_value(TEST_TOKEN)
                app.button[0].click().run()
                app.radio(key='ics_page').set_value('Conteúdo').run()
                self.assertFalse(app.exception)
                app.selectbox(key='content_product_select').set_value(product['id'])
                app.selectbox(key='content_offer_select').set_value(offer['id'])
                app.multiselect(key='content_generate_channels').set_value(['Instagram'])
                next(item for item in app.button if item.label == 'Gerar rascunho revisável').click().run()
                self.assertFalse(app.exception)

            persisted = Store(database)
            try:
                contents = persisted.list('content')
                self.assertEqual(len(contents), 1)
                self.assertEqual(contents[0]['source'], 'template_manual')
                self.assertIsNone(contents[0]['approval'])
                self.assertEqual(list(contents[0]['channels']), ['Instagram'])
            finally:
                persisted.db.close()


    def test_product_intelligence_page_shows_unknowns_and_conditional_commission(self):
        with tempfile.TemporaryDirectory() as folder:
            local_app_data = Path(folder)
            database = local_app_data / 'ICS-Studio' / 'product-intelligence.sqlite3'
            with patch.dict(os.environ, {'LOCALAPPDATA': str(local_app_data)}):
                secure_store = open_private_store(database)
                secure_store.db.close()

            store = Store(database)
            try:
                studio = Studio(store, settings=Settings())
                product = studio.product({
                    'id': 'UI-PI-P1',
                    'name': 'Organizador de teste',
                    'category': 'Casa e organização',
                    'audience': 'Pessoas que organizam espaços pequenos',
                    'status': 'candidate',
                    'evidence': [],
                })
                offer = studio.offer({
                    'product_id': product['id'],
                    'marketplace': 'Amazon',
                    'external_id': 'UI-PI-ASIN',
                    'url': 'https://www.amazon.com.br/dp/B0TEST1234',
                    'price': 49.90,
                    'commission_percent': 8.5,
                    'available': None,
                    'evidence': [],
                    'criteria': {},
                })
            finally:
                store.db.close()

            env = {
                'LOCALAPPDATA': str(local_app_data),
                'ICS_LOCAL_OPERATOR_TOKEN': TEST_TOKEN,
                'ICS_STUDIO_DB': str(database),
            }
            with patch.dict(os.environ, env, clear=False):
                app = AppTest.from_file(str(APP), default_timeout=20).run()
                app.text_input(key='ics_login_token').set_value(TEST_TOKEN)
                app.button[0].click().run()
                app.radio(key='ics_page').set_value('Inteligência de Produto').run()
                self.assertFalse(app.exception)
                self.assertTrue(any('49,90' in str(item.value) for item in app.metric))
                self.assertTrue(any('4,24' in str(item.value) for item in app.metric))
                self.assertEqual(app.dataframe[0].value.loc[app.dataframe[0].value['Campo'] == 'Elegibilidade no programa', 'Situação'].iloc[0], 'UNKNOWN')
                self.assertIn('UNKNOWN', set(app.dataframe[0].value['Situação']))
                self.assertTrue(any('não cria uma segunda pontuação' in item.value for item in app.caption))

if __name__ == '__main__':
    unittest.main()
