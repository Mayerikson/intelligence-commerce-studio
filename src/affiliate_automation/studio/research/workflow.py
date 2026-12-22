"""Bounded workflow on Store revisions/quota, with no automatic external activation."""
import json
import sqlite3
import time
from uuid import uuid4
from ..providers import ProviderBlocked, marketplace_url
from ..marketplace_registry import research_domain
from ..store import digest,now
from .contracts import brief, identifier, seal, verify, text, finite,stamp
from datetime import datetime,timezone,timedelta
from .evidence import get,save,acquire,chain,reference,resolve
from .extraction import extract,validate_extraction
from .ranking import compare
from ..policy import AuthorizationPolicy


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

    def _owned(self,run):
        """Fence obsolete workers; a response never grants a new execution lease."""
        latest=self.store.get('research_run',run['id']);verify(latest)
        if (latest['status']!='RUNNING' or latest['version']!=run['version'] or
            latest.get('worker_id')!=run.get('worker_id') or not run.get('worker_id') or
            (datetime.now(timezone.utc)-stamp(latest['started_at'])).total_seconds()>=60):
            raise ValueError('research_worker_fenced')
        return latest

    def _advance(self,run,**changes):
        with self.store.atomic():
            self._owned(run)
            return self.store.put('research_run',run['id'],seal(run|changes),run['version'])

    def run(self,data):
        key=identifier(data['request_id']);state=self.state(key);run=state['run']
        if run['status']!='DRAFT':return state
        policy=AuthorizationPolicy(self.settings)
        try:
            policy.require_search()
            policy.require_inference('product_research')
            intelligence=self.studio.intelligence
            if hasattr(intelligence,'for_purpose'):
                intelligence=intelligence.for_purpose('product_research')
            preflight=getattr(intelligence,'preflight',None)
            if callable(preflight):
                preflight()
            blocked=self.studio.search.name=='manual'
        except (ProviderBlocked,ValueError):
            # Missing credentials, stale evidence or invalid model configuration
            # must block before a search reservation is consumed.
            blocked=True
        with self.store.atomic():
            latest=self.store.get('research_run',key)
            if latest['version']!=run['version'] or latest['status']!='DRAFT':return self.state(key)
            changes=(dict(status='BLOCKED',limitation='Pesquisa estruturada bloqueada por configuração/autorização; use material manual autorizado.')
                     if blocked else dict(status='RUNNING',started_at=now(),worker_id=uuid4().hex))
            run=self.store.put('research_run',key,seal(run|changes),run['version'])
        if blocked:return self.state(key)
        b=state['brief']['brief'];evidences=[]
        try:
            for market in b['marketplaces']:
                self._owned(run)
                if run['search_calls']>=2:break
                query=f"{b['need']} {b['category']} {b['min_price']}-{b['max_price']} BRL site:"+research_domain(market)
                cache_key='Q-'+digest([query,market,self.studio.search.name,self.settings.cache_namespace,self.settings.cache_config_version])[:24]
                cache_allowed=policy.cache_allowed('search')
                cached=get(self.store,'research_query_cache',cache_key) if cache_allowed else None
                if cached:verify(cached)
                if cached and stamp(cached['expires_at'])>datetime.now(timezone.utc):
                    rows=cached['rows']
                    run=self._advance(run,search_cache_hits=run.get('search_cache_hits',0)+1)
                else:
                    # Commit one dispatch permit with its quota. UNKNOWN revokes all subsequent permits.
                    with self.store.atomic():
                        self._owned(run)
                        policy.require_search()
                        self.store.reserve('search',self.settings.max_requests)
                        run=self._advance(run,search_calls=run['search_calls']+1)
                    self._owned(run)
                    policy.require_search()
                    rows=self.studio.search.search(query)
                    self._owned(run)  # Late responses cannot write cache, evidence or candidates.
                    if isinstance(rows,list) and cache_allowed:
                        safe=[]
                        for row in rows[:10]:
                            try:marketplace_url(market,row['url'])
                            except (ValueError,KeyError,TypeError):continue
                            safe.append({k:row[k] for k in ('url','title','excerpt','observed_at','method','limitation','valid_until','conflict') if k in row}|dict(observed_at=row.get('observed_at') or now()))
                        entries=self.store.list('research_query_cache')
                        payload=dict(rows=safe,expires_at=(datetime.now(timezone.utc)+timedelta(seconds=self.settings.cache_ttl_seconds)).isoformat())
                        size=len(json.dumps(payload).encode());used=sum(len(json.dumps(e).encode()) for e in entries)
                        if size+used<=self.settings.cache_max_bytes and (cached or len(entries)<self.settings.cache_max_entries):
                            with self.store.atomic():
                                self._owned(run);save(self.store,'research_query_cache',cache_key,payload)
                        rows=safe
                if not isinstance(rows,list):raise ValueError('research_invalid_search_contract')
                for row in rows[:10]:
                    try:marketplace_url(market,row['url'])
                    except (ValueError,KeyError,TypeError):continue
                    with self.store.atomic():
                        self._owned(run)
                        e=acquire(self.store,row,market,self.studio.search.name)
                        if e['id'] not in [x['id'] for x in evidences]:
                            evidences.append(e)
                            run=self._advance(run,evidence_refs=[reference('research_evidence',v) for v in evidences])
            if not evidences:
                self._advance(run,status='COMPLETED',limitation='Nenhuma fonte elegível encontrada.')
                return self.state(key)
            self._owned(run)
            model=self.studio.intelligence
            if hasattr(model,'for_purpose'):model=model.for_purpose('product_research')
            if not hasattr(model,'complete_json'):raise ProviderBlocked('research_structured_model_unavailable')
            policy.require_inference('product_research')
            run=self._advance(run,llm_calls=1,tokens_est=6000)
            candidates,meta=extract(model,evidences,b,key+'-extract',before_call=lambda:(self._owned(run),policy.require_inference('product_research')))
            self._owned(run)
            self._candidates(key,run,candidates,dict(extraction=meta,llm_calls=meta['transport_calls'],
                llm_reserved_calls=1,llm_cache_hits=int(meta['transport_calls']==0)))
        except (ProviderBlocked,ValueError,KeyError,TypeError,AttributeError,OSError):
            # Only the current worker may close its run. Never revive UNKNOWN or echo provider text.
            try:
                self._advance(run,status='REVIEW_REQUIRED',
                    limitation='Pesquisa/extração bloqueada ou inválida; evidências preservadas para revisão.')
            except ValueError:pass
        return self.state(key)

    def material(self,data):
        """Explicit authorized-document contingency, never reported as online search."""
        key=identifier(data['request_id']);state=self.state(key)
        if state['run']['status'] not in ('DRAFT','BLOCKED'):raise ValueError('research_run_already_processed')
        AuthorizationPolicy.require_manual_import(data.get('authorized'))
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
            current=self.store.get('research_run',key)
            if run['status']=='RUNNING':self._owned(run)
            elif current['version']!=run['version'] or current['status'] not in ('DRAFT','BLOCKED'):
                raise ValueError('research_run_already_processed')
            for body in candidates:
                ident='C-'+digest([key,body])[:24]
                if not get(self.store,'research_candidate',ident):save(self.store,'research_candidate',ident,body)
                ids.append(ident)
            self.store.put('research_run',key,seal(run|changes|dict(status='REVIEW_REQUIRED',candidate_ids=list(dict.fromkeys(ids)))),run['version'])

    def review(self,data):
        c=self.store.get('research_candidate',identifier(data['id']));verify(c);chain(self.store,c)
        if data['version']!=c['version']:raise ValueError('research_stale_candidate')
        if c.get('decision',{}).get('status')=='REJECTED':raise ValueError('research_candidate_rejected')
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

    def reject(self,data):
        c=self.store.get('research_candidate',identifier(data['id']));verify(c);chain(self.store,c)
        if data['version']!=c['version'] or data['hash']!=c['record_hash']:
            raise ValueError('research_stale_candidate')
        note=text(data['note'],1000)
        if c.get('decision',{}).get('status')=='REJECTED':raise ValueError('research_candidate_rejected')
        self.store.put('research_candidate',c['id'],seal(c|dict(decision=dict(
            status='REJECTED',by='owner',at=now(),note=note))),c['version'])
        return self.state(c['brief_id'])

    def list_requests(self,limit=30):
        """Return bounded request summaries; detailed evidence remains behind the owner-scoped detail route."""
        rows=[]
        for brief_record in self.store.list('research_brief'):
            history=self.store.history('research_brief',brief_record['id'])
            created=history[0]['at'] if history else ''
            run=self.store.get('research_run',brief_record['id'])
            verify(brief_record);verify(run)
            rows.append(dict(request_id=brief_record['id'],created_at=created,
                need=brief_record['brief']['need'],category=brief_record['brief']['category'],
                marketplaces=brief_record['brief']['marketplaces'],status=run['status'],
                candidate_count=len(run.get('candidate_ids',[])),
                evidence_count=len(run.get('evidence_refs',[])),limitation=run.get('limitation')))
        rows.sort(key=lambda row:(row['created_at'],row['request_id']),reverse=True)
        return rows[:max(1,min(int(limit),30))]

    def state(self,key):
        b=self.store.get('research_brief',identifier(key));run=self.store.get('research_run',key)
        verify(b);verify(run)
        with self.store.atomic():
            run=self.store.get('research_run',key);verify(run)
            if run['status']=='RUNNING' and (datetime.now(timezone.utc)-stamp(run['started_at'])).total_seconds()>=60:
                run=self.store.put('research_run',key,seal(run|dict(status='UNKNOWN',
                    limitation='Reserva incerta após interrupção; reenvio automático bloqueado.')),run['version'])
        candidates=[self.store.get('research_candidate',i) for i in run['candidate_ids']]
        for c in candidates:chain(self.store,c)
        evidences=[resolve(self.store,r) for r in run['evidence_refs']]
        sources=[resolve(self.store,dict(kind='research_source',id=e['source_id'],version=e['source_version'],hash=e['source_hash'])) for e in evidences]
        return dict(brief=b,run=run,evidences=evidences,sources=sources,candidate_history={c['id']:self.store.history('research_candidate',c['id']) for c in candidates},items=compare(candidates,b['brief']))
