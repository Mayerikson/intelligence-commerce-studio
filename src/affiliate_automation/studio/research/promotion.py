"""Atomic promotion retaining complete versioned evidence outside legacy projections."""
import sqlite3
from ..store import digest,now
from .contracts import identifier,verify,eligible,stamp
from .evidence import get,save,chain,reference,resolve
from .ranking import indicators


def promote(studio,data):
    store=studio.store
    if data.get('approved') is not True:raise ValueError('research_human_approval_required')
    selections=data['candidates']
    if not isinstance(selections,list) or not 1<=len(selections)<=5:raise ValueError('research_selection_limit')
    if len({x['id'] for x in selections})!=len(selections):raise ValueError('research_duplicate_selection')
    signature=digest([selections,data.get('existing_product_id'),data.get('product_version')])
    key='PR-'+signature[:24]
    old=get(store,'research_promotion',key)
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
                status='approved',evidence=projections,image=existing.get('image') if existing else None,
                legacy_status=existing.get('legacy_status') if existing else None,version=existing['version'] if existing else 0))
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
                        evidence_hash=o['evidence_hash'],method=o['method'],observed_at=o['observed_at'],
                        origin=unique_e[o['evidence_id']]['url'],destination_kind='offer' if o['field'] not in ('name','variant','category','image') else 'product',
                        destination_id=offer['id'] if o['field'] not in ('name','variant','category','image') else p['id'],
                        source_value=o['value'],projected_value=offer.get(o['field']) if o['field'] not in ('name','variant','category','image') else p.get(o['field']),
                        transform='name_plus_variant' if o['field'] in ('name','variant') else 'brief_category' if o['field']=='category' else 'image_not_imported_without_rights' if o['field']=='image' else 'verified_value_or_null'))
            body=dict(schema_version='ics.promotion.v1',status='COMPLETED',request_id=candidates[0]['brief_id'],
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
    verify(manifest)
    if digest(manifest['approval_payload'])!=manifest['approval_hash']:raise ValueError('research_approval_hash_mismatch')
    for field in ('sources','evidences','candidates'):
        for ref in manifest[field]:resolve(store,ref)
    resolve(store,manifest['brief'])
    for dest in manifest['destinations']:
        rows=store.history(dest['kind'],dest['id'])
        row=next((r for r in rows if r['version']==dest['version']),None)
        if row is None or digest(row['body'])!=dest['hash']:raise ValueError('research_destination_hash_mismatch')
    expected_e=set();expected_s=set()
    for ref in manifest['candidates']:
        c=resolve(store,ref);evidences,sources=chain(store,c)
        expected_e.update((e['id'],e['version'],e['record_hash']) for e in evidences)
        expected_s.update((v['id'],v['version'],v['record_hash']) for v in sources)
    actual=lambda refs:{(v['id'],v['version'],v['hash']) for v in refs}
    if actual(manifest['evidences'])!=expected_e or actual(manifest['sources'])!=expected_s:raise ValueError('research_incomplete_manifest')
    for mapping in manifest['field_mapping']:
        c=resolve(store,mapping['candidate'])
        o=next(o for o in c['observations'] if o['field']==mapping['field'])
        if digest(o)!=mapping['observation_hash']:raise ValueError('research_mapping_mismatch')
        e=resolve(store,dict(kind='research_evidence',id=o['evidence_id'],version=o['evidence_version'],hash=o['evidence_hash']))
        if mapping['origin']!=e['url'] or mapping['method']!=o['method'] or mapping['observed_at']!=o['observed_at']:
            raise ValueError('research_mapping_origin_mismatch')
        dest=next(d for d in manifest['destinations'] if d['kind']==mapping['destination_kind'] and d['id']==mapping['destination_id'])
        body=next(r['body'] for r in store.history(dest['kind'],dest['id']) if r['version']==dest['version'])
        if mapping['projected_value']!=body.get(o['field']):raise ValueError('research_projection_value_mismatch')
        if dest['kind']=='product':
            cb=resolve(store,manifest['brief'])['brief'];ob={x['field']:x for x in c['observations']}
            expected_name=ob['name']['value']+' — '+ob['variant']['value']
            if body['name']!=expected_name or body['category']!=cb['category'] or body['audience']!=cb['audience'] or body['historical_segment']!=cb['segment']:
                raise ValueError('research_product_projection_mismatch')
        if mapping['source_value']!=o['value']:raise ValueError('research_mapping_value_mismatch')
        if dest['kind']=='offer' and o['field'] in ('price','commission_percent','rating','review_count','available','seller','delivery','external_id'):
            expected=o['value'] if eligible(o,stamp(manifest['approved_at'])) else None
            if body.get(o['field'])!=expected:raise ValueError('research_destination_value_mismatch')
    return True
