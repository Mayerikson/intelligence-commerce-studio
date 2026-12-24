"""Explicit, bounded provider ports. No marketplace scraping or link-generation API."""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Protocol
from urllib import request, error
from urllib.parse import urlencode, urlparse, urlsplit

from .policy import ProviderBlocked, AuthorizationPolicy


class SearchProvider(Protocol):
    name: str
    def search(self, query: str) -> list[dict]: ...


class IntelligenceProvider(Protocol):
    name: str
    def complete(self, messages: list[dict]) -> dict: ...


def https(url: str) -> str:
    if not isinstance(url, str) or any(c.isspace() for c in url):
        raise ValueError('Use URL HTTPS sem credenciais e com porta válida')
    try:
        p = urlsplit(url)
        port = p.port  # Force validation; urllib raises for malformed/out-of-range ports.
        hostname = p.hostname
    except ValueError:
        raise ValueError('Use URL HTTPS sem credenciais e com porta válida') from None
    if (p.scheme.lower() != 'https' or not hostname
            or p.username is not None or p.password is not None
            or port not in (None, 443) or p.fragment
            or p.netloc.endswith(':')):
        raise ValueError('Use URL HTTPS sem credenciais e com porta válida')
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
    mercado_livre_trends_authorized: bool = False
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
    free_tier_plans: list[dict] = field(default_factory=list)
    free_tier_max_age_days: int = 7

    def __post_init__(self):
        from ..llm.persistence import label
        for flag in (self.research_external_authorized,self.mercado_livre_trends_authorized,
                     self.research_search_cache_authorized,self.inference_external_authorized,
                     self.inference_cache_authorized):
            if type(flag) is not bool:raise ValueError('invalid_external_authorization')
        if type(self.cache_enabled) is not bool:
            raise ValueError('invalid_cache_opt_in')
        for value in (self.cache_namespace,self.cache_config_version):label(value)
        for value in (self.cache_ttl_seconds,self.cache_max_entries,self.cache_max_bytes):
            if type(value) is not int or value<1:raise ValueError('invalid_cache_limit')
        for limits in (self.purpose_daily_calls,self.model_daily_calls):
            if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('invalid_scope_limits')
        if self.daily_tokens_est is not None and (type(self.daily_tokens_est) is not int or self.daily_tokens_est<0):raise ValueError('invalid_token_limit')
        if (type(self.free_tier_plans) is not list or len(self.free_tier_plans) > 8
                or any(not isinstance(item, dict) for item in self.free_tier_plans)):
            raise ValueError('invalid_free_tier_registry')
        if type(self.free_tier_max_age_days) is not int or not 1 <= self.free_tier_max_age_days <= 30:
            raise ValueError('invalid_free_tier_verification_age')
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
        credential_fingerprints = set()
        for plan in self.free_tier_plans:
            key_env = plan.get('api_key_env') or (
                'ICS_OPENROUTER_KEY' if plan.get('provider') == 'openrouter' else ''
            )
            if isinstance(key_env, str) and re.fullmatch(
                r'ICS_OPENROUTER(?:_[A-Z0-9_]{1,40})?_KEY', key_env
            ):
                credential = os.getenv(key_env, '').strip()
                if credential:
                    credential_fingerprints.add(hashlib.sha256(credential.encode()).hexdigest())
        credential_count = len(credential_fingerprints)
        return dict(model=self.model or None, research=self.search_provider,
                    external_enabled=self.external_enabled,research_external_authorized=self.research_external_authorized,
                    mercado_livre_trends_authorized=self.mercado_livre_trends_authorized,
                    inference_external_authorized=self.inference_external_authorized,
                    research_search_cache_authorized=self.research_search_cache_authorized,
                    inference_cache_authorized=self.inference_cache_authorized,cache_enabled=self.cache_enabled,cash_budget_brl=0,
                    openrouter_key_present=bool(os.getenv('ICS_OPENROUTER_KEY')),
                    free_tier_provider_count=len(self.free_tier_plans),
                    free_tier_credentials_present=credential_count,
                    free_tier_registry_state='CONFIGURED' if self.free_tier_plans else 'EMPTY',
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

    def for_purpose(self, purpose):
        return OpenRouter(self.settings, self.store, purpose, ledger=self.ledger)

    def complete(self, messages, *, operation_id=None):
        return self._complete(messages, operation_id=operation_id)

    def complete_json(self, messages, *, operation_id):
        return self._complete(messages, operation_id=operation_id, json_mode=True)

    def _build_free_tier_runtime(self, ledger):
        from ..llm.free_tier import (
            FreeTierPlan, FreeTierRegistry, FreeTierPersistentRuntime,
            NoFreeCapacityError,
        )
        from ..llm.persistence import Limits
        from ..llm.runtime import OpenAICompatible

        if not self.settings.free_tier_plans:
            raise NoFreeCapacityError("no_verified_free_capacity")
        required = {
            'provider', 'model', 'billing_mode', 'verified_on', 'evidence_url',
            'evidence_kind', 'account_region', 'eligibility_verified',
            'max_daily_calls', 'max_daily_tokens',
        }
        allowed = required | {
            'reserve_percent', 'priority', 'paid_fallbacks', 'base_url', 'api_key_env',
        }
        plans, adapters = [], {}
        # Compare credential fingerprints, not environment-variable names: aliases
        # to the same OpenRouter account must never split one account's quota.
        used_credentials = set()
        for raw in self.settings.free_tier_plans:
            if not required.issubset(raw) or set(raw) - allowed:
                raise ProviderBlocked('Cadastro de provedor gratuito incompleto ou inválido')
            provider_name = raw['provider']
            if not isinstance(provider_name, str) or not re.fullmatch(r'[a-z0-9_-]{1,40}', provider_name):
                raise ProviderBlocked('Identidade de provedor inválida')
            base_url = raw.get(
                'base_url',
                'https://openrouter.ai/api/v1' if provider_name == 'openrouter' else '',
            )
            key_env = raw.get(
                'api_key_env',
                'ICS_OPENROUTER_KEY' if provider_name == 'openrouter' else '',
            )
            if not isinstance(key_env, str) or not re.fullmatch(r'ICS_OPENROUTER(?:_[A-Z0-9_]{1,40})?_KEY', key_env):
                raise ProviderBlocked('Variável de credencial do provedor inválida')
            api_key = os.getenv(key_env, '')
            credential = api_key.strip() if isinstance(api_key, str) else ''
            fingerprint = hashlib.sha256(credential.encode()).hexdigest() if credential else None
            if fingerprint and fingerprint in used_credentials:
                raise ProviderBlocked('Cada plano deve representar uma conta OpenRouter com cota independente')
            if fingerprint:
                used_credentials.add(fingerprint)
            try:
                plan = FreeTierPlan(
                    provider=provider_name,
                    model=raw['model'],
                    billing_mode=raw['billing_mode'],
                    verified_on=date.fromisoformat(raw['verified_on']),
                    evidence_url=raw['evidence_url'],
                    evidence_kind=raw['evidence_kind'],
                    account_region=raw['account_region'],
                    eligibility_verified=raw['eligibility_verified'],
                    max_daily_calls=raw['max_daily_calls'],
                    max_daily_tokens=raw['max_daily_tokens'],
                    reserve_percent=raw.get('reserve_percent', 20),
                    priority=raw.get('priority', 100),
                    paid_fallbacks=raw.get('paid_fallbacks', False),
                )
                adapter = OpenAICompatible(
                    model=plan.model,
                    api_key=api_key,
                    enabled=self.settings.external_enabled,
                    base_url=base_url,
                    project='ics',
                    provider_name=provider_name,
                )
            except (TypeError, ValueError):
                raise ProviderBlocked('Cadastro de provedor gratuito inválido') from None
            plans.append(plan)
            adapters[provider_name] = adapter

        registry = FreeTierRegistry(
            plans, max_age_days=self.settings.free_tier_max_age_days
        )
        return FreeTierPersistentRuntime(
            registry, adapters, ledger,
            Limits(
                self.settings.max_requests,
                self.settings.purpose_daily_calls.get(self.purpose),
                None,
                self.settings.daily_tokens_est,
            ),
            project='ics',
            purpose=self.purpose,
            namespace=self.settings.cache_namespace,
            config_version=self.settings.cache_config_version,
            max_tokens=self.settings.max_tokens,
            model_daily_calls=self.settings.model_daily_calls,
        )

    def _prepare_free_tier_runtime(self):
        """Validate model, evidence and credentials without opening a ledger or transport."""
        from ..llm.free_tier import NoFreeCapacityError

        model = self.settings.model
        if (not isinstance(model, str) or not model.endswith(':free')
                or not model[:-5].strip()):
            raise ProviderBlocked('Modelo gratuito configurado inválido ou ausente')
        runtime = self._build_free_tier_runtime(None)
        if model not in {plan.model for plan in runtime.registry.plans}:
            raise ProviderBlocked(
                'Modelo principal não corresponde a nenhum plano gratuito cadastrado'
            )
        today = datetime.now(timezone.utc).date()
        # Missing credentials, stale evidence and exhausted free quotas are
        # capacity states, not malformed configuration: direct inference must
        # persist a deferred task rather than silently discard the request.
        empty_usage = {
            name: {'calls': 0, 'tokens_est': 0}
            for name in runtime.adapters
        }
        if not runtime.registry.eligible(runtime.adapters, empty_usage, today=today):
            raise NoFreeCapacityError('no_verified_free_capacity')
        return runtime

    def preflight(self):
        """Validate a real free route and its reconciled quota before other work is dispatched."""
        from ..llm.free_tier import NoFreeCapacityError
        from .runtime_factory import build_ledger, RuntimeConfigurationError

        AuthorizationPolicy(self.settings).require_inference(self.purpose)
        try:
            runtime = self._prepare_free_tier_runtime()
        except NoFreeCapacityError:
            raise ProviderBlocked(
                'Nenhum provedor gratuito verificado e com credencial disponível'
            ) from None
        if self.store is None:
            raise ProviderBlocked('Ledger persistente obrigatório; execução bloqueada')
        ledger = self.ledger
        if ledger is None:
            try:
                ledger = build_ledger(self.store)
            except RuntimeConfigurationError:
                raise ProviderBlocked('Ledger persistente não configurado; execução bloqueada') from None
            self.ledger = ledger
        runtime.ledger = ledger
        try:
            usage = runtime._usage()
        except NoFreeCapacityError:
            raise ProviderBlocked('Uso de cotas não reconciliado; inferência bloqueada') from None
        if not runtime.registry.eligible(
            runtime.adapters, usage, today=datetime.now(timezone.utc).date()
        ):
            raise ProviderBlocked('Sem capacidade gratuita verificada disponível')
        return True

    def _complete(self, messages, *, operation_id=None, json_mode=False):
        from ..llm.free_tier import FreeTierPolicyError, NoFreeCapacityError
        from ..llm.runtime import LLMError, PreDispatchPolicyError, canonical
        from ..llm.task_queue import DeferredTaskQueue
        from uuid import uuid4

        policy = AuthorizationPolicy(self.settings)
        policy.require_inference(self.purpose)
        if self.store is None:
            raise ProviderBlocked('Ledger persistente obrigatório; execução bloqueada')

        operation = operation_id or uuid4().hex
        try:
            payload_hash = hashlib.sha256(canonical({
                "messages": messages, "purpose": self.purpose,
                "json_mode": json_mode, "max_tokens": self.settings.max_tokens,
            }).encode()).hexdigest()
            queue = DeferredTaskQueue(self.store)
            existing = queue.get(operation)
            started = False
            resume_deferred = False
            if existing is not None:
                if existing.get('payload_hash') != payload_hash or existing.get('purpose') != self.purpose:
                    raise ProviderBlocked('Identificador de tarefa já utilizado com outro conteúdo')
                status = existing.get('status')
                if status == 'DEFERRED':
                    resume_deferred = True
                elif status == 'COMPLETED':
                    raise ProviderBlocked('Tarefa já concluída; execução duplicada bloqueada')
                elif status == 'UNKNOWN':
                    raise ProviderBlocked('Resultado anterior desconhecido; repetição bloqueada')
                else:
                    raise ProviderBlocked('Tarefa já está em execução; repetição bloqueada')

            # Validate model, provider evidence and credentials before touching
            # the persistent ledger or consuming a deferred task.
            runtime = self._prepare_free_tier_runtime()
            policy.require_inference(self.purpose)
            ledger = self.ledger
            if ledger is None:
                from .runtime_factory import build_ledger, RuntimeConfigurationError
                try:
                    ledger = build_ledger(self.store)
                except RuntimeConfigurationError:
                    raise ProviderBlocked('Ledger persistente não configurado; execução bloqueada') from None
                self.ledger = ledger
            runtime.ledger = ledger
            if resume_deferred:
                queue.start(operation, payload_hash)
                started = True
            result = runtime.complete(
                messages,
                operation_id=operation,
                json_mode=json_mode,
                cache_allowed=policy.cache_allowed('inference', self.purpose),
            )
            if started:
                queue.complete(operation, payload_hash)
            keys = ('text', 'model', 'requested_model', 'usage') + (('json',) if json_mode else ())
            output = {key: result[key] for key in keys}
            if json_mode:
                output['transport_calls'] = result.get('transport_calls', 0)
            return output
        except PreDispatchPolicyError:
            task = DeferredTaskQueue(self.store).defer(
                task_id=operation, purpose=self.purpose, payload_hash=payload_hash,
                reason='global_limit_reached', requested_model=self.settings.model or None,
            )
            raise ProviderBlocked(
                f'Limite global de execução atingido antes do envio. Tarefa {task["id"]} '
                'persistida para adiamento; nenhum provedor alternativo foi chamado.'
            ) from None
        except NoFreeCapacityError as exc:
            reason = str(exc) if str(exc) in DeferredTaskQueue.REASONS else 'no_verified_free_capacity'
            task = DeferredTaskQueue(self.store).defer(
                task_id=operation, purpose=self.purpose, payload_hash=payload_hash,
                reason=reason, requested_model=self.settings.model or None,
            )
            raise ProviderBlocked(
                f'Nenhuma capacidade gratuita verificada. Tarefa {task["id"]} persistida para adiamento; '
                'reenvie o mesmo conteúdo com o mesmo operation_id quando houver capacidade.'
            ) from None
        except (LLMError, FreeTierPolicyError, ValueError):
            try:
                if 'started' in locals() and started:
                    DeferredTaskQueue(self.store).mark_unknown(operation, payload_hash)
            except Exception:
                pass
            raise ProviderBlocked(
                'Inferência bloqueada ou indisponível; sem fallback pago e sem repetição ambígua'
            ) from None


MARKETPLACES = {
 'Amazon': dict(state='MANUAL', hosts=('amazon.com.br','www.amazon.com.br','amzn.to'),
                # Links the owner generates; .amazon is a registry run by Amazon itself.
                short_hosts=('link.amazon',),
                official='https://associados.amazon.com.br/',
                api='Creators API BLOCKED — elegibilidade e contrato atuais não verificados',
                next='Verificar acesso autorizado à Creators API; sem acesso usar SiteStripe manualmente'),
 'Mercado Livre': dict(state='MANUAL', hosts=('mercadolivre.com.br','www.mercadolivre.com.br','mercadolivre.com','www.mercadolivre.com'),
                       short_hosts=('meli.la',),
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


def affiliate_link(market: str, url: str) -> str:
    """Also accept the program's short link, which hides the product and never serves as destination."""
    https(url)
    parsed = urlparse(url)
    if parsed.hostname in MARKETPLACES.get(market, {}).get('short_hosts', ()):
        if not parsed.path.strip('/'):
            raise ValueError('Link curto sem código')
        return url
    return marketplace_url(market, url)
