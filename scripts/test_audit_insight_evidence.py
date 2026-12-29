"""Regression cases for the read-only chart evidence guard. No build or network."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_insight_evidence as guard

SCOPE = 'ic-2026-12-reviewed-20261227-v2'


class ChartAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = guard.load(SCOPE)
        cls.snapshot = json.loads((guard.QA / f'{SCOPE}-charts.json').read_text('utf8'))

    def edited(self):
        scope, digest, materials, reviews, labels = self.inputs
        return scope, deepcopy(digest), materials, reviews, labels

    def test_source_only_never_claims_publication(self):
        out = guard.audit(self.inputs, None)
        self.assertEqual(out['findings'], [])
        self.assertEqual(out['chart_count'], len(self.snapshot['charts']))
        self.assertEqual((out['source'], out['snapshot']), ('passed', 'passed'))
        self.assertEqual((out['static'], out['remote']), ('not_checked', 'not_checked'))

    def test_every_chart_detects_plausible_numeric_drift(self):
        for i, original in enumerate(self.inputs[1]['recheck']['cases']):
            with self.subTest(case=original['key']):
                inputs = self.edited()
                inputs[1]['recheck']['cases'][i]['values'][0][1] += 0.1
                out = guard.audit(inputs, self.snapshot)
                self.assertEqual(out['snapshot'], 'failed')
                self.assertEqual(out['findings'][0]['target'], original['key'])
                self.assertIn('sha256', out['findings'][0]['fields'])

    def test_mismatch_and_incomplete_data(self):
        for field, value in [('version', 'v999'), ('page', 0), ('date', '2026-12-01'),
                             ('locator', '见附录'), ('topic', 'other'), ('status', '未复核'),
                             ('series', ['A', 'A']), ('values', [['X', 1]]),
                             ('values', [['X', 120, 35]]), ('values', [['X', True, 3]])]:
            with self.subTest(field=field, value=value):
                inputs = self.edited()
                inputs[1]['recheck']['cases'][0][field] = value
                out = guard.audit(inputs, self.snapshot)
                self.assertEqual(out['source'], 'failed')
                self.assertTrue(out['findings'])

    def test_unit_context_and_missing_chart(self):
        for field, value in [('unit', 'ms'), ('metric', '时延'), ('setting', '不同输入')]:
            with self.subTest(field=field):
                inputs = self.edited()
                inputs[1]['recheck']['cases'][0][field] = value
                self.assertEqual(guard.audit(inputs, self.snapshot)['snapshot'], 'failed')
        inputs = self.edited()
        inputs[1]['recheck']['cases'].pop()
        self.assertEqual(guard.audit(inputs, self.snapshot)['snapshot'], 'failed')

    def test_unrelated_editorial_changes_do_not_change_evidence(self):
        inputs = self.edited()
        inputs[1]['public_issue'] = {'title': '修订月刊标题'}
        inputs[1]['recheck']['cases'][0]['title'] = '另拟的标题'
        self.assertEqual(guard.audit(inputs, self.snapshot)['findings'], [])

    def test_stale_local_html_is_not_a_source_failure(self):
        read = Path.read_text
        def stale(path, *args, **kwargs):
            if path.name == f'{SCOPE}-report.html':
                return '<html>stale</html>'
            return read(path, *args, **kwargs)
        with patch.object(Path, 'read_text', stale):
            out = guard.audit(self.inputs, self.snapshot, guard.DIST)
        self.assertEqual((out['source'], out['snapshot']), ('passed', 'passed'))
        self.assertEqual((out['static'], out['remote']), ('failed', 'not_checked'))
        self.assertIn('report.html', out['findings'][0]['problem'])


if __name__ == '__main__':
    unittest.main()
