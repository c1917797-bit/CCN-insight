"""Mandatory algorithm sections, attribution and publication gates."""
from contextlib import redirect_stdout
from pathlib import Path
import io
import tempfile
import unittest

import ccn_algorithm as alg
import ccn_fulltext as queue
import ccn_review_pool as pool
import ccn_study as study
from ccn_cloud_render import algorithm_index
from test_ccn_cloud_focus import case, PAIR
from test_ccn_cloud_fulltext_queue import MONTH, TODAY, OfflineEngine, state, month, paper

METHOD='We select the top-k visual tokens using attention scores.'


class AlgorithmTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.issue=month(paper())
        self.row=queue.inventory(self.root,self.issue,{})[0]
        self.key=pool.key(self.row)
        self.doc,_=case(METHOD,PAIR)
        self.record=self.read(self.doc)
        self.note=alg.checked_algorithm(self.row,self.doc,self.record,OfflineEngine())
        self.assertIsNotNone(self.note)

    def read(self,doc):
        return queue.process(self.row,{},doc,OfflineEngine(),float('inf'),TODAY)

    def test_cloud_recipe_requires_positive_attribution_and_operation(self):
        alg.validate(self.note,self.record)
        alg.validate_automatic(self.note)
        self.assertEqual(self.note['basis'],'derived')
        self.assertIn('TopK',self.note['formula'])
        self.assertEqual(self.note['pages'],[2])
        for refusal in ('Do the authors explicitly','central to the authors'):
            self.assertIsNone(alg.checked_algorithm(self.row,self.doc,self.record,OfflineEngine(refuse=refusal)))
        for doc in (dict(self.doc,sha256='0'*64),dict(self.doc,version='v9'),dict(self.doc,ocr_pages=[2])):
            self.assertIsNone(alg.checked_algorithm(self.row,doc,self.record,OfflineEngine()))
        for variant in (METHOD.replace('top-k','some'),METHOD.replace('We','Previous methods'),
                        METHOD.replace('We select','We do not select')):
            doc,_=case(variant,PAIR)
            engine=OfflineEngine(refuse='central operation specified')
            self.assertIsNone(alg.checked_algorithm(self.row,doc,self.read(doc),engine))

    def test_new_mechanism_requires_full_outline_and_each_audit(self):
        doc,_=case('We compute the mean of the visual token scores and select all visual tokens with a score above that mean.',PAIR)
        record=self.read(doc)
        draft="""P|根据视觉词元分数的均值筛选输入，返回得分高于平均值的视觉词元。
F|m = sum(s) / n
S|m 为均值，s 为分数向量，n 为输入长度。
A|读取分数向量
A|计算全部分数的均值 m
A|返回分数高于均值的视觉词元
C|给定 n 个分数，逐项扫描两遍所需时间 O(n)，不计输出的额外空间 O(1)。
I|固定词元总数，比较均值阈值与固定阈值下小目标召回率。
END"""
        def run(answer=draft,refuse=None):
            engine=OfflineEngine(refuse=refuse) if refuse else OfflineEngine()
            return alg.checked_algorithm(self.row,doc,record,
                lambda p,g: answer if g==alg.OUTLINE_GRAMMAR else engine(p,g))
        note=run()
        self.assertEqual(note['pages'],[1,2])
        self.assertEqual(note['formula'],'m = sum(s) / n')
        alg.validate_automatic(note)
        for refusal in ('central operation specified','key mechanism is attributed','ordered procedure',
                        'Both computation','proposal is a testable extension'):
            self.assertIsNone(run(refuse=refusal),refusal)
        for bad in (draft[:-5],draft.replace('m =','m = 337 +'),draft.replace('O(1)','很少'),
                    draft.replace('返回分数','取出分数'),draft.replace('固定','提高 35% 后固定')):
            self.assertIsNone(run(bad))
        self.assertIsNone(alg.checked_algorithm(dict(self.row,version='v9'),doc,record,OfflineEngine()))

    def test_no_abstract_or_references_as_algorithm(self):
        doc,_=case(PAIR)
        doc['pages'][0]='Abstract\n'+METHOD+'\n1 Introduction\n'+doc['pages'][0]
        doc['pages'][2]+='\n'+METHOD
        self.assertIsNone(alg.checked_algorithm(self.row,doc,self.read(doc),OfflineEngine()))

    def test_all_supported_derivations_are_bounded_and_not_interchangeable(self):
        for name,_,_,fields in alg.RULES:
            note=dict(fields,pages=[1],locator='正文方法段 · '+name)
            alg.validate(note,self.record)
            alg.validate_automatic(note)
            with self.assertRaises(ValueError):
                alg.validate_automatic(dict(note,idea='other'))
        for field in self.note:
            bad=dict(self.note)
            del bad[field]
            with self.assertRaises(ValueError):
                alg.validate(bad,self.record)
        for override in (dict(pages=[]),dict(pages=[True]),dict(pages=[1,1]),dict(pages=[99]),
                         dict(principle='TODO'),dict(complexity='复杂度尚待重新计算和验证，现有资料不足以确认实现细节。'),
                         dict(pseudocode=['a','b','c']),dict(formula='仅有说明性文字'),
                         dict(idea='javascript:alert(123456789)')):
            with self.assertRaises(ValueError):
                alg.validate(dict(self.note,**override),self.record)

    def test_missing_algorithm_keeps_evidence_and_does_not_promote(self):
        doc,_=case(PAIR)
        checkpoint=state()
        first=self.read(doc)
        checkpoint['records'][self.key]=first
        part=pool.plan([self.row],checkpoint,TODAY)[0]
        with redirect_stdout(io.StringIO()):
            pool.run_focus(part,checkpoint,TODAY,OfflineEngine(),lambda _:doc,float('inf'),checkpoint['records'].__setitem__)
        record=checkpoint['records'][self.key]
        self.assertEqual(record['assessment']['reason'],'algorithm_unconfirmed')
        self.assertNotIn('study',record['assessment'])
        self.assertFalse(study.needs_focus(record,TODAY))
        pool.write(self.root/queue.DIRECTORY/(MONTH+'.json'),checkpoint)
        view=dict(items=[],period=MONTH)
        queue.project(self.root,self.issue,{},view,{})
        self.assertTrue(view['items'][0]['algorithm_pending'])
        self.assertIn('8GB',view['items'][0]['measurement']['finding'])
        self.assertEqual((view['deep']['complete'],view['deep']['focused']),(1,0))
        audit=record['assessment']
        legacy=dict(policy='study-v1',reason='verified',study=audit['measurement'],checked=TODAY.isoformat(),attempts=1)
        study.check_assessment(legacy,first)
        self.assertTrue(study.needs_focus(dict(first,assessment=legacy),TODAY))
        with self.assertRaises(ValueError):
            study.check_assessment(dict(legacy,policy=study.POLICY),first)

    def test_original_december_focus_records_and_live_monthly_markup(self):
        notes=study.notes(queue.ROOT,MONTH,'focus',{})
        records=queue.load_state(queue.ROOT,MONTH)['records']
        self.assertGreaterEqual(len(notes),16)
        items=[]
        for key,entry in notes.items():
            source=records[key]
            self.assertEqual(source['sha256'],entry['sha256'])
            r=dict(id=key.split('v')[0],paper=key,prep=source['prep'],topics=source['topics'],name=key)
            study.attach(r,source,notes)
            self.assertEqual(r['focus']['algorithm'],entry['algorithm'])
            items.append(r)
        self.assertEqual(len({r['focus']['algorithm']['formula'] for r in items}),len(items))
        html=algorithm_index(MONTH,items)
        for r in items:
            self.assertIn('data-algorithm="'+r['paper']+'"',html)
        for title in ('核心算法原理','数学公式','伪代码','复杂度分析','可借鉴的创新点'):
            self.assertEqual(html.count('<h3>'+title),len(items))
        self.assertEqual(html.count('algorithm=1#topic-monthly-review'),sum(len(r['topics']) for r in items))
        for r in items:
            for topic in r['topics']:
                self.assertIn('topic='+topic+'&amp;reviewMonth='+MONTH+'&amp;reviewPaper='+r['id']+
                              '&amp;algorithm=1#topic-monthly-review',html)


if __name__=='__main__':
    unittest.main()
