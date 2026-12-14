"""Explicit authorization of OFFLINE doubles, never imported by application code."""
import os
from unittest.mock import patch
from affiliate_automation.studio.providers import Settings


def authorized_settings(**changes):
    values=dict(search_provider='brave',external_enabled=True,research_external_authorized=True,
                inference_external_authorized=True,model='fixture/model:free')
    values.update(changes)
    return Settings(**values)


def synthetic_environment():
    return patch.dict(os.environ,dict(ICS_SEARCH_KEY='SYNTHETIC_SEARCH_ONLY',
        ICS_SEARCH_ZERO_COST_CONFIRMED='1',ICS_OPENROUTER_KEY='SYNTHETIC_LLM_ONLY'))
