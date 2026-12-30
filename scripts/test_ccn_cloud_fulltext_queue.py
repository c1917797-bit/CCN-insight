"""Offline end-to-end contracts for the full-text queue and its published projection."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import ccn_fulltext as queue
from ccn_fulltext_sources import SourceError
from ccn_cloud_render import reviewed_index, decision_examples
from test_ccn_cloud_fulltext_reader import BODY, META, OfflineEngine


MONTH = '2026-12'
TODAY = date(2024, 1, 1)  # Deliberately independent of the runner's clock.
PDF = {**META, 'pages': BODY}
TOPIC = 'activations-selection'


def paper(n=0, version='v2', vision=True):
    return dict(id='2612.'+str(10000+n), version=version, event='first',
                date=MONTH+'-04', kind='paper', tag='direct',
                title=('Training-free visual token pruning in vision language models' if vision
                       else 'Training-free KV cache quantization for LLMs'),
                lanes=['vision' if vision else 'kv'])


def month(*rows):
    return dict(period=MONTH, cutoff=MONTH+'-30', rows=list(rows))


def state():
    return dict(period=MONTH, records={})


class FullTextQueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.batch = queue.inventory(self.root, month(paper()), {})
        self.key = paper()['id']+'v2'

    def complete(self):
        record = queue.process(self.batch[0], {}, PDF, OfflineEngine(), float('inf'), TODAY)
        self.assertEqual(record['status'], 'complete', record)
        queue.validate_record(self.key, record)
        return record

    def run_batch(self, batch, checkpoint, fetch, today=TODAY):
        with redirect_stdout(io.StringIO()):
            queue.execute(month(), checkpoint, batch, today, OfflineEngine(), fetch, 300)

    def test_december_original_654_all_represented_once(self):
        original = {m['paper_id'] for m in queue.table(queue.ROOT, 'monthly_materials')
                    if m['period_id'] == MONTH and m['keyword_candidate']}
        self.assertEqual(len(original), 654)
        d = queue.read_month(queue.ROOT, MONTH)
        batch = queue.inventory(queue.ROOT, d, reviewed_index(queue.ROOT))
        ids = {x['id'] for x in batch}
        self.assertEqual(len(ids), len(batch))
        self.assertFalse(original - {x['id'] for x in batch if x['prior']})
        self.assertEqual(len(queue.order(batch, state(), TODAY)), len(ids))

    def test_execute_has_no_shortlist_limit_and_interleaves_domains(self):
        d = month(*(paper(i, vision=i<40) for i in range(80)))
        batch = queue.inventory(self.root, d, {})
        checkpoint = state()
        ready = queue.order(batch, checkpoint, TODAY)
        self.assertEqual([x['priority'] for x in ready], ['vision', 'text']*40)
        self.run_batch(batch, checkpoint, lambda _: PDF)
        self.assertEqual(len(checkpoint['records']), 80)
        self.assertTrue(all(x['status']=='complete' for x in checkpoint['records'].values()))
        self.assertEqual(queue.order(batch, checkpoint, TODAY), [])

    def test_short_runs_keep_both_modalities_and_show_partial_progress(self):
        batch=queue.inventory(self.root,month(paper(),paper(2),paper(1,vision=False)),{})
        st=state()
        st['records'][self.key]=self.complete()
        self.assertEqual(queue.order(batch,st,TODAY)[0]['priority'],'text')
        summary=queue.stats([dict(status='pending',stage='resume'),dict(status='pending',stage='manual')])
        self.assertEqual((summary['pending'],summary['interrupted'],summary['needs_review']),(2,1,1))

    def test_comparison_requires_matching_revision_units_and_pages(self):
        path=self.root/'data/compression/cloud-review-notes'/f'{MONTH}-decisions.json'
        path.parent.mkdir(parents=True)
        row=dict.fromkeys(('name','label','question','claim','setup','base','exception','test'),'read')
        pair=['accuracy','%',89,87,'up',4]
        row.update(variant='trial',paper=self.key,pairs=[pair,['latency','s',18,12,'down',2]])
        review=dict(period=MONTH,items=[dict(paper=self.key,level='fulltext',pages=4)])
        path.write_text(json.dumps([row]),encoding='utf8')
        self.assertEqual(decision_examples(self.root,review),[row])
        self.assertEqual(decision_examples(self.root,dict(period=MONTH,items=[])),[])
        for field,value in ((1,'other'),(2,101),(4,'n/a'),(5,5)):
            previous=pair[field]
            pair[field]=value
            path.write_text(json.dumps([row]),encoding='utf8')
            with self.assertRaises(ValueError):decision_examples(self.root,review)
            pair[field]=previous

    def test_schedule_serves_archives_and_rejects_mismatched_checkpoint(self):
        folder = self.root/'data/compression/cloud-monthly'
        folder.mkdir(parents=True)
        for period in ('2026-10', '2026-11', MONTH):
            (folder/(period+'.json')).write_text('{}', encoding='utf8')
        with patch.object(queue, 'read_month', side_effect=lambda root,p:dict(month(paper()),period=p)), \
                patch('ccn_cloud_render.reviewed_index', return_value={}):
            self.assertEqual({queue.todo(self.root,TODAY,i) for i in range(6)},
                             {'2026-10', '2026-11', MONTH})
        ledger = self.root/queue.DIRECTORY
        ledger.mkdir(parents=True)
        (ledger/'2026-11.json').write_text(json.dumps(state()), encoding='utf8')
        with self.assertRaises(ValueError):
            queue.load_state(self.root,'2026-11')
        with self.assertRaises(ValueError):
            queue.load_state(self.root,'../2026-12')

    def test_projection_only_replaces_the_same_version(self):
        folder = self.root/queue.DIRECTORY
        folder.mkdir(parents=True)
        st = state()
        st['records'][self.key] = self.complete()
        (folder/(MONTH+'.json')).write_text(json.dumps(st), encoding='utf8')
        for version in ('v2', 'v3'):
            old = dict(id=paper()['id'], paper=paper()['id']+version, level='abstract',
                       editorial=True, judgment='原有研究判断')
            review = dict(items=[old])
            public = queue.project(self.root, month(paper(version=version)), {}, review, {})
            self.assertEqual(len(review['items']), 1)
            self.assertEqual(review['deep']['by_topic'][TOPIC]['complete'], int(version=='v2'))
            self.assertNotIn('partial', public['rows'][0])
            if version=='v2':
                self.assertEqual(review['items'][0]['level'], 'fulltext')
                self.assertTrue(review['items'][0]['url'].endswith(self.key))
                self.assertIn(old['judgment'], review['items'][0]['judgment'])
            else:
                self.assertEqual(public['rows'][0]['status'], 'queued')
                self.assertEqual(review['items'], [old])

    def test_completed_requires_all_chunks_three_evidence_types_and_real_pages(self):
        record = self.complete()
        evidence = record['evidence']
        for change in (dict(checked_chunks=0), dict(version='v1'), dict(topics=[]),
                       dict(evidence=evidence[:2]),dict(evidence=[evidence[0]]*3),
                       dict(evidence=[dict(evidence[0], page=0), *evidence[1:]]),
                       dict(evidence=[dict(evidence[0], page=len(BODY)+1), *evidence[1:]]),
                       dict(evidence=[dict(evidence[0], text='word '*26), *evidence[1:]])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                queue.validate_record(self.key, dict(record, **change))
        st = state()
        with patch.object(queue, 'process', return_value=dict(record, checked_chunks=0)):
            self.run_batch(self.batch, st, lambda _: PDF)
        self.assertEqual(st['records'][self.key]['status'], 'pending')

    def test_resume_only_for_identical_pdf_and_protocol(self):
        row = self.batch[0]
        with patch.object(queue, 'time') as clock:
            clock.monotonic.side_effect = [0, 10]
            saved = queue.process(row, {}, PDF, OfflineEngine(), 5, TODAY)
        self.assertEqual(saved['reason'], 'partial')
        self.assertEqual(len(saved['partial']), 1)
        self.assertTrue(queue.due(row, dict(records={self.key:saved}), TODAY))
        cold = OfflineEngine()
        queue.process(row, {}, PDF, cold, float('inf'), TODAY)
        for previous, saved_calls in [(saved,1), (dict(saved,sha256='0'*64),0),
                                     (dict(saved,protocol='obsolete'),0)]:
            engine = OfflineEngine()
            result = queue.process(row, previous, PDF, engine, float('inf'), TODAY)
            self.assertEqual(result['status'], 'complete')
            self.assertEqual(len(engine.calls), len(cold.calls)-saved_calls)
            self.assertNotIn('partial', result)

    def test_resolve_from_body_and_keep_evidence_until_topic_exists(self):
        unknown = dict(self.batch[0], topics=[], title='Compression for language models')
        complete = queue.process(unknown, {}, PDF, OfflineEngine(), float('inf'), TODAY)
        self.assertEqual(complete['topics'], [TOPIC])
        self.assertEqual(queue.method_topics('We quantize the model weights offline.',None),['parameters-precision'])
        self.assertEqual(queue.method_topics('Experiments compare models.',None),[])
        delayed = dict(complete, status='pending', reason='no_topic', topics=[])
        st=state()
        st['records'][self.key]=delayed
        self.assertFalse(queue.due(unknown,st,TODAY+timedelta(days=70)))
        folder=self.root/queue.DIRECTORY
        folder.mkdir(parents=True)
        (folder/(MONTH+'.json')).write_text(json.dumps(st),encoding='utf8')
        review=dict(items=[])
        queue.project(self.root,month(dict(paper(),title=unknown['title'])),{},review,{self.key:{'topics':[TOPIC]}})
        self.assertEqual(review['items'][0]['evidence'],complete['evidence'])
        self.assertEqual(review['deep']['complete'],1)

    def test_page_reviews_are_version_bound_and_must_cover_all_pages(self):
        rec=dict(self.complete(),protocol=queue.PAGE_PROTOCOL,chunks=len(BODY),checked_chunks=len(BODY))
        queue.validate_record(self.key,rec)
        self.assertFalse(queue.due(self.batch[0],dict(records={self.key:rec}),TODAY))
        with self.assertRaises(ValueError):
            queue.validate_record(self.key,dict(rec,chunks=3,checked_chunks=3))
        st=dict(records={self.key:dict(rec,status='unavailable',reason='needs_ocr',attempts=2,consecutive=2)})
        self.assertFalse(queue.due(self.batch[0],st,TODAY+timedelta(days=99)))
        self.assertTrue(queue.due(dict(self.batch[0],version='v3'),st,TODAY+timedelta(days=99)))

    def test_retry_backoff_rate_limit_and_recovery(self):
        batch = queue.inventory(self.root, month(paper(),paper(1)), {})
        st = state()
        fetch = Mock(side_effect=SourceError('rate_limited'))
        self.run_batch(batch, st, fetch)
        fetch.assert_called_once()
        self.assertEqual(st['records'][self.key]['status'], 'unavailable')
        self.assertEqual(queue.order(batch, st, TODAY), batch[1:])
        self.run_batch(self.batch, st, fetch, TODAY+timedelta(days=1))
        self.assertEqual(fetch.call_count, 2)
        self.assertFalse(queue.due(batch[0], st, TODAY+timedelta(days=2)))
        self.run_batch(self.batch, st, lambda _: PDF, TODAY+timedelta(days=3))
        self.assertEqual(st['records'][self.key]['attempts'], 3)
        self.assertEqual(st['records'][self.key]['status'], 'complete')

    def test_scanned_pages_survive_network_and_deadline_but_not_a_new_pdf(self):
        row=self.batch[0]
        with patch('ccn_fulltext_reader._verify',return_value=None):
            pending=queue.process(row,{},dict(PDF,ocr_pages=[3]),OfflineEngine(),float('inf'),TODAY)
        self.assertEqual(pending['status'],'pending')
        self.assertTrue(queue.scan_complete(pending))
        st=dict(period=MONTH,records={self.key:pending})
        self.run_batch(self.batch,st,Mock(side_effect=SourceError('network')))
        failure=st['records'][self.key]
        self.assertEqual(failure['status'],'unavailable')
        self.run_batch(self.batch,st,Mock(side_effect=TimeoutError()),TODAY+timedelta(days=2))
        delayed=st['records'][self.key]
        self.assertEqual(delayed['reason'],'timeout')
        partial=queue.process(row,failure,PDF,OfflineEngine(),0,TODAY)
        self.assertEqual(partial['reason'],'partial')
        timeout=queue.process(row,pending,PDF,OfflineEngine(fail_on='primary application'),float('inf'),TODAY)
        self.assertEqual(timeout['reason'],'inference_failed')
        for rec in (failure,delayed,partial,timeout):
            queue.validate_record(self.key,rec)
            self.assertTrue(rec['retained_scan'])
            self.assertEqual(rec['ocr_pages'],[3])
            summary=queue.stats([rec])
            self.assertEqual((summary['scanned'],summary['complete']),(1,0))
        for doc,new_row in ((dict(PDF,sha256='0'*64),row),(dict(PDF,version='v3'),dict(row,version='v3'))):
            rec=queue.process(new_row,partial,doc,OfflineEngine(),0,TODAY)
            self.assertNotIn('retained_scan',rec)
            self.assertEqual(queue.stats([rec])['scanned'],0)
        repeated=queue.process(row,partial,PDF,OfflineEngine(),float('inf'),TODAY)
        self.assertNotIn('retained_scan',repeated)
        self.assertEqual(repeated['status'],'complete')
        for change in (dict(checked_chunks=0),dict(version='v3'),dict(sha256='broken')):
            with self.assertRaises(ValueError):
                queue.validate_record(self.key,dict(partial,**change))

    def test_versionless_source_resumes_only_the_same_verified_revision(self):
        unversioned=queue.inventory(self.root,month(paper(version='')), {})
        st=state()
        self.run_batch(unversioned,st,lambda _:PDF)
        original=st['records'][paper()['id']]
        self.assertIs(queue.existing(self.batch[0],st),original)
        self.assertFalse(queue.due(self.batch[0],st,TODAY))
        self.assertFalse(queue.lookup(paper()['id']+'v3',st))
        explicit=dict(original,attempts=2)
        st['records'][self.key]=explicit
        self.assertIs(queue.lookup(self.key,st),explicit)
        self.assertFalse(queue.lookup(self.key,dict(records={paper()['id']:dict(original,sha256='')})))
        st=state()
        self.run_batch(self.batch,st,lambda _:dict(PDF,version='v3'))
        self.assertEqual(st['records'][self.key]['reason'],'version_mismatch')
        self.assertEqual(queue.stats(st['records'].values())['scanned'],0)

    def test_independent_preparation_dispute_removes_training_free_claim(self):
        record=self.complete()
        self.assertEqual(record['prep'],'direct')
        folder=self.root/queue.DIRECTORY
        folder.mkdir(parents=True)
        for reason in ('prep_conflict','prep_unconfirmed','no_measurement'):
            assessment=dict(policy=queue.study_rules.POLICY,checked=TODAY.isoformat(),reason=reason,attempts=1,
                            version=record['version'],sha256=record['sha256'])
            if reason=='no_measurement':
                assessment['preparation']={k:record[k] for k in ('prep','prep_page','modality')}
            st=dict(period=MONTH,records={self.key:dict(record,assessment=assessment)})
            (folder/(MONTH+'.json')).write_text(json.dumps(st),encoding='utf8')
            old=dict(id=paper()['id'],paper=self.key,editorial=True,judgment='旧判断')
            review=dict(items=[old])
            ledger=queue.project(self.root,month(paper()),{},review,{})
            item=review['items'][0]
            self.assertEqual(review['deep']['complete'],1)
            self.assertEqual(review['deep']['focused'],0)
            self.assertEqual(item['prep'],ledger['rows'][0]['prep'])
            if reason=='no_measurement':
                self.assertEqual(item['prep'],'direct')
                self.assertIn('旧判断',item['judgment'])
                continue
            self.assertEqual(item['prep'],'unknown')
            self.assertNotIn('prep_page',item)
            self.assertNotIn('旧判断',item['judgment'])
            self.assertIn('暂不纳入免训练比较',item['judgment'])


if __name__ == '__main__':
    unittest.main()
