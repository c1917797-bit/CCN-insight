import datetime as dt
import unittest
from ccn_cloud_month import target,window,candidates,classify,validate
from ccn_cloud_render import render

class CloudTests(unittest.TestCase):
    def test_calendar(self):
        for end in ('2027-02-28','2028-02-29','2027-04-30','2026-12-31'):
            when=dt.datetime.fromisoformat(end)
            self.assertEqual(target(when,'closing'),end[:7])
            self.assertEqual(target(when-dt.timedelta(days=1),'closing'),'')
            self.assertEqual(target(when+dt.timedelta(days=4),'catchup'),end[:7])
            self.assertEqual(window(end[:7],when.date()+dt.timedelta(days=4))[1],end)
        with self.assertRaises(ValueError):
            target(when,'manual','../xxx')
    def test_lanes(self):
        def lane(t,s):
            return classify(dict(title=t,abstract=s,kind='paper'))
        self.assertIsNone(lane('Fast protein language models','LLM inference compression'))
        self.assertIsNone(lane('Multi-agent traffic simulation','resource allocation and route scheduling'))
        self.assertEqual(lane('Learned KV-cache compensation','LLM recurrent state. Training-free compensations help little.')[:2],(['kv','linear'],'trained'))
        self.assertEqual(lane('Video token pruning','Training-free multimodal language model')[1],'direct')
        self.assertEqual(lane('KV caching for efficient video inference','vision-language models')[0][0],'vision')
    def test_article(self):
        a=dict(id='2612.11111',title='Fast KV-cache compression <b>',date='2026-12-20',url='https://arxiv.org/abs/2612.11111',source='arXiv',kind='paper',event='first',version='v1')
        b=dict(a,id='repo-1',title='Engine v2',kind='industry',event='release',url='https://github.com/x/y/releases/tag/v2')
        rows=candidates([a,a,b,dict(b,id='x',url='https://github.com@example.com'),dict(a,id='y',date='2026-11-30')],'2026-12-01','2026-12-29')
        self.assertEqual(len(rows),2)
        d=dict(schema=1,period='2026-12',cutoff='2026-12-29',checked='2026-12-29',rows=rows,
               checks=[dict(source='arXiv',url='https://arxiv.org/',status='ok',count=1,note='')])
        with self.assertRaises(ValueError):
            validate(d)
        for r in rows:
            del r['abstract']
        validate(d)
        text=render(d,['2026-12','2026-11'])
        self.assertIn('compression &lt;b&gt;',text)
        self.assertIn('2026-11.html',text)
        self.assertEqual(text.count('<li data-areas='),2)
        entry=dict(name='Example method',paper='2612.11111v1',metric='example',setup='example')
        linked=render(d,['2026-12'],{'2612.11111':[('2026-12-29','/study',entry)]})
        self.assertIn('专题 · Example method',linked)
        self.assertEqual(linked.count('<li data-areas='),2)
        for incomplete in [[],rows[:1],rows+rows]:
            with self.assertRaises(ValueError):
                validate(dict(d,rows=incomplete))

if __name__=='__main__':
    unittest.main()
