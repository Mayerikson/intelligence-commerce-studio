"""Immutable source/evidence revisions on ICS Store, not a second ResearchStore.
Adapted from Biblr source/evidence hash and reference validation, 66677c5.
"""
from ..store import digest, now
from ..providers import marketplace_url
from .contracts import text, stamp, seal, verify, observation_metadata


def get(store,kind,key):
    try:return store.get(kind,key)
    except ValueError:return None


def save(store,kind,key,body):
    old=get(store,kind,key)
    return store.put(kind,key,seal(body),old['version'] if old else 0)


def acquire(store,row,market,provider):
    url=marketplace_url(market,row['url'])
    observed=row.get('observed_at') or now()
    stamp(observed)
    method=row.get('method','search_snippet')
    if method not in ('search_snippet','official_api','authorized_document','human_declaration'):
        raise ValueError('research_invalid_method')
    # Provider input cannot claim privileged verification. Human review is separate.
    source=seal(dict(schema_version='ics.source.v1',url=url,canonical_url=url,
        title=text(row.get('title') or url,240),provider=text(provider,80),marketplace=market,
        method=method,observed_at=observed,**observation_metadata(row),limitation=text(row.get('limitation') or
        'Fonte não verificada; requer conferência humana.',1000)))
    source_id='S-'+digest(source)[:24]
    s=get(store,'research_source',source_id) or store.put('research_source',source_id,source)
    raw_text=row.get('excerpt') or row.get('text')
    text(raw_text,20000)
    body=seal(dict(schema_version='ics.evidence.v1',source_id=s['id'],source_version=s['version'],
        source_hash=s['record_hash'],url=url,text=raw_text,
        observed_at=observed,method=method,provider=s['provider'],limitation=s['limitation'],**observation_metadata(s)))
    key='E-'+digest(body)[:24]
    return get(store,'research_evidence',key) or store.put('research_evidence',key,body)


def resolve(store,ref):
    # Always retrieve the fixed revision, not a mutable latest record.
    records=store.history(ref['kind'],ref['id'])
    for revision in records:
        if revision['version']==ref['version']:
            record=revision['body']|dict(id=ref['id'],version=revision['version'])
            verify(record)
            if record['record_hash']!=ref['hash']:raise ValueError('research_reference_hash_mismatch')
            return record
    raise ValueError('research_reference_missing')


def reference(kind,record):
    verify(record)
    return dict(kind=kind,id=record['id'],version=record['version'],hash=record['record_hash'])


def verify_source_metadata(evidence, source):
    if any(evidence.get(k)!=source.get(k) for k in ('url','observed_at','method','provider','valid_until','conflict','validity_policy')):
        raise ValueError('research_source_metadata_mismatch')


def chain(store,candidate):
    verify(candidate)
    evidences=[resolve(store,r) for r in candidate['evidence_refs']]
    sources=[resolve(store,dict(kind='research_source',id=e['source_id'],
             version=e['source_version'],hash=e['source_hash'])) for e in evidences]
    for e,s in zip(evidences,sources):
        verify_source_metadata(e,s)
    by_id={e['id']:e for e in evidences}
    for obs in candidate['observations']:
        e=by_id[obs['evidence_id']]
        if e['version']!=obs['evidence_version'] or e['record_hash']!=obs['evidence_hash']:
            raise ValueError('research_observation_reference_mismatch')
        if obs['observed_at']!=e['observed_at'] or obs['method']!=e['method']:
            raise ValueError('research_observation_metadata_mismatch')
        merged=observation_metadata(e,obs)
        if merged['conflict']!=obs.get('conflict',False) or (e.get('valid_until') and
                (not obs.get('valid_until') or stamp(obs['valid_until'])>stamp(e['valid_until']))):
            raise ValueError('research_observation_metadata_mismatch')
        if obs['quote'] not in e['text']:raise ValueError('research_quote_not_in_evidence')
    return evidences,sources
