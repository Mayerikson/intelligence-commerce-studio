"""Local Streamlit presentation layer for the existing ICS Python backend."""
from __future__ import annotations

import json
import math
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

from .csv_import import MAX_BYTES, parse_products_csv, template_csv
from .campaign_import import parse_campaign_workbook
from .xlsx_import import MAX_BYTES as XLSX_MAX_BYTES, parse_products_xlsx, template_xlsx
from .local_access import (authorized, configured_token, login, logout,
                           open_private_store, private_backup)
from .providers import Settings
from .radar import RadarFilters, filter_radar, radar_rows
from .opportunity_selection import select_opportunities
from .radar_alerts import acknowledge_alert, sync_review_alerts
from .scoring import WEIGHTS
from .service import CATEGORIES, CHANNELS, Studio
from .content_ui import render_content
from .voice_ui import render_voice_intelligence
from .store import Store

PAGE_NAMES = (
    'Visão Geral', 'Opportunity Radar', 'Produtos', 'Ofertas', 'Conteúdo',
    'Pesquisa', 'Alertas', 'Histórico', 'Voice Intelligence', 'Configurações',
)
_LOGIN_RESULT_KEY = '_ics_login_result'
_PRODUCT_IMPORT_PREVIEW_KEY = '_ics_product_import_preview'
_PRODUCT_IMPORT_RESULT_KEY = '_ics_product_import_result'

_STYLE = r"""
<style>
:root { --ics-ink:#102e2c; --ics-muted:#617772; --ics-teal:#126e65; --ics-lime:#d3f27a; --ics-paper:#f5f7f2; }
.stApp { background: radial-gradient(ellipse at 85% 4%,rgba(171,222,174,.16),transparent 34%),var(--ics-paper); color:var(--ics-ink); }
.block-container { max-width: 1440px; padding-top: 1.1rem; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#e9f1e7,#f8f8f4 68%); border-right:1px solid #d9e4d8; }
.ics-brand { letter-spacing:.18em; text-transform:uppercase; font-size:.72rem; font-weight:700; color:#55756d; }
.ics-hero { position:relative; overflow:hidden; min-height:170px; padding:1.8rem 2rem; margin:.15rem 0 1.35rem; border-radius:22px; color:#f6fff8; background:linear-gradient(118deg,#103b37 4%,#17685d 58%,#284d46 100%); box-shadow:0 16px 42px rgba(14,58,52,.13); }
.ics-hero:before { content:""; position:absolute; inset:-55% -15%; pointer-events:none; opacity:.34; background:repeating-radial-gradient(ellipse at 88% 50%,transparent 0 34px,rgba(211,242,122,.42) 35px 36px,transparent 37px 62px); animation:ics-radar-drift 18s linear infinite; }
.ics-hero:after { content:""; position:absolute; top:-50%; bottom:-50%; width:25%; left:-35%; transform:skewX(-18deg); background:linear-gradient(90deg,transparent,rgba(255,255,255,.13),transparent); animation:ics-sweep 9s ease-in-out infinite; }
.ics-hero > * { position:relative; z-index:1; }
.ics-hero h1 { color:#f6fff8; font-size:clamp(1.7rem,3vw,2.5rem); letter-spacing:-.035em; margin:.35rem 0; }
.ics-hero p { color:#d3e9de; max-width:58rem; margin:.4rem 0 0; }
.ics-hero .ics-kicker { color:var(--ics-lime); font-size:.76rem; font-weight:700; letter-spacing:.17em; text-transform:uppercase; }
[data-testid="stMetric"] { background:#fff; border:1px solid #e0e8df; border-radius:16px; padding:1rem 1.1rem; box-shadow:0 5px 18px rgba(21,53,46,.035); }
[data-testid="stMetricValue"] { color:#12564e; }
[data-testid="stExpander"] { border-color:#dce5dc; border-radius:14px; background:rgba(255,255,255,.72); }
.ics-note { border:1px solid #dce6dc; background:#fff; border-radius:14px; padding:1rem 1.2rem; }
.ics-pulse { display:inline-block; width:.55rem; height:.55rem; margin-right:.45rem; border-radius:50%; background:#c6ee72; box-shadow:0 0 0 0 rgba(198,238,114,.55); animation:ics-pulse 2.8s ease-out infinite; }
@keyframes ics-radar-drift { to { transform:rotate(360deg); } }
@keyframes ics-sweep { 0%,15% { left:-35%; opacity:0; } 35% { opacity:.75; } 65%,100% { left:125%; opacity:0; } }
@keyframes ics-pulse { 0% { box-shadow:0 0 0 0 rgba(198,238,114,.45); } 70%,100% { box-shadow:0 0 0 12px rgba(198,238,114,0); } }
@media (prefers-reduced-motion: reduce) { *,*::before,*::after { scroll-behavior:auto !important; animation:none !important; transition:none !important; } }
</style>
"""


def _money(value: Any) -> str:
    if value is None:
        return 'UNKNOWN'
    return f'R$ {value:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def _number(value: Any) -> str:
    if value is None or value == '':
        return 'UNKNOWN'
    try:
        return str(float(str(value).replace(',', '.')))
    except (TypeError, ValueError):
        raise ValueError('Informe um número válido ou deixe o campo vazio para UNKNOWN.')


def _coverage_label(score: dict[str, Any]) -> str:
    coverage = score.get('coverage')
    return 'UNKNOWN' if coverage is None else f'{round(coverage * 100)}%'


def _optional_float(value: Any, field: str) -> float | None:
    if value is None or str(value).strip() == '':
        return None
    try:
        parsed = float(str(value).strip().replace(',', '.'))
    except ValueError as exc:
        raise ValueError(f'{field}: informe um número válido ou deixe vazio para UNKNOWN.') from exc
    if not math.isfinite(parsed):
        raise ValueError(f'{field}: informe um número finito ou deixe vazio para UNKNOWN.')
    return parsed


def _evidence(url: str, observed_at: str, fact: str, limitation: str) -> list[dict]:
    values = [url.strip(), observed_at.strip(), fact.strip(), limitation.strip()]
    if not any(values):
        return []
    if not all(values):
        raise ValueError('Evidência parcial: preencha fonte, data observada, fato e limitação; ou deixe todos vazios.')
    return [dict(url=values[0], observed_at=values[1], fact=values[2], limitation=values[3])]


def _merge_evidence(existing: list[dict], additions: list[dict]) -> list[dict]:
    """Append new observations; the UI never drops persisted evidence on edit."""
    return list(existing or []) + list(additions or [])


def _read_upload(uploaded, limit: int = MAX_BYTES) -> bytes:
    """Reject oversized uploads before making a second in-memory copy."""
    size = getattr(uploaded, 'size', None)
    if isinstance(size, int) and size > limit:
        raise ValueError(f'Arquivo excede o limite de {limit} bytes.')
    payload = uploaded.getvalue()
    if len(payload) > limit:
        raise ValueError(f'Arquivo excede o limite de {limit} bytes.')
    return payload


def _safe_call(label: str, operation) -> None:
    try:
        result = operation()
    except Exception as exc:  # Domain exceptions are displayed without traceback/secrets.
        st.error(f'{label}: {str(exc)[:400]}')
        return
    if isinstance(result, dict) and result.get('status') == 'BLOCKED':
        st.warning(result.get('limitation') or 'Operação bloqueada pelas configurações locais.')
    else:
        st.success(label)
    st.rerun()


