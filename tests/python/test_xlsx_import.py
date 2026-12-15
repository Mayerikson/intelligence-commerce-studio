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


class CampaignSourceIntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "campaign-identity.sqlite3")
        self.studio = Studio(self.store)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def campaign_workbook(self):
        from openpyxl import Workbook
        from affiliate_automation.studio.campaign_import import PRODUCT_HEADERS, SCHEDULE_HEADERS, SHEET_NAMES
        book = Workbook()
        first = book.active
        first.title = SHEET_NAMES[0]
        first.append(["ICS — CAMPANHA DE AFILIADOS", "15 a 31 de dezembro de 2026 — 17 dias"])
        first.append(["Titular das contas", "Titular"])
        products = book.create_sheet(SHEET_NAMES[1])
        products.append(list(PRODUCT_HEADERS))
        ids = ["ML01", "ML02", "ML03", "ML04", "AMZ01", "AMZ02"]
        markets = ["Mercado Livre"] * 4 + ["Amazon"] * 2
        urls = ["https://meli.la/a1", "https://meli.la/a2", "https://meli.la/a3",
                "https://meli.la/a4", "https://link.amazon/B0eb33ksD",
                "https://link.amazon/B09YHpGoX"]
        for ident, market, url in zip(ids, markets, urls):
            products.append([ident, market, url, None, "Beleza (confirmar)", None,
                             None, None, "Pendente identificar anúncio", None])
        products.append(["PESQUISA", "Amazon — ranking",
                         "https://pro.divulgalinks.com.br/amazon-best-sellers/beauty",
                         "Ranking", "Pesquisa", None, None, "DivulgaLinks",
                         "Referência", "Não é link de produto"])
        calendar = book.create_sheet(SHEET_NAMES[2])
        calendar.append(list(SCHEDULE_HEADERS))
        for index in range(17):
            calendar.append([f"2026-12-{15 + index:02d}", "Tuesday", "Andreia",
                             "@andreia", ids[index % 6], markets[index % 6], "Reel",
                             "12h30", "Conferir anúncio", "Sem link", "Planejado", "Pendente"])
        scripts = book.create_sheet(SHEET_NAMES[3])
        scripts.append(["Formato", "Etapa", "Texto-base copiável", "Personalizar antes de publicar"])
        scripts.append(["Reel", "Abertura", "Texto", "Personalizar"])
        messages = book.create_sheet(SHEET_NAMES[4])
        messages.append(["Pessoa", "Perfil", "Mensagem pronta para copiar"])
        messages.append(["Andreia", "@andreia", "Mensagem"])
        results = book.create_sheet(SHEET_NAMES[5])
        results.append(["Data", "Pessoa", "Perfil", "Produto ID", "Marketplace", "Formato",
                        "Link publicado", "Cliques", "Pedidos", "Unidades",
                        "Comissão estimada (R$)", "Observações"])
        for index in range(17):
            results.append([f"2026-12-{15 + index:02d}", "Andreia", "@andreia",
                            ids[index % 6], markets[index % 6], "Reel", None, None,
                            None, None, None, None])
        output = io.BytesIO()
        book.save(output)
        book.close()
        return output.getvalue()

    def test_campaign_workbook_preserves_six_links_and_seventeen_schedule_rows(self):
        from affiliate_automation.studio.campaign_import import parse_campaign_workbook
        parsed = parse_campaign_workbook(self.campaign_workbook())
        self.assertEqual(len(parsed["products"]), 6)
        self.assertEqual(len(parsed["schedule"]), 17)
        self.assertEqual(parsed["reconciliation"]["product_identity_resolved"], 0)
        self.assertTrue(all(item["identity_status"] == "UNRESOLVED" for item in parsed["products"]))
        self.assertTrue(all(item["catalog_product_id"] is None for item in parsed["products"]))
        self.assertEqual(len(parsed["references"]), 1)

    def test_campaign_source_import_is_idempotent_and_never_creates_catalog_products(self):
        from affiliate_automation.studio.service import Studio
        from affiliate_automation.studio.store import Store
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "campaign.sqlite3")
            try:
                studio = Studio(store)
                payload = self.campaign_workbook()
                first = studio.import_campaign_workbook(payload)
                second = studio.import_campaign_workbook(payload)
                self.assertEqual(first["campaign_id"], second["campaign_id"])
                self.assertTrue(second["idempotent"])
                self.assertEqual(len(store.list("campaign_product_source")), 6)
                self.assertEqual(len(store.list("campaign_schedule_source")), 17)
                self.assertEqual(store.list("product"), [])
                self.assertEqual(first["catalog_promotions"], 0)
            finally:
                store.db.close()


