"""An upstream miss must get an independent pass, never automatic acceptance."""
from datetime import timedelta
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest

import ccn_fulltext as q
import ccn_review_pool as pool
from test_ccn_cloud_fulltext_queue import month, paper, TODAY, PDF, OfflineEngine
from ccn_table_evidence import _caption_below
from ccn_focus_reader import _passages


class TableEvidence(unittest.TestCase):
    def test_quality_and_cost_not_confused(self):
        source=('Method Acc. Calls Comp. tok. PFLOPs Online (s) Index GPU s '
                'Uniform-48 61.00 1.0 10.1k 0.9 22.2 – '
                'SelectA 68.99 7.0 34.0k 1.8 41.0 10.2 '
                'Table 3: End-to-end cost on VideoQA with VLM-8B. '
                'Accuracy is measured on all 2,000 questions; costs are measured on a '
                'stratified 300-question sample and weighted by the full benchmark’s duration distribution. '
                'Computed tokens subtract prefix-cache hits. Online latency excludes reusable index construction;')
        row,=list(_caption_below(4,source,'SelectA'))
        for token in ('在线时延从 22.2 s 变为 41.0 s','准确率从 61.00 变为 68.99','不含'):
            self.assertIn(token,row[3])
        self.assertIn('300 题',row[2])
        for bad in ['Index GPU s','41.0','–','excludes','Uniform-48','300-question']:
            self.assertFalse(list(_caption_below(4,source.replace(bad,''),'SelectA')))

    def test_averages_and_named_methods_required(self):
        source=('Compression Ratio Method 20% 40% 60% Average '
                'Short (Baseline) 0.200 0.400 0.300 0.300 '
                'VariantX (average across all variants) 0.400 0.700 0.700 0.600 '
                'Table 4: Comparison of VariantX and token-level com- pression methods on the QA dataset.')
        row,=list(_caption_below(3,source,'VariantX'))
        self.assertIn('各变体平均分 0.600',row[3])
        self.assertFalse(list(_caption_below(3,source.replace('0.600','0.800'),'VariantX')))
        self.assertFalse(list(_caption_below(3,source,'DifferentMethod')))

    def test_explicit_costs_and_required_dependencies(self):
        lines=[(5,'SelectA uses 46.5k computed tokens per request, about 1.42× as many as Uniform.'),
               (6,'SelectA assumes the availability of a reliable scoring function at setup.'),
               (7,'Prior work assumes the availability of a reliable scoring function at setup.'),
               (8,'SelectA uses 37.5k computed tokens per request, about 0.62× as many as Uniform.')]
        evidence=dict(method='',experiment='',limit='')
        rows=_passages(lines,'SelectA: video retrieval',evidence,'limit_unconfirmed')
        self.assertEqual([r[2] for r in rows if r[0]=='limit'],[5,6])


