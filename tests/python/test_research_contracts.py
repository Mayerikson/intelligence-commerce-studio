import copy
import unittest
from affiliate_automation.studio.research.contracts import brief,seal,verify,observation,eligible
from research_fixtures import briefing

class ResearchContractTests(unittest.TestCase):
    def test_brief_context_and_future_marketplaces(self):
        b=brief(briefing());self.assertEqual(b['segment'],'A/B')
        for changes in (dict(marketplaces=['Shopee']),dict(segment='women_are_low_income'),dict(max_price=float('nan')),dict(min_price=200),dict(request_id='../private')):
            with self.assertRaises((ValueError,TypeError)):brief(briefing()|changes)

    def test_hash_covers_origin_method_time_and_text(self):
        original=seal(dict(origin='source',method='authorized_document',observed_at='2026-12-13',text='Text'))
        verify(original)
        for key in ('origin','method','observed_at','text'):
            changed=original|{key:'tampered'}
            with self.assertRaises(ValueError):verify(changed)

    def test_quote_and_numeric_grounding(self):
        e=seal(dict(text='price=40',observed_at='2026-12-13T00:00:00Z',method='authorized_document'))|dict(id='E',version=1)
        obs=dict(field='price',value=40,evidence_id='E',quote='price=40')
        self.assertEqual(observation(obs,{'E':e})['value'],40)
        for changes in (dict(value=4),dict(quote='price=80'),dict(value=float('inf')),dict(field='sales_probability')):
            with self.assertRaises(ValueError):observation(obs|changes,{'E':e})
        with self.assertRaises(KeyError):observation(obs|dict(evidence_id='private'),{'E':e})

    def test_snippet_expiry_conflict_and_zero(self):
        from affiliate_automation.studio.store import now
        o=dict(field='commission_percent',value=0,verified=True,observed_at=now(),method='authorized_document')
        self.assertTrue(eligible(o))
        for change in (dict(value=None),dict(observed_at='2000-01-01T00:00:00Z'),dict(conflict=True),dict(method='search_snippet'),dict(verified=False)):
            self.assertFalse(eligible(o|change))
