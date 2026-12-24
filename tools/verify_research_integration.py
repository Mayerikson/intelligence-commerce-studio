"""Offline HTTP/process/restart/restore test. Never accepts an operational DB.
Test-only fake search and patched OpenAI transport; production defaults untouched.
"""
import contextlib
import copy
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'tests/python'))
from verify_mvp_integration import Client,offline
from research_fixtures import briefing,material,review


def fake_server(path,port=0):
    from affiliate_automation.studio.web import server
    from affiliate_automation.studio.providers import Settings,OpenRouter
    packet=material()
    class Search:
        name='offline_fixture'
        def search(self,q):return [r|dict(method='official_api') for r in packet['sources']]
    def response(request,**kwargs):
        sent=json.loads(request.data)
        assert sent['provider']['max_price']=={'prompt':0,'completion':0}
        assert sent['provider']['allow_fallbacks'] is False
        evidence=json.loads(sent['messages'][-1]['content']);cs=[]
        for e in evidence:
            index=0 if 'amazon' in e['url'] else 1
            obs=copy.deepcopy(packet['extraction']['candidates'][index]['observations'])
            for o in obs:o.pop('source_index');o['evidence_id']=e['evidence_id']
            cs.append(dict(observations=obs))
        res=io.BytesIO(json.dumps(dict(model='fixture/model:free',usage=dict(total_tokens=30),
            choices=[dict(message=dict(content=json.dumps(dict(candidates=cs))))])).encode());res.status=200
        return res
    with server(path,port=port) as http:
        # Only this isolated test child has a synthetic key, fake provider and mocked transport.
        from affiliate_automation.studio.web import Handler
        class FixtureHandler(Handler):
            def end_headers(self):
                self.send_header('X-ICS-Test-Fixture','research-offline')
                super().end_headers()
        http.RequestHandlerClass=FixtureHandler
        http.studio.settings=Settings(model='fixture/model:free',external_enabled=True,search_provider='brave',
                                      research_external_authorized=True,inference_external_authorized=True,
                                      free_tier_plans=[{
                                'provider': 'openrouter', 'model': 'fixture/model:free',
                                'billing_mode': 'free_tier', 'verified_on': datetime.now(timezone.utc).date().isoformat(),
                                'evidence_url': 'https://openrouter.ai/docs/limits',
                                'evidence_kind': 'official_limits', 'account_region': 'BR',
                                'eligibility_verified': True, 'max_daily_calls': 100,
                                'max_daily_tokens': 100000, 'reserve_percent': 20,
                                'priority': 1, 'paid_fallbacks': False,
                                'base_url': 'https://openrouter.ai/api/v1',
                                'api_key_env': 'ICS_OPENROUTER_KEY',
                            }])
        http.studio.search=Search()
        http.studio.intelligence=OpenRouter(http.studio.settings,http.studio.store)
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':'SYNTHETIC_RESEARCH_KEY','ICS_SEARCH_KEY':'SYNTHETIC_SEARCH_ONLY','ICS_SEARCH_ZERO_COST_CONFIRMED':'1'}),patch('urllib.request.build_opener') as build:
            build.return_value.open.side_effect=response
            print(http.authority,flush=True)
            try:http.serve_forever()
            except KeyboardInterrupt:pass
            finally:http.studio.store.db.close()


