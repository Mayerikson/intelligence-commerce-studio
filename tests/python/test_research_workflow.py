import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from affiliate_automation.studio.store import Store,digest
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.research.workflow import Research
from affiliate_automation.studio.research.evidence import save
from affiliate_automation.studio.research.ranking import indicators,compare
from research_fixtures import briefing,material,review

from gate_test_support import authorized_settings,synthetic_environment

class ResearchWorkflowTests(unittest.TestCase):
    def setUp(self):
        env=synthetic_environment();env.start();self.addCleanup(env.stop)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(Path(self.tmp.name)/'test.sqlite3');self.addCleanup(self.store.db.close)
        self.s=Studio(self.store);self.r=Research(self.s)

    def loaded(self):
        self.r.request(briefing());return self.r.material(material())

    def reviewed(self):
        state=self.loaded()
        for item in state['items']:state=self.r.review(review(item['candidate']))
        return state

    def test_defaults_block_no_transport_or_quota(self):
        self.r.request(briefing())
        with patch('urllib.request.build_opener',side_effect=AssertionError('No external transport')):
            result=self.r.run(dict(request_id='REQUEST-TEST'))
        self.assertEqual(result['run']['status'],'BLOCKED')
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM quota').fetchone()[0],0)
        self.assertEqual(result['run']['llm_calls'],0)

    def test_request_idempotence_and_conflict(self):
        a=self.r.request(briefing());self.assertEqual(a,self.r.request(briefing()))
        with self.assertRaises(ValueError):self.r.request(briefing()|dict(max_price=20))
        self.assertEqual(len(self.store.history('research_brief','REQUEST-TEST')),1)

    def test_import_explicit_contingency_and_atomic_invalid_citation(self):
        self.r.request(briefing());bad=material();bad['extraction']['candidates'][0]['observations'][0]['source_index']=999
        with self.assertRaises(ValueError):self.r.material(bad)
        self.assertEqual(self.store.list('research_source'),[])
        state=self.r.material(material());self.assertEqual(state['run']['mode'],'AUTHORIZED_IMPORT')
        self.assertEqual(len(state['items']),2)
        for item in state['items']:
            self.assertEqual(item['indicators']['fit']['state'],'INSUFFICIENT_DATA')
            self.assertIsNone(item['indicators']['fit']['score'])
            self.assertIsNone(item['indicators']['fit']['rank'])

    def test_fit_independent_from_commission_and_zero_known(self):
        state=self.reviewed();c=state['items'][0]['candidate'];b=state['brief']['brief'];baseline=indicators(c,b)['fit']
        for value in (None,0,5,20):
            other=copy.deepcopy(c)
            for o in other['observations']:
                if o['field']=='commission_percent':o['value']=value
            result=indicators(other,b)
            self.assertEqual(result['fit'],baseline)
            if value==0:self.assertEqual(result['economics']['gross_commission_cents'],0)
            if value is None:self.assertEqual(result['economics']['state'],'INSUFFICIENT_DATA')

    def test_masks_90_100_critical_missing_and_context(self):
        state=self.reviewed();one,two=[i['candidate'] for i in state['items']];b=state['brief']['brief']
        partial=copy.deepcopy(one)
        for o in partial['observations']:
            if o['field']=='delivery':o['verified']=False
        compared=compare([partial,two],b)
        self.assertEqual(compared[0]['indicators']['fit']['coverage'],.9)
        self.assertEqual(compared[1]['indicators']['fit']['comparison_coverage'],.9)
        broken=copy.deepcopy(one)
        for o in broken['observations']:
            if o['field']=='variant':o['verified']=False
        self.assertEqual(indicators(broken,b)['fit']['state'],'INSUFFICIENT_DATA')
        self.assertEqual(compare([one],b|dict(locality='Another'))[0]['indicators']['fit']['state'],'NOT_COMPARABLE')

    def test_repeat_run_after_uncertain_restart_does_not_send(self):
        self.r.request(briefing());run=self.store.get('research_run','REQUEST-TEST')
        save(self.store,'research_run',run['id'],run|dict(status='RUNNING',started_at='2000-01-01T00:00:00Z',search_calls=1))
        result=Research(Studio(self.store)).run(dict(request_id=run['id']))
        self.assertEqual(result['run']['status'],'UNKNOWN');self.assertEqual(result['run']['search_calls'],1)

    def test_search_to_structured_candidates_with_fake_providers(self):
        packet=material(count=1)
        class Search:
            name='offline_fake'
            calls=0
            def search(self,q):
                self.calls+=1;return packet['sources']
        class Model:
            def complete_json(self,messages,operation_id):
                e=json.loads(messages[-1]['content'])[0]
                data=copy.deepcopy(packet['extraction'])
                for c in data['candidates']:
                    for o in c['observations']:o.pop('source_index');o['evidence_id']=e['evidence_id']
                return dict(json=data,model='fake:free',usage={})
        search=Search();r=Research(Studio(self.store,settings=authorized_settings(),search=search,intelligence=Model()))
        r.request(briefing()|dict(marketplaces=['Amazon']))
        state=r.run(dict(request_id='REQUEST-TEST'));self.assertEqual(len(state['items']),1)
        self.assertEqual(state['run']['llm_calls'],1);self.assertEqual(search.calls,1)
        self.assertEqual(r.run(dict(request_id='REQUEST-TEST')),state);self.assertEqual(search.calls,1)

    def test_source_failure_is_sanitized_and_preserves_evidence(self):
        class Search:
            name='fake'
            def search(self,q):raise TimeoutError('PRIVATE_TOKEN')
        r=Research(Studio(self.store,settings=authorized_settings(),search=Search()));r.request(briefing())
        state=r.run(dict(request_id='REQUEST-TEST'))
        self.assertNotIn('PRIVATE_TOKEN',json.dumps(state))
        self.assertEqual(state['run']['search_calls'],1)
        self.assertEqual(r.run(dict(request_id='REQUEST-TEST')),state)

    def test_stale_review_and_tampered_hash_rejected(self):
        state=self.loaded();c=state['items'][0]['candidate'];self.r.review(review(c))
        with self.assertRaises(ValueError):self.r.review(review(c))
        self.store.db.execute("UPDATE revisions SET body=replace(body,'Organizador','Changed') WHERE kind='research_candidate'")
        with self.assertRaises(ValueError):self.r.state('REQUEST-TEST')

    def test_openrouter_json_facade_uses_existing_ledger_offline(self):
        import io,os
        from affiliate_automation.studio.providers import Settings
        packet=material()
        class Search:
            name='fixture'
            def search(self,q):return [r|dict(method='official_api') for r in packet['sources']]
        def respond(request,**kwargs):
            sent=json.loads(request.data)
            self.assertEqual(sent['provider']['max_price'],{'prompt':0,'completion':0})
            self.assertFalse(sent['provider']['allow_fallbacks'])
            es=json.loads(sent['messages'][-1]['content']);cs=[]
            for e in es:
                index=0 if 'amazon' in e['url'] else 1
                obs=copy.deepcopy(packet['extraction']['candidates'][index]['observations'])
                for o in obs:o.pop('source_index');o['evidence_id']=e['evidence_id']
                cs.append(dict(observations=obs))
            res=io.BytesIO(json.dumps(dict(model='fixture/model:free',usage=dict(total_tokens=30),
                choices=[dict(message=dict(content=json.dumps(dict(candidates=cs))))])).encode());res.status=200
            return res
        studio=Studio(self.store,settings=authorized_settings(cache_enabled=True,inference_cache_authorized=True),search=Search())
        r=Research(studio);r.request(briefing())
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':'SYNTHETIC_ONLY'}),patch('urllib.request.build_opener') as build:
            build.return_value.open.side_effect=respond
            state=r.run(dict(request_id='REQUEST-TEST'))
            self.assertEqual(len(state['items']),2)
            self.assertEqual(build.return_value.open.call_count,1)
            r.run(dict(request_id='REQUEST-TEST'));self.assertEqual(build.return_value.open.call_count,1)
        self.assertEqual(self.store.db.execute("SELECT used FROM quota WHERE provider='openrouter'").fetchone()[0],1)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_ledger').fetchone()[0],1)
        dump='\n'.join(self.store.db.iterdump());self.assertNotIn('SYNTHETIC_ONLY',dump)

    def test_search_cache_opt_in_restart_and_expiry(self):
        from datetime import datetime,timezone,timedelta
        from affiliate_automation.studio.providers import Settings
        packet=material(count=1)
        class Search:
            name='offline_cache_fixture'
            calls=0
            def search(self,q):self.calls+=1;return packet['sources']
        class Model:
            def complete_json(self,messages,operation_id):return dict(json={'candidates':[]},model='fake')
        search=Search();settings=authorized_settings(cache_enabled=True,research_search_cache_authorized=True)
        r=Research(Studio(self.store,settings,search=search,intelligence=Model()))
        for key in ('ONE','TWO'):
            r.request(briefing(key)|dict(marketplaces=['Amazon']));state=r.run(dict(request_id=key))
        self.assertEqual(search.calls,1);self.assertEqual(state['run']['search_cache_hits'],1)
        cache=self.store.list('research_query_cache')[0]
        save(self.store,'research_query_cache',cache['id'],cache|dict(expires_at='2000-01-01T00:00:00Z'))
        r.request(briefing('THREE')|dict(marketplaces=['Amazon']));r.run(dict(request_id='THREE'))
        self.assertEqual(search.calls,2)
        self.assertEqual(self.store.db.execute("SELECT used FROM quota WHERE provider='search'").fetchone()[0],2)

    def test_cross_offer_data_and_currency_conflict_rejected(self):
        self.r.request(briefing());bad=material()
        obs=next(o for o in bad['extraction']['candidates'][0]['observations'] if o['field']=='price')
        obs.update(source_index=1,quote='price=50',value=50)
        with self.assertRaises(ValueError):self.r.material(bad)
        bad=material()
        obs=next(o for o in bad['extraction']['candidates'][0]['observations'] if o['field']=='currency')
        obs.update(value='USD',quote='currency=USD');bad['sources'][0]['excerpt']=bad['sources'][0]['excerpt'].replace('currency=BRL','currency=USD')
        with self.assertRaises(ValueError):self.r.material(bad)
        self.assertEqual(self.store.list('research_candidate'),[])

    def test_real_adapter_requires_separate_research_authorization(self):
        from affiliate_automation.studio.providers import Settings
        r=Research(Studio(self.store,Settings(search_provider='brave',external_enabled=True)))
        r.request(briefing())
        with patch('urllib.request.build_opener',side_effect=AssertionError('No calls')):
            state=r.run(dict(request_id='REQUEST-TEST'))
        self.assertEqual(state['run']['status'],'BLOCKED');self.assertEqual(state['run']['search_calls'],0)

    def test_curated_corpus_twelve_independent_expected_outcomes(self):
        cases=json.loads((Path(__file__).parent/'fixtures/research_evidence_001.json').read_text())['cases']
        self.assertEqual(len(cases),12)
        state=self.reviewed();base=state['items'][0]['candidate'];b=state['brief']['brief']
        for case in cases:
            with self.subTest(case=case['id']):
                c=copy.deepcopy(base);c['review'].update(case.get('review',{}))
                for o in c['observations']:
                    if o['field']==case.get('field'):o.update(case['change'])
                result=indicators(c,b)
                self.assertEqual(result['fit']['state'],case['fit']);self.assertEqual(result['fit']['coverage'],case['fit_coverage'])
                self.assertEqual(result['economics']['state'],case['economics'])
                if case['fit']=='INSUFFICIENT_DATA':self.assertIsNone(result['fit']['score']);self.assertIsNone(result['fit']['rank'])
                if 'gross_cents' in case:self.assertEqual(result['economics']['gross_commission_cents'],case['gross_cents'])

    def test_concurrent_request_creation_never_resets_running_state(self):
        self.r.request(briefing());run=self.store.get('research_run','REQUEST-TEST')
        save(self.store,'research_run',run['id'],run|dict(status='RUNNING',started_at=__import__('affiliate_automation.studio.store',fromlist=['now']).now(),search_calls=1))
        # Reproduce stale initial read in the second request creator.
        import affiliate_automation.studio.research.workflow as module
        original=module.get
        with patch.object(module,'get',side_effect=lambda store,kind,key:None if kind=='research_brief' else original(store,kind,key)):
            state=self.r.request(briefing())
        self.assertEqual(state['run']['status'],'RUNNING');self.assertEqual(state['run']['search_calls'],1)

    def test_request_history_is_bounded_and_contains_no_evidence_payload(self):
        self.r.request(briefing('OLDER'))
        self.r.request(briefing('NEWER'))
        rows=self.r.list_requests(1)
        self.assertEqual(len(rows),1)
        self.assertIn(rows[0]['request_id'],('OLDER','NEWER'))
        self.assertIn('status',rows[0])
        self.assertNotIn('evidences',rows[0])

    def test_verified_outside_price_is_filtered_not_unknown_zero(self):
        state=self.reviewed();c=copy.deepcopy(state['items'][0]['candidate']);b=state['brief']['brief']
        for o in c['observations']:
            if o['field']=='price':o['value']=1000
        result=indicators(c,b)
        self.assertEqual(result['fit']['criteria']['budget'],0)
        self.assertEqual(result['fit']['state'],'NOT_COMPARABLE')
        self.assertEqual(result['fit']['reason'],'OUTSIDE_PRICE_RANGE')
        self.assertIsNone(result['fit']['score']);self.assertIsNone(result['fit']['rank'])
