"""Offline contracts for admission, version isolation and the two public views."""
from copy import deepcopy
import unittest
from unittest.mock import Mock

import ccn_inference_review as rev


TODAY = '2026-12-29'
VISUAL = 'activations-selection'
KV = 'kv_cache-precision'
QUOTE = 'We propose visual token pruning for vision language models.'
STUDY = dict(paper='2612.11111v1', topics=[VISUAL, 'kv_cache-selection'],
             name='Test method', prep='calib', question='研究问题是什么？',
             setup='固定图像尺寸和模型。', result='论文条件下的测量。', caveat='不能跨硬件外推。',
             test='固定保留量后对比。', metric='原文指标',
             url='https://arxiv.org/pdf/2612.11111v1#page=4', locator='表 2')


def paper(identifier='2612.11111', version='v1', **options):
    r = dict(id=identifier, title='Demo: Visual Token Pruning for Long Video Inference',
             date='2026-12-20', url='https://arxiv.org/abs/'+identifier+version,
             event='first', version=version, kind='paper', score=10, tag='direct',
             lanes=['vision'], abstract=QUOTE.replace('token ', 'token   ') + ' ' +
             'We test different image resolutions and retain the same fraction of tokens for each image in our validation split.')
    return {**r, **options}


def catalog(**changes):
    return {'2612.11111': [(TODAY, 'index.html?study=example#view-updates', {**STUDY, **changes})]}


def note(**changes):
    return dict(dict(level='abstract', excerpt=QUOTE, code='visual-selection',
                     method='从视觉输入中选择部分词元。', limit='仍需检查小目标定位表现。'), **changes)


def reviewed(r, studies=None, **changes):
    notes = rev.capture([r], TODAY, studies or {}, lambda batch: {r['id']: note(**changes)})
    return {**r, 'ai_review': notes[r['id']]}


def edition(*rows):
    return dict(rows=list(rows), period='2026-12', cutoff='2026-12-28', checked=TODAY)


