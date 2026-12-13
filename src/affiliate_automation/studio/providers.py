"""Explicit, bounded provider ports. No marketplace scraping or link-generation API."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Protocol
from urllib import request, error
from urllib.parse import urlencode, urlparse


class ProviderBlocked(ValueError):
    pass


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

    def __post_init__(self):
        if type(self.external_enabled) is not bool:
            raise ValueError('external_enabled deve ser booleano')
        if self.search_provider not in ('manual', 'brave'):
            raise ValueError('Provedor de pesquisa não suportado')
        if not 1 <= self.max_requests <= 20 or not 100 <= self.max_tokens <= 2000:
            raise ValueError('Limites de consumo inválidos')
        if not 0 <= self.trial < self.priority <= 100 or not 0 < self.economic < self.value:
            raise ValueError('Limites de classificação inválidos')
        # This release never permits a paid model or a paid search request.
        if self.model and (not self.model.endswith(':free') or len(self.model) > 120):
            raise ValueError('Somente modelo explicitamente :free nesta entrega de orçamento zero')

    @classmethod
    def load(cls, path=None):
        values = json.loads(path.read_text(encoding='utf-8')) if path else {}
        if not isinstance(values, dict) or set(values)-set(cls.__dataclass_fields__):
            raise ValueError('Configuração inválida; chaves secretas somente no ambiente administrativo')
        return cls(**values)

    def status(self):
        return dict(model=self.model or None, research=self.search_provider,
                    external_enabled=self.external_enabled, cash_budget_brl=0,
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
        if (not self.settings.external_enabled or not os.getenv('ICS_SEARCH_KEY')
                or os.getenv('ICS_SEARCH_ZERO_COST_CONFIRMED') != '1'):
            raise ProviderBlocked('Pesquisa externa bloqueada; falta autorização/configuração de quota gratuita')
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
    def __init__(self, settings: Settings):
        self.settings = settings

    def complete(self, messages):
        if (not self.settings.external_enabled or not self.settings.model
                or not os.getenv('ICS_OPENROUTER_KEY')):
            raise ProviderBlocked('OpenRouter bloqueado ou não configurado; edição manual disponível')
        payload = dict(model=self.settings.model, messages=messages,
                       max_tokens=self.settings.max_tokens, temperature=0,
                       provider={'max_price': {'prompt': 0, 'completion': 0}})
        req = request.Request('https://openrouter.ai/api/v1/chat/completions',
                              data=json.dumps(payload).encode(), method='POST',
                              headers={'Authorization':'Bearer '+os.environ['ICS_OPENROUTER_KEY'],
                                       'Content-Type':'application/json'})
        data = json_request(req)
        try:
            content = data['choices'][0]['message']['content']
            model = data['model']
            if not isinstance(content, str) or not isinstance(model, str):
                raise ValueError
            if len(content) > 12000:
                raise ValueError
            return dict(text=content, model=model, requested_model=self.settings.model,
                        usage=data.get('usage',{}))
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderBlocked('Contrato OpenRouter inválido; use modo manual') from None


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
