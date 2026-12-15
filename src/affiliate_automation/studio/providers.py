"""Explicit, bounded provider ports. No marketplace scraping or link-generation API."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Protocol
from urllib import request, error
from urllib.parse import urlencode, urlparse

from .policy import ProviderBlocked, AuthorizationPolicy


class SearchProvider(Protocol):
    name: str
    def search(self, query: str) -> list[dict]: ...


class IntelligenceProvider(Protocol):
    name: str
    def complete(self, messages: list[dict]) -> dict: ...


def https(url: str) -> str:
    p = urlparse(url)
    if (p.scheme != 'https' or not p.hostname or p.username or p.password
            or p.port not in (None, 443) or any(c.isspace() for c in url)):
        raise ValueError('Use URL HTTPS sem credenciais')
    return url


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def json_request(req: request.Request, timeout: int = 15) -> dict:
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=timeout) as res:
            raw = res.read(128_001)
            if len(raw) > 128_000:
                raise ProviderBlocked('Resposta externa excedeu o limite')
            return json.loads(raw)
    except error.HTTPError as exc:
        status = exc.code
        exc.close()
        raise ProviderBlocked(f'Provedor indisponível HTTP {status}; use modo manual') from None
    except (OSError, ValueError, error.URLError):
        raise ProviderBlocked('Resposta externa indisponível ou inválida; use modo manual') from None


@dataclass(frozen=True)
class Settings:
    model: str = ''
    search_provider: str = 'manual'
    external_enabled: bool = False
    max_requests: int = 6
    max_tokens: int = 1200
    priority: float = 80
    trial: float = 65
    economic: float = 50
    value: float = 200
    research_external_authorized: bool = False
    research_search_cache_authorized: bool = False
    inference_external_authorized: bool = False
    inference_cache_authorized: bool = False
    cache_enabled: bool = False
    cache_namespace: str = 'ics-public'
    cache_config_version: str = '1'
    cache_ttl_seconds: int = 3600
    cache_max_entries: int = 128
    cache_max_bytes: int = 1000000
    purpose_daily_calls: dict = field(default_factory=dict)
    model_daily_calls: dict = field(default_factory=dict)
    daily_tokens_est: int | None = None

    def __post_init__(self):
        from ..llm.persistence import label
        for flag in (self.research_external_authorized,self.research_search_cache_authorized,
                     self.inference_external_authorized,self.inference_cache_authorized):
            if type(flag) is not bool:raise ValueError('invalid_external_authorization')
        if type(self.cache_enabled) is not bool:
            raise ValueError('invalid_cache_opt_in')
        for value in (self.cache_namespace,self.cache_config_version):label(value)
        for value in (self.cache_ttl_seconds,self.cache_max_entries,self.cache_max_bytes):
            if type(value) is not int or value<1:raise ValueError('invalid_cache_limit')
        for limits in (self.purpose_daily_calls,self.model_daily_calls):
            if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('invalid_scope_limits')
        if self.daily_tokens_est is not None and (type(self.daily_tokens_est) is not int or self.daily_tokens_est<0):raise ValueError('invalid_token_limit')
        if type(self.external_enabled) is not bool:
            raise ValueError('external_enabled deve ser booleano')
        if self.search_provider not in ('manual', 'brave'):
            raise ValueError('Provedor de pesquisa não suportado')
        if (type(self.max_requests) is not int or type(self.max_tokens) is not int
                or not 1 <= self.max_requests <= 20 or not 100 <= self.max_tokens <= 2000):
            raise ValueError('Limites de consumo inválidos')
        if not 0 <= self.trial < self.priority <= 100 or not 0 < self.economic < self.value:
            raise ValueError('Limites de classificação inválidos')
        # This release never permits a paid model or a paid search request.
        if not isinstance(self.model,str) or (self.model and (not self.model.endswith(':free') or len(self.model) > 120)):
            raise ValueError('Somente modelo explicitamente :free nesta entrega de orçamento zero')

    @classmethod
    def load(cls, path=None):
        values = json.loads(path.read_text(encoding='utf-8')) if path else {}
        if not isinstance(values, dict) or set(values)-set(cls.__dataclass_fields__):
            raise ValueError('Configuração inválida; chaves secretas somente no ambiente administrativo')
        return cls(**values)

    def status(self):
        return dict(model=self.model or None, research=self.search_provider,
                    external_enabled=self.external_enabled,research_external_authorized=self.research_external_authorized,
                    inference_external_authorized=self.inference_external_authorized,
                    research_search_cache_authorized=self.research_search_cache_authorized,
                    inference_cache_authorized=self.inference_cache_authorized,cache_enabled=self.cache_enabled,cash_budget_brl=0,
                    openrouter_key_present=bool(os.getenv('ICS_OPENROUTER_KEY')),
                    search_key_present=bool(os.getenv('ICS_SEARCH_KEY')),
                    note='Configuração não equivale a integração homologada')


class ManualSearch:
    name = 'manual'
    def search(self, query):
        raise ProviderBlocked('Pesquisa web não configurada. Importe evidências autorizadas no modo manual.')


class BraveSearch:
    name = 'brave'
    def __init__(self, settings: Settings):
        self.settings = settings

    def search(self, query):
        AuthorizationPolicy(self.settings).require_search()
        req = request.Request('https://api.search.brave.com/res/v1/web/search?'+
                              urlencode(dict(q=query, count=10)),
                              headers={'X-Subscription-Token': os.environ['ICS_SEARCH_KEY'],
                                       'Accept': 'application/json'})
        data = json_request(req)
        results = data.get('web', {}).get('results', [])
        if not isinstance(results, list):
            raise ProviderBlocked('Formato de pesquisa inválido')
        return [dict(title=str(r.get('title',''))[:240], url=https(r['url']),
                     excerpt=str(r.get('description',''))[:1200],
                     status='search_hit_unverified') for r in results[:10]]


class OpenRouter:
    name = 'openrouter'
    def __init__(self, settings: Settings, store=None, purpose='market_analysis', ledger=None):
        self.settings = settings
        self.store = store
        self.ledger = ledger
        self.purpose = purpose
        self.manages_quota = store is not None

    def for_purpose(self,purpose):
        return OpenRouter(self.settings,self.store,purpose,ledger=self.ledger)

    def complete(self, messages, *, operation_id=None):
        return self._complete(messages,operation_id=operation_id)

    def complete_json(self,messages,*,operation_id):
        return self._complete(messages,operation_id=operation_id,json_mode=True)

    def _complete(self, messages, *, operation_id=None,json_mode=False):
        from ..llm import Budget, LLMError, OpenAICompatible, Runtime
        policy=AuthorizationPolicy(self.settings)
        policy.require_inference(self.purpose)  # Before constructing/opening a Ledger or reserving quota.
        # Compatibility facade. One invocation is one execution, with no model retry.
        # Studio's existing daily quota remains authoritative and is not multiplied.
        provider=OpenAICompatible(model=self.settings.model,
                                  api_key=os.getenv('ICS_OPENROUTER_KEY',''),
                                  enabled=self.settings.external_enabled,project='ics')
        runtime=Runtime([provider],project='ics',purpose='studio',
                        budget=Budget(max_calls=1,max_tokens_est=26000,max_seconds=15),
                        max_tokens=self.settings.max_tokens,max_cache_entries=0)
        try:
            if self.store is not None:
                from ..llm.persistence import Limits, PersistentRuntime
                from uuid import uuid4
                policy.require_inference(self.purpose)
                ledger = self.ledger
                if ledger is None:
                    # Select the durable Ledger that matches the injected Store.
                    # Local mode uses the Store path; cloud mode uses DATABASE_URL.
                    # This is reached only after authorization preflight succeeds.
                    from .runtime_factory import build_ledger, RuntimeConfigurationError
                    try:
                        ledger = build_ledger(self.store)
                    except RuntimeConfigurationError:
                        raise ProviderBlocked('Ledger persistente não configurado; execução bloqueada') from None
                    self.ledger = ledger
                persistent=PersistentRuntime(provider,ledger,
                    Limits(self.settings.max_requests,self.settings.purpose_daily_calls.get(self.purpose),
                           self.settings.model_daily_calls.get(self.settings.model),self.settings.daily_tokens_est),
                    project='ics',purpose=self.purpose,namespace=self.settings.cache_namespace,
                    config_version=self.settings.cache_config_version,max_tokens=self.settings.max_tokens,
                    budget=Budget(max_calls=1,max_tokens_est=26000,max_seconds=15))
                op=operation_id or uuid4().hex
                before={r['id'] for r in ledger.history() if r['purpose']==self.purpose and r['operation_id']==op}
                policy.require_inference(self.purpose)
                result=persistent.complete(messages,operation_id=op,json_mode=json_mode,
                       cache_allowed=policy.cache_allowed('inference',self.purpose))
            elif self.ledger is not None:
                raise ProviderBlocked('Ledger exige Store persistente configurado')
            else:
                policy.require_inference(self.purpose)
                result=runtime.complete(messages,json_mode=json_mode)
            transport_calls=(len({r['id'] for r in ledger.history() if r['purpose']==self.purpose and r['operation_id']==op}-before) if self.store is not None else runtime.budget.calls)
            keys=('text','model','requested_model','usage')+( ('json',) if json_mode else () )
            output={k:result[k] for k in keys}
            if json_mode:output['transport_calls']=transport_calls
            return output
        except LLMError:
            raise ProviderBlocked('OpenRouter indisponível ou bloqueado; edição manual disponível') from None


MARKETPLACES = {
 'Amazon': dict(state='MANUAL', hosts=('amazon.com.br','www.amazon.com.br','amzn.to'),
                official='https://associados.amazon.com.br/',
                api='Creators API BLOCKED — elegibilidade e contrato atuais não verificados',
                next='Verificar acesso autorizado à Creators API; sem acesso usar SiteStripe manualmente'),
 'Mercado Livre': dict(state='MANUAL', hosts=('mercadolivre.com.br','www.mercadolivre.com.br','mercadolivre.com','www.mercadolivre.com'),
                       official='https://www.mercadolivre.com.br/afiliados',
                       api='Sem API de geração de links homologada',
                       next='Gerar no mecanismo oficial e confirmar destino e etiqueta manualmente'),
 'Shopee': dict(state='BLOCKED', hosts=('shopee.com.br','www.shopee.com.br','s.shopee.com.br','shope.ee'),
               official='https://affiliate.shopee.com.br/', api='NOT_STARTED',
               next='Confirmar cadastro, canal, escopos, credenciais e contrato oficial'),
 'TikTok Shop': dict(state='BLOCKED', hosts=('www.tiktok.com','tiktok.com','vt.tiktok.com'),
                    official='https://www.tiktok.com/shop/br', api='NOT_STARTED',
                    next='Confirmar elegibilidade creator, permissões de comércio e contrato oficial'),
}


def marketplace_url(market: str, url: str) -> str:
    if market not in MARKETPLACES:
        raise ValueError('Marketplace não suportado')
    https(url)
    if urlparse(url).hostname not in MARKETPLACES[market]['hosts']:
        raise ValueError('Domínio não permitido para este programa')
    return url
