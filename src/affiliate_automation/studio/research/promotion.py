"""Atomic promotion retaining complete versioned evidence outside legacy projections."""
import sqlite3
from ..store import digest,now
from ..service import evidence as project_evidence
from .contracts import identifier,verify,eligible,stamp
from .evidence import get,save,chain,reference,resolve
from .ranking import indicators


def promote(studio,data):
    store=studio.store
    if data.get('approved') is not True:raise ValueError('research_human_approval_required')
    selections=data['candidates']
    if not isinstance(selections,list) or not 1<=len(selections)<=5:raise ValueError('research_selection_limit')
    if len({x['id'] for x in selections})!=len(selections):raise ValueError('research_duplicate_selection')
    selections=sorted(selections,key=lambda x:x['id'])
    signature=digest([selections,data.get('existing_product_id'),data.get('product_version')])
    key='PR-'+signature[:24]
    old=get(store,'research_promotion',key)
    # Read old ordered v1 approvals without rewriting their IDs, payloads or histories.
    if old is None:
        for prior in store.list('research_promotion'):
            payload=prior.get('approval_payload')
            if payload and sorted(payload[0],key=lambda x:x['id'])==selections and payload[1:]==[data.get('existing_product_id'),data.get('product_version')]:
                old=prior;break
    if old:
        validate_manifest(store,old)
        return old
    candidates=[];all_e=[];all_s=[];field_mapping=[]
    for selection in selections:
        c=store.get('research_candidate',identifier(selection['id']));verify(c)
        if c['version']!=selection['version'] or c['record_hash']!=selection['hash']:
            raise ValueError('research_stale_approval')
        b=store.get('research_brief',c['brief_id']);verify(b)
        if c['brief_hash']!=digest(b['brief']):raise ValueError('research_brief_mismatch')
        e,s=chain(store,c)
        if indicators(c,b['brief'])['fit']['state']!='COMPARABLE':raise ValueError('research_insufficient_data')
        candidates.append(c);all_e.extend(e);all_s.extend(s)
    if len({c['brief_id'] for c in candidates})!=1:raise ValueError('research_context_mismatch')
    observations=[{o['field']:o for o in c['observations']} for c in candidates]
    identity=lambda obs:(obs['name']['value'],obs['variant']['value'])
    if len({identity(o) for o in observations})!=1:raise ValueError('research_different_products')
    display=' — '.join(identity(observations[0]))
    if len(display)>240:raise ValueError('research_product_name_too_long')
    product_id=data.get('existing_product_id') or 'P-R-'+digest(identity(observations[0]))[:20]
    existing=get(store,'product',product_id)
    if existing and (data.get('existing_product_id')!=product_id or data.get('product_version')!=existing['version']):
        raise ValueError('research_existing_product_requires_explicit_version')
    if existing and existing['name']!=display:raise ValueError('research_existing_product_identity_conflict')
    unique_e={e['id']:e for e in all_e};unique_s={s['id']:s for s in all_s}
    previous=existing['evidence'] if existing else []
    projections=list(previous);projection_map=[]
    for e in unique_e.values():
        item=dict(url=e['url'],observed_at=e['observed_at'],fact=e['text'][:2000],
                  limitation=('Projeção resumida; prova integral ligada ao manifesto. '+e['limitation'])[:1000])
        item=project_evidence([item])[0]
        index=None
        if item in projections:index=projections.index(item)
        elif len(projections)<30:index=len(projections);projections.append(item)
        projection_map.append(dict(evidence=reference('research_evidence',e),projection_index=index,
            summarized=len(e['text'])>2000,omitted_from_projection=index is None))
    if not any(p['projection_index'] is not None for p in projection_map):raise ValueError('research_projection_limit_preserve_existing')
    if existing and existing['historical_segment']!=b['brief']['segment']:
        raise ValueError('research_historical_segment_conflict')
    try:
        with store.atomic():
            for c in candidates:
                current=store.get('research_candidate',c['id'])
                if current['version']!=c['version'] or current['record_hash']!=c['record_hash']:
                    raise ValueError('research_stale_approval')
            # Existing unique revisions PK claims the promotion before creating destinations.
            claimed=store.put('research_promotion',key,dict(status='PENDING'),0)
            p=studio.product(dict(id=product_id,name=display,category=b['brief']['category'],
                audience=b['brief']['audience'],historical_segment=b['brief']['segment'],
                status='candidate',evidence=projections,image=existing.get('image') if existing else None,
                legacy_status=existing.get('legacy_status') if existing else None,version=existing['version'] if existing else 0))
            # Research approval is explicit, but catalog approval must still traverse
            # the single owner-approval contract used by every other product workflow.
            p=studio.approve_product(dict(
                id=p['id'], version=p['version'],
                identity_checked=True, evidence_checked=True,
                category_checked=True, rights_checked=True,
                owner_note='Aprovação humana explícita dos candidatos de pesquisa; '
                           'evidências e limitações preservadas no manifesto.',
            ))
            destinations=[dict(kind='product',id=p['id'],version=p['version'],hash=digest({k:v for k,v in p.items() if k not in ('id','version')}))]
            for c,obs in zip(candidates,observations):
                values={k:o['value'] if eligible(o) else None for k,o in obs.items()}
                if not values.get('external_id'):raise ValueError('research_offer_identity_unknown')
                offer_id='O-'+digest([c['marketplace'],values['external_id']])[:20]
                old_offer=get(store,'offer',offer_id)
                if old_offer:raise ValueError('research_existing_offer_requires_separate_reconciliation')
                offer=studio.offer(dict(product_id=p['id'],marketplace=c['marketplace'],
                    external_id=values['external_id'],url=c['url'],seller=values.get('seller'),
                    price=values.get('price'),commission_percent=values.get('commission_percent'),
                    rating=values.get('rating'),review_count=values.get('review_count'),
                    available=values.get('available'),delivery=values.get('delivery'),evidence=projections,
                    criteria={}))
                destinations.append(dict(kind='offer',id=offer['id'],version=offer['version'],hash=digest({k:v for k,v in offer.items() if k not in ('id','version')})))
                for o in c['observations']:
                    field_mapping.append(dict(candidate=reference('research_candidate',c),field=o['field'],
                        observation_hash=digest(o),evidence_id=o['evidence_id'],evidence_version=o['evidence_version'],
                        evidence_hash=o['evidence_hash'],method=o['method'],observed_at=o['observed_at'],valid_until=o.get('valid_until'),
                        conflict=o.get('conflict',False),validity_policy=o.get('validity_policy'),
                        origin=unique_e[o['evidence_id']]['url'],destination_kind='offer' if o['field'] not in ('name','variant','category','image') else 'product',
                        destination_id=offer['id'] if o['field'] not in ('name','variant','category','image') else p['id'],
                        source_value=o['value'],projected_value=offer.get(o['field']) if o['field'] not in ('name','variant','category','image') else p.get(o['field']),
                        transform='name_plus_variant' if o['field'] in ('name','variant') else 'brief_category' if o['field']=='category' else 'image_not_imported_without_rights' if o['field']=='image' else 'verified_value_or_null'))
            body=dict(schema_version='ics.promotion.v2',status='COMPLETED',request_id=candidates[0]['brief_id'],
                approved_by='owner',approved_at=now(),approval_hash=signature,
                approval_payload=[selections,data.get('existing_product_id'),data.get('product_version')],
                brief=reference('research_brief',b),candidates=[reference('research_candidate',c) for c in candidates],
                evidences=[reference('research_evidence',e) for e in unique_e.values()],
                sources=[reference('research_source',s) for s in unique_s.values()],
                recommendations=[dict(candidate_id=c['id'],indicators=indicators(c,b['brief'])) for c in candidates],
                destinations=destinations,field_mapping=field_mapping,projection_map=projection_map)
            manifest=save(store,'research_promotion',key,body)
            validate_manifest(store,manifest)
        return manifest
    except sqlite3.IntegrityError:
        old=get(store,'research_promotion',key)
        if old and old.get('status')=='COMPLETED':validate_manifest(store,old);return old
        raise ValueError('research_promotion_conflict') from None