@contextlib.contextmanager
def running(path):
    process=subprocess.Popen([sys.executable,'-I','-B','-X','dev',__file__,'--server',str(path)],
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        authority=process.stdout.readline().strip()
        assert authority.startswith('127.0.0.1:'),'Child failed to start'
        yield Client(authority)
    finally:
        process.terminate();out,err=process.communicate(timeout=15)
        assert not err,err


def verify():
    with tempfile.TemporaryDirectory(prefix='ics-research-') as tmp:
        path=Path(tmp)/'research.sqlite3'
        with running(path) as app:
            app.action('research_brief',briefing())
            state=app.action('research_run',dict(request_id='REQUEST-TEST'))
            assert len(state['items'])==2
            for item in state['items']:state=app.action('research_review',review(item['candidate']))
            assert all(i['indicators']['fit']['state']=='COMPARABLE' for i in state['items'])
            payload=dict(approved=True,candidates=[dict(id=i['candidate']['id'],version=i['candidate']['version'],hash=i['candidate']['record_hash']) for i in state['items']])
            manifest=app.action('research_promote',payload)
            assert app.action('research_promote',payload)==manifest
            assert app.action('research_promote',payload|dict(candidates=list(reversed(payload['candidates']))))==manifest
            assert len(app.state()['products'])==1 and len(app.state()['offers'])==2
            assert app.action('research_run',dict(request_id='REQUEST-TEST'))==state
            app.action('research_brief',briefing('REQUEST-REJECT'))
            rejected=app.action('research_material',material('REQUEST-REJECT',count=1))
            c=rejected['items'][0]['candidate']
            rejected=app.action('research_reject',dict(id=c['id'],version=c['version'],hash=c['record_hash'],note='Rejeição sintética documentada'))
            assert rejected['items'][0]['indicators']['fit']['reason']=='CANDIDATE_REJECTED'
            for key,field,value in [('REQUEST-EXPIRED','commission_percent','2000-01-01T00:00:00Z'),('REQUEST-CONFLICT','price',True)]:
                app.action('research_brief',briefing(key));packet=material(key,count=1)
                obs=next(o for o in packet['extraction']['candidates'][0]['observations'] if o['field']==field)
                obs['valid_until' if field=='commission_percent' else 'conflict']=value
                special=app.action('research_material',packet)
                special=app.action('research_review',review(special['items'][0]['candidate']))
                if field=='price':assert special['items'][0]['indicators']['fit']['state']=='INSUFFICIENT_DATA'
                else:assert special['items'][0]['indicators']['economics']['state']=='INSUFFICIENT_DATA'
        with running(path) as app:
            assert app.action('research_detail',dict(request_id='REQUEST-REJECT'))==rejected
            assert app.action('research_promote',payload)==manifest
            assert len(app.state()['products'])==1 and len(app.state()['offers'])==2
            backup=path.parent/app.action('backup')['backup']
        restored=path.parent/'separate-restore.sqlite3';shutil.copyfile(backup,restored)
        with running(restored) as app:
            assert app.action('research_promote',payload)==manifest
            assert app.action('research_detail',dict(request_id='REQUEST-TEST'))==state
            assert app.action('research_detail',dict(request_id='REQUEST-REJECT'))==rejected
        from affiliate_automation.studio.store import Store
        from affiliate_automation.studio.research.promotion import validate_manifest
        with contextlib.closing(Store(restored).db) as db:
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
            assert db.execute("SELECT used FROM quota WHERE provider='openrouter'").fetchone()[0]==1
            assert db.execute('SELECT COUNT(*) FROM runtime_ledger').fetchone()[0]==1
            assert 'SYNTHETIC_RESEARCH_KEY' not in '\n'.join(db.iterdump())
        store=Store(restored)
        try:assert validate_manifest(store,store.get('research_promotion',manifest['id']))
        finally:store.db.close()
        print(json.dumps(dict(result='PASS',platform=sys.platform,products=1,offers=2,
            search_calls=state['run']['search_calls'],llm_calls=1,ledger_rows=1,
            repeat_and_restart_no_new_calls=True,backup_restore='ok',full_provenance=True,
            order_independent_promotion=True,rejection_persisted_restored=True,expiry_conflict_http=True,
            external_network='blocked',live01='NOT_RUN'),indent=2))
        print('::notice title=Research integration::PASS HTTP discovery to catalog, runtime ledger, restart and separate restore')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--server':fake_server(Path(sys.argv[2]))
    elif len(sys.argv)==2 and sys.argv[1]=='--browser-server':
        with tempfile.TemporaryDirectory(prefix='ics-research-browser-') as tmp:
            fake_server(Path(tmp)/'fixture.sqlite3',8767)
    elif len(sys.argv)==1:verify()
    else:raise SystemExit('Only the isolated test runner may select a database')
