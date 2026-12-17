"""Non-destructive intake for the original ICS affiliate campaign workbook.

This adapter preserves source records and conflicting schedules as campaign
artifacts. It never promotes unresolved campaign links into the product catalog.
"""
from __future__ import annotations

import hashlib
import io
from zipfile import BadZipFile
from urllib.parse import urlparse

MAX_BYTES = 2_000_000
SHEET_NAMES = (
    "Comece aqui", "Produtos e links", "Calendário 17 dias",
    "Roteiros e textos", "Mensagens WhatsApp", "Resultados",
)
PRODUCT_HEADERS = (
    "ID", "Marketplace", "Link fornecido", "Nome do produto (preencher)",
    "Categoria", "Preço conferido (R$)", "Comissão (%)", "Vendedor/loja",
    "Status", "Observações",
)
SCHEDULE_HEADERS = (
    "Data", "Dia", "Responsável principal", "Perfil", "Produto ID",
    "Marketplace", "Formato", "Horário teste", "Tarefa principal",
    "Ação das outras duas", "Status", "Link conferido?",
)


def _text(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("O workbook original deve conter somente texto nas abas de campanha.")
    return value.strip()


def _records(sheet, expected_headers, label, *, with_provenance=False):
    rows = sheet.iter_rows(values_only=False)
    header = next(rows, None)
    if header is None or tuple(_text(c.value) for c in header) != expected_headers:
        raise ValueError(f"Aba {label}: cabeçalho incompatível com o workbook ICS original.")
    output = []
    for number, cells in enumerate(rows, start=2):
        values = [c.value for c in cells]
        if all(v is None for v in values):
            continue
        if len(values) != len(expected_headers):
            raise ValueError(f"Aba {label}, linha {number}: quantidade de colunas inválida.")
        if any(c.data_type == "f" for c in cells):
            raise ValueError(f"Aba {label}, linha {number}: fórmulas não são permitidas.")
        record = {key: _text(value) for key, value in zip(expected_headers, values)}
        if with_provenance:
            record.update(source_sheet=label, source_row=number)
        output.append(record)
    return output


def parse_campaign_workbook(payload: bytes) -> dict:
    if not isinstance(payload, bytes) or not payload or len(payload) > MAX_BYTES:
        raise ValueError("Arquivo XLSX vazio, inválido ou maior que 2 MB.")
    try:
        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
    except ImportError as exc:
        raise RuntimeError("Instale o extra de planilhas do ICS para importar campanhas.") from exc

    book = None
    try:
        book = load_workbook(io.BytesIO(payload), read_only=True, data_only=False)
        if tuple(book.sheetnames) != SHEET_NAMES:
            raise ValueError("O arquivo não corresponde às seis abas do workbook ICS original.")
        intro = _records(book["Comece aqui"], ("ICS — CAMPANHA DE AFILIADOS", "15 a 31 de dezembro de 2026 — 17 dias"), "Comece aqui")
        # The first sheet is a key/value instruction sheet, not a table header.
        intro = []
        for row in book["Comece aqui"].iter_rows(values_only=True):
            if not row or all(value is None for value in row):
                continue
            if len(row) != 2 or any(not isinstance(value, str) for value in row):
                raise ValueError("Aba Comece aqui: estrutura de instruções inválida.")
            intro.append({"label": row[0].strip(), "value": row[1].strip()})

        products = _records(
            book["Produtos e links"], PRODUCT_HEADERS, "Produtos e links",
            with_provenance=True,
        )
        schedule = _records(
            book["Calendário 17 dias"], SCHEDULE_HEADERS, "Calendário 17 dias",
            with_provenance=True,
        )
        scripts = _records(book["Roteiros e textos"], (
            "Formato", "Etapa", "Texto-base copiável", "Personalizar antes de publicar"), "Roteiros e textos")
        messages = _records(book["Mensagens WhatsApp"], (
            "Pessoa", "Perfil", "Mensagem pronta para copiar"), "Mensagens WhatsApp")
        results = _records(book["Resultados"], (
            "Data", "Pessoa", "Perfil", "Produto ID", "Marketplace", "Formato",
            "Link publicado", "Cliques", "Pedidos", "Unidades",
            "Comissão estimada (R$)", "Observações"), "Resultados")

        affiliate_products = []
        references = []
        seen_ids = set()
        for row in products:
            if row["ID"] == "PESQUISA":
                references.append({
                    key: value for key, value in row.items()
                    if key not in ("source_sheet", "source_row")
                })
                continue
            source_row = row["source_row"]
            ident = row["ID"]
            if not ident or ident in seen_ids:
                raise ValueError("Aba Produtos e links: ID vazio ou duplicado.")
            seen_ids.add(ident)
            marketplace = row["Marketplace"]
            try:
                parsed = urlparse(row["Link fornecido"])
                hostname = parsed.hostname
                port = parsed.port
                expected_host = (
                    "meli.la" if marketplace == "Mercado Livre"
                    else "link.amazon" if marketplace == "Amazon"
                    else None
                )
                allowed_host = expected_host is not None and hostname == expected_host
                canonical_authority = expected_host is not None and parsed.netloc in (
                    expected_host, f"{expected_host}:443"
                )
                valid_url = (
                    parsed.scheme == "https"
                    and bool(hostname)
                    and bool(parsed.path) and parsed.path.startswith("/")
                    and allowed_host
                    and canonical_authority
                    and parsed.username is None
                    and parsed.password is None
                    and port in (None, 443)
                    and not parsed.fragment
                    and not any(char.isspace() or ord(char) < 32 or 127 <= ord(char) <= 159 or ord(char) == 92 for char in row["Link fornecido"])
                )
            except ValueError:
                valid_url = False
            if not valid_url:
                raise ValueError(f"{ident}: link original inválido para o marketplace declarado.")
            affiliate_products.append({
                "source_id": ident,
                "marketplace": marketplace,
                "original_affiliate_url": row["Link fornecido"],
                "product_name": row["Nome do produto (preencher)"] or None,
                "category_raw": row["Categoria"] or None,
                "price_brl": row["Preço conferido (R$)"] or None,
                "commission_percent": row["Comissão (%)"] or None,
                "seller": row["Vendedor/loja"] or None,
                "source_status": row["Status"] or None,
                "source_notes": row["Observações"] or None,
                "source_sheet": "Produtos e links",
                "source_row": source_row,
                "identity_status": "UNRESOLVED",
                "catalog_product_id": None,
                "promotion_blocked": True,
            })
        if len(affiliate_products) != 6:
            raise ValueError("O workbook original deve conter os seis links de afiliado selecionados.")
        valid_ids = {p["source_id"] for p in affiliate_products}
        if any(row["Produto ID"] not in valid_ids for row in schedule + results):
            raise ValueError("Calendário/resultados contém ID de produto sem registro na aba Produtos e links.")
        if len(schedule) != 17:
            raise ValueError("O calendário original deve conter 17 linhas; nenhuma linha será descartada.")

        return {
            "source_filename": "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx",
            "source_sha256": hashlib.sha256(payload).hexdigest(),
            "source_size_bytes": len(payload),
            "source_schema": "ics-affiliate-campaign-workbook-v1",
            "intro": intro,
            "products": affiliate_products,
            "references": references,
            "schedule": schedule,
            "scripts": scripts,
            "partner_messages": messages,
            "result_template": results,
            "reconciliation": {
                "campaign_window": "2026-12-15/2026-12-31",
                "schedule_rows": len(schedule),
                "selected_affiliate_links": len(affiliate_products),
                "product_identity_resolved": 0,
                "catalog_promotions": 0,
                "missing_product_names": sum(p["product_name"] is None for p in affiliate_products),
                "missing_prices": sum(p["price_brl"] is None for p in affiliate_products),
                "missing_commissions": sum(p["commission_percent"] is None for p in affiliate_products),
            },
        }
    except (BadZipFile, InvalidFileException, OSError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Arquivo XLSX inválido ou corrompido.") from exc
    finally:
        if book is not None:
            book.close()