def _header(title: str, subtitle: str, *, radar: bool = False) -> None:
    kicker = 'ICS · LOCAL / OFFLINE' if not radar else 'OPPORTUNITY RADAR · DADOS PERSISTIDOS'
    st.markdown(
        f'<section class="ics-hero"><div class="ics-kicker"><span class="ics-pulse"></span>{kicker}</div>'
        f'<h1>{title}</h1><p>{subtitle}</p></section>',
        unsafe_allow_html=True,
    )


def _ensure_login() -> bool:
    expected = configured_token()
    st.markdown('<div class="ics-brand">Intelligence Commerce Studio</div>', unsafe_allow_html=True)
    if expected is None:
        st.title('Acesso local fechado')
        st.error('Configure ICS_LOCAL_OPERATOR_TOKEN com pelo menos 24 caracteres no ambiente local para habilitar o operador.')
        st.caption('Sem credencial válida, nenhum banco é aberto e nenhum dado é consultado.')
        return False
    if authorized(st.session_state, expected):
        return True
    st.title('Acesso do operador')
    st.caption('A autenticação é local. Este MVP não implementa OIDC nem acesso multiusuário/cloud.')
    with st.form('ics_login_form'):
        st.text_input('Token local do operador', type='password', key='ics_login_token')
        submitted = st.form_submit_button('Entrar', type='primary', on_click=_login_callback)
    if submitted:
        if st.session_state.pop(_LOGIN_RESULT_KEY, False):
            st.rerun()
        st.error('Credencial inválida.')
    return False


def _login_callback() -> None:
    candidate = st.session_state.get('ics_login_token', '')
    result = login(st.session_state, candidate, configured_token())
    st.session_state['ics_login_token'] = ''
    st.session_state[_LOGIN_RESULT_KEY] = result


def _overview(studio: Studio, state: dict) -> None:
    _header('Visão Geral', 'Um painel local para organizar evidências, decisões e revisão humana — sem previsões inventadas.')
    products, offers = state['products'], state['offers']
    active_alerts = [a for a in studio.store.list('radar_alert') if a.get('status') == 'ACTIVE']
    metrics = (
        ('Produtos', len(products)),
        ('Produtos aprovados', sum(p.get('status') == 'approved' for p in products)),
        ('Ofertas', len(offers)),
        ('Ofertas com preço UNKNOWN', sum(o.get('price') is None for o in offers)),
        ('Alertas de revisão ativos', len(active_alerts)),
    )
    cols = st.columns(len(metrics))
    for col, (label, value) in zip(cols, metrics):
        col.metric(label, value)
    categories = sorted({p.get('category') or 'UNKNOWN' for p in products})
    if categories:
        st.subheader('Catálogo persistido por categoria')
        st.dataframe([{'Categoria': c, 'Produtos': sum(p.get('category') == c for p in products)} for c in categories],
                     width='stretch', hide_index=True)
    else:
        st.info('Ainda não há produtos persistidos. Não são exibidas métricas de mercado simuladas.')
    st.markdown('<div class="ics-note"><strong>Modo local / orçamento incremental R$ 0.</strong><br>'
                'Pesquisa externa, IA, publicação e conectores comerciais estão desligados nesta interface. '
                'Nenhuma métrica vazia é preenchida com fixtures.</div>', unsafe_allow_html=True)


def _radar(studio: Studio) -> None:
    _header('Opportunity Radar', 'Beleza tem prioridade visual; categorias e rubricas históricas permanecem independentes.', radar=True)
    st.caption('As notas e estados vêm do backend persistido. A prioridade de beleza é apenas ordenação de apresentação, nunca bônus de score.')
    state = studio.state()
    selection_rows = radar_rows(studio)
    with st.container(border=True):
        st.subheader('Seleção automática de oportunidades')
        st.caption('A seleção exige uma avaliação Product Intelligence atual com decisão SHORTLIST, além dos gates comerciais e de evidência existentes. A pontuação commercial-v1 permanece separada. É uma fila de revisão, não previsão de vendas nem aprovação automática.')
        freshness_days = st.number_input(
            'Atualidade máxima das evidências (dias)', min_value=1, max_value=365,
            value=30, step=1, key='radar_freshness_days')
        selection = select_opportunities(
            selection_rows, as_of=datetime.now(timezone.utc),
            freshness_window_days=int(freshness_days), limit=10)
        a, b, c = st.columns(3)
        a.metric('Candidatas avaliadas', selection['candidate_count'])
        b.metric('Elegíveis para revisão', selection['eligible_count'])
        c.metric('Excluídas por critérios', selection['excluded_count'])
        if selection['ranked']:
            st.dataframe([{
                'Posição': item['rank'],
                'Produto': item['product_name'],
                'Marketplace': item['marketplace'],
                'Classificação': item['classification'],
                'Score': item['commercial_score'],
                'Product Intelligence (1–5)': item['product_intelligence_score'],
                'Preço (R$)': item['price'],
                'Comissão bruta estimada/venda aprovada (R$)': item['estimated_gross_commission_per_approved_sale'],
                'Evidência mais antiga': item['oldest_evidence_at'],
                'Aprovação': 'Pendente do proprietário',
            } for item in selection['ranked']], width='stretch', hide_index=True)
        else:
            st.info('Nenhuma oportunidade atende a todos os critérios de seleção. Complete evidências, rubrica e dados da oferta; UNKNOWN não é convertido em zero.')
        with st.expander('Ver motivos de exclusão'):
            if selection['excluded']:
                st.dataframe([{
                    'Produto': item['product_name'],
                    'Oferta': item['offer_id'],
                    'Bloqueios': ', '.join(item['blockers']),
                } for item in selection['excluded']], width='stretch', hide_index=True)
            else:
                st.write('Nenhuma oferta foi excluída.')
    categories = ['Todas'] + list(state['categories'])
    marketplaces = ['Todos'] + list(state['marketplaces'])
    with st.container(border=True):
        a, b, c = st.columns(3)
        category = a.selectbox('Categoria', categories, key='radar_category')
        marketplace = b.selectbox('Marketplace', marketplaces, key='radar_marketplace')
        offer_state = c.selectbox('Estado', [
            'Todas', 'Produto aprovado', 'Produto candidato', 'Produto rejeitado',
            'Disponível', 'Indisponível', 'Disponibilidade desconhecida',
            'Link validado manualmente', 'Link pendente'], key='radar_state')
        d, e, f = st.columns(3)
        min_price = d.text_input('Preço mínimo (R$)', key='radar_min_price', placeholder='Sem mínimo')
        max_price = e.text_input('Preço máximo (R$)', key='radar_max_price', placeholder='Sem máximo')
        min_commission = f.text_input('Comissão mínima (%)', key='radar_min_commission', placeholder='Sem mínimo')
        query = st.text_input('Buscar por produto, ID ou marketplace', key='radar_query')
        dated = st.checkbox('Filtrar por data real de observação da evidência', key='radar_date_filter')
        observed_after = st.date_input('A partir de', value=date.today(), key='radar_observed_after') if dated else None
    try:
        filters = RadarFilters(
            category=None if category == 'Todas' else category,
            marketplace=None if marketplace == 'Todos' else marketplace,
            min_price=_optional_float(min_price, 'Preço mínimo'),
            max_price=_optional_float(max_price, 'Preço máximo'),
            min_commission=_optional_float(min_commission, 'Comissão mínima'),
            offer_state=offer_state,
            observed_after=observed_after,
            query=query,
        )
        if filters.min_price is not None and filters.max_price is not None and filters.min_price > filters.max_price:
            raise ValueError('Preço mínimo maior que preço máximo.')
        if filters.min_price is not None and filters.min_price < 0:
            raise ValueError('Preço mínimo não pode ser negativo.')
        if filters.max_price is not None and filters.max_price < 0:
            raise ValueError('Preço máximo não pode ser negativo.')
        if filters.min_commission is not None and not 0 <= filters.min_commission <= 100:
            raise ValueError('Comissão deve estar entre 0 e 100%.')
    except ValueError as exc:
        st.error(str(exc))
        return

    rows = filter_radar(radar_rows(studio), filters)
    st.write(f'{len(rows)} oferta(s) correspondem aos filtros aplicados.')
    if not rows:
        st.info('Nenhuma oferta corresponde aos filtros. UNKNOWN continua explícito e não é tratado como zero.')
        return
    for row in rows:
        product, offer = row['product'], row['offer']
        name = product.get('name') or 'Nome UNKNOWN'
        with st.container(border=True):
            left, right = st.columns([3, 1])
            left.subheader(name)
            left.caption(f"{row['category'] or 'Categoria UNKNOWN'} · {row['marketplace'] or 'Marketplace UNKNOWN'} · {product['id']} / {offer['id']}")
            left.write(f"Produto: **{row['product_status'] or 'UNKNOWN'}** · disponibilidade: **{('UNKNOWN' if row['available'] is None else 'Disponível' if row['available'] else 'Indisponível')}** · link: **{'validado manualmente' if row['link_validated'] else 'pendente'}**")
            score = row.get('commercial_score') or {}
            left.caption(f"Rubrica {score.get('version', 'UNKNOWN')} · {score.get('classification', 'dados insuficientes')} · cobertura {_coverage_label(score)}")
            right.metric('Preço', _money(row['price']))
            right.metric('Comissão registrada', 'UNKNOWN' if row['commission_percent'] is None else f"{row['commission_percent']}%")
            if row['observed_on'] is None:
                st.caption('Data da evidência: UNKNOWN')
            else:
                st.caption(f"Data da evidência: {row['observed_on'].isoformat()}")
            with st.expander('Ver rubrica, evidências e proveniência'):
                st.json({'score_existing': score, 'evidence': offer.get('evidence') or [],
                         'source_observation_date': row['observed_on'].isoformat() if row['observed_on'] else None,
                         'offer_version': offer.get('version'), 'product_version': product.get('version')})
            _product_intelligence_panel(studio, product, offer)


