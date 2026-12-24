import io
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook

from affiliate_automation.studio.campaign_import import (
    PRODUCT_HEADERS, SCHEDULE_HEADERS, SHEET_NAMES, parse_campaign_workbook,
)
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store


def workbook_bytes(url_overrides=None):
    book = Workbook()
    first = book.active
    first.title = SHEET_NAMES[0]
    first.append(["ICS — CAMPANHA DE AFILIADOS", "15 a 31 de dezembro de 2026 — 17 dias"])
    first.append(["Titular das contas", "Titular"])
    products = book.create_sheet(SHEET_NAMES[1])
    products.append(list(PRODUCT_HEADERS))
    markets = ["Mercado Livre"] * 4 + ["Amazon"] * 2
    hosts = ["https://meli.la/a1", "https://meli.la/a2", "https://meli.la/a3",
             "https://meli.la/a4", "https://link.amazon/B0eb33ksD",
             "https://link.amazon/B09YHpGoX"]
    ids = ["ML01", "ML02", "ML03", "ML04", "AMZ01", "AMZ02"]
    for ident, market, url in zip(ids, markets, hosts):
        url = (url_overrides or {}).get(ident, url)
        products.append([ident, market, url, None, "Beleza (confirmar)", None,
                         None, None, "Pendente identificar anúncio", None])
    products.append(["PESQUISA", "Amazon — ranking",
                     "https://pro.divulgalinks.com.br/amazon-best-sellers/beauty",
                     "Ranking", "Pesquisa", None, None, "DivulgaLinks",
                     "Referência", "Não é link de produto"])
    calendar = book.create_sheet(SHEET_NAMES[2])
    calendar.append(list(SCHEDULE_HEADERS))
    for index in range(17):
        ident = ids[index % 6]
        market = markets[index % 6]
        calendar.append([f"2026-12-{15 + index:02d}", "Tuesday", "pessoa-1",
                         "@pessoa-1", ident, market, "Reel", "12h30",
                         "Conferir anúncio", "Sem link", "Planejado", "Pendente"])
    scripts = book.create_sheet(SHEET_NAMES[3])
    scripts.append(["Formato", "Etapa", "Texto-base copiável", "Personalizar antes de publicar"])
    scripts.append(["Reel", "Abertura", "Texto", "Personalizar"])
    messages = book.create_sheet(SHEET_NAMES[4])
    messages.append(["Pessoa", "Perfil", "Mensagem pronta para copiar"])
    messages.append(["pessoa-1", "@pessoa-1", "Mensagem"])
    results = book.create_sheet(SHEET_NAMES[5])
    results.append(["Data", "Pessoa", "Perfil", "Produto ID", "Marketplace", "Formato",
                    "Link publicado", "Cliques", "Pedidos", "Unidades",
                    "Comissão estimada (R$)", "Observações"])
    for index in range(17):
        results.append([f"2026-12-{15 + index:02d}", "pessoa-1", "@pessoa-1",
                        ids[index % 6], markets[index % 6], "Reel", None, None,
                        None, None, None, None])
    output = io.BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()


class CampaignIntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "campaign.sqlite3")
        self.studio = Studio(self.store)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def test_parse_preserves_six_links_unknowns_and_seventeen_schedule_rows(self):
        parsed = parse_campaign_workbook(workbook_bytes())
        self.assertEqual(len(parsed["products"]), 6)
        self.assertEqual(len(parsed["schedule"]), 17)
        self.assertEqual(parsed["reconciliation"]["product_identity_resolved"], 0)
        self.assertTrue(all(p["identity_status"] == "UNRESOLVED" for p in parsed["products"]))
        self.assertTrue(all(p["catalog_product_id"] is None for p in parsed["products"]))
        self.assertEqual(parsed["products"][0]["original_affiliate_url"], "https://meli.la/a1")
        self.assertIsNone(parsed["products"][0]["product_name"])
        self.assertEqual(
            [(item["source_sheet"], item["source_row"]) for item in parsed["products"]],
            [("Produtos e links", row) for row in range(2, 8)],
        )
        self.assertEqual(
            [(parsed["schedule"][0]["source_sheet"], parsed["schedule"][0]["source_row"]),
             (parsed["schedule"][-1]["source_sheet"], parsed["schedule"][-1]["source_row"])],
            [("Calendário 17 dias", 2), ("Calendário 17 dias", 18)],
        )
        self.assertEqual(len(parsed["references"]), 1)

    def test_parse_preserves_physical_row_numbers_when_blank_rows_exist(self):
        payload = workbook_bytes()
        book = load_workbook(io.BytesIO(payload))
        book["Produtos e links"].insert_rows(4, 1)
        book["Calendário 17 dias"].insert_rows(3, 1)
        output = io.BytesIO()
        book.save(output)
        book.close()

        parsed = parse_campaign_workbook(output.getvalue())
        product_rows = {item["source_id"]: item["source_row"] for item in parsed["products"]}
        self.assertEqual(product_rows["ML01"], 2)
        self.assertEqual(product_rows["ML02"], 3)
        self.assertEqual(product_rows["ML03"], 5)
        self.assertEqual(product_rows["AMZ02"], 8)
        self.assertEqual(parsed["schedule"][0]["source_row"], 2)
        self.assertEqual(parsed["schedule"][1]["source_row"], 4)
        self.assertEqual(parsed["schedule"][-1]["source_row"], 19)
        self.assertEqual(len(parsed["schedule"]), 17)

    def test_affiliate_urls_reject_userinfo_nonstandard_ports_and_fragments(self):
        invalid_urls = (
            "https://user@meli.la/a1",
            "https://user:password@meli.la/a1",
            "https://meli.la:8443/a1",
            "https://meli.la:not-a-port/a1",
            "https://meli.la/a1#unexpected-fragment",
            "https://meli.la/a1 with-space",
            "https://meli.la/a1\\\\evil",
            "https://meli.la/a1?redirect=\\\\evil.example",
            "https://meli.la",
            "http://meli.la/a1",
            "https://evil.example/a1",
            "https://meli.la./a1",
            "https://MELI.LA/a1",
            "https://meli.la:0443/a1",
            "https://meli.la/a1\ttracking",
            "https://meli.la/a1\u00a0tracking",
            "https://meli.la/a1\x7ftracking",
            "https://meli.la/a1\x85tracking",
        )
        for invalid_url in invalid_urls:
            with self.subTest(url=invalid_url):
                with self.assertRaisesRegex(ValueError, "link original inválido"):
                    parse_campaign_workbook(workbook_bytes({"ML01": invalid_url}))

    def test_affiliate_urls_accept_default_https_port(self):
        parsed = parse_campaign_workbook(
            workbook_bytes({"ML01": "https://meli.la:443/a1"})
        )
        self.assertEqual(
            parsed["products"][0]["original_affiliate_url"],
            "https://meli.la:443/a1",
        )

    def test_import_is_idempotent_and_never_promotes_catalog_products(self):
        payload = workbook_bytes()
        first = self.studio.import_campaign_workbook(payload)
        second = self.studio.import_campaign_workbook(payload)
        self.assertEqual(first["campaign_id"], second["campaign_id"])
        self.assertTrue(second["idempotent"])
        self.assertEqual(len(self.store.list("campaign_import")), 1)
        self.assertEqual(len(self.store.list("campaign_product_source")), 6)
        self.assertEqual(len(self.store.list("campaign_schedule_source")), 17)
        first_product = self.store.get("campaign_product_source", first["campaign_id"] + "-ML01")
        last_product = self.store.get("campaign_product_source", first["campaign_id"] + "-AMZ02")
        first_schedule = self.store.get("campaign_schedule_source", first["campaign_id"] + "-S001")
        last_schedule = self.store.get("campaign_schedule_source", first["campaign_id"] + "-S017")
        self.assertEqual((first_product["source_sheet"], first_product["source_row"]), ("Produtos e links", 2))
        self.assertEqual((last_product["source_sheet"], last_product["source_row"]), ("Produtos e links", 7))
        self.assertEqual((first_schedule["source_sheet"], first_schedule["source_row"]), ("Calendário 17 dias", 2))
        self.assertEqual((last_schedule["source_sheet"], last_schedule["source_row"]), ("Calendário 17 dias", 18))
        self.assertEqual(self.store.list("product"), [])
        self.assertEqual(first["catalog_promotions"], 0)

    def test_legacy_campaign_source_records_without_sheet_metadata_remain_idempotent(self):
        payload = workbook_bytes()
        first = self.studio.import_campaign_workbook(payload)
        source_id = first["campaign_id"] + "-ML01"
        source = self.store.get("campaign_product_source", source_id)
        source_body = {k: v for k, v in source.items() if k not in ("id", "version")}
        source_body.pop("source_sheet", None)
        source_body.pop("source_row", None)
        self.store.put("campaign_product_source", source_id, source_body, source["version"])

        schedule_id = first["campaign_id"] + "-S001"
        schedule = self.store.get("campaign_schedule_source", schedule_id)
        schedule_body = {k: v for k, v in schedule.items() if k not in ("id", "version")}
        schedule_body.pop("source_sheet", None)
        self.store.put("campaign_schedule_source", schedule_id, schedule_body, schedule["version"])

        second = self.studio.import_campaign_workbook(payload)
        self.assertTrue(second["idempotent"])
        self.assertEqual(second["campaign_id"], first["campaign_id"])
        self.assertEqual(len(self.store.list("campaign_product_source")), 6)
        self.assertEqual(len(self.store.list("campaign_schedule_source")), 17)

    def test_conflicting_existing_source_row_metadata_blocks_reimport(self):
        payload = workbook_bytes()
        first = self.studio.import_campaign_workbook(payload)
        source_id = first["campaign_id"] + "-ML01"
        source = self.store.get("campaign_product_source", source_id)
        body = {k: v for k, v in source.items() if k not in ("id", "version")}
        body["source_row"] = 99
        self.store.put("campaign_product_source", source_id, body, source["version"])
        with self.assertRaisesRegex(ValueError, "Proveniência da linha"):
            self.studio.import_campaign_workbook(payload)

    def test_source_identity_verification_is_manual_official_and_non_promoting(self):
        payload = workbook_bytes()
        imported = self.studio.import_campaign_workbook(payload)
        source_id = imported["campaign_id"] + "-ML01"
        source = self.store.get("campaign_product_source", source_id)

        invalid = {
            "source_record_id": source_id, "version": source["version"],
            "product_name": "Organizador de maquiagem",
            "category": "Beleza e cuidados pessoais",
            "destination_url": "https://marketplace.example.invalid/p/MLB123456",
            "observed_at": "2026-12-17T12:00:00Z",
            "fact": "Identidade observada em uma página não oficial.",
            "limitation": "A fonte não pertence ao marketplace oficial.",
        }
        naive_timestamp = invalid | {
            "destination_url": "https://www.mercadolivre.com.br/p/MLB123456",
            "observed_at": "2026-12-17T12:00:00",
        }
        with self.assertRaisesRegex(ValueError, "fuso horário explícito"):
            self.studio.verify_campaign_product_source(naive_timestamp)
        with self.assertRaisesRegex(ValueError, "URL direta do anúncio"):
            self.studio.verify_campaign_product_source(invalid)
        unchanged = self.store.get("campaign_product_source", source_id)
        self.assertEqual(unchanged["identity_status"], "UNRESOLVED")
        self.assertEqual(self.store.list("product"), [])
        self.assertEqual(self.store.list("offer"), [])

        verified = self.studio.verify_campaign_product_source(invalid | {
            "destination_url": "https://www.mercadolivre.com.br/p/MLB123456",
            "fact": "Página direta do anúncio identificada manualmente.",
            "limitation": "Preço, vendedor, comissão, elegibilidade e direitos ainda não foram verificados.",
        })
        self.assertEqual(verified["identity_status"], "VERIFIED")
        self.assertFalse(verified["catalog_product_created"])
        self.assertTrue(verified["promotion_blocked"])
        saved = self.store.get("campaign_product_source", source_id)
        self.assertEqual(saved["original_affiliate_url"], "https://meli.la/a1")
        self.assertEqual(
            saved["identity_verification"]["destination_url"],
            "https://www.mercadolivre.com.br/p/MLB123456",
        )
        self.assertEqual(self.store.list("product"), [])
        self.assertEqual(self.store.list("offer"), [])

        with self.assertRaisesRegex(ValueError, "já verificada"):
            self.studio.verify_campaign_product_source({
                **invalid,
                "version": saved["version"],
                "destination_url": "https://www.mercadolivre.com.br/p/MLB999999",
            })

    def test_candidate_creation_requires_verified_source_and_preserves_provenance(self):
        payload = workbook_bytes()
        imported = self.studio.import_campaign_workbook(payload)
        source_id = imported["campaign_id"] + "-ML01"
        source = self.store.get("campaign_product_source", source_id)
        with self.assertRaisesRegex(ValueError, "Verifique a identidade"):
            self.studio.create_candidate_from_campaign_source({
                "source_record_id": source_id, "version": source["version"],
                "audience": "Pessoas que procuram organização para maquiagem",
            })
        self.assertEqual(self.store.list("product"), [])

        self.studio.verify_campaign_product_source({
            "source_record_id": source_id, "version": source["version"],
            "product_name": "Organizador de maquiagem",
            "category": "Beleza e cuidados pessoais",
            "destination_url": "https://www.mercadolivre.com.br/p/MLB123456",
            "observed_at": "2026-12-17T12:00:00Z",
            "fact": "A página direta do anúncio identifica o produto como organizador de maquiagem.",
            "limitation": "A identidade foi verificada; preço, estoque, vendedor, comissão e direitos ainda precisam de evidência própria.",
        })
        verified_source = self.store.get("campaign_product_source", source_id)
        created = self.studio.create_candidate_from_campaign_source({
            "source_record_id": source_id, "version": verified_source["version"],
            "audience": "Pessoas que procuram organização para maquiagem",
        })
        self.assertEqual(created["product_status"], "candidate")
        self.assertFalse(created["approved"])
        self.assertFalse(created["offer_created"])
        self.assertEqual(len(self.store.list("product")), 1)
        self.assertEqual(self.store.list("offer"), [])

        product = self.store.get("product", created["product_id"])
        self.assertEqual(product["name"], "Organizador de maquiagem")
        self.assertEqual(product["status"], "candidate")
        self.assertEqual(len(product["evidence"]), 1)
        self.assertEqual(
            product["evidence"][0]["url"],
            "https://www.mercadolivre.com.br/p/MLB123456",
        )
        self.assertEqual(
            product["evidence"][0]["fact"],
            "A página direta do anúncio identifica o produto como organizador de maquiagem.",
        )
        self.assertEqual(
            product["evidence"][0]["limitation"],
            "A identidade foi verificada; preço, estoque, vendedor, comissão e direitos ainda precisam de evidência própria.",
        )

        reconciled = self.store.get("campaign_product_source", source_id)
        self.assertEqual(reconciled["catalog_product_id"], created["product_id"])
        self.assertFalse(reconciled["promotion_blocked"])
        self.assertTrue(reconciled["catalog_candidate_created"])

        repeated = self.studio.import_campaign_workbook(payload)
        self.assertTrue(repeated["idempotent"])
        self.assertEqual(len(self.store.list("campaign_product_source")), 6)
        self.assertEqual(len(self.store.list("campaign_schedule_source")), 17)
        self.assertEqual(len(self.store.list("product")), 1)
        self.assertEqual(self.store.list("offer"), [])

    def test_tampered_source_revision_blocks_reimport_without_more_records(self):
        payload = workbook_bytes()
        first = self.studio.import_campaign_workbook(payload)
        key = first["campaign_id"] + "-ML01"
        existing = self.store.get("campaign_product_source", key)
        body = {k: v for k, v in existing.items() if k not in ("id", "version")}
        body["source_notes"] = "Tampered"
        self.store.put("campaign_product_source", key, body, existing["version"])
        with self.assertRaisesRegex(ValueError, "conflitante"):
            self.studio.import_campaign_workbook(payload)
        self.assertEqual(len(self.store.list("campaign_product_source")), 6)
        self.assertEqual(self.store.list("product"), [])

    def test_wrong_sheet_contract_is_rejected(self):
        book = Workbook()
        book.active.title = "Wrong"
        output = io.BytesIO()
        book.save(output)
        book.close()
        with self.assertRaises(ValueError):
            parse_campaign_workbook(output.getvalue())

    def test_formula_cells_are_rejected(self):
        book = Workbook()
        first = book.active
        first.title = SHEET_NAMES[0]
        first.append(["ICS — CAMPANHA DE AFILIADOS", "15 a 31 de dezembro de 2026 — 17 dias"])
        first.append(["Titular das contas", "Titular"])
        products = book.create_sheet(SHEET_NAMES[1])
        products.append(list(PRODUCT_HEADERS))
        products.append(["ML01", "Mercado Livre", "https://meli.la/a1", "=1+1",
                         "Beleza", "", "", "", "", ""])
        for name in SHEET_NAMES[2:]:
            sheet = book.create_sheet(name)
            if name == SHEET_NAMES[2]:
                sheet.append(list(SCHEDULE_HEADERS))
        output = io.BytesIO()
        book.save(output)
        book.close()
        with self.assertRaises(ValueError):
            parse_campaign_workbook(output.getvalue())


if __name__ == "__main__":
    unittest.main()
