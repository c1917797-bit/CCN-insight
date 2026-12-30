"""Contracts for subsequent review of a specific edition, also run in the cloud."""
from copy import deepcopy
from datetime import date
import unittest

import ccn_fulltext as queue
import ccn_study as study
from ccn_cloud_render import reviewed_index, review_data, recheck_index, algorithm_index


class Rechecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=queue.ROOT
        cls.month='2026-12'
        cls.data=queue.read_month(cls.root,cls.month)
        cls.rechecks=study.notes(cls.root,cls.month,'rechecks',{})
        cls.state=queue.load_state(cls.root,cls.month)
        cls.catalog=reviewed_index(cls.root)
        cls.batch=queue.inventory(cls.root,cls.data,cls.catalog)
        cls.review=review_data(cls.root,cls.data,cls.catalog)
        cls.active={r['paper']:r for r in cls.review['items'] if r.get('recheck')}

    def test_exact_editions_in_both_views(self):
        self.assertTrue(self.rechecks)
        expected={}
        for q in self.batch:
            rec=queue.existing(q,self.state)
            key=q['id']+rec.get('version','')
            note=self.rechecks.get(key)
            if note and rec.get('sha256')==note['sha256'] and rec.get('status')=='complete':
                expected[key]=note
                self.assertFalse(queue.focus_due(q,self.state,date.today()))
        self.assertEqual(self.active.keys(),expected.keys())
        log=recheck_index(self.month,self.review['items'])
        alg=algorithm_index(self.month,self.review['items'])
        for key,row in self.active.items():
            n=expected[key]
            self.assertIn('data-recheck="'+key+'"',log)
            self.assertEqual((row['judgment'],row['topics'],row['prep']),(n['reason'],n['topics'],n['prep']))
            self.assertEqual(row.get('focus'),n['study'])
            self.assertEqual('data-algorithm="'+key+'"' in alg,n['kind']!='reference')
            self.assertFalse(row.get('algorithm_pending'))
            self.assertTrue(set(row['topics'])<=set(self.review['topic_names']))
            if not row.get('focus'):
                self.assertNotEqual(row['recheck']['kind'],'method')
        detailed=[r for r in self.review['items'] if r.get('focus')]
        self.assertEqual(self.review['deep']['focused'],len(detailed))
        for t,counts in self.review['deep']['by_topic'].items():
            self.assertEqual(counts['focused'],sum(t in r['topics'] for r in detailed))

    def test_different_pdf_does_not_inherit_training_label_or_study(self):
        r=dict(sha256='a'*64)
        item={}
        self.assertFalse(study.apply_recheck(item,{},r,{'sha256':'b'*64},queue.LABELS))
        self.assertEqual(item,{})
        row=dict(id='2612.11111',version='v2',reviewed_versions={'v1':'a'*64})
        state={'records':{'2612.11111v2':dict(r,version='v2',status='complete',protocol='pdf-v2',
                    modality='text',prep='direct',prep_page=2)}}
        self.assertTrue(queue.focus_due(row,state,date.today()))
        row['reviewed_versions']['v2']='b'*64
        self.assertTrue(queue.focus_due(row,state,date.today()))
        row['reviewed_versions']['v2']='a'*64
        self.assertFalse(queue.focus_due(row,state,date.today()))

    def test_reject_invalid_edition_evidence_or_incomplete_focus(self):
        good=next(n for n in self.rechecks.values() if n['study'])
        record=dict(sha256=good['sha256'],checked=good['checked'],pages=500,checked_chunks=1,chunks=1,status='complete')
        self.assertTrue(study.apply_recheck({},{},record,good,queue.LABELS))
        partial=deepcopy(good)
        del partial['study']['algorithm']['complexity']
        for bad in (partial,dict(good,prep='trained'),dict(good,kind='reference'),dict(good,pages=[501]),
                    dict(good,topics=['invalid']),dict(good,reason=''),dict(good,study=None)):
            with self.assertRaises(ValueError):
                study.apply_recheck({},{},record,bad,queue.LABELS)

if __name__=='__main__':
    unittest.main()