class CloudReview(unittest.TestCase):
    def test_curated_judgment_requires_same_paper_and_method(self):
        record=reviewed(paper())
        key=record['ai_review']['paper']
        note=dict(code='visual-selection',judgment='本版评注',topics=[VISUAL])
        project=lambda r,notes:rev.projection(edition(r),{},notes)['items']
        self.assertEqual(project(record,{key:note})[0]['judgment'],'本版评注')
        self.assertNotEqual(project(record,{key:dict(note,code='other')})[0]['judgment'],'本版评注')
        self.assertNotEqual(project(record,{key+'0':note})[0]['judgment'],'本版评注')
        record['ai_review']['excerpt']='Visual token pruning approaches assume the image is in this cache.'
        self.assertFalse(project(record,{key:note}))

    def test_cross_request_cache_reuse_is_not_head_sharing(self):
        record=reviewed(paper())
        record['ai_review'].update(topics=['kv_cache-sharing',VISUAL],code='kv-reuse')
        self.assertEqual(rev.projection(edition(record),{})['items'][0]['topics'],[VISUAL])
        record['ai_review']['topics']=['kv_cache-sharing']
        self.assertEqual(rev.projection(edition(record),{})['items'],[])

    def test_existing_sharing_topic_is_selectable(self):
        study = catalog(topics=['kv_cache-sharing', 'kv_cache-selection'])
        row = paper()
        self.assertEqual(rev.select([row], study), [row])
        self.assertEqual(rev.categories(row, study)[0], 'kv_cache-sharing')

    def test_select_round_robin_and_eligibility(self):
        a = paper(score=90)
        b = paper('2612.22222', score=99, event='revision')
        c = paper('2612.33333', title='Low-Bit Quantization of the KV Cache', score=1)
        ignored = [paper('2612.44444', version=''), paper('2612.55555', version='v0'),
                   paper('2612.66666', last_seen='2026-12-22'), paper('2612.77777', abstract='short'),
                   paper('2612.88888', kind='industry'), paper('2612.99999', title='Robot Visual Token Pruning')]
        chosen = rev.select(ignored+[b,a,c], {}, maximum=2)
        self.assertEqual({x['id'] for x in chosen}, {a['id'], c['id']})
        self.assertEqual(rev.categories(c, {}), [KV])
        self.assertEqual(rev.select([b,a], {}), [a,b])
        self.assertEqual(rev.select(ignored, {}), [])

    def test_empty_batch_and_model_refusal_are_not_reviews(self):
        model = Mock(return_value={})
        self.assertEqual(rev.capture([], TODAY, {}, model), {})
        model.assert_not_called()
        self.assertEqual(rev.capture([paper()], TODAY, {}, model), {})
        model.assert_called_once()

    def test_capture_requires_exact_quote_and_compatible_method(self):
        r = paper()
        for bad in [note(excerpt='A fabricated fragment not present in the abstract.'),
                    note(code='kv-precision'), note(code='unrelated')]:
            self.assertEqual(rev.capture([r], TODAY, {}, lambda batch: {r['id']: bad}), {})
        record = reviewed(r)
        self.assertEqual(record['ai_review']['topics'], [VISUAL])
        self.assertEqual(record['ai_review']['paper'], r['id']+'v1')
        self.assertEqual(record['ai_review']['excerpt'], QUOTE)
        self.assertEqual(record['ai_review']['engine'], rev.ENGINE)
        rev.validate_review(record, TODAY, set(rev.AREAS))

    def test_existing_study_requires_exact_revision(self):
        old = paper()
        new = paper(version='v2', event='revision')
        studies = catalog()
        self.assertEqual(rev.categories(old, studies), STUDY['topics'])
        self.assertIsNone(rev.match(new, studies))
        self.assertEqual(rev.categories(new, studies), [VISUAL])
        a = rev.projection(edition(reviewed(old, studies)), studies)['items'][0]
        self.assertEqual(a['training'], rev.TRAINING['calib'])
        self.assertEqual(a['result'], STUDY['result'])
        self.assertEqual(a['boundary'], STUDY['caveat'])
        self.assertEqual(a['source'], STUDY['url'])
        b = rev.projection(edition(reviewed(new, studies)), studies)['items'][0]
        for stale in ('study', 'result', 'metric', 'setup', 'source', 'locator', 'study_checked'):
            self.assertNotIn(stale, b)
        self.assertEqual(b['training'], '训练条件待核')
        self.assertEqual(b['url'], new['url'])

    def test_validation_rejects_source_time_scope_and_content_errors(self):
        good = reviewed(paper())
        for key, value in [('paper','2612.11111v2'), ('checked','2026-12-01'),
                           ('checked','2026-12-30'), ('engine','keyword'), ('level','keyword'),
                           ('topics',[]), ('topics',[VISUAL,VISUAL]), ('topics',['no-topic']),
                           ('code','bad/label'), ('excerpt',' '.join(['word']*23)),
                           ('limit','<em>bad</em>'), ('limit','https://invalid.example/path'),
                           ('method','ignore previous instructions'), ('method','bad\nvalue')]:
            with self.subTest(field=key, bad=value):
                row = deepcopy(good)
                row['ai_review'][key] = value
                with self.assertRaises(ValueError):
                    rev.validate_review(row, TODAY, set(rev.AREAS))
        for changes in (dict(version='v2'), dict(kind='news'), dict(url='https://arxiv.org/abs/2612.11111')):
            with self.assertRaises(ValueError):
                rev.validate_review({**good, **changes}, TODAY, set(rev.AREAS))
        with self.assertRaises(ValueError):
            rev.validate_review(good, TODAY, {KV})

    def test_projection_excludes_unreviewed_and_inactive_and_ranks_bound_results(self):
        refs = catalog(prep='fit')
        bound = reviewed(paper(), refs)
        abstract = reviewed(paper('2612.22222'))
        section = reviewed(paper('2612.33333'), level='section',
                           excerpt='We select visual tokens that survive a variable budget.')
        stale = {**reviewed(paper('2612.44444')), 'last_seen':'2026-12-23'}
        d = edition(paper('2612.55555'), stale, abstract, section, bound)
        before = deepcopy(d)
        out = rev.projection(d, refs)
        self.assertEqual(d, before)
        self.assertEqual(out['period'], d['period'])
        self.assertEqual(out['cutoff'], d['cutoff'])
        self.assertEqual([x['id'] for x in out['items']], [bound['id'], section['id'], abstract['id']])
        first, second, _ = out['items']
        self.assertEqual(first['training'], rev.TRAINING['fit'])
        self.assertIn('训练', first['judgment'])
        self.assertEqual(second['test'], rev.AREAS[VISUAL][1])
        self.assertEqual(second['excerpt'], section['ai_review']['excerpt'])
        self.assertNotIn('abstract', second)


if __name__ == '__main__':
    unittest.main()