def validate_manifest(store,manifest):
    try:return _validate_manifest(store,manifest)
    except (KeyError,TypeError,IndexError,StopIteration) as exc:
        raise ValueError('research_invalid_manifest_structure') from None


def _validate_manifest(store,manifest):
    verify(manifest)
    if manifest['status']!='COMPLETED' or manifest['approved_by']!='owner':raise ValueError('research_invalid_approval')
    approved_at=stamp(manifest['approved_at'])
    payload=manifest['approval_payload']
    if len(payload)!=3 or digest(payload)!=manifest['approval_hash']:raise ValueError('research_approval_hash_mismatch')
    candidates=[resolve(store,r) for r in manifest['candidates']]
    if not 1<=len(candidates)<=5 or len({c['id'] for c in candidates})!=len(candidates):raise ValueError('research_invalid_candidates')
    selections=sorted(payload[0],key=lambda v:v['id'])
    expected_selections=sorted([dict(id=c['id'],version=c['version'],hash=c['record_hash']) for c in candidates],key=lambda v:v['id'])
    if digest(selections)!=digest(expected_selections):raise ValueError('research_approval_candidate_mismatch')
    b=resolve(store,manifest['brief'])
    if manifest['request_id']!=b['id']:raise ValueError('research_context_mismatch')
    expected_e=set();expected_s=set();evidence_by_id={}
    for c in candidates:
        if c['brief_id']!=b['id'] or c['brief_hash']!=digest(b['brief']):raise ValueError('research_context_mismatch')
        if indicators(c,b['brief'],approved_at)['fit']['state']!='COMPARABLE':raise ValueError('research_insufficient_data')
        evidences,sources=chain(store,c)
        evidence_by_id.update({e['id']:e for e in evidences})
        expected_e.update((e['id'],e['version'],e['record_hash']) for e in evidences)
        expected_s.update((v['id'],v['version'],v['record_hash']) for v in sources)
    expected_recommendations=[dict(candidate_id=c['id'],indicators=indicators(c,b['brief'],approved_at)) for c in candidates]
    if manifest['schema_version']=='ics.promotion.v1':
        for rec in expected_recommendations:rec['indicators'].pop('effective_values',None)
    if digest(manifest['recommendations'])!=digest(expected_recommendations):raise ValueError('research_recommendation_mismatch')
    def actual(refs,kind):
        if any(r['kind']!=kind for r in refs):raise ValueError('research_reference_kind_mismatch')
        result={(v['id'],v['version'],v['hash']) for v in refs}
        if len(result)!=len(refs):raise ValueError('research_duplicate_reference')
        for ref in refs:resolve(store,ref)
        return result
    if actual(manifest['evidences'],'research_evidence')!=expected_e or actual(manifest['sources'],'research_source')!=expected_s:
        raise ValueError('research_incomplete_manifest')
    if any(r['kind']!='research_candidate' for r in manifest['candidates']) or manifest['brief']['kind']!='research_brief':
        raise ValueError('research_reference_kind_mismatch')
    destinations={}
    for dest in manifest['destinations']:
        ident=(dest['kind'],dest['id'])
        if ident in destinations or dest['kind'] not in ('product','offer'):raise ValueError('research_invalid_destinations')
        row=next(r for r in store.history(*ident) if r['version']==dest['version'])
        if digest(row['body'])!=dest['hash']:raise ValueError('research_destination_hash_mismatch')
        destinations[ident]=row['body']
    products=[(ident,body) for ident,body in destinations.items() if ident[0]=='product']
    if len(products)!=1 or len(destinations)!=len(candidates)+1:raise ValueError('research_incomplete_destinations')
    (product_kind,product_id),product=products[0]
    expected_pairs={(c['id'],o['field']) for c in candidates for o in c['observations']}
    mappings=manifest['field_mapping']
    if len(mappings)!=len(expected_pairs) or {(m['candidate']['id'],m['field']) for m in mappings}!=expected_pairs:
        raise ValueError('research_incomplete_field_mapping')
    candidate_by_id={c['id']:c for c in candidates}
    used_offers=set()
    for c in candidates:
        obs={o['field']:o for o in c['observations']}
        if not eligible(obs.get('external_id'),approved_at):raise ValueError('research_offer_identity_unknown')
        offer_id='O-'+digest([c['marketplace'],obs['external_id']['value']])[:20]
        if offer_id in used_offers:raise ValueError('research_duplicate_offer')
        used_offers.add(offer_id)
        offer=destinations[('offer',offer_id)]
        if offer['product_id']!=product_id or offer['marketplace']!=c['marketplace'] or offer['url']!=c['url']:
            raise ValueError('research_offer_projection_mismatch')
        if offer['evidence']!=product['evidence']:raise ValueError('research_projection_evidence_mismatch')
        if (product['name']!=obs['name']['value']+' — '+obs['variant']['value'] or
            product['category']!=b['brief']['category'] or product['audience']!=b['brief']['audience'] or
            product['historical_segment']!=b['brief']['segment']):raise ValueError('research_product_projection_mismatch')
        for field in ('price','commission_percent','rating','review_count','available','seller','delivery','external_id'):
            expected=obs[field]['value'] if eligible(obs.get(field),approved_at) else None
            if digest(offer.get(field))!=digest(expected):raise ValueError('research_destination_value_mismatch')
    for mapping in mappings:
        c=candidate_by_id[mapping['candidate']['id']]
        if mapping['candidate']!=reference('research_candidate',c):raise ValueError('research_mapping_candidate_mismatch')
        o=next(o for o in c['observations'] if o['field']==mapping['field'])
        e=evidence_by_id[o['evidence_id']]
        kind='product' if o['field'] in ('name','variant','category','image') else 'offer'
        obs={v['field']:v for v in c['observations']}
        dest_id=product_id if kind=='product' else 'O-'+digest([c['marketplace'],obs['external_id']['value']])[:20]
        transform=('name_plus_variant' if o['field'] in ('name','variant') else 'brief_category' if o['field']=='category'
                   else 'image_not_imported_without_rights' if o['field']=='image' else 'verified_value_or_null')
        expected=dict(candidate=reference('research_candidate',c),field=o['field'],observation_hash=digest(o),
            evidence_id=o['evidence_id'],evidence_version=o['evidence_version'],evidence_hash=o['evidence_hash'],
            method=o['method'],observed_at=o['observed_at'],origin=e['url'],destination_kind=kind,destination_id=dest_id,
            source_value=o['value'],projected_value=destinations[(kind,dest_id)].get(o['field']),transform=transform)
        if manifest['schema_version']=='ics.promotion.v2':
            expected.update(valid_until=o.get('valid_until'),conflict=o.get('conflict',False),validity_policy=o.get('validity_policy'))
        elif manifest['schema_version']!='ics.promotion.v1':raise ValueError('research_manifest_schema')
        if digest(mapping)!=digest(expected):raise ValueError('research_mapping_mismatch')
    projections=manifest['projection_map']
    if len(projections)!=len(expected_e) or {digest(p['evidence']) for p in projections}!={digest(reference('research_evidence',e)) for e in evidence_by_id.values()}:
        raise ValueError('research_incomplete_projection_map')
    for projection in projections:
        e=resolve(store,projection['evidence']);index=projection['projection_index']
        item=dict(url=e['url'],observed_at=e['observed_at'],fact=e['text'][:2000],
            limitation=('Projeção resumida; prova integral ligada ao manifesto. '+e['limitation'])[:1000])
        item=project_evidence([item])[0]
        if projection['summarized']!=(len(e['text'])>2000) or projection['omitted_from_projection']!=(index is None):
            raise ValueError('research_projection_flag_mismatch')
        if index is None:
            if len(product['evidence'])<30 or item in product['evidence']:raise ValueError('research_invalid_projection_omission')
        elif type(index) is not int or index<0 or product['evidence'][index]!=item:
            raise ValueError('research_projection_value_mismatch')
    return True
