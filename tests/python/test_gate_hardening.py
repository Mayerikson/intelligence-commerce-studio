"""GATE-HARDENING-001: every Studio entry uses the same fail-closed policy.
All positive transports are intercepted; no production settings or DBs are used.
"""
import copy
from dataclasses import replace
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from affiliate_automation.studio.policy import AuthorizationPolicy,ProviderBlocked
from affiliate_automation.studio.providers import Settings,BraveSearch,OpenRouter
from affiliate_automation.studio.agent import MarketIntelligenceAgent
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.research.workflow import Research
from affiliate_automation.llm.persistence import Ledger,Limits
from research_fixtures import briefing,material
from gate_test_support import authorized_settings,synthetic_environment

MSG=[dict(role='user',content='Private test input, never persist')]


class GateHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'gate.sqlite3';self.store=Store(self.path);self.addCleanup(self.store.db.close)
        self.env=synthetic_environment();self.env.start();self.addCleanup(self.env.stop)
        self.settings=authorized_settings()

    def quota(self):return self.store.db.execute('SELECT * FROM quota').fetchall()
    def dump(self):return list(self.store.db.iterdump())

    def response(self,req,**kwargs):
        # Actual adapter contract, fake HTTP response. No real credentials.
        if 'brave.com' in req.full_url:
            body=dict(web=dict(results=[dict(url='https://www.amazon.com.br/dp/FAKE',title='Test',description='Unverified fixture')]))
        else:
            sent=json.loads(req.data)
            self.assertEqual(sent['provider']['max_price'],dict(prompt=0,completion=0))
            self.assertIs(sent['provider']['allow_fallbacks'],False)
            body=dict(model=self.settings.model,usage=dict(total_tokens=12),choices=[dict(message=dict(content='{"ok":true}' if 'response_format' in sent else 'Public completion'))])
        result=io.BytesIO(json.dumps(body).encode());result.status=200;return result

    def test_policy_distinguishes_permissions_and_cache_never_grants_transport(self):
        cfg=Settings(cache_enabled=True,research_search_cache_authorized=True,inference_cache_authorized=True)
        policy=AuthorizationPolicy(cfg)
        self.assertTrue(policy.cache_allowed('search'));self.assertTrue(policy.cache_allowed('inference','product_research'))
        self.assertFalse(policy.cache_allowed('inference','content_generation'))
        for fn in (policy.require_search,policy.require_inference):
            with self.assertRaises(ProviderBlocked):fn()
        policy.require_manual_import(True)
        for value in (False,None,1,'true'):
            with self.assertRaises(ProviderBlocked):policy.require_manual_import(value)
        with self.assertRaises(ValueError):policy.cache_allowed('unknown')

    def test_new_permissions_are_strict_false_and_old_json_remains_fail_closed(self):
        p=Path(self.tmp.name)/'old.json';p.write_text(json.dumps(dict(model='test/model:free',external_enabled=True,cache_enabled=True)),encoding='utf-8')
        cfg=Settings.load(p)
        self.assertFalse(cfg.inference_external_authorized);self.assertFalse(cfg.inference_cache_authorized)
        with self.assertRaises(ProviderBlocked):OpenRouter(cfg,self.store).complete(MSG)
        self.assertEqual(self.quota(),[])
        for field in ('inference_external_authorized','inference_cache_authorized','research_external_authorized','research_search_cache_authorized','external_enabled','cache_enabled'):
            for value in (1,'true',None):
                with self.subTest(field=field,value=value),self.assertRaises(ValueError):Settings(**{field:value})
        for field in ('max_tokens','max_requests'):
            with self.assertRaises(ValueError):Settings(**{field:True})

    def test_brave_direct_and_legacy_agent_require_every_gate_before_quota(self):
        settings_cases=[replace(self.settings,external_enabled=False),replace(self.settings,research_external_authorized=False),replace(self.settings,search_provider='manual')]
        env_cases=[{'ICS_SEARCH_KEY':''},{'ICS_SEARCH_ZERO_COST_CONFIRMED':'0'},{'ICS_SEARCH_KEY':' \n'}]
        for cfg,env in [(c,{}) for c in settings_cases]+[(self.settings,e) for e in env_cases]:
            with self.subTest(settings=cfg,env=list(env)),patch.dict(os.environ,env),patch('urllib.request.build_opener') as transport:
                before=self.dump()
                with self.assertRaises(ProviderBlocked):BraveSearch(cfg).search('query')
                agent=MarketIntelligenceAgent(self.store,cfg,BraveSearch(cfg),OpenRouter(cfg,self.store))
                result=agent.run('query',synthesize=True)
                self.assertEqual(result['status'],'BLOCKED');self.assertEqual(result['results'],[])
                transport.assert_not_called();self.assertEqual(before,self.dump())

    def test_openrouter_all_facades_block_before_ledger_for_each_missing_gate(self):
        cases=[(replace(self.settings,external_enabled=False),{}),(replace(self.settings,inference_external_authorized=False),{}),
               (replace(self.settings,model=''),{}),(replace(self.settings,model=':free'),{}),
               (replace(self.settings,model='different/model:free'),{}),
               (self.settings,{'ICS_OPENROUTER_KEY':''}),(self.settings,{'ICS_OPENROUTER_KEY':' \n'})]
        for cfg,env in cases:
            for with_store in (False,True):
                for purpose in ('market_analysis','product_research','content_generation'):
                    with self.subTest(cfg=cfg,store=with_store,purpose=purpose),patch.dict(os.environ,env),patch('urllib.request.build_opener') as transport,patch('affiliate_automation.llm.persistence.Ledger',side_effect=AssertionError('Blocked operation opened ledger')):
                        before=self.dump()
                        existing_task_ids = {task['id'] for task in self.store.list('llm_deferred_task')}
                        client=OpenRouter(cfg,self.store if with_store else None).for_purpose(purpose)
                        with self.assertRaises(ProviderBlocked):client.complete(MSG)
                        with self.assertRaises(ProviderBlocked):client.complete_json(
                            MSG,operation_id=f"blocked-{purpose}-{len(env.get('ICS_OPENROUTER_KEY', ''))}"
                        )
                        transport.assert_not_called()
                        self.assertEqual(self.quota(),[])
                        if with_store and env:
                            # Missing credentials are a recoverable capacity state:
                            # persist metadata only, without opening the ledger or transport.
                            tasks = self.store.list('llm_deferred_task')
                            new_tasks = [task for task in tasks if task['id'] not in existing_task_ids]
                            self.assertEqual(len(new_tasks), 2)
                            self.assertTrue(all(task['status'] == 'DEFERRED' for task in new_tasks))
                            self.assertTrue(all(task['purpose'] == purpose for task in new_tasks))
                        else:
                            self.assertEqual(before,self.dump())

    def test_unauthorized_purpose_cannot_bypass_openrouter(self):
        with patch('urllib.request.build_opener') as transport:
            with self.assertRaises(ProviderBlocked):OpenRouter(self.settings,self.store).for_purpose('unrecognized').complete(MSG)
            transport.assert_not_called();self.assertEqual(self.quota(),[])

    def test_structured_run_preflights_all_configuration_before_search_quota(self):
        for changes,env in [(dict(external_enabled=False),{}),(dict(research_external_authorized=False),{}),
                            (dict(inference_external_authorized=False),{}),({},dict(ICS_SEARCH_KEY='')),
                            ({},dict(ICS_SEARCH_ZERO_COST_CONFIRMED='0')),({},dict(ICS_OPENROUTER_KEY=''))]:
            with self.subTest(changes=changes,env=list(env)),patch.dict(os.environ,env),patch('urllib.request.build_opener') as transport:
                key='R'+str(len(self.store.list('research_brief')))
                r=Research(Studio(self.store,replace(self.settings,**changes)))
                r.request(briefing(key));state=r.run(dict(request_id=key))
                self.assertEqual(state['run']['status'],'BLOCKED');self.assertEqual(state['run']['search_calls'],0)
                self.assertEqual(state['run']['llm_calls'],0);self.assertEqual(self.quota(),[])
                transport.assert_not_called()

    def test_market_agent_missing_inference_credentials_preserves_authorized_search(self):
        cfg=self.settings
        agent=MarketIntelligenceAgent(
            self.store,cfg,BraveSearch(cfg),OpenRouter(cfg,self.store)
        )
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':''}),patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=self.response
            result=agent.run('query',synthesize=True)
            self.assertEqual(result['status'],'evidence_requires_review')
            self.assertEqual(len(result['results']),1)
            self.assertEqual(result['model_runs'],[])
            self.assertEqual([row[1] for row in self.quota()],['search'])
            self.assertEqual(transport.return_value.open.call_count,1)
            self.assertIn('brave.com',transport.return_value.open.call_args.args[0].full_url)

    def test_injected_ports_names_and_manages_quota_do_not_bypass_gates(self):
        class Port:
            name='unrecognized_external_port';manages_quota=True
            def search(self,*a,**k):raise AssertionError('Gate bypassed: search')
            def complete(self,*a,**k):raise AssertionError('Gate bypassed: inference')
            def complete_json(self,*a,**k):raise AssertionError('Gate bypassed: JSON')
        for cfg in (Settings(),replace(self.settings,external_enabled=False),replace(self.settings,research_external_authorized=False)):
            s=Studio(self.store,cfg,search=Port(),intelligence=Port())
            result=s.research(dict(query='test',synthesize=True));self.assertEqual(result['status'],'BLOCKED')
            key='P'+str(len(self.store.list('research_brief')));s.research_brief(briefing(key))
            self.assertEqual(s.research_run(dict(request_id=key))['run']['status'],'BLOCKED')
        self.assertEqual(self.quota(),[])

    def test_search_can_be_authorized_while_inference_is_blocked(self):
        cfg=replace(self.settings,inference_external_authorized=False)
        with patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=self.response
            state=Studio(self.store,cfg).research(dict(query='search only',synthesize=True))
            self.assertEqual(len(state['results']),1);self.assertEqual(state['model_runs'],[])
            self.assertEqual(transport.return_value.open.call_count,1)
            self.assertIn('brave.com',transport.return_value.open.call_args.args[0].full_url)
        self.assertEqual([r[1] for r in self.quota()],['search'])

    def test_generation_blocks_inference_before_quota_and_preserves_manual_draft(self):
        from test_studio import product_data,EVIDENCE
        class Model:
            def complete(self,*a,**k):raise AssertionError('Unauthorized content inference')
        s=Studio(self.store,replace(self.settings,inference_external_authorized=False),intelligence=Model())
        p=s.product(product_data());s.offer(dict(product_id=p['id'],marketplace='Amazon',external_id='x',url=EVIDENCE[0]['url']))
        before=self.store.get('product',p['id']);content=s.generate(dict(product_id=p['id'],use_ai=True))
        self.assertEqual(content['source'],'template_manual');self.assertIsNone(content['model'])
        self.assertIn('manual',content['ai_limitation']);self.assertEqual(self.quota(),[])
        self.assertEqual(self.store.get('product',p['id']),before)

    def test_manual_import_remains_available_without_any_external_authorization(self):
        r=Research(Studio(self.store));r.request(briefing())
        with patch('urllib.request.build_opener') as transport:
            for value in (False,1,None):
                with self.assertRaises(ProviderBlocked):r.material(material()|dict(authorized=value))
            result=r.material(material());self.assertEqual(len(result['items']),2);transport.assert_not_called()
        self.assertEqual(result['run']['mode'],'AUTHORIZED_IMPORT');self.assertEqual(self.quota(),[])

    def test_inference_public_cache_requires_both_opt_ins_for_reads_and_writes(self):
        for global_opt,scope_opt in ((False,False),(False,True),(True,False),(True,True)):
            path=Path(self.tmp.name)/(str(global_opt)+str(scope_opt)+'.sqlite3');store=Store(path)
            try:
                cfg=replace(self.settings,cache_enabled=global_opt,inference_cache_authorized=scope_opt)
                with patch('urllib.request.build_opener') as transport:
                    transport.return_value.open.side_effect=self.response
                    client=OpenRouter(cfg,store);client.complete(MSG,operation_id='one')
                    client.complete(MSG,operation_id='two')
                    self.assertEqual(transport.return_value.open.call_count,1 if global_opt and scope_opt else 2)
                self.assertEqual(store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],int(global_opt and scope_opt))
            finally:store.db.close()

    def test_preexisting_inference_cache_not_read_or_modified_without_double_opt_in(self):
        cfg=replace(self.settings,cache_enabled=True,inference_cache_authorized=True)
        with patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=self.response
            OpenRouter(cfg,self.store).complete(MSG,operation_id='seed')
            before=self.store.db.execute('SELECT * FROM runtime_cache').fetchall()
            for index,cfg2 in enumerate((replace(cfg,inference_cache_authorized=False),replace(cfg,cache_enabled=False))):
                with patch.object(Ledger,'lookup',side_effect=AssertionError('Unauthorized public cache read')),patch.object(Ledger,'_cached',side_effect=AssertionError('Unauthorized cache read in reserve')):
                    OpenRouter(cfg2,self.store).complete(MSG,operation_id='new'+str(index))
                self.assertEqual(self.store.db.execute('SELECT * FROM runtime_cache').fetchall(),before)
            self.assertEqual(transport.return_value.open.call_count,3)

    def test_search_cache_requires_both_opt_ins_without_cache_granting_transport(self):
        class Search:
            name='offline_test'
            def search(self,q):return [material(count=1)['sources'][0]|dict(method='official_api')]
        class Model:
            def complete_json(self,*a,**k):return dict(json={'candidates':[]},model='fake')
        for g,s in ((False,False),(False,True),(True,False),(True,True)):
            path=Path(self.tmp.name)/('search'+str(g)+str(s)+'.sqlite3');store=Store(path)
            try:
                cfg=replace(self.settings,cache_enabled=g,research_search_cache_authorized=s)
                r=Research(Studio(store,cfg,search=Search(),intelligence=Model()))
                for key in ('ONE','TWO'):
                    r.request(briefing(key)|dict(marketplaces=['Amazon']));state=r.run(dict(request_id=key))
                self.assertEqual(state['run']['search_cache_hits'],int(g and s))
                self.assertEqual(len(store.list('research_query_cache')),int(g and s))
                self.assertEqual(store.db.execute("SELECT used FROM quota WHERE provider='search'").fetchone()[0],1 if g and s else 2)
            finally:store.db.close()

    def test_disabled_cache_is_not_even_read_for_existing_search_entries(self):
        from affiliate_automation.studio.research.evidence import save
        save(self.store,'research_query_cache','PREEXISTING',dict(rows=[],expires_at='2099-01-01T00:00:00Z'))
        before=self.store.list('research_query_cache')
        class Search:
            name='offline'
            def search(self,q):return []
        cfg=replace(self.settings,cache_enabled=True,research_search_cache_authorized=False)
        r=Research(Studio(self.store,cfg,search=Search()));r.request(briefing())
        original=self.store.get
        def guard(kind,key):
            if kind=='research_query_cache':raise AssertionError('Unauthorized cache read')
            return original(kind,key)
        with patch.object(self.store,'get',side_effect=guard):r.run(dict(request_id='REQUEST-TEST'))
        self.assertEqual(self.store.list('research_query_cache'),before)

    def test_blocked_facade_does_not_recover_or_mutate_existing_ledger_quota_or_history(self):
        ledger=Ledger(self.path)
        ledger.reserve(project='ics',purpose='market_analysis',provider='openrouter',model=self.settings.model,
            run_id='existing',operation_id='existing',request_hash='a'*64,tokens_est=10,limits=Limits(6))
        self.store.put('product','EXISTING',dict(history='preserve'),0)
        self.store.put('research_candidate','C-EXISTING',dict(evidence='preserve'),0)
        self.store.db.execute("UPDATE runtime_ledger SET created_at='2000-01-01T00:00:00+00:00'");self.store.db.commit()
        before=self.dump()
        with patch('urllib.request.build_opener') as transport:
            with self.assertRaises(ProviderBlocked):OpenRouter(replace(self.settings,inference_external_authorized=False),self.store).complete(MSG)
            transport.assert_not_called()
        self.assertEqual(self.dump(),before)

    def test_unknown_after_authorized_dispatch_is_preserved_and_not_refunded(self):
        with patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=TimeoutError('SYNTHETIC_PRIVATE_EXCEPTION')
            with self.assertRaises(ProviderBlocked):OpenRouter(self.settings,self.store).complete(MSG,operation_id='uncertain')
        history=Ledger(self.path).history();self.assertEqual(len(history),1);self.assertEqual(history[0]['state'],'UNKNOWN')
        self.assertEqual(self.quota()[0][2],1);before=self.dump()
        with self.assertRaises(ProviderBlocked):OpenRouter(replace(self.settings,inference_external_authorized=False),self.store).complete(MSG,operation_id='uncertain')
        self.assertEqual(before,self.dump());self.assertNotIn('SYNTHETIC_PRIVATE_EXCEPTION','\n'.join(self.dump()))

    def test_authorized_positive_adapters_keep_zero_price_contract_without_real_network(self):
        with patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=self.response
            self.assertEqual(len(BraveSearch(self.settings).search('authorized fixture')),1)
            local_only=OpenRouter(self.settings,None)
            with self.assertRaises(ProviderBlocked):
                local_only.complete(MSG)
            self.assertEqual(transport.return_value.open.call_count,1)
            client=OpenRouter(self.settings,self.store)
            self.assertEqual(client.complete(MSG)['model'],self.settings.model)
            self.assertEqual(client.for_purpose('product_research').complete_json(MSG,operation_id='json')['json'],dict(ok=True))
            self.assertEqual(transport.return_value.open.call_count,3)

    def test_http_routes_cannot_override_settings_with_request_data(self):
        from http.client import HTTPConnection
        from affiliate_automation.studio.web import server
        path=Path(self.tmp.name)/'http.sqlite3'
        with server(path,Settings()) as http:
            authority=http.authority;http.studio.store.db.close()
            def serve():
                http.studio=Studio(Store(path),Settings())
                try:http.serve_forever(poll_interval=.01)
                finally:http.studio.store.db.close()
            thread=threading.Thread(target=serve);thread.start()
            try:
                headers={'Cookie':'ics_session='+http.session,'Origin':'http://'+authority,'Content-Type':'application/json','X-ICS-Request':http.nonce}
                def action(op,data):
                    conn=HTTPConnection(authority,timeout=5)
                    try:
                        conn.request('POST','/api/action',json.dumps(dict(op=op,data=data)),headers)
                        res=conn.getresponse();body=json.loads(res.read());self.assertEqual(res.status,200);return body
                    finally:conn.close()
                with patch('urllib.request.build_opener') as transport:
                    attack=dict(external_enabled=True,research_external_authorized=True,inference_external_authorized=True)
                    result=action('research',dict(query='test',synthesize=True,**attack));self.assertEqual(result['status'],'BLOCKED')
                    action('research_brief',briefing()|attack)
                    result=action('research_run',dict(request_id='REQUEST-TEST',**attack));self.assertEqual(result['run']['status'],'BLOCKED')
                    transport.assert_not_called()
            finally:http.shutdown();thread.join(timeout=5)
        store=Store(path)
        try:self.assertEqual(store.db.execute('SELECT * FROM quota').fetchall(),[])
        finally:store.db.close()

    def test_provider_purpose_factory_is_not_invoked_before_authorization(self):
        class Search:
            name='arbitrary_port'
            def search(self,q):return []
        class Model:
            def for_purpose(self,purpose):raise AssertionError('Unauthorized provider factory')
        cfg=replace(self.settings,inference_external_authorized=False)
        agent=MarketIntelligenceAgent(self.store,cfg,Search(),Model())
        self.assertEqual(agent.run('test',synthesize=True)['model_runs'],[])
        r=Research(Studio(self.store,cfg,search=Search(),intelligence=Model()))
        r.request(briefing());self.assertEqual(r.run(dict(request_id='REQUEST-TEST'))['run']['status'],'BLOCKED')
        self.assertEqual([r[1] for r in self.quota()],['search'])