class AlternativePass(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.row=q.inventory(Path(d.name),month(paper()),{})[0]
        self.key=pool.key(self.row)
        self.prev=q.process(self.row,{},PDF,OfflineEngine(scope='O'),float('inf'),TODAY)
        self.assertEqual(self.prev['reason'],'scope_uncertain')
        self.prev.update(attempts=2,body_attempts=2,consecutive=2,challenge=True)
        self.row.update(_focus=True,_challenge=True)

    def state(self,rec):
        return dict(period='2026-12',records={self.key:rec})

    def test_all_stalled_kinds_have_a_single_larger_reader(self):
        for reason in q.followup.GAPS:
            state=self.state(dict(self.prev,reason=reason))
            jobs=pool.plan([self.row],state,TODAY)
            self.assertEqual(len(jobs),1)
            self.assertEqual(len(jobs[0]),1)
            self.assertTrue(jobs[0][0].get('_challenge'))
            self.assertEqual(pool.mode(jobs[0]),'focus')
            with self.assertRaises(ValueError):
                pool.verify_coverage([self.row],state,TODAY,[])
        for reason in ('no_topic','ocr_evidence','needs_ocr','version_mismatch'):
            self.assertFalse(q.alternate_due(dict(self.prev,reason=reason)))

    def test_attribution_repair_reuses_roles_continues_to_training_audit(self):
        engine=OfflineEngine()
        def infer(prompt,grammar):
            if 'What is the primary application' in prompt:
                return 'O'
            return engine(prompt,grammar)
        rec=q.process(self.row,self.prev,PDF,infer,float('inf'),TODAY)
        self.assertEqual(engine.blocks,[])
        self.assertEqual(rec['status'],'complete')
        self.assertEqual(rec['followup'],q.followup.EDITION)
        self.assertEqual(rec['modality'],'vision')
        self.assertEqual(rec['checked_chunks'],rec['chunks'])
        self.assertEqual(len(rec['evidence']),3)
        q.validate_record(self.key,rec)
        self.assertTrue(q.focus_due(self.row,self.state(rec),TODAY))

    def test_ambiguous_evidence_is_never_passed_off_as_read(self):
        for veto in ('scope','conflict','ocr'):
            def infer(prompt,grammar):
                if 'What is the primary application' in prompt:
                    return 'O'
                if 'Identify the inference workload' in prompt and veto=='scope':
                    return 'O'
                if 'same proposed model inference' in prompt and veto=='conflict':
                    return 'N'
                return OfflineEngine()(prompt,grammar)
            doc=dict(PDF,ocr_pages=[4]) if veto=='ocr' else PDF
            rec=q.process(self.row,self.prev,doc,infer,float('inf'),TODAY)
            self.assertEqual(rec['status'],'pending')
            self.assertFalse(q.due(self.row,self.state(rec),TODAY+timedelta(days=70)))
            self.assertFalse(q.focus_due(self.row,self.state(rec),TODAY))
            with patch.object(q.followup,'EDITION',2):
                self.assertTrue(q.due(self.row,self.state(rec),TODAY))

    def test_new_pdf_gets_fresh_classification_not_legacy_evidence(self):
        engine=OfflineEngine(scope='O')
        rec=q.process(self.row,self.prev,dict(PDF,sha256='de'*32),engine,float('inf'),TODAY)
        self.assertTrue(engine.blocks)
        self.assertNotIn('followup',rec)
        self.assertEqual(rec['status'],'pending')

    def test_limit_must_come_from_body_not_abstract_or_prior_work(self):
        test='Our accuracy drops on small objects when the token budget is below thirty.'
        pages=PDF['pages'][:3]+['Appendix A\n'+test]
        for line,expected in [(test,'complete'),('Prior methods report that '+test,'pending')]:
            doc=dict(PDF,pages=pages[:3]+['Appendix A\n'+line])
            previous=q.process(self.row,{},doc,OfflineEngine(scope='O'),float('inf'),TODAY)
            previous.update(attempts=2,body_attempts=2,consecutive=2,challenge=True)
            def infer(prompt,grammar):
                if 'What is the primary application' in prompt:
                    return 'O'
                return OfflineEngine()(prompt,grammar)
            r=q.process(self.row,previous,doc,infer,float('inf'),TODAY)
            self.assertEqual(r['status'],expected)
            if expected=='complete':
                self.assertEqual(r['evidence'][-1]['page'],4)
                q.validate_record(self.key,r)

    def test_deadline_and_network_failure_do_not_erase_the_retry(self):
        rec=q.process(self.row,self.prev,PDF,OfflineEngine(),0,TODAY)
        self.assertTrue(rec['retry_gap'])
        self.assertTrue(pool.challenge(rec))
        self.assertTrue(q.due(self.row,self.state(rec),TODAY))
        unavailable=dict(rec,status='unavailable',reason='rate_limited',body_attempts=3)
        self.assertFalse(q.due(self.row,self.state(unavailable),TODAY))
        self.assertTrue(q.due(self.row,self.state(unavailable),TODAY+timedelta(days=28)))
