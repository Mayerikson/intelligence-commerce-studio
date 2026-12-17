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
                    "Rascunho legado criado; nenhuma publicação foi realizada.",
                    lambda: studio.generate({
                        "product_id": product_id,
                        "offer_id": offer_id,
                        "channels": channels,
                        "use_ai": False,
                    }),
                )

        st.subheader("Content Engine · roteiro comercial fundamentado")
        st.caption(
            "Gera um pacote por canal a partir de uma oferta atual, Product Intelligence em SHORTLIST, "
            "produto aprovado e evidências persistidas. A geração é local; não chama IA nem publica."
        )
        with st.form("content_engine_package_form"):
            audience = st.text_input(
                "Público-alvo", value=product_by_id[product_id].get("audience") or ""
            )
            problem = st.text_area("Necessidade / problema do público", max_chars=1000)
            objective = st.text_input(
                "Objetivo comercial do roteiro",
                value="Apresentar informações verificáveis para apoiar uma decisão consciente",
                max_chars=500,
            )
            engine_channel = st.selectbox(
                "Canal do roteiro", options=list(CHANNELS), key="content_engine_channel"
            )
            duration = st.slider(
                "Duração estimada (segundos)", min_value=10, max_value=180,
                value=30, step=5, key="content_engine_duration",
            )
            generate_package = st.form_submit_button(
                "Gerar roteiro com evidências", type="primary"
            )
        if generate_package:
            try:
                saved = studio.generate_content_package({
                    "product_id": product_id,
                    "product_version": product_by_id[product_id]["version"],
                    "offer_id": offer_id,
                    "offer_version": offer_by_id[offer_id]["version"],
                    "audience": audience,
                    "problem": problem,
                    "objective": objective,
                    "channel": engine_channel,
                    "duration_seconds": duration,
                })
            except Exception as exc:
                st.error(f"Content Engine: {str(exc)[:400]}")
            else:
                st.success(
                    f"Pacote {saved['id']} criado como DRAFT · hash {saved['content_hash'][:16]}. "
                    "Nenhuma publicação foi realizada."
                )
                st.rerun()

    st.divider()
    st.subheader("Pacotes Content Engine · revisão e aprovação")
    packages = sorted(
        studio.store.list("content_package"),
        key=lambda item: (item.get("created_at", ""), item["id"]),
        reverse=True,
    )
    if not packages:
        st.info("Nenhum pacote Content Engine foi gerado.")
    for record in packages:
        package = record["package"]
        brief = package["brief"]
        with st.expander(
            f'{brief["product_name"]} · {brief["channel"]} · {record["id"]} · '
            f'{record["status"].upper()}',
            expanded=False,
        ):
            st.caption(
                f'Produto {record["product_id"]} v{record["product_version"]} · '
                f'Oferta {record["offer_id"]} v{record["offer_version"]} · '
                f'PI {record["product_intelligence_id"]} · SHA-256 {record["content_hash"]}'
            )
            if package.get("quality_gates"):
                st.warning("Pontos obrigatórios de revisão: " + ", ".join(package["quality_gates"]))
            evaluation = record.get("quality_evaluation") or {}
            if evaluation:
                if evaluation.get("status") == "REVIEWABLE":
                    st.info("Avaliação estrutural: REVIEWABLE · ainda exige revisão humana, conferência factual e direitos de mídia.")
                else:
                    st.error("Avaliação estrutural: BLOCKED · não aprovar nem exportar este pacote.")
                if evaluation.get("checks"):
                    st.markdown("**Verificações estruturais**")
                    for check_name, check_status in evaluation["checks"]:
                        st.write(f"{check_name}: {check_status}")
                if evaluation.get("blockers"):
                    st.error("Bloqueios: " + ", ".join(evaluation["blockers"]))
                if evaluation.get("warnings"):
                    st.warning("Limitações e avisos: " + ", ".join(evaluation["warnings"]))
            st.markdown("**Hooks**")
            for hook in package["hooks"]:
                st.write(f"• {hook}")
            st.markdown("**Roteiro comercial**")
            st.text(package["script"])
            st.markdown("**Plano de cenas**")
            for scene in package["scenes"]:
                st.markdown(f'**Cena {scene["order"]}** — {scene["visual_direction"]}')
                st.write(scene["voice_over"])
                st.caption(scene["on_screen_text"])
            st.markdown("**Legenda, CTA e divulgação**")
            st.write(package["caption"])
            st.write(package["call_to_action"])
            st.write(package["affiliate_disclosure"])
            st.markdown("**Proveniência das alegações**")
            for item in brief["evidence"]:
                st.write(f'{item["evidence_id"]} · {item["fact"]}')
                st.caption(
                    f'{item["source_url"]} · observado: {item["observed_at"]} · '
                    f'limitação: {item["limitation"]}'
                )
            if record.get("approval"):
                st.success(
                    f'Aprovado para exportação manual · destino {record["approval"]["destination"]} · '
                    f'{record["approval"]["at"]}'
                )
            elif record["status"] == "draft":
                with st.form(f'content_engine_approve_{record["id"]}'):
                    st.caption(
                        "A aprovação vincula o hash e o destino desta versão. "
                        "Ela não envia o conteúdo nem autoriza publicação."
                    )
                    claims_checked = st.checkbox("Conferi cada alegação contra as fontes")
                    rights_checked = st.checkbox("Tenho direitos de uso dos ativos de mídia")
                    disclosure_checked = st.checkbox("Conferi a divulgação publicitária/afiliado")
                    destination_checked = st.checkbox("Confirmei o canal e suas regras")
                    rights_note = st.text_area("Registro de direitos e revisão", max_chars=2000)
                    st.markdown("**Rubrica editorial CE-012**")
                    point_of_view = st.text_area("Ponto de vista específico", max_chars=500)
                    original_value = st.text_area("Valor original além da descrição do vendedor", max_chars=1000)
                    editorial_identity = st.text_area("Identidade editorial reconhecível", max_chars=500)
                    series_context = st.text_area("Série/episódio ou justificativa para conteúdo avulso", max_chars=500)
                    demonstration_basis = st.selectbox(
                        "Base de demonstração",
                        options=("source_only", "no_product_demo", "owner_tested"),
                        format_func=lambda value: {
                            "source_only": "Somente fontes documentais",
                            "no_product_demo": "Sem demonstração do produto",
                            "owner_tested": "Teste próprio documentado",
                        }[value],
                    )
                    demonstration_note = st.text_area(
                        "Demonstração, prova e limitações", max_chars=1200
                    )
                    demonstration_reference = st.text_input(
                        "Referência do registro de teste próprio (se aplicável)", max_chars=500
                    )
                    pov_checked = st.checkbox("Ponto de vista específico, não anúncio genérico")
                    original_checked = st.checkbox("Há valor útil original além do anúncio")
                    identity_checked = st.checkbox("Identidade editorial consistente")
                    series_checked = st.checkbox("Série ou conteúdo avulso está contextualizado")
                    proportionality_checked = st.checkbox("A prova é proporcional às alegações")
                    no_experience_checked = st.checkbox("Não há experiência ou teste pessoal inventado")
                    no_social_proof_checked = st.checkbox("Não há depoimentos ou engajamento fabricados")
                    no_template_checked = st.checkbox("Não é repetição em massa de template sem valor")
                    approve_package = st.form_submit_button("Aprovar para exportação manual")
                if approve_package:
                    _run(
                        "Pacote aprovado para exportação manual; nada foi publicado.",
                        lambda item=record: studio.approve_content_package({
                            "id": item["id"], "version": item["version"],
                            "destination": brief["channel"],
                            "claims_checked": claims_checked,
                            "rights_checked": rights_checked,
                            "disclosure_checked": disclosure_checked,
                            "destination_checked": destination_checked,
                            "rights_note": rights_note,
                            "editorial_review": {
                                "point_of_view": point_of_view,
                                "original_value": original_value,
                                "editorial_identity": editorial_identity,
                                "series_context": series_context,
                                "demonstration_basis": demonstration_basis,
                                "demonstration_note": demonstration_note,
                                "demonstration_reference": demonstration_reference or None,
                                "point_of_view_checked": pov_checked,
                                "original_value_checked": original_checked,
                                "editorial_identity_checked": identity_checked,
                                "series_context_checked": series_checked,
                                "claim_proportionality_checked": proportionality_checked,
                                "no_fabricated_experience_checked": no_experience_checked,
                                "no_fabricated_social_proof_checked": no_social_proof_checked,
                                "no_mass_template_checked": no_template_checked,
                            },
                        }),
                    )

            if record.get("approval"):
                st.markdown("**Preparação da narração · sem síntese de áudio**")
                st.caption(
                    "Prepara somente o texto exato das falas, vinculado ao hash e destino aprovados. "
                    "Nenhuma voz é selecionada e nenhum áudio ou chamada externa é gerado."
                )
                with st.form(f'narration_preflight_{record["id"]}'):
                    prepare_narration = st.form_submit_button(
                        "Preparar texto para narração (sem gerar áudio)"
                    )
                if prepare_narration:
                    _run(
                        "Preparação de narração registrada; provider não selecionado e áudio não gerado.",
                        lambda item=record, channel=brief["channel"]: studio.prepare_narration_request({
                            "id": item["id"],
                            "version": item["version"],
                            "destination": channel,
                        }),
                    )
                requests = [
                    item for item in studio.store.list("narration_request")
                    if item.get("content_package_id") == record["id"]
                ]
                for narration_request in requests:
                    try:
                        current_request = studio.checked_narration_request(narration_request["id"])
                    except ValueError as exc:
                        st.warning(
                            f'Preparação {narration_request["id"]} inválida/desatualizada: {str(exc)[:250]}'
                        )
                    else:
                        st.success(
                            f'Preparação {current_request["id"]} válida · '
                            f'{current_request["scene_count"]} cenas · '
                            f'texto SHA-256 {current_request["voice_over_sha256"]}'
                        )
                        st.caption(
                            "Estado: PREPARED_PROVIDER_UNSELECTED · NOT_GENERATED · "
                            f'Destino: {current_request["destination"]}'
                        )
                        st.text(current_request["voice_over_text"])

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
