"""Studio authorization policy. No transport, persistence or credential logging.

Cache consent never grants transport consent. Existing configuration files remain
fail-closed: new inference permissions default to False, with no implicit upgrade.
"""
import os
import re


class ProviderBlocked(ValueError):
    pass


class AuthorizationPolicy:
    PUBLIC_PURPOSES = ('product_research', 'market_analysis')
    INFERENCE_PURPOSES = PUBLIC_PURPOSES + ('content_generation',)

    def __init__(self, settings):
        self.settings = settings

    @staticmethod
    def _key(name):
        value = os.getenv(name, '')
        return bool(value) and not any(c.isspace() for c in value)

    def require_search(self):
        s = self.settings
        if (s.external_enabled is not True or s.research_external_authorized is not True
                or s.search_provider != 'brave' or not self._key('ICS_SEARCH_KEY')
                or os.getenv('ICS_SEARCH_ZERO_COST_CONFIRMED') != '1'):
            raise ProviderBlocked('Pesquisa externa bloqueada; use material autorizado/manual.')

    def require_marketplace_trends(self):
        """Require explicit external-research, account, and zero-cost authorization."""
        s = self.settings
        if (s.external_enabled is not True
                or s.research_external_authorized is not True
                or s.mercado_livre_trends_authorized is not True
                or os.getenv('ICS_MERCADO_LIVRE_TRENDS_AUTHORIZED') != '1'
                or os.getenv('ICS_MERCADO_LIVRE_TRENDS_ZERO_COST_CONFIRMED') != '1'):
            raise ProviderBlocked(
                'Mercado Livre Trends desativado; confirme autorização da conta e custo zero.'
            )

    def require_inference(self, purpose='market_analysis'):
        s = self.settings
        if (s.external_enabled is not True or s.inference_external_authorized is not True
                or purpose not in self.INFERENCE_PURPOSES
                or type(s.max_requests) is not int or not 1 <= s.max_requests <= 20
                or type(s.max_tokens) is not int or not 100 <= s.max_tokens <= 2000):
            raise ProviderBlocked('Inferência externa bloqueada; edição manual disponível.')

    def cache_allowed(self, kind, purpose=None):
        s = self.settings
        if kind == 'search':
            return s.cache_enabled is True and s.research_search_cache_authorized is True
        if kind == 'inference':
            return (s.cache_enabled is True and s.inference_cache_authorized is True
                    and purpose in self.PUBLIC_PURPOSES)
        raise ValueError('invalid_cache_operation')

    @staticmethod
    def require_manual_import(authorized):
        if authorized is not True:
            raise ProviderBlocked('research_material_authorization_required')
