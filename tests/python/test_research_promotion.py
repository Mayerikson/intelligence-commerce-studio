import copy
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from affiliate_automation.studio.store import Store,digest
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.research.workflow import Research
from affiliate_automation.studio.research.promotion import promote,validate_manifest
from affiliate_automation.studio.research.evidence import acquire,save,reference
from research_fixtures import briefing,material,review

class ResearchPromotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.sqlite3';self.store=Store(self.path);self.addCleanup(self.store.db.close)
        self.s=Studio(self.store);r=Research(self.s);r.request(briefing());state=r.material(material())
        for item in state['items']:state=r.review(review(item['candidate']))
        self.state=state
        self.payload=dict(approved=True,candidates=[dict(id=i['candidate']['id'],version=i['candidate']['version'],hash=i['candidate']['record_hash']) for i in state['items']])

    def test_atomic_promotion_two_offers_and_complete_lineage(self):
        m=promote(self.s,self.payload)
        self.assertEqual(len(self.store.list('product')),1);self.assertEqual(len(self.store.list('offer')),2)
        self.assertEqual(self.store.list('product')[0]['status'], 'candidate')
        self.assertNotIn('approval', self.store.list('product')[0])
        # Research promotion must not approve the catalog product. A separate,
        # explicit owner decision through the dedicated route may approve it later.
        candidate = self.store.list('product')[0]
        approved = self.s.approve_product(dict(
            id=candidate['id'], version=candidate['version'],
            identity_checked=True, evidence_checked=True,
            category_checked=True, rights_checked=True,
            owner_note='Fixture: owner explicitly reviewed identity, evidence, category and rights.',
        ))
        self.assertEqual(approved['status'], 'approved')
        self.assertEqual(approved['approval']['actor'], 'owner')
        self.assertTrue(validate_manifest(self.store,m));self.assertEqual(len(m['evidences']),2)
        self.assertEqual(len(m['sources']),2)
        self.assertEqual({(v['candidate']['id'],v['field']) for v in m['field_mapping']},
                         {(i['candidate']['id'],o['field']) for i in self.state['items'] for o in i['candidate']['observations']})
        for o in self.store.list('offer'):
            self.assertEqual(o['criteria'],{});self.assertEqual(o['score']['classification'],'dados insuficientes')
            self.assertIsNone(o['affiliate_url']);self.assertIsNone(o['link_validation'])
        self.assertEqual(promote(self.s,self.payload),m)
        self.assertEqual(len(self.store.history('research_promotion',m['id'])),2)

    def test_partial_failure_rolls_back_all_destinations(self):
        real=self.s.offer;calls=[]
        def fail(d):
            calls.append(d)
            if len(calls)==2:raise ValueError('fixture failure')
            return real(d)
        with patch.object(self.s,'offer',side_effect=fail),self.assertRaises(ValueError):promote(self.s,self.payload)
        for kind in ('product','offer','research_promotion'):self.assertEqual(self.store.list(kind),[])
        self.assertEqual(len(self.store.list('research_candidate')),2)

    def test_stale_or_unapproved_or_insufficient_refused(self):
        with self.assertRaises(ValueError):promote(self.s,self.payload|dict(approved=False))
        bad=copy.deepcopy(self.payload);bad['candidates'][0]['version']=1
        with self.assertRaises(ValueError):promote(self.s,bad)
        c=self.state['items'][0]['candidate'];save(self.store,'research_candidate',c['id'],c|dict(review={}))
        with self.assertRaises(ValueError):promote(self.s,self.payload)
        self.assertEqual(self.store.list('product'),[])

    def test_backup_restore_lineage_and_history_after_catalog_edit(self):
        m=promote(self.s,self.payload);p=self.store.list('product')[0]
        self.s.product(p|dict(status='rejected'))
        backup=self.store.backup()
        with closing(Store(backup).db) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        restored=Store(backup)
        try:
            self.assertTrue(validate_manifest(restored,restored.get('research_promotion',m['id'])))
            self.assertEqual(promote(Studio(restored),self.payload),m)
        finally:restored.db.close()

    def test_corrupted_or_missing_proof_blocks_without_side_effects(self):
        ref=self.state['items'][0]['candidate']['evidence_refs'][0]
        self.store.db.execute("UPDATE revisions SET body=replace(body,'price=40','price=99') WHERE kind='research_evidence' AND id=?",(ref['id'],))
        self.store.db.commit()
        with self.assertRaises(ValueError):promote(self.s,self.payload)
        self.assertEqual(self.store.list('product'),[])

    def test_projection_above_30_keeps_full_evidence_and_long_text(self):
        c=self.state['items'][0]['candidate'];refs=list(c['evidence_refs'])
        for n in range(35):
            e=acquire(self.store,dict(url=c['url'],title='Long authorized fixture',excerpt=('evidence '+str(n)+' ')*500,
                      limitation='Synthetic only'),c['marketplace'],'fixture')
            refs.append(reference('research_evidence',e))
        c=save(self.store,'research_candidate',c['id'],c|dict(evidence_refs=refs))
        payload=copy.deepcopy(self.payload);payload['candidates'][0]=dict(id=c['id'],version=c['version'],hash=c['record_hash'])
        m=promote(self.s,payload)
        self.assertGreater(len(m['evidences']),30)
        self.assertEqual(len(self.store.list('product')[0]['evidence']),30)
        self.assertTrue(any(x['summarized'] for x in m['projection_map']))
        self.assertTrue(any(x['omitted_from_projection'] for x in m['projection_map']))
        self.assertTrue(validate_manifest(self.store,m))

    def test_mutated_manifest_detected_even_if_resealed(self):
        m=promote(self.s,self.payload)
        from affiliate_automation.studio.research.contracts import seal
        bad=copy.deepcopy(m);bad['field_mapping'][0]['origin']='https://example.invalid'
        with self.assertRaises(ValueError):validate_manifest(self.store,seal(bad))
        bad=copy.deepcopy(m);bad['evidences'].pop()
        with self.assertRaises(ValueError):validate_manifest(self.store,seal(bad))

    def test_concurrent_connections_do_not_duplicate(self):
        def worker():
            store=Store(self.path)
            try:
                try:return promote(Studio(store),self.payload)['id']
                except (ValueError,sqlite3.OperationalError):return 'BLOCKED'
            finally:store.db.close()
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:worker(),range(2)))
        self.assertTrue(any(x!='BLOCKED' for x in results))
        self.assertEqual(len(self.store.list('product')),1);self.assertEqual(len(self.store.list('offer')),2)
        manifests=self.store.list('research_promotion');self.assertEqual(len(manifests),1)
        self.assertTrue(validate_manifest(self.store,manifests[0]))