class CampaignIdentityVerificationTests(CampaignSourceIntakeTests):
    def test_verified_destination_is_evidence_backed_and_does_not_promote_catalog(self):
        from affiliate_automation.studio.campaign_import import parse_campaign_workbook
        payload = self.campaign_workbook()
        imported = self.studio.import_campaign_workbook(payload)
        source_id = imported["campaign_id"] + "-ML01"
        current = self.store.get("campaign_product_source", source_id)
        result = self.studio.verify_campaign_product_source({
            "source_record_id": source_id,
            "version": current["version"],
            "product_name": "Produto confirmado no anúncio",
            "category": "Beleza e cuidados pessoais",
            "destination_url": "https://produto.mercadolivre.com.br/MLB-1234567890-produto-confirmado",
            "observed_at": "2026-12-15T12:00:00Z",
            "fact": "Nome e variante conferidos na página direta do anúncio.",
            "limitation": "Preço, estoque, vendedor e comissão não foram confirmados.",
        })
        saved = self.store.get("campaign_product_source", source_id)
        self.assertEqual(result["identity_status"], "VERIFIED")
        self.assertTrue(result["promotion_blocked"])
        self.assertEqual(saved["identity_status"], "VERIFIED")
        self.assertIsNone(saved["product_name"])
        self.assertEqual(saved["category_raw"], "Beleza (confirmar)")
        self.assertEqual(saved["verified_product_name"], "Produto confirmado no anúncio")
        self.assertEqual(saved["verified_category"], "Beleza e cuidados pessoais")
        self.assertIsNone(saved["catalog_product_id"])
        self.assertTrue(saved["promotion_blocked"])
        self.assertEqual(saved["original_affiliate_url"], "https://meli.la/a1")
        self.assertEqual(saved["destination_url"], "https://produto.mercadolivre.com.br/MLB-1234567890-produto-confirmado")
        self.assertEqual(saved["price_brl"], None)
        self.assertEqual(saved["commission_percent"], None)
        self.assertEqual(self.store.list("product"), [])

    def test_destination_marketplace_host_and_listing_path_are_enforced(self):
        imported = self.studio.import_campaign_workbook(self.campaign_workbook())
        source_id = imported["campaign_id"] + "-ML01"
        current = self.store.get("campaign_product_source", source_id)
        invalid = {
            "source_record_id": source_id, "version": current["version"],
            "product_name": "Produto", "category": "Beleza e cuidados pessoais",
            "destination_url": "https://example.com/MLB-1234",
            "observed_at": "2026-12-15T12:00:00Z",
            "fact": "Conferido", "limitation": "Limitação",
        }
        with self.assertRaisesRegex(ValueError, "domínio oficial"):
            self.studio.verify_campaign_product_source(invalid)
        self.assertEqual(self.store.get("campaign_product_source", source_id)["identity_status"], "UNRESOLVED")

    def test_stale_version_and_duplicate_verification_are_rejected(self):
        imported = self.studio.import_campaign_workbook(self.campaign_workbook())
        source_id = imported["campaign_id"] + "-AMZ01"
        current = self.store.get("campaign_product_source", source_id)
        payload = {
            "source_record_id": source_id, "version": current["version"],
            "product_name": "Produto Amazon confirmado", "category": "Beleza e cuidados pessoais",
            "destination_url": "https://www.amazon.com.br/dp/B0EB33KSD",
            "observed_at": "2026-12-15T12:00:00Z",
            "fact": "Título e ASIN conferidos no anúncio.",
            "limitation": "Preço e comissão permanecem UNKNOWN.",
        }
        self.studio.verify_campaign_product_source(payload)
        with self.assertRaisesRegex(ValueError, "Registro mudou"):
            self.studio.verify_campaign_product_source(payload)


    def test_idempotent_source_reimport_preserves_verified_identity_revision(self):
        imported = self.studio.import_campaign_workbook(self.campaign_workbook())
        source_id = imported["campaign_id"] + "-ML01"
        current = self.store.get("campaign_product_source", source_id)
        self.studio.verify_campaign_product_source({
            "source_record_id": source_id, "version": current["version"],
            "product_name": "Produto confirmado", "category": "Beleza e cuidados pessoais",
            "destination_url": "https://produto.mercadolivre.com.br/MLB-1234567890-produto",
            "observed_at": "2026-12-15T12:00:00Z",
            "fact": "Título conferido no anúncio.", "limitation": "Preço não conferido.",
        })
        verified = self.store.get("campaign_product_source", source_id)
        repeated = self.studio.import_campaign_workbook(self.campaign_workbook())
        after = self.store.get("campaign_product_source", source_id)
        self.assertTrue(repeated["idempotent"])
        self.assertEqual(after, verified)
        self.assertEqual(after["identity_status"], "VERIFIED")
        self.assertIsNone(after["product_name"])
        self.assertEqual(after["category_raw"], "Beleza (confirmar)")
        self.assertEqual(after["verified_product_name"], "Produto confirmado")
        self.assertEqual(len(self.store.history("campaign_product_source", source_id)), 2)


    def test_candidate_creation_requires_verified_identity_and_stays_unapproved(self):
        imported = self.studio.import_campaign_workbook(self.campaign_workbook())
        source_id = imported["campaign_id"] + "-ML01"
        current = self.store.get("campaign_product_source", source_id)
        with self.assertRaisesRegex(ValueError, "Verifique a identidade"):
            self.studio.create_candidate_from_campaign_source({
                "source_record_id": source_id, "version": current["version"],
                "audience": "Público confirmado",
            })
        self.studio.verify_campaign_product_source({
            "source_record_id": source_id, "version": current["version"],
            "product_name": "Produto confirmado", "category": "Beleza e cuidados pessoais",
            "destination_url": "https://produto.mercadolivre.com.br/MLB-1234567890-produto",
            "observed_at": "2026-12-15T12:00:00Z",
            "fact": "Título conferido na página do anúncio.",
            "limitation": "Preço, vendedor e comissão não foram confirmados.",
        })
        verified = self.store.get("campaign_product_source", source_id)
        result = self.studio.create_candidate_from_campaign_source({
            "source_record_id": source_id, "version": verified["version"],
            "audience": "Mulheres — público definido para o piloto",
        })
        product = self.store.get("product", result["product_id"])
        saved_source = self.store.get("campaign_product_source", source_id)
        self.assertEqual(result["product_status"], "candidate")
        self.assertFalse(result["approved"])
        self.assertFalse(result["offer_created"])
        self.assertEqual(product["status"], "candidate")
        self.assertEqual(product["name"], "Produto confirmado")
        self.assertEqual(product["evidence"][0]["url"], verified["destination_url"])
        self.assertEqual(saved_source["catalog_product_id"], product["id"])
        self.assertFalse(saved_source["promotion_blocked"])
        self.assertEqual(self.store.list("offer"), [])
