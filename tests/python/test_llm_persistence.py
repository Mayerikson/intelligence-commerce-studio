"""Durable reservations and opt-in cache, offline and cross-platform."""
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import time
from datetime import datetime, timedelta, timezone
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from affiliate_automation.llm.persistence import Ledger, Limits, PersistentRuntime
from affiliate_automation.llm.runtime import Completion, LLMError
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.providers import OpenRouter,Settings,ProviderBlocked

MSG=[{'role':'user','content':'PRIVATE_PROMPT_NOT_STORED'}]


class Fake:
    name='openrouter';model='test/model:free';project='ics';zero_cost=True;scope='ephemeral'
    def __init__(self,fail=False,invalid=False):self.calls=0;self.fail=fail;self.invalid=invalid
    def complete(self,messages,**kwargs):
        self.calls+=1
        if self.fail:raise TimeoutError('DO_NOT_STORE_SECRET')
        return Completion('invalid' if self.invalid else '{"public":true}',self.model,{'total_tokens':12})


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'studio.sqlite3'
        self.store=Store(self.path);self.addCleanup(self.store.db.close)
        self.l=Ledger(self.path)

    def runtime(self,provider=None,**kwargs):
        return PersistentRuntime(provider or Fake(),Ledger(self.path),Limits(6),**kwargs)

    def reserve(self,ledger=None,**changes):
        args=dict(project='ics',purpose='market_analysis',provider='openrouter',model='test/model:free',
                  run_id='run',operation_id='op',request_hash='a'*64,tokens_est=100,limits=Limits(6),key='key')
        args.update(changes)
        return (ledger or self.l).reserve(**args)

    def test_migration_idempotent_and_integrity(self):
        Ledger(self.path);Ledger(self.path)
        versions = {row[0] for row in self.store.db.execute(
            'SELECT version FROM runtime_migrations'
        )}
        self.assertEqual(versions, {1, 2, 3})
        Ledger(self.path)
        self.assertEqual(
            {row[0] for row in self.store.db.execute(
                'SELECT version FROM runtime_migrations'
            )},
            versions,
        )
        self.assertEqual(self.store.db.execute('PRAGMA user_version').fetchone()[0],0)
        self.assertEqual(self.store.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertEqual(self.store.db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_cache_and_ledger_survive_restart(self):
        p=Fake();first=self.runtime(p).complete(MSG,operation_id='one',cache_allowed=True)
        p2=Fake();second=self.runtime(p2).complete(MSG,operation_id='two',cache_allowed=True)
        self.assertEqual(first,second);self.assertEqual(p2.calls,0)
        history=Ledger(self.path).history()
        self.assertEqual(len(history),1);self.assertEqual(history[0]['state'],'COMPLETED')
        self.assertEqual(history[0]['tokens_actual'],12)
        self.assertGreater(history[0]['tokens_est'],0)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)

    def test_opt_out_never_persists_responses(self):
        self.runtime().complete(MSG,operation_id='private')
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],0)
        values=' '.join(str(tuple(r)) for r in self.store.db.execute('SELECT * FROM runtime_ledger'))
        self.assertNotIn('PRIVATE_PROMPT',values)
        self.assertNotIn('public',values)

    def test_scope_model_namespace_version_and_invalidation(self):
        for i,kwargs in enumerate(({},dict(purpose='other'),dict(namespace='other'),dict(config_version='2'))):
            p=Fake();self.runtime(p,**kwargs).complete(MSG,operation_id=str(i),cache_allowed=True)
            self.assertEqual(p.calls,1)
        p=Fake();p.model='another/model:free'
        self.runtime(p).complete(MSG,operation_id='model',cache_allowed=True)
        self.assertEqual(p.calls,1)
        self.l.invalidate(project='ics',purpose='inference',namespace='public')
        p=Fake();self.runtime(p).complete(MSG,operation_id='new',cache_allowed=True)
        self.assertEqual(p.calls,1)

    def test_project_isolation(self):
        self.reserve()
        self.reserve(project='other',operation_id='other',key='otherkey',limits=Limits(1))
        self.assertEqual(len(self.l.history('ics')),1)
        self.assertEqual(len(self.l.history('other')),1)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM quota').fetchone()[0],2)

    def test_idempotent_reservation_and_conflict(self):
        a=self.reserve();b=self.reserve()
        self.assertEqual(a['id'],b['id'])
        self.assertEqual(len(self.l.history()),1)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)
        with self.assertRaises(LLMError):self.reserve(request_hash='b'*64)

    def test_limits_preserve_legacy_quota(self):
        self.store.reserve('openrouter',1)
        p=Fake()
        with self.assertRaises(LLMError):PersistentRuntime(p,self.l,Limits(1)).complete(MSG,operation_id='blocked')
        self.assertEqual(p.calls,0)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)

    def test_global_pre_dispatch_limit_is_deferred_without_fallback_or_transport(self):
        settings = Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True,
            purpose_daily_calls={'market_analysis': 0},
            free_tier_plans=[{
                'provider': 'openrouter', 'model': 'test/model:free',
                'billing_mode': 'free_tier', 'verified_on': '2026-12-16',
                'evidence_url': 'https://openrouter.ai/docs/limits',
                'evidence_kind': 'official_limits', 'account_region': 'BR',
                'eligibility_verified': True, 'max_daily_calls': 100,
                'max_daily_tokens': 100000, 'reserve_percent': 20,
                'priority': 1, 'paid_fallbacks': False,
                'base_url': 'https://openrouter.ai/api/v1',
                'api_key_env': 'ICS_OPENROUTER_KEY',
            }],
        )
        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': 'TEST_KEY_ONLY'}), \
             patch('urllib.request.build_opener') as transport:
            with self.assertRaises(ProviderBlocked):
                OpenRouter(settings, store=self.store).complete(
                    MSG, operation_id='global-limit-deferred'
                )
        self.assertEqual(transport.return_value.open.call_count, 0)
        task = self.store.get('llm_deferred_task', 'global-limit-deferred')
        self.assertEqual(task['status'], 'DEFERRED')
        self.assertEqual(task['reason'], 'global_limit_reached')

    def test_non_openrouter_endpoint_is_rejected_before_transport(self):
        settings = Settings(
            model='', external_enabled=True, inference_external_authorized=True,
            free_tier_plans=[{
                'provider': 'testprovider', 'model': 'test/model:free',
                'billing_mode': 'free_tier', 'verified_on': '2026-12-16',
                'evidence_url': 'https://provider.example/official/limits',
                'evidence_kind': 'official_limits', 'account_region': 'BR',
                'eligibility_verified': True, 'max_daily_calls': 100,
                'max_daily_tokens': 100000, 'reserve_percent': 20,
                'priority': 1, 'paid_fallbacks': False,
                'base_url': 'https://provider.example/v1',
                'api_key_env': 'ICS_OPENROUTER_TEST_KEY',
            }],
        )
        with patch.dict(os.environ, {'ICS_OPENROUTER_TEST_KEY': 'TEST_ONLY'}), \
             patch('urllib.request.build_opener') as transport:
            with self.assertRaises(ProviderBlocked):
                OpenRouter(settings, store=self.store).complete(MSG)
        self.assertEqual(transport.return_value.open.call_count, 0)


    def test_provider_usage_marks_unreconciled_legacy_quota_unknown(self):
        self.store.reserve("legacy-provider", 1)
        usage = self.l.provider_usage()
        self.assertEqual(usage["legacy-provider"]["calls"], 1)
        self.assertIsNone(usage["legacy-provider"]["tokens_est"])

    def test_provider_rolling_token_ceiling_is_atomic_and_provider_scoped(self):
        self.reserve(limits=Limits(6, provider_rolling_tokens=100))
        with self.assertRaisesRegex(LLMError, "provider_rolling_token_limit"):
            self.reserve(operation_id='provider-over-cap', key='provider-over-cap',
                         limits=Limits(6, provider_rolling_tokens=100))
        self.reserve(provider='backup', operation_id='backup-cap',
                     key='backup-cap', limits=Limits(6, provider_rolling_tokens=100))

    def test_purpose_model_and_token_limits(self):
        for cap in (Limits(6,purpose_calls=0),Limits(6,model_calls=0),Limits(6,daily_tokens=0)):
            with self.assertRaises(LLMError):self.reserve(limits=cap)
        self.assertEqual(self.l.history(),[])
        self.reserve(limits=Limits(6,purpose_calls=1))
        with self.assertRaises(LLMError):self.reserve(operation_id='2',key='k2',limits=Limits(6,purpose_calls=1))
        self.reserve(purpose='content_generation',operation_id='3',key='k3',limits=Limits(6,purpose_calls=1))

    def test_atomic_limit_across_connections(self):
        def worker(i):
            try:return self.reserve(Ledger(self.path),operation_id=str(i),key=str(i),limits=Limits(1))['status']
            except LLMError:return 'BLOCKED'
        with ThreadPoolExecutor(max_workers=4) as pool:statuses=list(pool.map(worker,range(4)))
        self.assertEqual(statuses.count('NEW'),1)
        self.assertEqual(len(self.l.history()),1)

    def test_concurrent_claim_prevents_duplicate_call(self):
        import threading
        entered=threading.Event();release=threading.Event()
        class Slow(Fake):
            def complete(self,messages,**kw):
                entered.set();release.wait(3)
                return super().complete(messages,**kw)
        a=Slow();b=Fake()
        with ThreadPoolExecutor(max_workers=2) as pool:
            running=pool.submit(lambda:self.runtime(a).complete(MSG,operation_id='a',cache_allowed=True))
            self.assertTrue(entered.wait(2))
            with self.assertRaises(LLMError):self.runtime(b).complete(MSG,operation_id='b',cache_allowed=True)
            release.set();running.result()
        self.assertEqual(a.calls,1);self.assertEqual(b.calls,0)

    def test_timeout_unknown_survives_restart_without_refund(self):
        with self.assertRaises(LLMError):self.runtime(Fake(fail=True)).complete(MSG,operation_id='one',cache_allowed=True)
        self.assertEqual(self.l.history()[0]['state'],'UNKNOWN')
        p=Fake()
        with self.assertRaises(LLMError):self.runtime(p).complete(MSG,operation_id='two',cache_allowed=True)
        self.assertEqual(p.calls,0)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)

    def test_expired_lease_becomes_unknown_never_replayed(self):
        a=self.reserve()
        self.store.db.execute('UPDATE runtime_claims SET lease_until=0');self.store.db.commit()
        Ledger(self.path).recover()
        self.assertEqual(self.l.history()[0]['state'],'UNKNOWN')
        self.assertEqual(self.reserve(operation_id='next')['status'],'UNKNOWN')
        self.assertEqual(len(self.l.history()),1)

    def test_in_progress_then_completed_without_cache_not_repeated(self):
        a=self.reserve();self.assertEqual(self.reserve(operation_id='other')['status'],'IN_PROGRESS')
        self.l.finish(a['id'],'COMPLETED')
        p=Fake();r=self.runtime(p)
        r.complete(MSG,operation_id='private')
        with self.assertRaises(LLMError):self.runtime(p).complete(MSG,operation_id='private')
        self.assertEqual(p.calls,1)

    def test_invalid_json_not_cached_or_refunded(self):
        with self.assertRaises(LLMError):self.runtime(Fake(invalid=True)).complete(MSG,operation_id='bad',json_mode=True,cache_allowed=True)
        self.assertEqual(self.l.history()[0]['state'],'FAILED')
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],0)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)

    def test_ttl_expiration_and_size_limits(self):
        self.runtime().complete(MSG,operation_id='one',cache_allowed=True)
        self.store.db.execute('UPDATE runtime_cache SET expires_at=0');self.store.db.commit()
        p=Fake();self.runtime(p).complete(MSG,operation_id='two',cache_allowed=True)
        self.assertEqual(p.calls,1)
        small=Ledger(self.path,max_bytes=1)
        self.l.invalidate(project='ics',purpose='inference',namespace='public')
        PersistentRuntime(Fake(),small,Limits(6)).complete(MSG,operation_id='small',cache_allowed=True)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],0)

    def test_cache_entry_eviction_and_tampering(self):
        l=Ledger(self.path,max_entries=1)
        for i in range(2):PersistentRuntime(Fake(),l,Limits(6)).complete([{'role':'user','content':str(i)}],operation_id=str(i),cache_allowed=True)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],1)
        self.store.db.execute("UPDATE runtime_cache SET body='corrupted'");self.store.db.commit()
        p=Fake();PersistentRuntime(p,l,Limits(6)).complete([{'role':'user','content':'1'}],operation_id='retry',cache_allowed=True)
        self.assertEqual(p.calls,1)

    def test_backup_and_restore_includes_runtime(self):
        self.runtime().complete(MSG,operation_id='one',cache_allowed=True)
        backup=self.store.backup();restored=Store(backup)
        try:
            l=Ledger(backup);p=Fake()
            PersistentRuntime(p,l,Limits(6)).complete(MSG,operation_id='two',cache_allowed=True)
            self.assertEqual(p.calls,0)
            self.assertEqual(len(l.history()),1)
        finally:restored.db.close()

    def test_studio_facade_counts_once_and_uses_store_path(self):
        settings=Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True, cache_enabled=True,
            inference_cache_authorized=True,
            free_tier_plans=[{
                'provider': 'openrouter', 'model': 'test/model:free',
                'billing_mode': 'free_tier', 'verified_on': '2026-12-16',
                'evidence_url': 'https://openrouter.ai/docs/limits',
                'evidence_kind': 'official_limits', 'account_region': 'BR',
                'eligibility_verified': True, 'max_daily_calls': 100,
                'max_daily_tokens': 100000, 'reserve_percent': 20,
                'priority': 1, 'paid_fallbacks': False,
                'base_url': 'https://openrouter.ai/api/v1',
                'api_key_env': 'ICS_OPENROUTER_KEY',
            }],
        )
        client=OpenRouter(settings,store=self.store)
        def response():
            r=io.BytesIO(json.dumps(dict(model='test/model:free',choices=[{'message':{'content':'public result'}}])).encode());r.status=200;return r
        with patch.dict(os.environ,{'ICS_OPENROUTER_KEY':'TEST_KEY_ONLY'}),patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect=lambda *a,**k:response()
            client.complete(MSG);OpenRouter(settings,store=self.store).complete(MSG)
            self.assertEqual(transport.return_value.open.call_count,1)
        self.assertEqual(self.store.db.execute('SELECT used FROM quota').fetchone()[0],1)
        self.assertNotIn('TEST_KEY_ONLY',repr(self.l.history()))

    def test_openrouter_persists_deferred_task_and_resumes_only_same_payload(self):
        settings = Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True,
            free_tier_plans=[{
                'provider': 'openrouter', 'model': 'test/model:free',
                'billing_mode': 'free_tier', 'verified_on': '2026-12-16',
                'evidence_url': 'https://openrouter.ai/docs/limits',
                'evidence_kind': 'official_limits', 'account_region': 'BR',
                'eligibility_verified': True, 'max_daily_calls': 100,
                'max_daily_tokens': 100000, 'reserve_percent': 20,
                'priority': 1, 'paid_fallbacks': False,
                'base_url': 'https://openrouter.ai/api/v1',
                'api_key_env': 'ICS_OPENROUTER_KEY',
            }],
        )
        client = OpenRouter(settings, store=self.store)
        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': ''}):
            with self.assertRaises(ProviderBlocked):
                client.complete(MSG, operation_id='deferred-resume-001')
        task = self.store.get('llm_deferred_task', 'deferred-resume-001')
        self.assertEqual(task['status'], 'DEFERRED')
        self.assertNotIn('PRIVATE_PROMPT_NOT_STORED', repr(task))

        def response():
            value = io.BytesIO(json.dumps({
                'model': 'test/model:free',
                'choices': [{'message': {'content': 'safe resumed output'}}],
            }).encode())
            value.status = 200
            return value

        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': 'TEST_KEY_ONLY'}), \
             patch('urllib.request.build_opener') as transport:
            transport.return_value.open.side_effect = lambda *a, **k: response()
            result = client.complete(MSG, operation_id='deferred-resume-001')
        self.assertEqual(result['text'], 'safe resumed output')
        self.assertEqual(self.store.get('llm_deferred_task', 'deferred-resume-001')['status'], 'COMPLETED')
        self.assertEqual(transport.return_value.open.call_count, 1)

    def test_invalid_resume_configuration_keeps_deferred_task_recoverable(self):
        plan = {
            'provider': 'openrouter', 'model': 'test/model:free',
            'billing_mode': 'free_tier', 'verified_on': '2026-12-16',
            'evidence_url': 'https://openrouter.ai/docs/limits',
            'evidence_kind': 'official_limits', 'account_region': 'BR',
            'eligibility_verified': True, 'max_daily_calls': 100,
            'max_daily_tokens': 100000, 'reserve_percent': 20,
            'priority': 1, 'paid_fallbacks': False,
            'base_url': 'https://openrouter.ai/api/v1',
            'api_key_env': 'ICS_OPENROUTER_KEY',
        }
        settings = Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True, free_tier_plans=[plan],
        )
        client = OpenRouter(settings, store=self.store)
        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': ''}):
            with self.assertRaises(ProviderBlocked):
                client.complete(MSG, operation_id='resume-preflight-001')
        task = self.store.get('llm_deferred_task', 'resume-preflight-001')
        self.assertEqual(task['status'], 'DEFERRED')

        invalid_plan = dict(plan, api_key_env='OPENROUTER_KEY')
        invalid_settings = Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True, free_tier_plans=[invalid_plan],
        )
        with patch.dict(os.environ, {'ICS_OPENROUTER_KEY': 'TEST_KEY_ONLY'}):
            with self.assertRaises(ProviderBlocked):
                OpenRouter(invalid_settings, store=self.store).complete(
                    MSG, operation_id='resume-preflight-001'
                )
        task = self.store.get('llm_deferred_task', 'resume-preflight-001')
        self.assertEqual(task['status'], 'DEFERRED')
        self.assertEqual(task['attempt_count'], 0)

    def test_duplicate_openrouter_secret_aliases_are_rejected(self):
        common = {
            'model': 'test/model:free', 'billing_mode': 'free_tier',
            'verified_on': '2026-12-16',
            'evidence_url': 'https://openrouter.ai/docs/limits',
            'evidence_kind': 'official_limits', 'account_region': 'BR',
            'eligibility_verified': True, 'max_daily_calls': 100,
            'max_daily_tokens': 100000, 'reserve_percent': 20,
            'paid_fallbacks': False, 'base_url': 'https://openrouter.ai/api/v1',
        }
        plans = [
            dict(common, provider='primary', priority=1, api_key_env='ICS_OPENROUTER_KEY'),
            dict(common, provider='secondary', priority=2, api_key_env='ICS_OPENROUTER_SECOND_KEY'),
        ]
        settings = Settings(
            model='test/model:free', external_enabled=True,
            inference_external_authorized=True, free_tier_plans=plans,
        )
        with patch.dict(os.environ, {
            'ICS_OPENROUTER_KEY': 'SAME_ACCOUNT_SECRET',
            'ICS_OPENROUTER_SECOND_KEY': 'SAME_ACCOUNT_SECRET',
        }):
            with self.assertRaisesRegex(ProviderBlocked, 'conta OpenRouter'):
                OpenRouter(settings, store=self.store)._build_free_tier_runtime(self.l)
        self.assertEqual(self.l.history(), [])

    def test_provider_limits_are_separate_purpose_limit_is_shared(self):
        self.reserve(limits=Limits(1,purpose_calls=1))
        with self.assertRaises(LLMError):
            self.reserve(provider='another',operation_id='2',key='2',limits=Limits(1,purpose_calls=1))
        self.reserve(provider='another',purpose='other',operation_id='3',key='3',limits=Limits(1))
        self.assertEqual(len(self.l.history()),2)

    def test_crashed_process_reservation_recovered_without_refund(self):
        import subprocess,sys
        source=str(Path(__file__).resolve().parents[2]/'src')
        code="import sys;sys.path.insert(0,sys.argv[1]);from affiliate_automation.llm.persistence import Ledger,Limits;Ledger(sys.argv[2]).reserve(project='ics',purpose='inference',provider='openrouter',model='test/model:free',run_id='crashed',operation_id='crash',request_hash='a'*64,tokens_est=1,limits=Limits(1),key='crash-key')"
        subprocess.run([sys.executable,'-B','-c',code,source,str(self.path)],check=True,capture_output=True)
        self.store.db.execute('UPDATE runtime_claims SET lease_until=0');self.store.db.commit()
        recovered=Ledger(self.path)
        self.assertEqual(recovered.history()[0]['state'],'UNKNOWN')
        with self.assertRaises(LLMError):self.reserve(operation_id='next',key='next',limits=Limits(1))

    def test_transaction_rollback_releases_lock_and_budget(self):
        with self.assertRaises(RuntimeError):
            with self.l.connection() as c:
                c.execute("INSERT INTO quota VALUES('2000-01-01','rollback',99)")
                raise RuntimeError('test rollback')
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM quota WHERE provider='rollback'").fetchone()[0],0)
        self.reserve(Ledger(self.path))
        self.assertEqual(len(self.l.history()),1)

    def test_operation_conflict_is_not_hidden_by_cache_hit(self):
        self.runtime().complete(MSG,operation_id='one',cache_allowed=True)
        other=[{'role':'user','content':'other'}]
        self.runtime().complete(other,operation_id='two',cache_allowed=True)
        with self.assertRaises(LLMError):self.runtime().complete(other,operation_id='one',cache_allowed=True)

    def test_prompt_echo_and_untrusted_usage_are_not_cached(self):
        class Echo(Fake):
            def complete(self,messages,**kw):
                return Completion(messages[0]['content'],self.model,{'total_tokens':1,'secret':'NOT_ALLOWED'})
        self.runtime(Echo()).complete(MSG,operation_id='echo',cache_allowed=True)
        self.assertEqual(self.store.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0],0)
        self.assertEqual(self.l.history()[0]['state'],'COMPLETED')

    def test_persistent_cache_project_separation(self):
        self.runtime().complete(MSG,operation_id='ics',cache_allowed=True)
        other=Fake();other.project='other'
        self.runtime(other,project='other').complete(MSG,operation_id='other',cache_allowed=True)
        self.assertEqual(other.calls,1)
        other2=Fake();other2.project='other'
        self.runtime(other2,project='other').complete(MSG,operation_id='again',cache_allowed=True)
        self.assertEqual(other2.calls,0)

    def test_zero_execution_budget_does_not_create_reservation(self):
        from affiliate_automation.llm.runtime import Budget
        p=Fake()
        with self.assertRaises(LLMError):self.runtime(p,budget=Budget(max_calls=0)).complete(MSG,operation_id='blocked')
        self.assertEqual(p.calls,0)
        self.assertEqual(self.l.history(),[])

    def test_disabled_studio_never_reserves_or_calls(self):
        client=OpenRouter(Settings(),store=self.store)
        with patch('urllib.request.build_opener') as transport:
            with self.assertRaises(ValueError):client.complete(MSG)
            transport.assert_not_called()
        self.assertEqual(self.l.history(),[])
