"""Read-only Product Intelligence view over the existing catalog and offers."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

import streamlit as st

from ..product_intelligence import estimate_gross_commission


def _unknown(value):
    return "UNKNOWN" if value is None or value == "" else value


def _money(value):
    if value is None:
        return "UNKNOWN"
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            return "UNKNOWN"
    except (InvalidOperation, TypeError, ValueError):
        return "UNKNOWN"
    return f"R$ {amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_product_intelligence(studio) -> None:
    st.markdown(
        '<section class="ics-hero"><div class="ics-kicker">ICS · PRODUCT INTELLIGENCE</div>'
        '<h1>Inteligência de Produto</h1><p>Visão consolidada de evidências, condições comerciais e lacunas por produto e oferta.</p></section>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Leitura somente. Não altera commercial-v1, não aprova produtos e não inicia pesquisa externa."
    )
    products = sorted(studio.store.list("product"), key=lambda item: item["id"])
    offers = sorted(studio.store.list("offer"), key=lambda item: item["id"])
    if not products:
        st.info("Catálogo vazio. Cadastre ou importe candidatos na página Produtos.")
        return

    product_by_id = {item["id"]: item for item in products}
    product_id = st.selectbox(
        "Produto", list(product_by_id),
        format_func=lambda key: f'{product_by_id[key].get("name", "Nome UNKNOWN")} · {key}',
        key="pi_product_select",
    )
    product = product_by_id[product_id]
    product_offers = [item for item in offers if item.get("product_id") == product_id]
    st.subheader(product.get("name", "Nome UNKNOWN"))
    st.write(
        f'Catálogo: **{product.get("status", "UNKNOWN")}** · '
        f'Categoria: **{_unknown(product.get("category"))}** · '
        f'Versão: **{product.get("version", "UNKNOWN")}**'
    )
    st.write(
        f'Público: **{_unknown(product.get("audience"))}** · '
        f'Segmento histórico: **{_unknown(product.get("historical_segment"))}**'
    )
    if not product_offers:
        st.warning("Este produto ainda não possui oferta vinculada. Condições comerciais permanecem UNKNOWN.")
        return

    offer_by_id = {item["id"]: item for item in product_offers}
    offer_id = st.selectbox(
        "Oferta / marketplace", list(offer_by_id),
        format_func=lambda key: (
            f'{offer_by_id[key].get("marketplace", "Marketplace UNKNOWN")} · '
            f'{offer_by_id[key].get("external_id", "ID UNKNOWN")} · {key}'
        ),
        key="pi_offer_select",
    )
    offer = offer_by_id[offer_id]
    st.caption(
        f'Oferta {offer_id} · versão {offer.get("version", "UNKNOWN")} · '
        f'rubrica comercial existente: {(offer.get("score") or {}).get("version", "UNKNOWN")}'
    )

    left, right, third = st.columns(3)
    left.metric("Preço observado", _money(offer.get("price")))
    commission = offer.get("commission_percent")
    right.metric("Comissão registrada", "UNKNOWN" if commission is None else f"{commission}%")
    available = offer.get("available")
    third.metric("Disponibilidade", "UNKNOWN" if available is None else "Disponível" if available else "Indisponível")

    if offer.get("price") is not None and commission is not None:
        try:
            estimate = estimate_gross_commission(
                Decimal(str(offer["price"])), Decimal(str(commission))
            )
            st.metric("Comissão bruta condicional por venda elegível", _money(estimate.gross_commission_brl))
            st.caption(
                "Cálculo sobre o preço informado e a taxa registrada. Não é lucro líquido; "
                "depende da elegibilidade e da base efetivamente aprovada pelo programa."
            )
        except (InvalidOperation, TypeError, ValueError):
            st.warning("Preço ou comissão inválidos; estimativa não calculada.")
    else:
        st.info("Estimativa de comissão indisponível: preço e comissão precisam estar registrados.")

    st.subheader("Cobertura de dados e gates")
    evidence = list(product.get("evidence") or []) + list(offer.get("evidence") or [])
    evidence_urls = {item.get("url") for item in evidence if item.get("url")}
    gates = [
        ("Identidade do produto", product.get("name")),
        ("Preço observado", offer.get("price")),
        ("Comissão e fonte", commission if commission is not None and evidence_urls else None),
        ("Elegibilidade no programa", offer.get("eligibility")),
        ("Estoque / disponibilidade", available),
        ("Frete / prazo", offer.get("delivery")),
        ("Devolução / garantia", offer.get("returns_notes")),
        ("Direitos de mídia", product.get("media_rights_notes")),
        ("Conceito de demonstração", product.get("demo_concept")),
        ("Problema principal do cliente", product.get("main_customer_problem")),
        ("Diferenciação", product.get("differentiation")),
    ]
    st.dataframe(
        [{"Campo": label, "Situação": "UNKNOWN" if value is None or value == "" else "Registrado",
          "Valor": _unknown(value)} for label, value in gates],
        width="stretch", hide_index=True,
    )
    if not evidence:
        st.warning("Nenhuma evidência persistida para este produto/oferta.")
    else:
        with st.expander(f"Evidências de origem ({len(evidence)})", expanded=False):
            for index, item in enumerate(evidence, start=1):
                st.markdown(f"**Evidência {index}** · {_unknown(item.get('observed_at'))}")
                st.write(item.get("fact", "Fato UNKNOWN"))
                st.caption(f"Fonte: {item.get('url', 'UNKNOWN')} · Limitação: {item.get('limitation', 'UNKNOWN')}")

    st.subheader("Rubrica comercial existente")
    st.json(offer.get("score") or {"status": "UNKNOWN", "note": "Nenhuma pontuação commercial-v1 registrada."})
    st.caption(
        "Esta etapa não cria uma segunda pontuação nem altera commercial-v1. "
        "Uma rubrica própria de Product Intelligence só será ativada quando seus critérios e pesos forem formalmente definidos."
    )
