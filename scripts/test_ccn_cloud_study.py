"""Cross-stage contracts for monthly and topic reading, without network or real inference."""
from copy import deepcopy
from datetime import timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, nullcontext
from unittest.mock import patch

import ccn_fulltext as q
import ccn_study as study
import ccn_review_pool as pool
from ccn_fulltext_sources import SourceError
from test_ccn_cloud_focus import case, PAIR
from test_ccn_cloud_fulltext_queue import MONTH, TODAY, TOPIC, OfflineEngine, state, month, paper


class StudyTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.issue=month(paper(version=''))
        self.row=q.inventory(self.root,self.issue,{})[0]
        self.doc,_=case('We select the top-k visual tokens using attention scores.',PAIR)
        self.first=q.process(self.row,{},self.doc,OfflineEngine(),float('inf'),TODAY)
        self.assertEqual(self.first['status'],'complete')
        self.key=self.row['id']
        self.state=state()
        self.state['records'][self.key]=self.first
        self.parts=pool.plan([self.row],self.state,TODAY)
        self.deadline=float('inf')

    def review(self,doc=None,engine=None):
        output={}
        with redirect_stdout(io.StringIO()):
            pool.run_focus(self.parts[0],deepcopy(self.state),TODAY,engine or OfflineEngine(),
                           lambda r:doc or self.doc,self.deadline,output.__setitem__)
        return output

    def delta(self,entries):
        return dict(lane=0,binding=pool.binding(MONTH,TODAY,self.parts),records=entries)

    def test_pinned_pdf_to_month_and_topic_then_no_repeat(self):
        self.assertEqual(pool.mode(self.parts[0]),'focus')
        self.assertEqual(pool.fetch_target(self.parts[0][0],self.state)['url'],
                         'https://arxiv.org/abs/'+self.key+'v2')
        result=self.review()
        rec=result[self.key]
        self.assertEqual(rec['assessment']['reason'],'verified')
        self.assertNotIn('assessment',self.first)
        original=deepcopy(self.state)
        pool.combine(self.state,TODAY,self.parts,[self.delta(result)])
        self.assertFalse(pool.plan([self.row],self.state,TODAY))
        out=self.root/q.DIRECTORY/(MONTH+'.json')
        pool.write(out,self.state)
        view={'items':[],'period':MONTH}
        ledger=q.project(self.root,self.issue,{},view,{})
        item=view['items'][0]
        self.assertTrue(ledger['rows'][0]['focused'])
        self.assertEqual(item['paper'],self.key+'v2')
        self.assertEqual(item['focus']['experiment_page'],2)
        self.assertIn('8GB',item['focus']['finding'])
        self.assertEqual(view['deep']['by_topic'][TOPIC]['focused'],1)
        self.assertEqual(view['deep']['scanned'],1)
        pool.write(self.root/'part-0.json',self.delta(result))
        with patch.object(pool.queue,'ROOT',self.root),patch.object(pool,'review_data',return_value=view),redirect_stdout(io.StringIO()):
            pool.merge(self.issue,original,TODAY,self.parts,self.root,{})

    def test_invalid_fingerprint_and_source_failure_do_not_demote(self):
        changed=self.review(dict(self.doc,sha256='2'*64))[self.key]
        self.assertEqual(changed['assessment']['reason'],'source_mismatch')
        self.assertEqual(changed['status'],'complete')
        self.assertFalse(study.needs_focus(changed,TODAY))
        result={}
        def fail(row):
            raise SourceError('network')
        with redirect_stdout(io.StringIO()):
            pool.run_focus(self.parts[0],self.state,TODAY,OfflineEngine(),fail,self.deadline,result.__setitem__)
        row=result[self.key]
        self.assertEqual(row['status'],'complete')
        self.assertNotIn('study',row['assessment'])
        self.assertFalse(study.needs_focus(row,TODAY))
        self.assertTrue(study.needs_focus(row,TODAY+timedelta(days=1)))
        self.deadline=0
        self.assertEqual(self.review(),{})

    def test_reject_altered_source_or_locator(self):
        record=self.review()[self.key]
        audit=record['assessment']
        detail=audit['study']
        for bad in (dict(record,method='tampered method'),dict(record,checked_chunks=1),
                    dict(record,assessment=dict(audit,attempts=8)),
                    dict(record,assessment=dict(audit,reason='missing')),
                    dict(record,assessment=dict(audit,study=dict(detail,limit_page=0))),
                    dict(record,assessment=dict(audit,study=dict(detail,finding='better'))),
                    dict(record,assessment=dict(audit,study=dict(detail,setup='<style>')))):
            with self.assertRaises(ValueError):
                pool.combine(self.state,TODAY,self.parts,[self.delta({self.key:bad})])
        self.assertNotIn('assessment',self.first)

    def test_challenge_reuses_scan_but_checks_attribution_again(self):
        with patch('ccn_fulltext_reader._verify',return_value=None):
            pending=q.process(self.row,{},self.doc,OfflineEngine(),self.deadline,TODAY)
        self.state['records'][self.key]=pending
        self.parts=pool.plan([self.row],self.state,TODAY)
        self.assertEqual(len(self.parts),1)
        self.assertTrue(self.parts[0][0]['_challenge'])
        engine=OfflineEngine()
        verified=self.review(engine=engine)
        self.assertFalse(any('Classify this paper passage' in p for p in engine.calls))
        self.assertTrue(engine.calls)
        self.assertEqual(verified[self.key]['status'],'complete')
        self.assertTrue(verified[self.key]['challenge'])
        pool.combine(self.state,TODAY,self.parts,[self.delta(verified)])
        again=pool.plan([self.row],self.state,TODAY)
        self.assertEqual(pool.mode(again[0]),'focus')
        self.assertNotIn('_challenge',again[0][0])

    def test_disjoint_bounded_workers_and_priority(self):
        batch=q.inventory(self.root,month(*(paper(i) for i in range(90))),{})
        checkpoint=state()
        for i,r in enumerate(batch[:40]):
            checkpoint['records'][pool.key(r)]=dict(self.first,prep='calibration' if i<4 else 'direct',
                                                    modality='vision' if i%2 else 'text')
        jobs=pool.plan(batch,checkpoint,TODAY)
        self.assertEqual(len(jobs),16)
        self.assertEqual([pool.mode(p) for p in jobs],['screen']*12+['focus']*4)
        self.assertEqual({pool.key(r) for job in jobs for r in job},set(map(pool.key,batch)))
        self.assertEqual(sum(map(len,jobs)),len(batch))
        heads=[q.existing(j[0],checkpoint) for j in jobs[12:]]
        self.assertEqual({r['prep'] for r in heads},{'direct'})
        self.assertEqual({r['modality'] for r in heads},{'vision','text'})
        self.assertEqual(pool.plan(batch,checkpoint,TODAY),jobs)

    def test_worker_end_to_end_and_engine_isolation(self):
        with patch.dict('os.environ',{'CCN_ANALYSIS_DIR':str(self.root),'REVIEW_MODE':'focus'}), \
             patch('ccn_cloud_analysis._engine',return_value=nullcontext(OfflineEngine())) as engine, \
             patch('ccn_fulltext_sources.fetch',return_value=self.doc) as source, redirect_stdout(io.StringIO()):
            pool.worker(self.issue,self.state,[self.row],TODAY,self.parts,0,180,self.root)
            self.assertTrue(engine.call_args.kwargs['focus'])
            self.assertEqual(source.call_args.args[0]['version'],'v2')
            delta=json.loads((self.root/'part-0.json').read_text('utf8'))
            self.assertIn('study',delta['records'][self.key]['assessment'])
            with patch.dict('os.environ',{'REVIEW_MODE':'screen'}),self.assertRaises(ValueError):
                pool.worker(self.issue,self.state,[self.row],TODAY,self.parts,0,180,self.root)

    def test_ordered_prefetch_and_stop(self):
        rows=[paper(i) for i in range(3)]
        calls=[]
        def fetch(r):
            calls.append(r)
            return r
        with pool.prefetch(rows,fetch,self.deadline) as get:
            self.assertEqual([get(r) for r in rows],rows)
        self.assertEqual(calls,rows)
        calls.clear()
        with pool.prefetch(rows,fetch,0) as get:
            self.assertEqual(get(rows[0]),rows[0])
            with self.assertRaises(ValueError):
                get(rows[2])
        self.assertEqual(calls,rows[:1])

    def test_automatic_pair_must_have_complementary_evidence(self):
        rec=self.review()[self.key]
        a=dict(rec,id=self.key,paper=self.key+'v2',level='fulltext',focus=rec['assessment']['study'])
        b=dict(a,id='2612.77777',paper='2612.77777v1',focus=dict(a['focus'],axis='latency',finding='作者实测 2ms。'))
        def assess(other):
            view=dict(items=[a,other],period=MONTH)
            study.synthesize(self.root,view)
            return view.get('synthesis',[])
        judge=assess(b)[0]
        self.assertEqual(judge['kind'],'automatic')
        self.assertEqual(len(judge['sources']),2)
        self.assertTrue(judge['revise'])
        for bad in (dict(b,prep='trained'),dict(b,prep='gradient'),dict(b,modality='text'),
                    dict(b,id=self.key), dict(b,topics=['parameters-precision']),
                    dict(b,focus=a['focus']),dict(b,level='abstract')):
            self.assertFalse(assess(bad))
        with self.assertRaises(ValueError):
            assess(dict(b,focus=dict(b['focus'],experiment_page=22)))


if __name__=='__main__':
    unittest.main()
