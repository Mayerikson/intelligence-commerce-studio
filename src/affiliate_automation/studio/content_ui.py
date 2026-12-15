"""Local, human-reviewed Content Engine workflow for the ICS Streamlit app."""
from __future__ import annotations

import streamlit as st

from .service import CHANNELS, Studio


def _run(label: str, operation) -> None:
    try:
        operation()
    except Exception as exc:
        st.error(f"{label}: {str(exc)[:400]}")
        return
    st.success(label)
    st.rerun()


def render_content(studio: Studio) -> None:
    st.markdown(
        '<section class="ics-hero"><div class="ics-kicker">ICS · CONTENT ENGINE</div>'
        '<h1>Conteúdo</h1><p>Rascunhos rastreáveis, revisão humana e aprovação vinculada à versão do produto e da oferta.</p></section>',
        unsafe_allow_html=True,
    )
    st.caption(
        "A geração é local e determinística por padrão. IA, publicação e envio externo permanecem desligados nesta interface."
    )

    products = studio.store.list("product")
    offers = studio.store.list("offer")
    if not products:
        st.info("Cadastre ou importe um produto antes de preparar conteúdo.")
        return

    product_by_id = {item["id"]: item for item in products}
    product_ids = sorted(product_by_id)
    product_id = st.selectbox(
        "Produto", product_ids,
        format_func=lambda key: f'{product_by_id[key]["name"]} · {key}',
        key="content_product_select",
    )
    product_offers = sorted(
        (item for item in offers if item.get("product_id") == product_id),
        key=lambda item: item["id"],
    )
    if not product_offers:
        st.warning("Este produto ainda não possui oferta cadastrada. Cadastre a oferta antes de gerar conteúdo.")
    else:
        offer_by_id = {item["id"]: item for item in product_offers}
        offer_id = st.selectbox(
            "Oferta / anúncio", list(offer_by_id),
            format_func=lambda key: (
                f'{offer_by_id[key]["marketplace"]} · {offer_by_id[key]["external_id"]} · '
                f'preço {"UNKNOWN" if offer_by_id[key].get("price") is None else offer_by_id[key]["price"]}'
            ),
            key="content_offer_select",
        )
        with st.form("content_generate_form"):
            channels = st.multiselect(
                "Canais para preparar", options=list(CHANNELS),
                default=["Instagram", "Facebook"], key="content_generate_channels",
            )
            submitted = st.form_submit_button("Gerar rascunho revisável", type="primary")
        if submitted:
            if not channels:
                st.error("Selecione ao menos um canal.")
            else:
                _run(
                    "Rascunho criado; nenhuma publicação foi realizada.",
                    lambda: studio.generate({
                        "product_id": product_id,
                        "offer_id": offer_id,
                        "channels": channels,
                        "use_ai": False,
                    }),
                )

    st.divider()
    st.subheader("Rascunhos e revisão humana")
    contents = sorted(
        studio.store.list("content"),
        key=lambda item: (item.get("at", ""), item["id"]),
        reverse=True,
    )
    if not contents:
        st.info("Nenhum rascunho criado.")
        return

    for content in contents:
        product = product_by_id.get(content.get("product_id"), {})
        title = product.get("name", content.get("product_id", "Produto"))
        approval = content.get("approval")
        with st.expander(
            f'{title} · {content["id"]} · v{content["version"]} · '
            f'{"APROVADO" if approval else "PENDENTE DE REVISÃO"}',
            expanded=False,
        ):
            st.write(
                f'Produto: {content["product_id"]} · Oferta: {content["offer_id"]} · '
                f'Origem: {content.get("source", "UNKNOWN")}'
            )
            if content.get("ai_limitation"):
                st.warning(content["ai_limitation"])
            if approval:
                st.success(
                    f'Aprovação registrada em {approval.get("at", "UNKNOWN")} · '
                    f'hash {approval.get("hash", "UNKNOWN")}'
                )
            for channel, variant in content.get("channels", {}).items():
                st.markdown(f"**{channel}**")
                if variant.get("blocked"):
                    st.warning("Canal bloqueado pelas regras atuais para esta oferta.")
                    continue
                st.caption(variant.get("adaptation", ""))
                st.write("**Título**")
                st.write(variant.get("title", ""))
                st.write("**Roteiro**")
                st.text(variant.get("script", ""))
                st.write("**Legenda**")
                st.write(variant.get("caption", ""))
                st.write("**CTA e divulgação**")
                st.write(variant.get("cta", ""))
                st.write(variant.get("disclosure", ""))
                st.write("**Direção visual**")
                st.write(variant.get("visual", ""))

                with st.form(f'content_edit_{content["id"]}_{channel}'):
                    title_value = st.text_input("Título", value=variant.get("title", ""))
                    script_value = st.text_area("Roteiro", value=variant.get("script", ""), height=180)
                    caption_value = st.text_area("Legenda", value=variant.get("caption", ""), height=100)
                    cta_value = st.text_input("Chamada para ação", value=variant.get("cta", ""))
                    visual_value = st.text_area("Direção visual / direitos de mídia", value=variant.get("visual", ""))
                    disclosure_value = st.text_area("Divulgação publicitária", value=variant.get("disclosure", ""))
                    edit = st.form_submit_button(f"Salvar revisão · {channel}")
                if edit:
                    changes = {
                        "title": title_value,
                        "script": script_value,
                        "caption": caption_value,
                        "cta": cta_value,
                        "visual": visual_value,
                        "disclosure": disclosure_value,
                    }
                    _run(
                        "Revisão salva; a aprovação anterior foi invalidada.",
                        lambda c=content, ch=channel, fields=changes: studio.edit_content({
                            "id": c["id"], "version": c["version"],
                            "channel": ch, "changes": fields,
                        }),
                    )

            try:
                studio.validate_content(content)
                validation_error = None
            except (KeyError, ValueError) as exc:
                validation_error = str(exc)
            if approval:
                st.caption("A aprovação está registrada na revisão atual. Qualquer edição material exige nova aprovação.")
            elif validation_error:
                st.warning(f"Aprovação indisponível: {validation_error}")
            else:
                with st.form(f'content_approve_{content["id"]}'):
                    st.caption("Confirme cada verificação antes de aprovar esta versão.")
                    claims_checked = st.checkbox("Conferi todas as alegações com as evidências")
                    rights_checked = st.checkbox("Tenho direito de uso de todas as imagens, vídeos e áudios")
                    disclosure_checked = st.checkbox("A divulgação de publicidade / afiliado está correta")
                    link_checked = st.checkbox("Conferi o link, destino e canal autorizado")
                    rights_note = st.text_area("Registro de direitos, fontes e observações", max_chars=2000)
                    approve = st.form_submit_button("Aprovar versão atual")
                if approve:
                    _run(
                        "Conteúdo aprovado para compor uma campanha manual.",
                        lambda c=content: studio.approve_content({
                            "id": c["id"], "version": c["version"],
                            "claims_checked": claims_checked,
                            "rights_checked": rights_checked,
                            "disclosure_checked": disclosure_checked,
                            "link_checked": link_checked,
                            "rights_note": rights_note,
                        }),
                    )
