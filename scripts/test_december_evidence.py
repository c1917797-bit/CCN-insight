"""Check the archived Dec 27 evidence against its downloadable ledgers (offline)."""
import csv
import json
from collections import Counter
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compression_store import rows

SCOPE = 'ic-2026-12-reviewed-20261227-v1'
DATA = ROOT / 'research' / 'ai-infra'
LEDGERS = ROOT / 'dist/business_insight/cloud_core/local-content/monthly-digests'


def ledger(name):
    with (LEDGERS / f'{SCOPE}-{name}.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class DecemberEdition(unittest.TestCase):
    def setUp(self):
        scope = next(x for x in rows('ic_monthly_scopes') if x['scope_id'] == SCOPE)
        self.edition = json.loads(scope['digest_json'])
        self.metrics = {m['key']: m['count'] for m in self.edition['metrics']}

    def test_paper_denominators(self):
        papers = ledger('materials')
        self.assertEqual(len({p['论文ID'] for p in papers}), len(papers))
        self.assertEqual(len(papers), self.metrics['discovered'])
        self.assertEqual(sum(p['关键词命中'] == 'True' for p in papers), self.metrics['keyword_candidates'])
        read = [p for p in papers if p['阅读层级'] != 'discovery_only']
        self.assertEqual(len(read), self.metrics['primary_checked'])
        self.assertEqual(sum(p['阅读层级'] == 'method_results_checked' for p in read), self.metrics['section_checked'])
        self.assertEqual(sum(p['选择状态'] != 'adjacent_reviewed' for p in read), self.metrics['curated_papers'])
        self.assertTrue(all(p['原文'] and p['核查定位'] for p in read))
        self.assertEqual(len(self.edition['themes']), 7)
        self.assertEqual(self.edition['cutoff'], '2026-12-27')

    def test_candidate_audit(self):
        scope = SCOPE[:-1] + '2'
        digest = json.loads(next(r['digest_json'] for r in rows('ic_monthly_scopes') if r['scope_id']==scope))
        with (LEDGERS / f'{scope}-candidates.csv').open(encoding='utf-8-sig', newline='') as f:
            data = list(csv.DictReader(f))
        index = json.loads((LEDGERS / f'{scope}-review.json').read_text('utf8'))['papers']
        self.assertEqual(len(data), 654)
        self.assertEqual({p['arXiv 编号'] for p in data}, {r['论文ID'] for r in ledger('materials') if r['关键词命中']=='True'})
        self.assertEqual([p['arXiv 编号'] for p in data], [p['id'] for p in index if not p['targeted']])
        with (LEDGERS / f'{scope}-reviewed.csv').open(encoding='utf-8-sig', newline='') as f:
            reviewed = list(csv.DictReader(f))
        self.assertEqual([p['arXiv 编号'] for p in reviewed], [p['id'] for p in index])
        self.assertEqual({p['id'] for p in index}, set(digest['candidate_audit']['mapping']))
        self.assertEqual(sum(p['targeted'] for p in index), 11)
        self.assertEqual(sum(p['deep'] for p in index), 70)
        self.assertEqual(sum(bool(p['Agent 调度核对位置']) for p in reviewed), 6)
        self.assertTrue(any(p['id']=='2612.01722' and p['targeted'] for p in index))
        self.assertCountEqual([k for group in digest['reading_groups'] for k in group['themes']],
                              [t['id'] for t in digest['themes']])
        self.assertTrue(all(p['取舍理由与边界'] and p['原文'].endswith(p['arXiv 编号']+p['版本']) for p in data))
        self.assertEqual(sum(p['first'] for p in index),38)
        self.assertEqual(sum(p['deep'] and not p['first'] and not p['targeted'] for p in index),36)
        self.assertEqual(len(digest['candidate_audit']['mapping']),665)
        self.assertEqual(len(digest['themes']),11)
        agent = ROOT / 'research' / 'agent-scheduling'
        with (agent/'report-context.csv').open(encoding='utf-8-sig', newline='') as f:
            live = next(csv.DictReader(f))
        self.assertGreaterEqual(live['cutoff'], digest['cutoff'])
        self.assertEqual(sum(bool(p.get('agent')) for p in index), 6)
        home = (LEDGERS.parents[1] / 'agent_orchestration/index.html').read_text('utf8')
        for item in index:
            if item.get('agent'):
                self.assertIn('id="publication-'+item['agent']+'"', home)
                self.assertIn('https://arxiv.org/abs/'+item['id']+item['version'], home)
        self.assertIn(live['cutoff'], home)

    def test_directory_and_source_sweep(self):
        run = next(r for r in rows('ic_collection_runs') if r['run_id'] == self.edition['run_id'])
        receipts = [r for r in rows('ic_channel_retrievals') if r['run_id'] == run['run_id']]
        self.assertEqual(len({r['channel_id'] for r in receipts}), run['requested_channels'])
        self.assertEqual(len(receipts), run['requested_channels'])
        self.assertEqual(Counter(r['status'] for r in receipts), {'success':311, 'failed':21})
        sweep = json.loads((DATA / 'december-source-sweep-20261227.json').read_text('utf8'))
        self.assertEqual(sweep['window_end'], self.edition['cutoff'])
        self.assertEqual(len(ledger('coverage')), len(receipts) + len(sweep['daily_lists']))
        self.assertEqual(len({e['url'] for e in sweep['endpoints']}), 455)
        self.assertEqual(sum(e['status']=='fetched' for e in sweep['endpoints']), sweep['responses'])
        self.assertEqual(len(sweep['arxiv']['pages']), 10)
        self.assertTrue(all(p['count'] == p['total'] for p in sweep['arxiv']['pages']))

    def test_infra_scope(self):
        report = json.loads((DATA / 'december_2026.json').read_text('utf8'))
        entries = [t for d in report['domains'] for t in d['subtopics']]
        self.assertEqual(len(report['domains']), 6)
        self.assertEqual(len(entries), 16)
        self.assertEqual(Counter(t['status'] for t in entries), {'canonical':4,'reviewed':11,'partial':1})
        self.assertTrue(all(t['events'] or t['status']=='canonical' for t in entries))


class FollowUpChecks(unittest.TestCase):
    def setUp(self):
        scope = SCOPE[:-1] + '2'
        self.digest = json.loads(next(r for r in rows('ic_monthly_scopes') if r['scope_id']==scope)['digest_json'])
        self.review = self.digest['recheck']
        self.records = [r for r in rows('ic_paper_rechecks') if r['scope_id']==scope]
        self.index = json.loads((LEDGERS / (scope+'-review.json')).read_text('utf8'))
        self.report = (LEDGERS / (scope+'-report.html')).read_text('utf8')
        self.prefix = scope

    def test_follow_up_is_disjoint_and_complete(self):
        by_id = {r['paper_id']:r for r in self.records}
        self.assertEqual(len(by_id),595)
        self.assertEqual(sum(r['pages'] for r in self.records),11974)
        self.assertEqual(Counter(r['depth'] for r in self.records),{'sections':595})
        self.assertEqual(Counter(r['decision'] for r in self.records),{'promote':38,'track':384,'exclude':173})
        papers=self.index['papers']
        self.assertEqual(len(papers),665)
        self.assertEqual({p['id'] for p in papers if not p['deep']}, set(by_id))
        for p in papers:
            if p['deep']:
                self.assertNotIn('recheck',p)
                continue
            row=by_id[p['id']]
            self.assertEqual(p['version'],row['version'])
            for k,v in p['recheck'].items():
                self.assertEqual(v,row[k])
        with (LEDGERS / (self.prefix+'-rechecks.csv')).open(encoding='utf-8-sig',newline='') as f:
            out=list(csv.DictReader(f))
        self.assertEqual(len(out),595)
        self.assertEqual({r['论文编号']:r['PDF SHA-256'] for r in out},{k:r['sha256'] for k,r in by_id.items()})

    def test_no_double_count_and_no_missing_source(self):
        self.assertEqual(len(self.review['focus']),38)
        self.assertEqual(sum(h['existing'] for h in self.review['focus']),7)
        self.assertEqual(self.report.count('<article id='),9)
        self.assertNotIn('@@',self.report)
        self.assertNotIn('<script src=',self.report)
        self.assertNotIn('http://127.',self.report)
        for c in self.review['cases']:
            self.assertIn('href="#'+c['key']+'"',self.report)
            self.assertIn('https://arxiv.org/pdf/'+c['source']+c['version']+'#page='+str(c['page']),self.report)
            self.assertIn('https://arxiv.org/abs/'+c['source']+c['version'],self.report)
            from html import escape
            prior=next(p for p in self.index['papers'] if p['id']==c['source'])
            self.assertIn(escape(prior['reason']),self.report)
            self.assertFalse(prior['deep'])
            self.assertIn(c['challenge'],self.report)
            self.assertIn(c['verdict'],self.report)
        cases={c['key']:c for c in self.review['cases']}
        self.assertEqual(cases['errors']['values'][0][1:],[133,232,180])
        self.assertEqual(cases['batch']['values'][0][1:],[181.5,167.6])
        self.assertEqual(cases['batch']['values'][1][1:],[181.5,574.5])

    def test_reject_version_and_locator_drift(self):
        from judgment_report import validate
        inputs=(self.index['papers'],self.index['labels'])
        validate(self.digest,self.records,*inputs)
        for k,v in [('version','v999'),('locator',''),('sha256','')]:
            bad=[dict(self.records[0],**{k:v})]+self.records[1:]
            with self.assertRaises(ValueError):
                validate(self.digest,bad,*inputs)


if __name__ == '__main__':
    unittest.main()
