"""Offline contracts adapted from Biblr test_units.py, no commercial providers."""
import io
import json
import logging
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

from affiliate_automation.llm.runtime import (Budget,BudgetExceeded,Completion,LLMError,
                                             NoRedirect,OpenAICompatible,Runtime,extract_json)

MESSAGES=[{'role':'user','content':'Somente fixture'}]


class Fake:
    zero_cost=True
    model='fake:free'
    project='ics'
    def __init__(self,name='fake',reply='{"ok":true}',fail=False):
        self.name=name;self.scope=name;self.reply=reply;self.fail=fail;self.calls=0
    def complete(self,messages,**kwargs):
        self.calls+=1
        if self.fail:raise TimeoutError('SECRET FROM PROVIDER')
        return Completion(self.reply,self.model)


class RuntimeTests(unittest.TestCase):
    def test_json_recovery_and_limits(self):
        for value in ('{"a":1}','```json\n{"a":1}\n```','texto {"a":1} fim'):
            self.assertEqual(extract_json(value),{'a':1})
        self.assertEqual(extract_json('[{"a":"quote \\" and }"}]')[0]['a'],'quote " and }')
        for value in ('invalid','NaN','x'*12001):
            with self.assertRaises(LLMError):extract_json(value)

    def test_budget_reserved_before_call(self):
        for b in (Budget(max_calls=0),Budget(max_tokens_est=0)):
            f=Fake();r=Runtime([f],budget=b)
            with self.assertRaises(BudgetExceeded):r.complete(MESSAGES)
            self.assertEqual(f.calls,0)
        with self.assertRaises(ValueError):Budget(max_cost_brl=1)
        with self.assertRaises(ValueError):Budget(max_calls=True)

    def test_provider_failure_opens_circuit(self):
        f=Fake(fail=True);r=Runtime([f])
        for _ in range(2):
            with self.assertRaises(LLMError):r.complete(MESSAGES)
        self.assertEqual(f.calls,1)
        self.assertEqual(r.budget.calls,1)
        self.assertIn('fake',r.broken)

    def test_explicit_free_fallback_only(self):
        a=Fake('a',fail=True);b=Fake('b')
        self.assertEqual(Runtime([a,b]).complete(MESSAGES)['model'],'fake:free')
        b.zero_cost=False
        with self.assertRaises(ValueError):Runtime([b])

    def test_json_repair_is_bounded_and_budgeted(self):
        f=Fake(reply='invalid');r=Runtime([f],json_retries=1)
        with self.assertRaises(LLMError):r.complete(MESSAGES,json_mode=True)
        self.assertEqual(f.calls,2)
        with self.assertRaises(LLMError):r.complete(MESSAGES,json_mode=True)
        self.assertEqual(f.calls,2)
        f=Fake(reply='invalid');r=Runtime([f],json_retries=1,budget=Budget(max_calls=1))
        with self.assertRaises(BudgetExceeded):r.complete(MESSAGES,json_mode=True)
        self.assertEqual(f.calls,1)

    def test_recovered_json_requires_no_additional_call(self):
        f=Fake(reply='```json\n{"ok":true}\n```');r=Runtime([f])
        self.assertEqual(r.complete(MESSAGES,json_mode=True)['json'],{'ok':True})
        self.assertEqual(f.calls,1)

    def test_cache_dedup_and_copy_isolation(self):
        f=Fake();r=Runtime([f],budget=Budget(max_calls=1))
        a=r.complete(MESSAGES);a['text']='mutated'
        self.assertEqual(r.complete(MESSAGES)['text'],'{"ok":true}')
        self.assertEqual(f.calls,1)
        self.assertEqual(r.budget.calls,1)

    def test_concurrent_deduplication(self):
        f=Fake();r=Runtime([f])
        with ThreadPoolExecutor(max_workers=5) as pool:
            values=list(pool.map(lambda _:r.complete(MESSAGES),range(5)))
        self.assertEqual(f.calls,1)
        self.assertEqual(len({v['run_id'] for v in values}),1)

    def test_cache_disabled_and_scope_parameters(self):
        f=Fake();r=Runtime([f],max_cache_entries=0)
        r.complete(MESSAGES);r.complete(MESSAGES)
        self.assertEqual(f.calls,2)
        g=Fake();r=Runtime([g])
        r.complete(MESSAGES);r.complete(MESSAGES,json_mode=True)
        self.assertEqual(g.calls,2)

    def test_restart_has_new_identity_and_no_implicit_authorization(self):
        a=Runtime([Fake()]);b=Runtime([Fake()])
        self.assertNotEqual(a.run_id,b.run_id)
        self.assertIsNot(a.budget,b.budget)
        for _ in range(2):
            r=Runtime([OpenAICompatible(model='test/model:free')])
            with patch('urllib.request.build_opener') as transport:
                with self.assertRaises(LLMError):r.complete(MESSAGES)
                transport.assert_not_called()

    def test_project_isolation(self):
        f=Fake()
        with self.assertRaises(ValueError):Runtime([f],project='biblr')
        a=Runtime([f],purpose='research');b=Runtime([f],purpose='content')
        a.complete(MESSAGES);b.complete(MESSAGES)
        self.assertEqual(f.calls,2)
        self.assertIsNot(a._cache,b._cache)

    def test_deadline_and_timeout(self):
        f=Fake();budget=Budget(max_seconds=1);r=Runtime([f],budget=budget)
        budget._started-=2
        with self.assertRaises(BudgetExceeded):r.complete(MESSAGES)
        self.assertEqual(f.calls,0)
        f=Fake(fail=True)
        with self.assertRaises(LLMError):Runtime([f]).complete(MESSAGES)
        self.assertEqual(f.calls,1)

    def test_transport_price_zero_timeout_and_usage(self):
        p=OpenAICompatible(model='test/model:free',api_key='TEST_ONLY',enabled=True)
        response=io.BytesIO(json.dumps(dict(model='test/model:free',choices=[{'message':{'content':'{}'}}],
                                        usage={'total_tokens':4,'untrusted':'DO NOT LOG'})).encode())
        response.status=200
        with patch('urllib.request.build_opener') as build:
            build.return_value.open.return_value=response
            result=Runtime([p]).complete(MESSAGES,json_mode=True)
            req=build.return_value.open.call_args.args[0]
            payload=json.loads(req.data)
            self.assertEqual(payload['provider']['max_price'],{'prompt':0,'completion':0})
            self.assertFalse(payload['provider']['allow_fallbacks'])
            self.assertEqual(payload['max_tokens'],1200)
            self.assertLessEqual(build.return_value.open.call_args.kwargs['timeout'],15)
            self.assertEqual(result['usage'],{'total_tokens':4})
        self.assertNotIn('TEST_ONLY',repr(p))

    def test_redirect_and_http_error_closing(self):
        p=OpenAICompatible(model='test/model:free',api_key='TEST_ONLY',enabled=True)
        req=Request('https://openrouter.ai/api/v1',headers={'Authorization':'Bearer TEST_ONLY'})
        self.assertIsNone(NoRedirect().redirect_request(req,None,302,'Found',{},'https://evil.invalid'))
        for code in (302,408,429,503):
            exc=HTTPError('https://openrouter.ai',code,'SECRET',{},io.BytesIO(b'SECRET'))
            with patch('urllib.request.build_opener') as build:
                build.return_value.open.side_effect=exc
                with self.assertRaises(LLMError) as raised:Runtime([p]).complete(MESSAGES)
                self.assertNotIn('SECRET',str(raised.exception))
                self.assertTrue(exc.closed)
                self.assertEqual(build.return_value.open.call_count,1)

    def test_invalid_endpoint_paid_and_payload(self):
        for url in ('http://openrouter.ai','https://user:password@openrouter.ai','https://openrouter.ai?token=x'):
            with self.assertRaises(ValueError):OpenAICompatible(base_url=url)
        with self.assertRaises(ValueError):OpenAICompatible(model='paid/model')
        for messages in ([{'role':'tool','content':'x'}],[{'role':'user','content':'x'*25000}]):
            f=Fake()
            with self.assertRaises(LLMError):Runtime([f]).complete(messages)
            self.assertEqual(f.calls,0)

    def test_budget_cannot_be_shared_between_executions(self):
        budget=Budget()
        Runtime([Fake()],budget=budget)
        with self.assertRaises(ValueError):Runtime([Fake()],budget=budget)

    def test_transport_timeout_is_sanitized(self):
        p=OpenAICompatible(model='test/model:free',api_key='TEST_ONLY',enabled=True)
        with patch('urllib.request.build_opener') as build:
            build.return_value.open.side_effect=TimeoutError('SECRET')
            with self.assertRaises(LLMError) as raised:Runtime([p]).complete(MESSAGES)
            self.assertNotIn('SECRET',str(raised.exception))
            self.assertEqual(build.return_value.open.call_count,1)

    def test_observability_never_logs_provider_payload(self):
        f=Fake(fail=True);r=Runtime([f])
        with self.assertLogs('ics.llm',level=logging.INFO) as captured:
            with self.assertRaises(LLMError):r.complete([{'role':'user','content':'PRIVATE PROMPT'}])
        self.assertNotIn('PRIVATE',str(captured.output)+str(r.events))
        self.assertNotIn('SECRET',str(captured.output)+str(r.events))
        self.assertEqual(r.events[-1]['status'],'provider_failure')
