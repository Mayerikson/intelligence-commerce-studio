"""Adapted from Biblr llm.py/Budget at 66677c54ec8085adfaf9dbe5ba07b00373162df7.

Retains pre-call reservation, JSON recovery and execution-scoped circuit breaking.
Removes editorial State/Observer coupling. Only zero-price providers are accepted.
Cache and deduplication live only inside one execution, never in shared SQLite.
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import math
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Protocol
from urllib import request, error
from urllib.parse import urlsplit
from uuid import uuid4


class LLMError(ValueError):
    """Safe diagnostic code. Provider messages, URLs and payloads are never logged."""


class BudgetExceeded(LLMError):
    pass


class PreDispatchCapacityError(LLMError):
    """Provider-specific quota rejection proven to precede network dispatch."""


class PreDispatchPolicyError(LLMError):
    """Global purpose/model/token policy rejection proven to precede dispatch."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


def extract_json(text: str):
    """Biblr's pure/fenced/embedded recovery, bounded to 64 candidates and 12 KB.

    raw_decode handles escaped quotes and mixed arrays/objects deterministically.
    No eval, model repair or permissive Python literal parsing is performed here.
    """
    if not isinstance(text, str) or len(text) > 12000:
        raise LLMError('invalid_json')
    candidate = text.strip()
    fence = re.search(r'```(?:json)?\s*(.+?)```', candidate, re.S)
    if fence:
        candidate = fence.group(1).strip()
    decoder = json.JSONDecoder(parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    try:
        return decoder.decode(candidate)
    except (ValueError, RecursionError):
        pass
    for match in list(re.finditer(r'[\[{]', candidate))[:64]:
        try:
            value, _ = decoder.raw_decode(candidate[match.start():])
            return value
        except (ValueError, RecursionError):
            continue
    raise LLMError('invalid_json')


@dataclass
class Budget:
    """Biblr pre-call reservation adapted to zero-cost inference, per execution.

    Tokens are a reservation estimate, not provider billing. Input UTF-8 bytes
    plus output cap are used as a conservative local bound. Wall time includes
    all attempts. An explicit new execution is required to obtain a new budget.
    """
    max_calls: int = 3
    max_tokens_est: int = 16000
    max_seconds: float = 45
    max_cost_brl: float = 0
    calls: int = field(default=0, init=False)
    tokens_est: int = field(default=0, init=False)
    _started: float = field(default_factory=time.monotonic, init=False, repr=False)

    def __post_init__(self):
        for value in (self.max_calls, self.max_tokens_est):
            if type(value) is not int or value < 0:
                raise ValueError('invalid_budget')
        if (type(self.max_seconds) not in (int,float) or not math.isfinite(self.max_seconds)
                or not 0 < self.max_seconds <= 300
                or type(self.max_cost_brl) not in (int,float) or self.max_cost_brl != 0):
            raise ValueError('invalid_zero_cost_budget')

    def remaining(self):
        remaining = self.max_seconds - (time.monotonic() - self._started)
        if remaining <= 0:
            raise BudgetExceeded('deadline_exceeded')
        return remaining

    def reserve(self, tokens_est):
        self.remaining()
        if type(tokens_est) is not int or tokens_est < 0:
            raise ValueError('invalid_tokens')
        if self.calls + 1 > self.max_calls or self.tokens_est + tokens_est > self.max_tokens_est:
            raise BudgetExceeded('budget_exceeded')
        self.calls += 1
        self.tokens_est += tokens_est


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    usage: dict = field(default_factory=dict)


class Provider(Protocol):
    name: str
    model: str
    scope: str
    zero_cost: bool
    def complete(self, messages: list[dict], *, max_tokens: int, timeout: float,
                 json_mode: bool) -> Completion: ...


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OpenAICompatible:
    """OpenAI-compatible adapter with explicit provider identity and activation."""
    provider_family = "openrouter"
    zero_cost = True
    paid_fallbacks = False

    def __init__(self, *, model='', api_key='', enabled=False,
                 base_url='https://openrouter.ai/api/v1', project='ics',
                 provider_name=None):
        parsed = urlsplit(base_url)
        if (parsed.scheme != 'https' or parsed.hostname not in ('openrouter.ai','api.openrouter.ai')
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.port not in (None,443)):
            raise ValueError('verified_openrouter_endpoint_required')
        if (type(enabled) is not bool or not re.fullmatch(r'[a-z0-9_-]{1,40}',project)
                or not isinstance(api_key, str)):
            raise ValueError('invalid_provider_config')
        if model and (not isinstance(model,str) or not model.endswith(':free') or len(model)>120):
            raise ValueError('paid_model_denied')
        inferred_name='openrouter' if parsed.hostname=='openrouter.ai' else 'openai-compatible'
        self.name=provider_name or inferred_name
        if not isinstance(self.name,str) or not re.fullmatch(r'[a-z0-9_-]{1,40}',self.name):
            raise ValueError('invalid_provider_identity')
        self.model=model
        self._key=api_key.strip()
        self._enabled=enabled
        self._base=base_url.rstrip('/')
        credential_fingerprint=hashlib.sha256(self._key.encode()).hexdigest()
        self.cache_identity=hashlib.sha256(
            canonical([project,self.name,self._base,credential_fingerprint]).encode()
        ).hexdigest()
        self.project=project
        # Runtime scope is ephemeral; cache identity is stable but credential-bound.
        self.scope=hashlib.sha256(canonical([project,self.cache_identity,uuid4().hex]).encode()).hexdigest()

    @property
    def available(self):
        return self._enabled is True and bool(self.model) and bool(self._key.strip())

    def __repr__(self):
        return f'OpenAICompatible(name={self.name!r}, configured={bool(self.model)})'

    def complete(self, messages, *, max_tokens, timeout, json_mode=False):
        if not self._enabled or not self.model or not self._key:
            raise LLMError('provider_disabled')
        if type(max_tokens) is not int or not 1 <= max_tokens <= 2000 or not 0 < timeout <= 30:
            raise LLMError('invalid_request_limits')
        payload=dict(model=self.model,messages=messages,max_tokens=max_tokens,
                     temperature=0,provider={'max_price':{'prompt':0,'completion':0},
                                              'allow_fallbacks':False})
        if json_mode:
            payload['response_format']={'type':'json_object'}
        req=request.Request(self._base+'/chat/completions',data=canonical(payload).encode(),
                            method='POST',headers={'Authorization':'Bearer '+self._key,
                                                   'Content-Type':'application/json'})
        try:
            with request.build_opener(NoRedirect()).open(req,timeout=timeout) as response:
                if response.status != 200:
                    raise LLMError('provider_http_error')
                raw=response.read(128001)
                if len(raw)>128000:
                    raise LLMError('provider_response_too_large')
                data=json.loads(raw)
        except error.HTTPError as exc:
            exc.close()
            raise LLMError('provider_http_error') from None
        except (OSError,error.URLError,ValueError,RecursionError):
            raise LLMError('provider_unavailable') from None
        try:
            content=data['choices'][0]['message']['content']
            model=data['model']
            if not isinstance(content,str) or len(content)>12000 or not isinstance(model,str):
                raise ValueError
            # Only numeric, known usage fields are returned, never arbitrary provider text.
            usage={k:v for k,v in data.get('usage',{}).items()
                   if k in ('prompt_tokens','completion_tokens','total_tokens')
                   and type(v) is int and v>=0}
            return Completion(content,model,usage)
        except (KeyError,IndexError,TypeError,ValueError,AttributeError):
            raise LLMError('provider_invalid_contract') from None


class Runtime:
    """One explicit execution. Serializes requests for bounded, safe deduplication.

    Fallback must be explicitly supplied and every provider must be zero-cost.
    No process-global cache, breaker or counters. No persistence or environment reads.
    """
    def __init__(self, providers, *, project='ics', purpose='inference', budget=None,
                 max_tokens=1200, json_retries=0, max_cache_entries=32,
                 propagate_errors=False):
        if not providers or len({p.name for p in providers})!=len(providers):
            raise ValueError('invalid_provider_chain')
        if any(getattr(p,'project',project)!=project for p in providers):
            raise ValueError('provider_project_mismatch')
        if any(p.zero_cost is not True for p in providers):
            raise ValueError('paid_provider_denied')
        if any(not re.fullmatch(r'[a-z0-9_-]{1,40}',v) for v in (project,purpose)):
            raise ValueError('invalid_execution_scope')
        if (type(max_tokens) is not int or not 1<=max_tokens<=2000
                or type(json_retries) is not int or not 0<=json_retries<=1
                or type(max_cache_entries) is not int or not 0<=max_cache_entries<=128
                or type(propagate_errors) is not bool):
            raise ValueError('invalid_execution_limits')
        self.providers=tuple(providers)
        self.project,self.purpose=project,purpose
        if budget is not None and not isinstance(budget,Budget):
            raise ValueError('invalid_budget_contract')
        self.budget=budget or Budget()
        if getattr(self.budget,'_execution_owner',None) is not None:
            raise ValueError('budget_already_bound')
        self.budget._execution_owner=(project,purpose,uuid4().hex)
        self.max_tokens,self.json_retries=max_tokens,json_retries
        self.max_cache_entries=max_cache_entries
        self.propagate_errors=propagate_errors
        self.run_id=uuid4().hex
        self.broken=set()
        self._cache={}
        self._lock=threading.RLock()
        self.events=[]

    def event(self, status):
        # Allowlisted status only. No prompt, completion, endpoint, exception or secret.
        if status not in {'reserved','success','cache_hit','invalid_json',
                          'provider_failure','deadline_exceeded'}:
            raise ValueError('invalid_event_status')
        record=dict(run_id=self.run_id,project=self.project,purpose=self.purpose,
                    status=status,calls=self.budget.calls,tokens_est=self.budget.tokens_est)
        self.events.append(record)
        if len(self.events)>128:
            del self.events[0]
        logging.getLogger('ics.llm').info('llm_event',extra={'llm':record})

    def complete(self, messages, *, json_mode=False):
        if (not isinstance(messages,list) or not 0<=len(messages)<=20
                or any(not isinstance(m,dict) or set(m)!={'role','content'}
                       or m['role'] not in ('system','user','assistant')
                       or not isinstance(m['content'],str) for m in messages)):
            raise LLMError('invalid_messages')
        serialized=canonical(messages)
        if len(serialized.encode())>24000:
            raise LLMError('input_too_large')
        with self._lock:
            self.budget.remaining()
            for provider in self.providers:
                key=hashlib.sha256(canonical([self.project,self.purpose,provider.scope,
                     provider.name,provider.model,self.max_tokens,json_mode,messages]).encode()).hexdigest()
                if key in self._cache:
                    self.event('cache_hit')
                    return copy.deepcopy(self._cache[key])
                if provider.name in self.broken:
                    continue
                current=copy.deepcopy(messages)
                for attempt in range(self.json_retries+1):
                    self.budget.reserve(len(canonical(current).encode())+self.max_tokens)
                    self.event('reserved')
                    try:
                        result=provider.complete(current,max_tokens=self.max_tokens,
                                 timeout=min(15,self.budget.remaining()),json_mode=json_mode)
                        self.budget.remaining()
                    except BudgetExceeded:
                        self.event('deadline_exceeded')
                        raise
                    except (PreDispatchCapacityError, PreDispatchPolicyError):
                        if self.propagate_errors:
                            raise
                        self.broken.add(provider.name)
                        self.event('provider_failure')
                        break
                    except Exception:
                        self.broken.add(provider.name)
                        self.event('provider_failure')
                        break
                    try:
                        if not isinstance(result,Completion) or not isinstance(result.text,str) or len(result.text)>12000:
                            raise LLMError('provider_invalid_contract')
                        parsed=extract_json(result.text) if json_mode else None
                    except LLMError:
                        self.event('invalid_json')
                        if attempt<self.json_retries:
                            current=messages+[{'role':'user','content':'Retorne somente JSON válido conforme o pedido original.'}]
                            continue
                        self.broken.add(provider.name)
                        break
                    value=dict(text=result.text,model=result.model,requested_model=provider.model,
                               usage=result.usage,run_id=self.run_id)
                    if json_mode:
                        value['json']=parsed
                    if self.max_cache_entries:
                        if len(self._cache)>=self.max_cache_entries:
                            self._cache.pop(next(iter(self._cache)))
                        self._cache[key]=copy.deepcopy(value)
                    self.event('success')
                    return value
            raise LLMError('all_providers_unavailable')
