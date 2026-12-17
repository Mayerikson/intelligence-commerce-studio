"""Local Voice Intelligence operator page. No provider calls or audio uploads."""
from __future__ import annotations

import json
import streamlit as st

from .voice_governance import VoiceRegistry, SCORES, PROVIDERS


def render_voice_intelligence(studio) -> None:
    registry = VoiceRegistry(studio.store)
    st.title("Voice Intelligence")
    st.caption("Cadastro, avaliação e governança. Esta tela não gera áudio, não chama provedores e não publica campanhas.")
    st.info("Perfis novos começam como candidatos. Aprovação exige avaliação humana, direitos documentados e, para provedores remotos, aceite específico do tratamento de dados.")

    profiles = registry.list()
    columns = st.columns(4)
    columns[0].metric("Perfis", len(profiles))
    columns[1].metric("Candidatos", sum(p["status"] == "candidate" for p in profiles))
    columns[2].metric("Aprovados", sum(p["status"] == "approved" for p in profiles))
    columns[3].metric("Ativos", sum(p["status"] == "active" for p in profiles))

    with st.expander("Cadastrar perfil de voz", expanded=not profiles):
        with st.form("voice_profile_register"):
            profile_id = st.text_input("ID do perfil", max_chars=80)
            provider = st.selectbox("Provedor", sorted(PROVIDERS))
            model = st.text_input("Modelo", max_chars=160)
            voice_id = st.text_input("Voice ID / nome da voz", max_chars=160)
            language = st.text_input("Idioma", value="pt-BR", max_chars=32)
            role = st.text_input("Função editorial", placeholder="Ex.: apresentadora premium")
            config_raw = st.text_area("Configuração não secreta (JSON)", value="{}")
            notes = st.text_area("Observações", max_chars=2000)
            submitted = st.form_submit_button("Cadastrar como candidato")
        if submitted:
            try:
                config = json.loads(config_raw)
                if not isinstance(config, dict):
                    raise ValueError("A configuração deve ser um objeto JSON.")
                result = registry.register({
                    "id": profile_id, "provider_id": provider, "model_id": model,
                    "voice_id": voice_id, "language": language,
                    "intended_role": role, "configuration": config, "notes": notes,
                })
                st.success(f"Perfil {result['id']} cadastrado como candidato.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])

    if not profiles:
        st.warning("Nenhum perfil cadastrado. Nenhuma voz está aprovada ou ativa.")
        return

    st.subheader("Perfis registrados")
    st.dataframe([{
        "ID": p["id"], "Provedor": p["provider_id"], "Modelo": p["model_id"],
        "Voice ID": p["voice_id"], "Idioma": p["language"],
        "Função": p["intended_role"], "Estado": p["status"],
    } for p in profiles], use_container_width=True, hide_index=True)

    selected_id = st.selectbox("Perfil para revisão", [p["id"] for p in profiles], key="voice_selected_profile")
    profile = registry.checked(selected_id)
    st.markdown(f"**Estado:** {profile['status']} · **Provedor:** {profile['provider_id']} · **Modelo:** {profile['model_id']}")
    st.caption("A configuração é metadado. Chaves, tokens e credenciais não são aceitos nem exibidos.")

    with st.expander("Registrar avaliação auditiva humana"):
        st.caption("Avalie uma amostra ouvida pelo revisor. Os hashes vinculam a avaliação ao áudio e ao texto exatos; a interface não recebe nem envia o áudio.")
        with st.form("voice_evaluation"):
            reviewer = st.text_input("Revisor")
            sample_hash = st.text_input("SHA-256 da amostra", max_chars=64)
            text_hash = st.text_input("SHA-256 do texto", max_chars=64)
            scores = {key: st.slider(key.replace("_", " ").title(), 1, 5, 3, key=f"voice_score_{key}") for key in SCORES}
            evaluation_notes = st.text_area("Notas da avaliação", max_chars=2000)
            evaluated = st.form_submit_button("Salvar avaliação")
        if evaluated:
            try:
                registry.record_evaluation(selected_id, scores | {
                    "reviewer": reviewer, "sample_sha256": sample_hash,
                    "text_sha256": text_hash, "notes": evaluation_notes,
                })
                st.success("Avaliação registrada. Aprovação anterior, se existente, foi invalidada.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])

    with st.expander("Direitos e licença"):
        rights = profile.get("rights") or {}
        st.write("Direitos confirmados:", "Sim" if rights.get("confirmed") else "Não")
        with st.form("voice_rights"):
            evidence_ref = st.text_input("Referência verificável da licença/autorização")
            rights_reviewer = st.text_input("Responsável pela revisão dos direitos")
            confirmed = st.checkbox("Confirmo que revisei a evidência e que ela cobre o uso pretendido.")
            rights_saved = st.form_submit_button("Registrar revisão de direitos")
        if rights_saved:
            try:
                registry.record_rights(selected_id, evidence_ref=evidence_ref,
                                       reviewer=rights_reviewer, confirmed=confirmed)
                st.success("Revisão de direitos registrada; aprovação anterior invalidada.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])

    if profile["provider_kind"] == "local":
        with st.expander("Procedência do modelo local e licença comercial"):
            provenance = profile.get("model_provenance") or {}
            st.write("SHA-256 do modelo:", provenance.get("model_sha256") or "Não registrado")
            st.write("SHA-256 da configuração:", provenance.get("config_sha256") or "Não registrado")
            with st.form("voice_model_provenance"):
                model_hash = st.text_input("SHA-256 do arquivo do modelo", max_chars=64)
                config_hash = st.text_input("SHA-256 do arquivo de configuração", max_chars=64)
                source_ref = st.text_input("Origem verificável do modelo")
                license_ref = st.text_input("Referência verificável da licença comercial")
                provenance_reviewer = st.text_input("Responsável pela verificação da procedência")
                commercial_use = st.checkbox("Confirmei que a licença cobre uso comercial.")
                provenance_saved = st.form_submit_button("Registrar procedência e licença")
            if provenance_saved:
                try:
                    registry.record_model_provenance(
                        selected_id, model_sha256=model_hash, config_sha256=config_hash,
                        source_ref=source_ref, license_evidence_ref=license_ref,
                        reviewer=provenance_reviewer, commercial_use_confirmed=commercial_use,
                    )
                    st.success("Procedência registrada. Qualquer aprovação anterior foi invalidada.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc)[:300])

    if profile["provider_kind"] == "remote":
        with st.expander("Tratamento de dados do provedor"):
            ack = profile.get("data_processing") or {}
            st.write("Aceite registrado:", "Sim" if ack.get("accepted") else "Não")
            st.caption("Este aceite é separado dos direitos de uso da voz. Registre somente após ler e aceitar as condições do serviço e da modalidade indicados.")
            with st.form("voice_data_processing"):
                tier = st.text_input("Modalidade / service tier", placeholder="Ex.: free_tier")
                accepted_by = st.text_input("Responsável pelo aceite")
                accepted = st.checkbox("Li e aceito as condições aplicáveis ao tratamento de dados.")
                ack_saved = st.form_submit_button("Registrar aceite")
            if ack_saved:
                try:
                    registry.acknowledge_data_processing(
                        selected_id, service_tier=tier, accepted_by=accepted_by, accepted=accepted,
                    )
                    st.success("Aceite documentado; aprovação anterior invalidada.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc)[:300])

    if profile.get("evaluation"):
        st.subheader("Última avaliação")
        st.json(profile["evaluation"])
    if profile.get("approval"):
        st.subheader("Registro de aprovação")
        st.json(profile["approval"])
    if profile.get("activation"):
        st.subheader("Ativação")
        st.json(profile["activation"])

    status = profile["status"]
    if status == "under_evaluation":
        if st.button("Aprovar perfil (revisão do proprietário)", key="voice_approve"):
            try:
                registry.approve(selected_id, owner_authorized=True)
                st.success("Perfil aprovado. Ainda não está ativo e não pode gerar áudio por esta tela.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])
    elif status == "approved":
        if st.button("Ativar perfil", key="voice_activate"):
            try:
                registry.activate(selected_id, owner_authorized=True)
                st.success("Perfil ativado no registro de governança. Nenhum provedor foi acionado.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])
    elif status == "active":
        st.success("Perfil ativo no registro. Isso não autoriza síntese nem publicação.")
    if status in ("approved", "active"):
        with st.form("voice_revoke"):
            reason = st.text_input("Motivo da revogação")
            revoked = st.form_submit_button("Revogar perfil")
        if revoked:
            try:
                registry.revoke(selected_id, owner_authorized=True, reason=reason)
                st.warning("Perfil revogado.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc)[:300])
