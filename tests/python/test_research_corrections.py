"""PR40 audit reproductions through public contracts, isolated stores, no providers."""
import copy
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from affiliate_automation.studio.store import Store, digest
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.research.workflow import Research
from affiliate_automation.studio.research.contracts import seal, eligible, stamp, FIELDS
from affiliate_automation.studio.research.evidence import save
from affiliate_automation.studio.research.extraction import extract
from affiliate_automation.studio.research.promotion import promote, validate_manifest
from research_fixtures import briefing, material, review


from gate_test_support import authorized_settings,synthetic_environment

class ResearchCorrectionsTests(unittest.TestCase):
    def setUp(self):
        env=synthetic_environment();env.start();self.addCleanup(env.stop)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'audit.sqlite3'
        self.store=Store(self.path);self.addCleanup(self.store.db.close)
        self.s=Studio(self.store);self.r=Research(self.s)

    def load(self,packet=None):
        self.r.request(briefing());state=self.r.material(packet or material())
        for x in state['items']:state=self.r.review(review(x['candidate']))
        return state

    def payload(self,state):
        return dict(approved=True,candidates=[dict(id=x['candidate']['id'],version=x['candidate']['version'],
            hash=x['candidate']['record_hash']) for x in state['items']])

    def test_expired_commission_survives_import_review_promotion_and_restore(self):
        packet=material()
        for c in packet['extraction']['candidates']:
            next(o for o in c['observations'] if o['field']=='commission_percent')['valid_until']='2000-01-01T00:00:00Z'
        state=self.load(packet)
        for item in state['items']:
            o=next(o for o in item['candidate']['observations'] if o['field']=='commission_percent')
            self.assertEqual(stamp(o['valid_until']).year,2000);self.assertFalse(eligible(o))
            self.assertEqual(item['indicators']['fit']['state'],'COMPARABLE')
            self.assertIsNone(item['indicators']['effective_values']['commission_percent'])
            self.assertEqual(item['indicators']['economics']['state'],'INSUFFICIENT_DATA')
        manifest=promote(self.s,self.payload(state))
        self.assertTrue(all(o['commission_percent'] is None for o in self.store.list('offer')))
        self.assertTrue(any(m['valid_until'] for m in manifest['field_mapping']))
        restored=Store(self.store.backup())
        try:
            self.assertTrue(validate_manifest(restored,restored.get('research_promotion',manifest['id'])))
            self.assertEqual(restored.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(restored.db.execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:restored.db.close()

    def test_source_expiry_cannot_be_extended_or_removed_by_extractor(self):
        packet=material()
        packet['sources'][0]['valid_until']='2000-01-01T00:00:00Z'
        for o in packet['extraction']['candidates'][0]['observations']:
            o['valid_until']='2099-01-01T00:00:00Z';o['conflict']=False
        state=self.load(packet)
        c=next(x for x in state['items'] if 'amazon' in x['candidate']['url'])
        self.assertEqual(c['indicators']['fit']['state'],'INSUFFICIENT_DATA')
        self.assertIsNone(c['indicators']['fit']['score']);self.assertIsNone(c['indicators']['fit']['rank'])
        for kind in ('research_source','research_evidence','research_candidate'):
            records=self.store.list(kind)
            if kind=='research_candidate':records=[o for c in records for o in c['observations']]
            self.assertTrue(any(stamp(r['valid_until']).year==2000 for r in records if r.get('valid_until')))
        with self.assertRaises(ValueError):promote(self.s,self.payload(state))
        self.assertEqual(self.store.list('product'),[])

    def test_conflicting_price_is_visible_but_never_ranked_or_promoted(self):
        packet=material()
        for c in packet['extraction']['candidates']:
            next(o for o in c['observations'] if o['field']=='price')['conflict']=True
        state=self.load(packet)
        for item in state['items']:
            o=next(o for o in item['candidate']['observations'] if o['field']=='price')
            self.assertTrue(o['conflict']);self.assertIsNotNone(o['value'])  # historical proof retained
            self.assertIsNone(item['indicators']['effective_values']['price'])
            self.assertIn('price: CONFLICT',item['indicators']['limitations'])
            self.assertEqual(item['indicators']['fit']['state'],'INSUFFICIENT_DATA')
            self.assertIsNone(item['indicators']['fit']['rank'])
        with self.assertRaises(ValueError):promote(self.s,self.payload(state))

    def test_source_conflict_cannot_be_cleared_by_model_or_review(self):
        packet=material();packet['sources'][0]['conflict']=True
        for o in packet['extraction']['candidates'][0]['observations']:o['conflict']=False
        state=self.load(packet)
        c=next(x for x in state['items'] if 'amazon' in x['candidate']['url'])
        self.assertTrue(all(o['conflict'] for o in c['candidate']['observations']))
        self.assertEqual(c['indicators']['fit']['state'],'INSUFFICIENT_DATA')

    def test_invalid_metadata_rejected_atomically(self):
        self.r.request(briefing())
        for field,value in [('valid_until','not-a-date'),('valid_until','2026-12-13'),('conflict','false')]:
            with self.subTest(field=field,value=value):
                packet=material();packet['extraction']['candidates'][0]['observations'][0][field]=value
                with self.assertRaises(ValueError):self.r.material(packet)
                self.assertEqual(self.store.list('research_candidate'),[])
                self.assertEqual(self.store.list('research_evidence'),[])

    def test_prompt_strict_extractor_includes_currency_and_completes_promotion(self):
        packet=material(count=1);test=self
        class Search:
            name='offline'
            def search(self,q):return [x|dict(method='official_api') for x in packet['sources']]
        class Model:
            def complete_json(self,messages,operation_id):
                system=messages[0]['content'];es=json.loads(messages[-1]['content'])
                for field in FIELDS:test.assertIn(field,system)
                test.assertIn('never assume',system)
                test.assertIn('valid_until',system);test.assertIn('conflict',system)
                allowed=system.split('"field":"')[1].split('"')[0].split('|')
                raw=copy.deepcopy(packet['extraction'])
                for c in raw['candidates']:
                    c['observations']=[o for o in c['observations'] if o['field'] in allowed]
                    for o in c['observations']:o.pop('source_index');o['evidence_id']=es[0]['evidence_id']
                return dict(json=raw,model='fake',usage={})
        r=Research(Studio(self.store,settings=authorized_settings(),search=Search(),intelligence=Model()))
        r.request(briefing()|dict(marketplaces=['Amazon']));state=r.run(dict(request_id='REQUEST-TEST'))
        state=r.review(review(state['items'][0]['candidate']))
        self.assertEqual(state['items'][0]['indicators']['fit']['state'],'COMPARABLE')
        self.assertTrue(validate_manifest(self.store,promote(r.studio,self.payload(state))))

    def test_missing_currency_is_unknown_not_implicitly_brl(self):
        packet=material()
        for c in packet['extraction']['candidates']:c['observations']=[o for o in c['observations'] if o['field']!='currency']
        state=self.load(packet)
        for i in state['items']:
            self.assertEqual(i['indicators']['fit']['state'],'INSUFFICIENT_DATA')
            self.assertIsNone(i['indicators']['fit']['criteria']['budget'])

    def test_late_search_cannot_revive_unknown_or_write_evidence_cache_or_call_model(self):
        from affiliate_automation.studio.providers import Settings
        packet=material(count=1);store=self.store
        class Search:
            name='fake'
            def search(self,q):
                run=store.get('research_run','REQUEST-TEST');save(store,'research_run',run['id'],run|dict(status='UNKNOWN'))
                return packet['sources']
        class Model:
            def complete_json(self,*a,**k):raise AssertionError('Model called after UNKNOWN')
        r=Research(Studio(store,authorized_settings(cache_enabled=True,research_search_cache_authorized=True),search=Search(),intelligence=Model()))
        r.request(briefing());state=r.run(dict(request_id='REQUEST-TEST'))
        self.assertEqual(state['run']['status'],'UNKNOWN');self.assertEqual(state['run']['search_calls'],1)
        for kind in ('research_source','research_evidence','research_candidate','research_query_cache'):self.assertEqual(store.list(kind),[])
        self.assertEqual(r.run(dict(request_id='REQUEST-TEST')),state)

    def test_second_connection_recovers_while_worker_is_in_flight(self):
        packet=material(count=1);started=threading.Event();release=threading.Event();path=self.path
        class Search:
            name='fake'
            def search(self,q):
                started.set()
                if not release.wait(5):raise AssertionError('Recovery test stalled')
                return packet['sources']
        class Model:
            def complete_json(self,*a,**k):raise AssertionError('Late model call')
        self.r.request(briefing())
        def worker():
            store=Store(path)
            try:return Research(Studio(store,settings=authorized_settings(),search=Search(),intelligence=Model())).run(dict(request_id='REQUEST-TEST'))
            finally:store.db.close()
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(worker)
            try:
                self.assertTrue(started.wait(5))
                run=self.store.get('research_run','REQUEST-TEST')
                save(self.store,'research_run',run['id'],run|dict(started_at='2000-01-01T00:00:00Z'))
                recovered=self.r.state('REQUEST-TEST');self.assertEqual(recovered['run']['status'],'UNKNOWN')
            finally:release.set()
            state=future.result(timeout=5)
        self.assertEqual(state['run']['status'],'UNKNOWN');self.assertEqual(state['items'],[])
        history=self.store.history('research_run','REQUEST-TEST');statuses=[r['body']['status'] for r in history]
        self.assertTrue(all(v=='UNKNOWN' for v in statuses[statuses.index('UNKNOWN'):]))
        self.assertEqual(self.store.db.execute("SELECT used FROM quota WHERE provider='search'").fetchone()[0],1)

    def test_late_model_response_is_discarded_without_overwriting_unknown(self):
        packet=material(count=1);store=self.store
        class Search:
            name='fake'
            def search(self,q):return packet['sources']
        class Model:
            calls=0
            def complete_json(self,messages,operation_id):
                self.calls+=1
                run=store.get('research_run','REQUEST-TEST');save(store,'research_run',run['id'],run|dict(status='UNKNOWN'))
                return dict(json={'candidates':[]},model='fake')
        model=Model();r=Research(Studio(store,settings=authorized_settings(),search=Search(),intelligence=model))
        r.request(briefing()|dict(marketplaces=['Amazon']));state=r.run(dict(request_id='REQUEST-TEST'))
        self.assertEqual(state['run']['status'],'UNKNOWN');self.assertEqual(model.calls,1)
        self.assertEqual(store.list('research_candidate'),[])
        r.run(dict(request_id='REQUEST-TEST'));self.assertEqual(model.calls,1)
        self.assertEqual(len(store.list('research_evidence')),1)

    def test_expiry_between_prompt_build_and_model_dispatch_prevents_call(self):
        packet=material(count=1);store=self.store
        class Search:
            name='fake'
            def search(self,q):return packet['sources']
        class Model:
            def for_purpose(self,purpose):
                run=store.get('research_run','REQUEST-TEST');save(store,'research_run',run['id'],run|dict(status='UNKNOWN'))
                return self
            def complete_json(self,*a,**k):raise AssertionError('Called after UNKNOWN')
        r=Research(Studio(store,settings=authorized_settings(),search=Search(),intelligence=Model()))
        r.request(briefing()|dict(marketplaces=['Amazon']))
        self.assertEqual(r.run(dict(request_id='REQUEST-TEST'))['run']['status'],'UNKNOWN')

    def test_stale_worker_identity_and_version_cannot_write(self):
        self.r.request(briefing());run=self.store.get('research_run','REQUEST-TEST')
        run=save(self.store,'research_run',run['id'],run|dict(status='RUNNING',worker_id='old',started_at=datetime.now(timezone.utc).isoformat()))
        current=save(self.store,'research_run',run['id'],run|dict(worker_id='new'))
        with self.assertRaises(ValueError):self.r._advance(run,status='REVIEW_REQUIRED')
        self.assertEqual(self.store.get('research_run',run['id']),current)

    def test_order_independent_promotion_and_repeat_after_restore(self):
        state=self.load();payload=self.payload(state);m=promote(self.s,payload)
        reverse=payload|dict(candidates=list(reversed(payload['candidates'])))
        events=len(self.store.events());history=len(self.store.history('research_promotion',m['id']))
        self.assertEqual(promote(self.s,reverse),m);self.assertEqual(len(self.store.events()),events)
        self.assertEqual(len(self.store.history('research_promotion',m['id'])),history)
        restored=Store(self.store.backup())
        try:self.assertEqual(promote(Studio(restored),reverse),m)
        finally:restored.db.close()

    def test_legacy_ordered_manifest_reused_without_rewriting(self):
        state=self.load();payload=self.payload(state);m=promote(self.s,payload)
        # Genuine old v1 shape: ordered approval, no new metadata in mapping.
        old=copy.deepcopy(m);old['schema_version']='ics.promotion.v1'
        for rec in old['recommendations']:rec['indicators'].pop('effective_values',None)
        old['approval_payload'][0].reverse();old['approval_hash']=digest(old['approval_payload'])
        for mapping in old['field_mapping']:
            for k in ('valid_until','conflict','validity_policy'):mapping.pop(k)
        self.assertTrue(validate_manifest(self.store,seal(old)))
        old_id='PR-'+old['approval_hash'][:24]
        old=save(self.store,'research_promotion',old_id,old)
        # Remove canonical lookup only in this synthetic database, leaving historical v1.
        self.store.db.execute("DELETE FROM revisions WHERE kind='research_promotion' AND id=?",(m['id'],));self.store.db.commit()
        self.assertEqual(promote(self.s,payload),old)

    def test_manifest_incomplete_or_mutated_even_if_resealed_is_rejected(self):
        m=promote(self.s,self.payload(self.load()))
        def missing_map(v):v['field_mapping']=[]
        def duplicate_map(v):v['field_mapping'][-1]=copy.deepcopy(v['field_mapping'][0])
        def mapping_ref(v):v['field_mapping'][0]['evidence_hash']='0'*64
        def wrong_destination(v):v['field_mapping'][0]['destination_id']='OTHER'
        def missing_dest(v):v['destinations'].pop()
        def missing_projection(v):v['projection_map'].pop()
        def omitted_projection(v):v['projection_map'][0].update(projection_index=None,omitted_from_projection=True)
        def wrong_approval(v):v['approval_payload'][0].pop();v['approval_hash']=digest(v['approval_payload'])
        def wrong_expiry(v):v['field_mapping'][0]['valid_until']='2099-01-01T00:00:00Z'
        def changed_json_type(v):
            next(m for m in v['field_mapping'] if m['field']=='available')['source_value']=1
        def duplicate_source(v):v['sources'].append(copy.deepcopy(v['sources'][0]))
        for mutation in (missing_map,duplicate_map,mapping_ref,wrong_destination,missing_dest,missing_projection,omitted_projection,wrong_approval,wrong_expiry,changed_json_type,duplicate_source):
            with self.subTest(mutation=mutation.__name__):
                bad=copy.deepcopy(m);mutation(bad)
                with self.assertRaises(ValueError):validate_manifest(self.store,seal(bad))
        self.assertTrue(validate_manifest(self.store,m))

    def test_rejection_is_versioned_blocks_review_and_promotion_and_survives_restore(self):
        state=self.load();c=state['items'][0]['candidate'];before=self.payload(state)
        data=dict(id=c['id'],version=c['version'],hash=c['record_hash'],note='Evidência inadequada ao público sintético')
        state=self.s.research_reject(data)
        item=next(i for i in state['items'] if i['candidate']['id']==c['id'])
        self.assertEqual(item['candidate']['decision']['status'],'REJECTED')
        self.assertEqual(item['indicators']['fit']['reason'],'CANDIDATE_REJECTED');self.assertIsNone(item['indicators']['fit']['rank'])
        self.assertEqual(item['candidate']['evidence_refs'],c['evidence_refs'])
        self.assertEqual(len(state['candidate_history'][c['id']]),3)
        with self.assertRaises(ValueError):promote(self.s,before)
        with self.assertRaises(ValueError):promote(self.s,self.payload(state))
        with self.assertRaises(ValueError):self.r.review(review(item['candidate']))
        backup=self.store.backup();restored=Store(backup)
        try:
            recovered=Research(Studio(restored)).state('REQUEST-TEST')
            self.assertEqual(next(i['candidate']['decision'] for i in recovered['items'] if i['candidate']['id']==c['id']),item['candidate']['decision'])
        finally:restored.db.close()

    def test_rejection_requires_current_hash_version_and_nonempty_reason(self):
        state=self.load();c=state['items'][0]['candidate']
        data=dict(id=c['id'],version=c['version'],hash=c['record_hash'],note='Motivo')
        for changes in (dict(hash='0'*64),dict(version=1),dict(note=' ')):
            with self.assertRaises(ValueError):self.r.reject(data|changes)
        self.assertNotIn('decision',self.store.get('research_candidate',c['id']))

    def test_actual_d663362_database_and_manifest_remain_readable_without_changes(self):
        fixture=json.loads((Path(__file__).parent/'fixtures/research_promotion_v1.json').read_text(encoding='utf-8'))
        self.store.db.executemany('INSERT INTO revisions VALUES(?,?,?,?,?)',fixture['revisions']);self.store.db.commit()
        before=list(self.store.db.iterdump());m=self.store.get('research_promotion',fixture['manifest_id'])
        self.assertTrue(validate_manifest(self.store,m))
        payload=fixture['payload'];payload['candidates'].reverse()
        self.assertEqual(promote(self.s,payload),m)
        self.assertEqual(before,list(self.store.db.iterdump()))

    def test_brief_rejects_non_brl_and_prompt_guard_fences_last_dispatch(self):
        with self.assertRaises(ValueError):self.r.request(briefing()|dict(currency='USD'))
        self.assertEqual(self.store.list('research_brief'),[])
        class Model:
            def complete_json(self,*a,**k):raise AssertionError('Dispatch after revoked permit')
        def fenced():raise ValueError('research_worker_fenced')
        with self.assertRaisesRegex(ValueError,'research_worker_fenced'):
            extract(Model(),[],briefing(),'guard-test',before_call=fenced)

    def test_concurrent_reversed_promotions_have_one_result(self):
        state=self.load();payload=self.payload(state);path=self.path
        def worker(reverse):
            store=Store(path)
            try:
                data=payload|dict(candidates=list(reversed(payload['candidates'])) if reverse else payload['candidates'])
                try:return promote(Studio(store),data)['id']
                except (ValueError,sqlite3.OperationalError):return 'BLOCKED'
            finally:store.db.close()
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(worker,[False,True]))
        self.assertTrue(any(x!='BLOCKED' for x in results))
        self.assertEqual(len(self.store.list('product')),1);self.assertEqual(len(self.store.list('offer')),2)
        self.assertEqual(len(self.store.list('research_promotion')),1)
        self.assertEqual(promote(self.s,payload)['id'],next(x for x in results if x!='BLOCKED'))
