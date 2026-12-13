"""Bounded workflow on Store revisions/quota, with no automatic external activation."""
import json
import sqlite3
import time
from ..providers import ProviderBlocked, marketplace_url
from ..store import digest,now
from .contracts import brief, identifier, seal, verify, text, finite,stamp
from datetime import datetime,timezone,timedelta
from .evidence import get,save,acquire,chain,reference,resolve
from .extraction import extract,validate_extraction
from .ranking import compare


class Research:
    def __init__(self,studio):
        self.studio=studio;self.store=studio.store;self.settings=studio.settings

    def request(self,data):
        b=brief(data);key=b['request_id'];old=get(self.store,'research_brief',key)
        if old:
            verify(old)
            if old['brief']!=b:raise ValueError('research_request_id_conflict')
            return self.state(key)
        try:
            with self.store.atomic():
                self.store.put('research_brief',key,seal(dict(brief=b)),0)
                self.store.put('research_run',key,seal(dict(status='DRAFT',search_calls=0,search_cache_hits=0,llm_calls=0,
                    tokens_est=0,evidence_refs=[],candidate_ids=[],extraction=None,limitation=None)),0)
        except (ValueError,sqlite3.IntegrityError):
            existing=self.store.get('research_brief',key);verify(existing)
            if existing['brief']!=b:raise ValueError('research_request_id_conflict') from None
        return self.state(key)

    def run(self,data):
        key=identifier(data['request_id']);state=self.state(key);run=state['run']
        if run['status'] not in ('DRAFT',):return state
        if self.studio.search.name=='manual' or (self.studio.search.name=='brave' and not self.settings.research_external_authorized):
            save(self.store,'research_run',key,run|dict(status='BLOCKED',limitation='Fonte externa não configurada; importação autorizada é contingência.'))
            return self.state(key)
        b=state['brief']['brief'];start=time.monotonic()
        # Claim before any transport, including a crash after reservation.
        with self.store.atomic():
            latest=self.store.get('research_run',key)
            if latest['status']!='DRAFT':return self.state(key)
            run=save(self.store,'research_run',key,run|dict(status='RUNNING',started_at=now()))
        evidences=[]
        try:
            for market in b['marketplaces']:
                if run['search_calls']>=2 or time.monotonic()-start>=60:break
                query=f"{b['need']} {b['category']} {b['min_price']}-{b['max_price']} BRL site:"+('amazon.com.br' if market=='Amazon' else 'mercadolivre.com.br')
                cache_key='Q-'+digest([query,market,self.studio.search.name,self.settings.cache_namespace,self.settings.cache_config_version])[:24]
                cache_allowed=self.settings.cache_enabled and self.settings.research_search_cache_authorized
                cached=get(self.store,'research_query_cache',cache_key) if cache_allowed else None
                if cached:verify(cached)
                if cached and stamp(cached['expires_at'])>datetime.now(timezone.utc):
                    rows=cached['rows']
                    run=save(self.store,'research_run',key,run|dict(search_cache_hits=run.get('search_cache_hits',0)+1))
                else:
                    with self.store.atomic():
                        self.store.reserve('search',self.settings.max_requests)
                        run=save(self.store,'research_run',key,run|dict(search_calls=run['search_calls']+1))
                    rows=self.studio.search.search(query)
                    if isinstance(rows,list) and cache_allowed:
                        safe=[]
                        for row in rows[:10]:
                            try:marketplace_url(market,row['url'])
                            except (ValueError,KeyError,TypeError):continue
                            safe.append({k:row[k] for k in ('url','title','excerpt','observed_at','method','limitation') if k in row}|dict(observed_at=row.get('observed_at') or now()))
                        entries=self.store.list('research_query_cache')
                        payload=dict(rows=safe,expires_at=(datetime.now(timezone.utc)+timedelta(seconds=self.settings.cache_ttl_seconds)).isoformat())
                        size=len(json.dumps(payload).encode())
                        used=sum(len(json.dumps(e).encode()) for e in entries)
                        if size+used<=self.settings.cache_max_bytes and (cached or len(entries)<self.settings.cache_max_entries):
                            save(self.store,'research_query_cache',cache_key,payload)
                        rows=safe
                if not isinstance(rows,list):raise ValueError('research_invalid_search_contract')
                for row in rows[:10]:
                    try:marketplace_url(market,row['url'])
                    except (ValueError,KeyError,TypeError):continue
                    e=acquire(self.store,row,market,self.studio.search.name)
                    if e['id'] not in [x['id'] for x in evidences]:
                        evidences.append(e)
                        run=save(self.store,'research_run',key,run|dict(evidence_refs=[reference('research_evidence',v) for v in evidences]))
            run=save(self.store,'research_run',key,run|dict(evidence_refs=[reference('research_evidence',e) for e in evidences]))
            if not evidences:
                save(self.store,'research_run',key,run|dict(status='COMPLETED',limitation='Nenhuma fonte elegível encontrada.'))
                return self.state(key)
            if time.monotonic()-start>=60:raise ValueError('research_deadline_exceeded')
            model=self.studio.intelligence
            if hasattr(model,'for_purpose'):model=model.for_purpose('product_research')
            if not hasattr(model,'complete_json'):raise ProviderBlocked('research_structured_model_unavailable')
            # Reserve a conservative 6000-token estimate before inference. No retries.
            run=save(self.store,'research_run',key,run|dict(llm_calls=1,tokens_est=6000))
            candidates,meta=extract(model,evidences,b,key+'-extract')
            if time.monotonic()-start>=60:raise ValueError('research_deadline_exceeded')
            self._candidates(key,run,candidates,dict(extraction=meta,llm_calls=meta['transport_calls'],
                llm_reserved_calls=1,llm_cache_hits=int(meta['transport_calls']==0)))
        except (ProviderBlocked,ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
            # No exception/provider text persisted: it may contain secrets.
            current=self.store.get('research_run',key)
            if current['status']=='UNKNOWN':return self.state(key)
            save(self.store,'research_run',key,current|dict(status='REVIEW_REQUIRED',
                limitation='Pesquisa/extração bloqueada ou inválida; evidências preservadas para revisão.'))
        return self.state(key)

    def material(self,data):
        """Explicit authorized-document contingency, never reported as online search."""
        key=identifier(data['request_id']);state=self.state(key)
        if state['run']['status'] not in ('DRAFT','BLOCKED'):raise ValueError('research_run_already_processed')
        if data.get('authorized') is not True:raise ValueError('research_material_authorization_required')
        rows=data['sources']
        if not isinstance(rows,list) or not 1<=len(rows)<=20:raise ValueError('research_material_limit')
        with self.store.atomic():
            evidences=[]
            for row in rows:
                if row['marketplace'] not in state['brief']['brief']['marketplaces']:raise ValueError('research_marketplace_not_selected')
                e=acquire(self.store,row|dict(method='authorized_document'),row['marketplace'],'authorized_import')
                evidences.append(e)
            # Index-based source references simplify safe import without inventing evidence IDs.
            raw=json.loads(json.dumps(data['extraction']))
            for c in raw.get('candidates',[]):
                for o in c.get('observations',[]):
                    index=o.pop('source_index')
                    if type(index) is not int or not 0<=index<len(evidences):raise ValueError('research_source_index_invalid')
                    o['evidence_id']=evidences[index]['id']
            candidates=validate_extraction(raw,evidences,state['brief']['brief'])
            run=state['run']|dict(evidence_refs=[reference('research_evidence',e) for e in evidences])
            self._candidates(key,run,candidates,dict(mode='AUTHORIZED_IMPORT',limitation='Contingência documental; não é pesquisa online.'))
        return self.state(key)

    def _candidates(self,key,run,candidates,changes):
        ids=[]
        with self.store.atomic():
            if self.store.get('research_run',key)['status']=='UNKNOWN':raise ValueError('research_uncertain_run')
            for body in candidates:
                ident='C-'+digest([key,body])[:24]
                if not get(self.store,'research_candidate',ident):save(self.store,'research_candidate',ident,body)
                ids.append(ident)
            save(self.store,'research_run',key,run|changes|dict(status='REVIEW_REQUIRED',candidate_ids=list(dict.fromkeys(ids))))

    def review(self,data):
        c=self.store.get('research_candidate',identifier(data['id']));verify(c);chain(self.store,c)
        if data['version']!=c['version']:raise ValueError('research_stale_candidate')
        note=text(data['note'],1000)
        if data.get('sources_checked') is not True:raise ValueError('research_review_requires_sources')
        selected=data.get('verified_fields',[])
        if not isinstance(selected,list) or set(selected)-{o['field'] for o in c['observations']}:raise ValueError('research_invalid_verified_fields')
        obs=[o|dict(verified=o['field'] in selected,confidence='HUMAN_REVIEWED' if o['field'] in selected else 'UNVERIFIED') for o in c['observations']]
        review=dict(note=note,at=now(),sources_checked=True,
            need_checked=data.get('need_checked') is True,identity_checked=data.get('identity_checked') is True,
            need_score=finite(data['need_score'],100) if data.get('need_checked') is True else None,
            identity_score=finite(data['identity_score'],100) if data.get('identity_checked') is True else None,
            delivery_checked=data.get('delivery_checked') is True,delivery_score=finite(data['delivery_score'],100) if data.get('delivery_checked') is True else None,
            eligibility_checked=data.get('eligibility_checked') is True,channel_checked=data.get('channel_checked') is True,
            channel=data.get('channel'))
        if review['channel_checked'] and review['channel'] not in self.studio.state()['channels']:raise ValueError('research_invalid_channel')
        self.store.put('research_candidate',c['id'],seal(c|dict(observations=obs,review=review)),c['version'])
        return self.state(c['brief_id'])

    def state(self,key):
        b=self.store.get('research_brief',identifier(key));run=self.store.get('research_run',key)
        verify(b);verify(run)
        if run['status']=='RUNNING' and (datetime.now(timezone.utc)-stamp(run['started_at'])).total_seconds()>60:
            run=save(self.store,'research_run',key,run|dict(status='UNKNOWN',limitation='Reserva incerta após interrupção; reenvio automático bloqueado.'))
        candidates=[self.store.get('research_candidate',i) for i in run['candidate_ids']]
        for c in candidates:chain(self.store,c)
        evidences=[resolve(self.store,r) for r in run['evidence_refs']]
        sources=[resolve(self.store,dict(kind='research_source',id=e['source_id'],version=e['source_version'],hash=e['source_hash'])) for e in evidences]
        return dict(brief=b,run=run,evidences=evidences,sources=sources,items=compare(candidates,b['brief']))
