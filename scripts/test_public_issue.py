"""Regression checks for the issue, topic links, and cross-month quotations."""
from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compression_store import rows
from scripts.issue_links import validate_issue
from scripts.public_issue import render

SCOPE = 'ic-2026-12-reviewed-20261227-v2'
OUT = ROOT / 'dist/business_insight/cloud_core/local-content/monthly-digests'


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.anchors, self.urls = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if 'src' in a:
            raise AssertionError('Standalone report has a runtime dependency')
        if tag == 'a':
            href = a['href']
            if href.startswith('#'):
                self.anchors.append(href[1:])
            else:
                self.urls.append(href)


class PublicIssue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = {'ic_monthly_scopes': list(rows('ic_monthly_scopes'))}
        cls.editions = {r['scope_id']: json.loads(r['digest_json']) for r in cls.tables['ic_monthly_scopes']
                        if r.get('digest_json')}
        cls.d = cls.editions[SCOPE]
        cls.issue = cls.d['public_issue']

    def test_exact_export(self):
        for scope, d in self.editions.items():
            if not d.get('public_issue'):
                continue
            page = (OUT / f'{scope}-issue.html').read_text(encoding='utf-8')
            self.assertEqual(render(d), page)
            hist = validate_issue(d, self.tables)
            if hist:
                self.assertEqual(json.loads((OUT / f'{scope}-history.json').read_text(encoding='utf-8')), hist)
            reader = Reader()
            reader.feed(page)
            self.assertEqual(len(reader.ids), len(set(reader.ids)))
            self.assertTrue(set(reader.anchors).issubset(reader.ids))
            self.assertEqual(reader.urls, [link for a in d['public_issue']['articles'] for _, link in a['src']])
            for a in d['public_issue']['articles']:
                self.assertIn(a['id'], reader.anchors)

    def test_quote_the_historical_record(self):
        hist = validate_issue(self.d, self.tables)
        self.assertEqual((len(self.issue['articles']),len(hist['linked'])), (10,5))
        self.assertEqual(hist['month'], '2026-11')
        old = {t['id']: t for t in self.editions[hist['prior']]['themes']}
        for c in self.issue['changes']:
            quote = hist['linked'][c['article']]
            self.assertEqual(quote['id'], c['previous'])
            self.assertEqual(quote['assessment'], old[c['previous']]['judgment_zh'])

    def test_wrong_links_are_blocked(self):
        for mutate in (
            lambda p: p.update(previous_scope=SCOPE),
            lambda p: p['changes'][0].update(previous='absent'),
            lambda p: p['changes'][0].update(previous='visual_token_pruning'),
            lambda p: p['changes'].append(p['changes'][0]),
            lambda p: p['articles'][0].update(topic='not-on-this-route'),
            lambda p: p['articles'][0].update(id=p['articles'][1]['id']),
            lambda p: p['articles'][0].update(src=[['paper','https://arxiv.org/abs/2612.02036v999']]),
            lambda p: p['articles'][0].update(src=[['source','https://unrelated.example/path']]),
            lambda p: p['articles'][0].update(src=[['source','javascript:alert(1)']]),
        ):
            d = deepcopy(self.d)
            mutate(d['public_issue'])
            with self.assertRaises(ValueError):
                validate_issue(d, self.tables)

    def test_speedup_parameters(self):
        d = deepcopy(self.d)
        item = next(a for a in d['public_issue']['articles'] if a['id']=='scaleshift')
        cfg = item['estimate']
        f = cfg['share']/100
        self.assertEqual(round(1 / (1 - f + f / cfg['speed']), 2), 1.24)
        self.assertIn('1.42', item['table']['v'][1][1])
        for bad in (dict(share=102), dict(speed=0), dict(speed=float('nan'))):
            item['estimate'] = {**cfg, **bad}
            with self.assertRaises(ValueError):
                render(d)


if __name__ == '__main__':
    unittest.main()