def _product_intelligence_panel(studio: Studio, product: dict, offer: dict) -> None:
    """Owner-entered PI assessment; never derives evidence, rights or eligibility."""
    with st.expander('Product Intelligence · avaliação fundamentada', expanded=False):
        records = []
        labels = {}
        for scope, entity in (("P", product), ("O", offer)):
            for index, item in enumerate(entity.get('evidence') or [], start=1):
                ref = f"{scope}-{entity['id']}-{index}"
                records.append((ref, item))
                labels[ref] = f"{ref} · {item.get('observed_at', 'UNKNOWN')} · {item.get('fact', '')[:90]}"
        if not records:
            st.warning('Cadastre evidências de produto/oferta antes de realizar a avaliação PI.')
            return
        evidence_ids = [item[0] for item in records]
        evidence_by_id = {ref: item for ref, item in records}
        st.caption('A avaliação usa apenas evidências já persistidas. Pesos, notas, elegibilidade, direitos de mídia e fontes são informados pelo operador; nada é inferido do commercial-v1.')
        st.write(f"Produto v{product['version']} · Oferta v{offer['version']} · {offer['marketplace']}")
        previous = studio.product_intelligence_list(product['id'])
        for assessment in previous:
            if assessment['offer_id'] != offer['id']:
                continue
            result = assessment['assessment']
            st.write(f"**{result['decision'].upper()}** · nota {result['score'] or 'UNKNOWN'} · cobertura {result['coverage']} · {'OBSOLETA' if assessment['stale'] else 'ATUAL'}")
            if result['blocking_gates']:
                st.caption('Bloqueios: ' + ', '.join(result['blocking_gates']))
        with st.form(f"pi_assessment_{offer['id']}"):
            eligibility = st.selectbox('Elegibilidade no programa de afiliados', ['unknown', 'eligible', 'ineligible'])
            eligibility_refs = st.multiselect('Evidências de elegibilidade', evidence_ids, format_func=lambda value: labels[value])
            commission_source = st.text_input('Fonte da comissão (ex.: painel oficial do programa)')
            commission_refs = st.multiselect('Evidências da comissão', evidence_ids, format_func=lambda value: labels[value])
            media_rights = st.text_area('Direitos e limitações de uso de mídia (deixe vazio se UNKNOWN)')
            media_refs = st.multiselect('Evidências dos direitos de mídia', evidence_ids, format_func=lambda value: labels[value])
            price_ref = st.selectbox('Evidência/data de observação do preço', [''] + evidence_ids, format_func=lambda value: 'UNKNOWN' if not value else labels[value])
            review_ref = st.selectbox('Evidência/data de observação da avaliação (se houver rating)', [''] + evidence_ids, format_func=lambda value: 'UNKNOWN' if not value else labels[value])
            st.markdown('**Rubrica desta avaliação**')
            st.caption('Informe critérios e pesos explicitamente. Critérios sem nota permanecem ausentes e reduzem a cobertura; não use notas presumidas.')
            criteria = []
            for index in range(1, 7):
                st.markdown(f'Critério {index}')
                name = st.text_input('Nome', key=f"pi_{offer['id']}_name_{index}")
                weight = st.text_input('Peso', key=f"pi_{offer['id']}_weight_{index}")
                score_value = st.text_input('Nota (1 a 5; vazio = UNKNOWN)', key=f"pi_{offer['id']}_score_{index}")
                refs = st.multiselect('Evidências do critério', evidence_ids, key=f"pi_{offer['id']}_refs_{index}", format_func=lambda value: labels[value])
                if name.strip():
                    criteria.append({'name': name.strip(), 'weight': weight.strip(), 'score': score_value.strip() or None, 'evidence_ids': refs, 'rationale': ''})
            threshold = st.text_input('Nota mínima para shortlist (1 a 5)')
            submitted = st.form_submit_button('Calcular e registrar avaliação PI', type='primary')
        if submitted:
            try:
                if not price_ref and offer.get('price') is not None:
                    raise ValueError('Selecione a evidência de preço observada.')
                if not review_ref and offer.get('rating') is not None:
                    raise ValueError('Selecione a evidência da avaliação observada.')
                payload = {
                    'product_id': product['id'], 'product_version': product['version'],
                    'offer_id': offer['id'], 'offer_version': offer['version'],
                    'eligibility': eligibility, 'eligibility_evidence_ids': eligibility_refs,
                    'commission_source': commission_source.strip() or None,
                    'commission_evidence_ids': commission_refs,
                    'media_rights_notes': media_rights.strip() or None,
                    'media_rights_evidence_ids': media_refs,
                    'price_observed_at': evidence_by_id[price_ref]['observed_at'] if price_ref else None,
                    'price_evidence_ids': [price_ref] if price_ref else [],
                    'review_observed_at': evidence_by_id[review_ref]['observed_at'] if review_ref else None,
                    'review_evidence_ids': [review_ref] if review_ref else [],
                    'criteria': criteria, 'shortlist_threshold': threshold.strip(),
                }
                result = studio.product_intelligence_assess(payload)
                st.success(f"Avaliação registrada: {result['assessment']['decision'].upper()} · nota {result['assessment']['score'] or 'UNKNOWN'} · cobertura {result['assessment']['coverage']}")
                if result['assessment']['blocking_gates']:
                    st.warning('Bloqueios: ' + ', '.join(result['assessment']['blocking_gates']))
                st.rerun()
            except (ValueError, KeyError) as exc:
                st.error(str(exc))


