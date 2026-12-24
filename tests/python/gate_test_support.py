"""Explicit authorization of OFFLINE doubles, never imported by application code."""
import os
from datetime import datetime, timezone
from unittest.mock import patch
from affiliate_automation.studio.providers import Settings


def authorized_settings(**changes):
    values=dict(search_provider='brave',external_enabled=True,research_external_authorized=True,
                inference_external_authorized=True,model='fixture/model:free')
    values.update(changes)
    values.setdefault('free_tier_plans', [{
        'provider': 'openrouter', 'model': values['model'],
        'billing_mode': 'free_tier', 'verified_on': datetime.now(timezone.utc).date().isoformat(),
        'evidence_url': 'https://openrouter.ai/docs/limits',
        'evidence_kind': 'official_limits', 'account_region': 'BR',
        'eligibility_verified': True, 'max_daily_calls': 100,
        'max_daily_tokens': 100000, 'reserve_percent': 20,
        'priority': 1, 'paid_fallbacks': False,
        'base_url': 'https://openrouter.ai/api/v1',
        'api_key_env': 'ICS_OPENROUTER_KEY',
    }])
    return Settings(**values)


def synthetic_environment():
    return patch.dict(os.environ,dict(ICS_SEARCH_KEY='SYNTHETIC_SEARCH_ONLY',
        ICS_SEARCH_ZERO_COST_CONFIRMED='1',ICS_OPENROUTER_KEY='SYNTHETIC_LLM_ONLY'))