def _products(studio: Studio, state: dict) -> None:
    _header('Produtos', 'Catálogo persistido com revisões e aprovações humanas; produtos importados entram como candidatos.')
    import_result = st.session_state.pop(_PRODUCT_IMPORT_RESULT_KEY, None)
    if import_result:
        st.success("Importação concluída: " + str(import_result['count']) + " candidato(s) processado(s) de " + import_result['filename'] + ".")
    products = state['products']
    if products:
        st.dataframe([{
            'ID': p['id'], 'Produto': p.get('name'), 'Categoria': p.get('category'),
            'Público histórico': p.get('historical_segment') or 'UNKNOWN',
            'Estado': p.get('status'), 'Evidências': len(p.get('evidence') or []),
            'Versão': p.get('version'),
        } for p in products], width='stretch', hide_index=True)
        for product in products:
            with st.expander(f"{product['id']} · {product.get('name')}"):
                st.json(product)
                c1, c2 = st.columns(2)
                if c1.button('Aprovar versão atual', key=f"approve_product_{product['id']}", disabled=product.get('status') == 'approved'):
                    _safe_call('Produto aprovado', lambda p=product: studio.product(p | {'status': 'approved', 'version': p['version']}))
                if c2.button('Rejeitar versão atual', key=f"reject_product_{product['id']}", disabled=product.get('status') == 'rejected'):
                    _safe_call('Produto rejeitado', lambda p=product: studio.product(p | {'status': 'rejected', 'version': p['version']}))
    else:
        st.info('Catálogo vazio. Cadastre ou importe candidatos autorizados.')

    with st.expander('Cadastrar produto manualmente', expanded=not products):
        with st.form('product_create_form'):
            product_id = st.text_input('ID interno/histórico (opcional)')
            name = st.text_input('Nome do produto')
            category = st.selectbox('Categoria', CATEGORIES)
            audience = st.text_input('Público explicitamente observado/definido')
            segment = st.selectbox('Segmento histórico', ['UNKNOWN', 'A', 'B', 'C', 'A/B', 'B/C'])
            st.markdown('**Evidência (opcional).** Se informada, todos os campos abaixo são obrigatórios; não use a data atual como substituto da observação original.')
            url = st.text_input('URL HTTPS da fonte')
            observed_at = st.text_input('Data/hora observada (ISO 8601 com fuso)')
            fact = st.text_area('Fato literal observado')
            limitation = st.text_input('Limitação da evidência')
            submitted = st.form_submit_button('Salvar como candidato', type='primary')
        if submitted:
            try:
                evidence = _evidence(url, observed_at, fact, limitation)
                _safe_call('Produto salvo como candidato', lambda: studio.product({
                    'id': product_id.strip() or None, 'name': name, 'category': category,
                    'audience': audience, 'historical_segment': None if segment == 'UNKNOWN' else segment,
                    'status': 'candidate', 'evidence': evidence,
                }))
            except ValueError as exc:
                st.error(str(exc))

    st.subheader('Importação de produtos — CSV e Excel')
    st.caption('Os dois formatos usam o contrato ics-products-v1 e o mesmo Studio.import_products. Preencha template_version com ics-products-v1 em cada linha. A validação prepara uma prévia; nada é gravado até a confirmação em uma segunda etapa.')
    st.download_button('Baixar template CSV', data=template_csv(), file_name='ics-products-v1.csv', mime='text/csv')
    try:
        xlsx_template = template_xlsx()
        st.download_button('Baixar template Excel', data=xlsx_template, file_name='ics-products-v1.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except RuntimeError as exc:
        st.caption(str(exc))

    with st.form('csv_import_form'):
        uploaded = st.file_uploader('Arquivo CSV UTF-8 ou Excel XLSX', type=['csv', 'xlsx'])
        authorized_upload = st.checkbox('Confirmo que tenho autorização para usar este arquivo e suas evidências.')
        validate_submitted = st.form_submit_button('Validar arquivo e preparar prévia')
    if validate_submitted:
        if not authorized_upload:
            st.error('Confirme a autorização explícita antes de validar o arquivo.')
        elif uploaded is None:
            st.error('Selecione um arquivo CSV ou XLSX.')
        else:
            try:
                is_xlsx = uploaded.name.lower().endswith('.xlsx')
                payload = _read_upload(uploaded, XLSX_MAX_BYTES if is_xlsx else MAX_BYTES)
                rows = parse_products_xlsx(payload) if is_xlsx else parse_products_csv(payload)
                st.session_state[_PRODUCT_IMPORT_PREVIEW_KEY] = {
                    'filename': uploaded.name,
                    'rows': rows,
                }
                st.success(f'{len(rows)} candidato(s) validados. Revise a prévia abaixo; o catálogo ainda não foi alterado.')
            except (ValueError, UnicodeError, RuntimeError) as exc:
                st.error(str(exc))

    pending_import = st.session_state.get(_PRODUCT_IMPORT_PREVIEW_KEY)
    if pending_import:
        pending_rows = pending_import['rows']
        st.subheader('Pré-visualização — nenhuma gravação realizada')
        st.caption(f"Arquivo: {pending_import['filename']} · {len(pending_rows)} candidato(s). Campos ausentes continuam UNKNOWN; todos os registros serão criados como candidatos.")
        st.dataframe([{
            'ID': row.get('id'),
            'Produto': row.get('name'),
            'Categoria': row.get('category'),
            'Público': row.get('audience'),
            'Segmento histórico': row.get('historical_segment') or 'UNKNOWN',
            'Fontes': ' | '.join(item.get('url', '') for item in row.get('evidence') or []) or 'UNKNOWN',
            'Fatos observados': ' | '.join(item.get('fact', '') for item in row.get('evidence') or []) or 'UNKNOWN',
            'Limitações': ' | '.join(item.get('limitation', '') for item in row.get('evidence') or []) or 'UNKNOWN',
            'Datas de observação': ' | '.join(item.get('observed_at', '') for item in row.get('evidence') or []) or 'UNKNOWN',
            'Estado após importar': 'candidate',
        } for row in pending_rows], width='stretch', hide_index=True)
        with st.form('confirm_product_import_form'):
            final_authorization = st.checkbox('Revisei os registros e autorizo gravar estes candidatos no catálogo.')
            confirm_col, cancel_col = st.columns(2)
            import_submitted = confirm_col.form_submit_button('Confirmar e importar', type='primary')
            cancel_submitted = cancel_col.form_submit_button('Cancelar prévia')
        if cancel_submitted:
            st.session_state.pop(_PRODUCT_IMPORT_PREVIEW_KEY, None)
            st.info('Prévia cancelada. Nenhum registro foi gravado.')
            st.rerun()
        if import_submitted:
            if not final_authorization:
                st.error('A confirmação final é obrigatória. Nenhum registro foi gravado.')
            else:
                try:
                    result = studio.import_products({'rows': pending_rows})
                    st.session_state.pop(_PRODUCT_IMPORT_PREVIEW_KEY, None)
                    st.session_state[_PRODUCT_IMPORT_RESULT_KEY] = {
                        'count': result.get('imported', len(pending_rows)),
                        'filename': pending_import['filename'],
                    }
                    st.rerun()
                except Exception as exc:
                    st.error(f'Falha na importação: {str(exc)[:400]}')
                    st.caption('A prévia foi preservada para inspeção. Nenhuma confirmação de sucesso foi emitida.')


    st.subheader('Importar workbook original da campanha ICS')
    st.caption('Importa os seis links originais, as 17 linhas do calendário e os materiais de campanha como registros-fonte imutáveis. Não cria produtos no catálogo nem resolve automaticamente os links curtos.')
    with st.form('campaign_source_import_form'):
        campaign_file = st.file_uploader('Workbook ICS original (.xlsx)', type=['xlsx'], key='campaign_source_file')
        campaign_authorized = st.checkbox('Confirmo que este workbook é um material autorizado do ICS.')
        campaign_preview_submit = st.form_submit_button('Validar e preparar prévia da campanha')
    if campaign_preview_submit:
        if campaign_file is None or not campaign_authorized:
            st.error('Selecione o workbook e confirme a autorização.')
        else:
            try:
                campaign_payload = _read_upload(campaign_file, 2_000_000)
                parsed_campaign = parse_campaign_workbook(campaign_payload)
                st.session_state['_ics_campaign_import_preview'] = {
                    'filename': campaign_file.name,
                    'payload': campaign_payload,
                    'parsed': parsed_campaign,
                }
                st.success('Workbook validado. Nenhum registro foi gravado; revise os seis links e o calendário abaixo.')
            except (ValueError, RuntimeError) as exc:
                st.error(str(exc))

    campaign_preview = st.session_state.get('_ics_campaign_import_preview')
    if campaign_preview:
        parsed = campaign_preview['parsed']
        st.subheader('Prévia da campanha — identidade dos produtos ainda não verificada')
        st.caption(f"Arquivo: {campaign_preview['filename']} · SHA-256: {parsed['source_sha256']}")
        st.dataframe([{
            'ID': item['source_id'],
            'Marketplace': item['marketplace'],
            'Link original': item['original_affiliate_url'],
            'Nome': item['product_name'] or 'UNKNOWN',
            'Categoria original': item['category_raw'] or 'UNKNOWN',
            'Preço': item['price_brl'] or 'UNKNOWN',
            'Comissão': item['commission_percent'] or 'UNKNOWN',
            'Vendedor': item['seller'] or 'UNKNOWN',
            'Identidade': item['identity_status'],
            'Promoção ao catálogo': 'BLOQUEADA',
        } for item in parsed['products']], width='stretch', hide_index=True)
        st.caption(f"{len(parsed['schedule'])} linhas de calendário · {len(parsed['scripts'])} roteiros · {len(parsed['partner_messages'])} mensagens · {len(parsed['references'])} referência(s) não comercial(is).")
        with st.form('campaign_source_import_confirm_form'):
            campaign_confirm = st.checkbox('Revisei os dados-fonte e autorizo preservar estes registros na área de campanhas, sem criar produtos no catálogo.')
            c1, c2 = st.columns(2)
            campaign_import_submit = c1.form_submit_button('Confirmar importação da fonte', type='primary')
            campaign_cancel_submit = c2.form_submit_button('Cancelar prévia')
        if campaign_cancel_submit:
            st.session_state.pop('_ics_campaign_import_preview', None)
            st.info('Prévia cancelada. Nenhum registro foi gravado.')
            st.rerun()
        if campaign_import_submit:
            if not campaign_confirm:
                st.error('Confirmação explícita obrigatória.')
            else:
                try:
                    result = studio.import_campaign_workbook(campaign_preview['payload'])
                    st.session_state.pop('_ics_campaign_import_preview', None)
                    st.success(f"Fonte preservada: {result['campaign_id']} · {result['products']} links · {result['schedule_rows']} tarefas de calendário · zero produtos promovidos ao catálogo.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Importação bloqueada: {str(exc)[:400]}")

    campaign_sources = studio.store.list('campaign_import')
    if campaign_sources:
        st.subheader('Campanhas-fonte preservadas')
        st.dataframe([{
            'ID': item['id'],
            'Arquivo': item.get('source_filename'),
            'SHA-256': item.get('source_sha256'),
            'Links': item.get('products_count'),
            'Calendário': item.get('schedule_count'),
            'Promoções ao catálogo': item.get('catalog_promotions'),
        } for item in campaign_sources], width='stretch', hide_index=True)

        st.subheader('Verificação de identidade dos links selecionados')
        st.caption('Abra o link original, confira o anúncio no marketplace e registre somente o destino direto e os fatos observados. A verificação não cria produto no catálogo.')
        source_records = studio.store.list('campaign_product_source')
        for source in source_records:
            with st.expander(f"{source['source_id']} · {source['marketplace']} · {source['identity_status']}"):
                st.markdown(f"[Abrir link afiliado original]({source['original_affiliate_url']})")
                st.write(f"Nome verificado: **{source.get('verified_product_name') or source.get('product_name') or 'UNKNOWN'}** · Categoria original: **{source.get('category_raw') or 'UNKNOWN'}** · Categoria verificada: **{source.get('verified_category') or 'UNKNOWN'}** · Preço: **{source.get('price_brl') or 'UNKNOWN'}** · Comissão: **{source.get('commission_percent') or 'UNKNOWN'}**")
                if source.get('identity_status') == 'VERIFIED':
                    st.success('Identidade verificada com evidência. A criação do candidato é uma ação separada; aprovação e oferta continuam bloqueadas.')
                    st.json(source.get('identity_verification') or {})
                    if source.get('promotion_blocked', True):
                        with st.form(f"create_campaign_candidate_{source['id']}"):
                            audience = st.text_input('Público do candidato (informação explícita)', key=f"candidate_audience_{source['id']}")
                            create_candidate = st.form_submit_button('Criar produto como candidato — não aprovado')
                        if create_candidate:
                            _safe_call('Produto criado como candidato; sem aprovação ou oferta', lambda item=source, audience_text=audience: studio.create_candidate_from_campaign_source({
                                'source_record_id': item['id'], 'version': item['version'],
                                'audience': audience_text,
                            }))
                else:
                    with st.form(f"verify_campaign_source_{source['id']}"):
                        verified_name = st.text_input('Nome exato do produto e variante', key=f"verify_name_{source['id']}")
                        verified_category = st.selectbox('Categoria confirmada', CATEGORIES, key=f"verify_category_{source['id']}")
                        destination_url = st.text_input('URL direta do anúncio no domínio oficial', key=f"verify_url_{source['id']}")
                        observed_at = st.text_input('Data/hora real da conferência (ISO 8601 com fuso)', key=f"verify_at_{source['id']}")
                        fact = st.text_area('Fato observado no anúncio', key=f"verify_fact_{source['id']}")
                        limitation = st.text_input('Limitação (ex.: preço/estoque/comissão não conferidos)', key=f"verify_limitation_{source['id']}")
                        submitted = st.form_submit_button('Registrar identidade verificada')
                    if submitted:
                        _safe_call('Identidade registrada com evidência; catálogo não alterado', lambda item=source, name=verified_name, category=verified_category, url=destination_url, at=observed_at, fact_text=fact, limit_text=limitation: studio.verify_campaign_product_source({
                            'source_record_id': item['id'], 'version': item['version'],
                            'product_name': name, 'category': category,
                            'destination_url': url, 'observed_at': at,
                            'fact': fact_text, 'limitation': limit_text,
                        }))


def _offers(studio: Studio, state: dict) -> None:
    _header('Ofertas', 'Registre condições observadas e rubrica existente; preço, comissão e disponibilidade podem permanecer UNKNOWN.')
    offers = state['offers']
    if offers:
        products = {p['id']: p for p in state['products']}
        st.dataframe([{
            'Oferta': o['id'], 'Produto': products.get(o['product_id'], {}).get('name', 'UNKNOWN'),
            'Marketplace': o.get('marketplace'), 'Preço R$': o.get('price') if o.get('price') is not None else 'UNKNOWN',
            'Comissão %': o.get('commission_percent') if o.get('commission_percent') is not None else 'UNKNOWN',
            'Disponibilidade': 'UNKNOWN' if o.get('available') is None else 'Sim' if o.get('available') else 'Não',
            'Classificação existente': (o.get('score') or {}).get('classification', 'dados insuficientes'),
            'Validação de link': 'Manual' if o.get('link_validation') else 'Pendente',
            'Versão': o.get('version'),
        } for o in offers], width='stretch', hide_index=True)
        with st.expander('Inspecionar oferta e histórico'):
            chosen = st.selectbox('Oferta', [o['id'] for o in offers], key='offer_inspect')
            item = next(o for o in offers if o['id'] == chosen)
            st.json(item)
            if st.button('Abrir histórico da oferta', key='offer_history_button'):
                st.json(studio.store.history('offer', chosen))
    else:
        st.info('Ainda não há ofertas. Não há resultados comerciais carregados automaticamente.')

    products = state['products']
    if not products:
        st.warning('Cadastre ou importe um produto candidato antes de registrar uma oferta.')
        return
    product_map = {p['id']: p for p in products}
    offer_labels = ['Nova oferta'] + [o['id'] for o in offers]
    selected_id = st.selectbox('Oferta a editar (ou cadastrar nova)', offer_labels, key='offer_edit_select')
    current = next((o for o in offers if o['id'] == selected_id), None)
    default_product_id = current.get('product_id') if current else products[0]['id']
    product_ids = list(product_map)
    product_index = product_ids.index(default_product_id) if default_product_id in product_ids else 0
    key_suffix = current['id'] if current else 'new'
    marketplace_options = list(state['marketplaces'])
    market_index = marketplace_options.index(current['marketplace']) if current and current.get('marketplace') in marketplace_options else 0
    old_criteria = (current or {}).get('criteria') or {}
    with st.form(f'offer_form_{key_suffix}'):
        product_id = st.selectbox('Produto', product_ids, index=product_index, format_func=lambda pid: f"{pid} · {product_map[pid].get('name')}", key=f'offer_product_{key_suffix}')
        marketplace = st.selectbox('Marketplace/programa', marketplace_options, index=market_index, key=f'offer_market_{key_suffix}')
        external_id = st.text_input('ID externo (ASIN/SKU)', value=(current or {}).get('external_id', ''), key=f'offer_external_{key_suffix}')
        url = st.text_input('URL HTTPS da oferta', value=(current or {}).get('url', ''), key=f'offer_url_{key_suffix}')
        seller = st.text_input('Vendedor (se conhecido)', value=(current or {}).get('seller') or '', key=f'offer_seller_{key_suffix}')
        c1, c2, c3 = st.columns(3)
        price = c1.text_input('Preço em R$ (vazio = UNKNOWN)', value='' if not current or current.get('price') is None else str(current.get('price')), key=f'offer_price_{key_suffix}')
        commission = c2.text_input('Comissão % (vazio = UNKNOWN)', value='' if not current or current.get('commission_percent') is None else str(current.get('commission_percent')), key=f'offer_commission_{key_suffix}')
        availability_options = ['UNKNOWN', 'Disponível', 'Indisponível']
        availability_value = 'UNKNOWN' if not current or current.get('available') is None else 'Disponível' if current.get('available') else 'Indisponível'
        availability = c3.selectbox('Disponibilidade', availability_options, index=availability_options.index(availability_value), key=f'offer_availability_{key_suffix}')
        rating = st.text_input('Avaliação (vazio = UNKNOWN)', value='' if not current or current.get('rating') is None else str(current.get('rating')), key=f'offer_rating_{key_suffix}')
        review_count = st.text_input('Quantidade de avaliações (vazio = UNKNOWN)', value='' if not current or current.get('review_count') is None else str(current.get('review_count')), key=f'offer_review_count_{key_suffix}')
        existing_evidence = (current or {}).get('evidence') or []
        if existing_evidence:
            with st.expander('Evidências já registradas (preservadas na edição)'):
                st.json(existing_evidence)
        st.markdown('**Adicionar evidência da oferta (opcional)**')
        st.caption('Deixe todos os campos vazios para manter a lista existente; uma nova observação é acrescentada, não substitui as anteriores.')
        evidence_url = st.text_input('Fonte HTTPS da oferta', key=f'offer_evidence_url_{key_suffix}')
        evidence_observed = st.text_input('Data/hora real da observação (ISO 8601 com fuso)', key=f'offer_evidence_at_{key_suffix}')
        evidence_fact = st.text_area('Fato observado', key=f'offer_evidence_fact_{key_suffix}')
        evidence_limitation = st.text_input('Limitação', key=f'offer_evidence_limitation_{key_suffix}')
        st.markdown('**Rubrica `commercial-v1` existente. Notas exigem fonte, justificativa e data.**')
        criteria_raw = {}
        for name, weight in WEIGHTS.items():
            old = old_criteria.get(name) or {}
            with st.expander(f'{name.replace("_", " ").title()} · peso existente {weight}%'):
                value = st.text_input(f'Nota {name} (vazio = UNKNOWN)', value='' if old.get('value') is None else str(old.get('value')), key=f'criterion_value_{name}_{key_suffix}')
                source = st.text_input(f'Fonte registrada {name}', value=old.get('source', ''), key=f'criterion_source_{name}_{key_suffix}')
                reason = st.text_input(f'Justificativa {name}', value=old.get('reason', ''), key=f'criterion_reason_{name}_{key_suffix}')
                observed = st.text_input(f'Data real da nota {name} (ISO 8601 com fuso)', value=old.get('observed_at', ''), key=f'criterion_observed_{name}_{key_suffix}')
                criteria_raw[name] = (value, source, reason, observed)
        submitted = st.form_submit_button('Salvar oferta e rubrica', type='primary')
    if submitted:
        try:
            evidence = _merge_evidence(
                existing_evidence,
                _evidence(evidence_url, evidence_observed, evidence_fact, evidence_limitation),
            )
            criteria = {}
            for name, (value, source, reason, observed) in criteria_raw.items():
                if str(value).strip():
                    criteria[name] = {
                        'value': _optional_float(value, f'Nota {name}'),
                        'source': source.strip(), 'reason': reason.strip(),
                        'observed_at': observed.strip(),
                    }
            payload = {
                'product_id': product_id, 'marketplace': marketplace,
                'external_id': external_id, 'url': url, 'seller': seller or None,
                'price': _optional_float(price, 'Preço'),
                'commission_percent': _optional_float(commission, 'Comissão'),
                'rating': _optional_float(rating, 'Avaliação'),
                'review_count': None if not review_count.strip() else int(review_count),
                'available': None if availability == 'UNKNOWN' else availability == 'Disponível',
                'evidence': evidence, 'criteria': criteria,
                'version': current['version'] if current else 0,
            }
            _safe_call('Oferta salva pelo Studio.offer', lambda: studio.offer(payload))
        except (ValueError, TypeError) as exc:
            st.error(str(exc))

    if current:
        validation = current.get('link_validation') or {}
        with st.expander('Validar link afiliado manualmente', expanded=True):
            st.caption('Use o fluxo oficial do programa fora desta interface. O ICS não abre links, não segue redirecionamentos e não valida por API.')
            if current.get('link_validation'):
                st.json(current['link_validation'])
            with st.form(f'link_form_{current["id"]}'):
                affiliate_url = st.text_input('URL afiliada gerada pelo programa', value=current.get('affiliate_url') or '', key=f'link_affiliate_url_{current["id"]}')
                resolved_url = st.text_input('URL final do produto conferida no navegador', value=validation.get('resolved_url') or current.get('url', ''), key=f'link_resolved_url_{current["id"]}')
                link_note = st.text_input('Nota da conferência humana', value=validation.get('note') or '', key=f'link_note_{current["id"]}')
                link_channels = st.multiselect('Canais autorizados', CHANNELS, default=validation.get('channels') or [], key=f'link_channels_{current["id"]}')
                destination_matches = st.checkbox('Confirmei que o destino é o produto/variante corretos.', key=f'link_destination_{current["id"]}')
                official_generator = st.checkbox('Confirmei que usei o fluxo oficial do programa para gerar o link.', key=f'link_generator_{current["id"]}')
                tag_preserved = st.checkbox('Confirmei que a etiqueta/identificador de afiliado foi preservado.', key=f'link_tag_{current["id"]}')
                channel_allowed = st.checkbox('Confirmei que os canais selecionados são permitidos pelo programa.', key=f'link_channels_allowed_{current["id"]}')
                link_submitted = st.form_submit_button('Registrar validação humana')
            if link_submitted:
                confirmations = (destination_matches, official_generator, tag_preserved, channel_allowed)
                if not all(confirmations):
                    st.error('Confirme os quatro itens antes de registrar a validação.')
                else:
                    _safe_call('Validação humana registrada pelo Studio.link', lambda: studio.link({
                        'offer_id': current['id'], 'version': current['version'],
                        'affiliate_url': affiliate_url, 'resolved_url': resolved_url,
                        'note': link_note, 'channels': link_channels,
                        'destination_matches': destination_matches,
                        'official_generator': official_generator,
                        'tag_preserved': tag_preserved, 'channel_allowed': channel_allowed,
                    }))


def _show_research_result(result: dict) -> None:
    run = result.get('run') or {}
    st.subheader(f"Pesquisa {run.get('id', '')} · {run.get('status', 'UNKNOWN')}")
    if run.get('limitation'):
        st.warning(run['limitation'])
    st.caption('Comparabilidade/score são fornecidos pelo backend; nenhuma nota é recalculada na interface.')
    for item in result.get('items', []):
        candidate = item['candidate']
        indicators = item['indicators']
        fit = indicators.get('fit') or {}
        economics = indicators.get('economics') or {}
        with st.expander(f"{candidate['id']} · {fit.get('state')} · adequação {fit.get('score') if fit.get('score') is not None else 'UNKNOWN'}"):
            st.json({'candidate': candidate, 'indicators_from_backend': indicators,
                     'history': result.get('candidate_history', {}).get(candidate['id'], [])})
            st.caption(f"Monetização: {economics.get('state')} · comissão bruta condicional: {economics.get('gross_commission_cents') if economics.get('gross_commission_cents') is not None else 'UNKNOWN'} centavos")


def _research(studio: Studio, state: dict) -> None:
    _header('Pesquisa', 'Briefings, importação documental autorizada, revisão e promoção pelos fluxos existentes de Research & Evidence.')
    st.warning('Fontes externas e IA ficam OFF nesta entrega. Abrir a página não dispara pesquisa, recuperação de workers ou consumo de quota.')
    briefs = state.get('research_briefs') or []
    brief_ids = [b['id'] for b in briefs]
    with st.expander('Criar briefing', expanded=not brief_ids):
        with st.form('research_brief_form'):
            request_id = st.text_input('ID único da pesquisa')
            need = st.text_input('Necessidade/nicho')
            category = st.selectbox('Categoria do briefing', CATEGORIES)
            audience = st.text_input('Público do briefing')
            segment = st.selectbox('Segmento declarado', ['A/B', 'A', 'B', 'C', 'B/C'])
            minimum = st.text_input('Preço mínimo BRL')
            maximum = st.text_input('Preço máximo BRL')
            locality = st.text_input('Localidade')
            amazon = st.checkbox('Amazon', value=True)
            ml = st.checkbox('Mercado Livre', value=True)
            submitted = st.form_submit_button('Salvar briefing')
        if submitted:
            try:
                markets = [m for m, on in (('Amazon', amazon), ('Mercado Livre', ml)) if on]
                if not markets:
                    raise ValueError('Selecione pelo menos um marketplace.')
                payload = {
                    'request_id': request_id.strip(), 'need': need.strip(), 'category': category,
                    'audience': audience.strip(), 'segment': segment,
                    'min_price': float(minimum.replace(',', '.')),
                    'max_price': float(maximum.replace(',', '.')),
                    'locality': locality.strip(), 'marketplaces': markets,
                }
                _safe_call('Briefing salvo em Research', lambda: studio.research_brief(payload))
            except (ValueError, TypeError) as exc:
                st.error(str(exc))

    if brief_ids:
        st.subheader('Briefings persistidos')
        for brief_id in brief_ids:
            b = next(x for x in briefs if x['id'] == brief_id)
            with st.expander(f"{brief_id} · {b.get('brief', {}).get('need', 'Briefing')}"):
                st.json(b)
                if st.button('Carregar candidatos e estado', key=f'load_research_{brief_id}'):
                    try:
                        _show_research_result(studio.research_detail({'request_id': brief_id}))
                    except Exception as exc:
                        st.error(str(exc)[:400])
                if st.button('Executar gate local (sem transporte externo)', key=f'run_research_{brief_id}'):
                    _safe_call('Gate local executado', lambda: studio.research_run({'request_id': brief_id}))

        st.subheader('Importar material documental autorizado')
        st.caption('O JSON precisa obedecer ao contrato Research existente (`sources` + `extraction`). A importação é rotulada como documento autorizado, não pesquisa online; fontes e trechos devem ser verdadeiros.')
        with st.form('research_material_form'):
            chosen_brief = st.selectbox('Briefing de destino', brief_ids)
            source_file = st.file_uploader('Arquivo JSON de material autorizado', type=['json'])
            authorized_file = st.checkbox('Tenho autorização para usar as fontes e confirmo que o material não contém credenciais/dados privados.')
            submitted = st.form_submit_button('Importar e validar evidências')
        if submitted:
            if source_file is None or not authorized_file:
                st.error('Selecione o JSON e confirme a autorização explícita.')
            else:
                try:
                    raw = json.loads(_read_upload(source_file).decode('utf-8-sig'))
                    payload = raw | {'request_id': chosen_brief, 'authorized': True}
                    _safe_call('Material enviado ao Research.material', lambda: studio.research_material(payload))
                except (ValueError, UnicodeDecodeError, TypeError) as exc:
                    st.error(f'Material inválido: {str(exc)[:300]}')
    else:
        st.info('Nenhum briefing persistido. Criar um briefing não inicia providers; o modo manual permanece disponível.')


def _alerts(studio: Studio) -> None:
    _header('Alertas', 'Avisos locais de dados que precisam de revisão; alertas não afirmam oportunidade, venda ou comissão.')
    if st.button('Analisar snapshot persistido e atualizar alertas', type='primary', key='sync_alerts'):
        _safe_call('Alertas sincronizados de forma idempotente', lambda: sync_review_alerts(studio))
    alerts = studio.store.list('radar_alert')
    alerts.sort(key=lambda a: (a.get('status') != 'ACTIVE', a.get('status') != 'ACKNOWLEDGED', a.get('created_at', '')))
    if not alerts:
        st.info('Nenhum alerta registrado. A análise é explícita; não há scanner ou scheduler de fundo.')
        return
    for alert in alerts:
        with st.expander(f"{alert['id']} · {alert.get('status')} · oferta {alert.get('offer_id')}"):
            st.write('**Sinais de revisão:** ' + '; '.join(alert.get('reasons') or []))
            st.json({'rule': alert.get('rule_id'), 'references': alert.get('references'),
                     'created_at': alert.get('created_at'), 'acknowledged_at': alert.get('acknowledged_at'),
                     'resolved_at': alert.get('resolved_at'), 'acknowledgement': alert.get('acknowledgement')})
            if alert.get('status') == 'ACTIVE':
                with st.form(f"ack_alert_{alert['id']}"):
                    note = st.text_input('Nota/motivo do reconhecimento')
                    submitted = st.form_submit_button('Reconhecer e registrar no histórico')
                if submitted:
                    _safe_call('Reconhecimento persistido', lambda a=alert, n=note: acknowledge_alert(
                        studio.store, a['id'], a['version'], n))


def _history(studio: Studio, state: dict) -> None:
    _header('Histórico', 'Revisões do Store, eventos recentes e hashes continuam no SQLite existente.')
    if state['audit']:
        st.dataframe([{
            'Seq.': e.get('seq'), 'Data UTC': e.get('at'), 'Ação': e.get('action'),
            'Referência': e.get('ref'), 'Hash': e.get('hash'),
        } for e in state['audit']], width='stretch', hide_index=True)
    else:
        st.info('Ainda não há eventos persistidos.')
    kinds = {
        'Produtos': 'product', 'Ofertas': 'offer', 'Briefings Research': 'research_brief',
        'Candidatos Research': 'research_candidate', 'Alertas': 'radar_alert',
        'Resultados reportados': 'result', 'Conteúdo': 'content', 'Campanhas': 'campaign',
        'Importações de campanha': 'campaign_import', 'Links-fonte de campanha': 'campaign_product_source',
        'Calendário-fonte de campanha': 'campaign_schedule_source',
        'Avaliações Product Intelligence': 'product_intelligence_assessment',
    }
    all_records = []
    for kind in kinds.values():
        all_records.extend((kind, item['id']) for item in studio.store.list(kind))
    if all_records:
        with st.form('history_select_form'):
            selected = st.selectbox('Entidade', all_records, format_func=lambda ref: f'{kinds.get(next((label for label,k in kinds.items() if k == ref[0]), ref[0]), ref[0])} · {ref[1]}')
            submitted = st.form_submit_button('Consultar revisões')
        if submitted:
            st.json(studio.store.history(selected[0], selected[1]))
    st.caption('O contrato legado de auditoria mostra até 100 eventos recentes; as revisões por entidade permanecem consultáveis pelo Store.history.')


def _settings(studio: Studio, store: Store) -> None:
    _header('Configurações', 'Estado de segurança e persistência do processo local. Segredos nunca são renderizados.')
    st.subheader('Providers e orçamento')
    status = studio.settings.status()
    st.json(status)
    st.info('Esta interface instancia Settings() com defaults fechados em cada execução; não lê credenciais de marketplace nem habilita provedores por ambiente.')
    st.subheader('Acesso local')
    st.write(f"Token configurado: **{'sim' if configured_token() else 'não'}**. O token nunca é mostrado. Para revogar uma sessão, remova/rotacione a variável e atualize/reinicie o processo.")
    if st.button('Sair desta sessão', key='logout_button'):
        st.session_state.pop(_PRODUCT_IMPORT_PREVIEW_KEY, None)
        st.session_state.pop(_PRODUCT_IMPORT_RESULT_KEY, None)
        logout(st.session_state)
        st.rerun()
    st.subheader('SQLite local')
    st.write(f'Banco local: `{store.path}`')
    st.caption('O banco local persiste entre reinícios neste computador. Não há sincronização, backup remoto ou garantia de durabilidade cloud.')
    if st.button('Criar backup SQLite local', key='backup_button'):
        _safe_call('Backup local validado pelo Store.backup', lambda: private_backup(store))


def main() -> None:
    st.set_page_config(page_title='ICS · Opportunity Radar', page_icon='◉', layout='wide', initial_sidebar_state='expanded')
    st.markdown(_STYLE, unsafe_allow_html=True)
    if not _ensure_login():
        return

    with st.sidebar:
        st.markdown('<div class="ics-brand">ICS · Radar local</div>', unsafe_allow_html=True)
        page = st.radio('Navegação', PAGE_NAMES, key='ics_page')
        st.caption('Single operator · SQLite · R$ 0 · providers OFF')

    default_db = Path(os.environ.get('LOCALAPPDATA') or Path.home()) / 'ICS-Studio' / 'studio.sqlite3'
    db_path = Path(os.environ.get('ICS_STUDIO_DB', str(default_db))).expanduser()
    store = None
    try:
        store = open_private_store(db_path)
        # Do not read provider secrets or enable transport from this UI.
        studio = Studio(store, settings=Settings())
        state = studio.state()
        if page == 'Visão Geral':
            _overview(studio, state)
        elif page == 'Opportunity Radar':
            _radar(studio)
        elif page == 'Produtos':
            _products(studio, state)
        elif page == 'Ofertas':
            _offers(studio, state)
        elif page == 'Conteúdo':
            render_content(studio)
        elif page == 'Pesquisa':
            _research(studio, state)
        elif page == 'Alertas':
            _alerts(studio)
        elif page == 'Histórico':
            _history(studio, state)
        elif page == 'Voice Intelligence':
            render_voice_intelligence(studio)
        elif page == 'Configurações':
            _settings(studio, store)
    except Exception as exc:
        st.error(f'Aplicação local indisponível: {str(exc)[:400]}')
    finally:
        if store is not None:
            try:
                store.db.close()
            except Exception:
                pass
