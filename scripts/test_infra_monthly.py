"""Check monthly draft projection, linkage, and safe source handling."""
from pathlib import Path
from tempfile import TemporaryDirectory
from html.parser import HTMLParser
import copy
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from infra_monthly import build, render_page, latest_compression_link
from home_design import render as render_home

def sample_edition(month, position, status='reviewed_sample'):
    return dict(period_id=month, position=position, status=status, digest_json='{}',
                window_end=month+'-20', collected_at=month+'-21',
                scope_id='ic-'+month+'-reviewed-test-v'+str(position))

options=[sample_edition('2026-12',2),sample_edition('2026-12',1),sample_edition('2027-01',3,'draft')]
assert latest_compression_link(options)[1].endswith('test-v2#view-home')
assert latest_compression_link(options+[sample_edition('2027-01',1)])[0]=='1 月推理压缩洞察'

class DOM(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]; self.hrefs=[]; self.details=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if tag=='a': self.hrefs.append(a.get('href',''))
        if tag in ('details','summary'): self.details += 1

data=json.loads((ROOT/'research/ai-infra/november_2026.json').read_text(encoding='utf8'))
events=[event for domain in data['domains'] for topic in domain['subtopics'] for event in topic['events']]
assert len(events) == 18, 'Unexpected curated event count'
assert all('2026-11-01' <= event['date'] <= '2026-11-30' for event in events), 'Event outside review window'
assert len({event['source_url'] for event in events}) == len(events), 'Duplicate primary source'
html=render_page(data)
page=DOM(); page.feed(html)
assert len(page.ids)==len(set(page.ids)), 'Duplicate monthly IDs'
assert page.details==0, 'Monthly information must remain expanded'
assert all('#domain-'+d['id'] in page.hrefs for d in data['domains']), 'Missing direction navigation'
assert all(t['topic_url'] in page.hrefs for d in data['domains'] for t in d['subtopics']), 'Missing topic link'
assert all('topic-'+d['id']+'-'+t['id'] in page.ids for d in data['domains'] for t in d['subtopics']), 'Missing subtopic anchor'
assert 'source-review-november.html' in page.hrefs
assert '本地审阅 · 未发布' not in html and '核对日期' in html
invalid=copy.deepcopy(data)
canonical=next(t for d in invalid['domains'] for t in d['subtopics'] if t['status']=='canonical')
canonical['events']=[{'title':'not allowed'}]
try:
    render_page(invalid)
except ValueError:
    pass
else:
    raise AssertionError('Existing canonical evidence must not be duplicated')
sample=copy.deepcopy(data)
sample['takeaways']=[dict(label='<重点>',body='综合判断',href='#domain-evaluation')]
sample['priorities']=[dict(label='验证',body='具体动作',href='#domain-operators')]
target=next(t for d in sample['domains'] for t in d['subtopics'] if t['status']!='canonical')
target['status']='reviewed'
target['events']=[dict(title='<示例>',date='2026-11-01',kind='论文',mechanism='机制',result='结果及条件',boundary='限制',judgment='判断',source_url='https://example.org/paper',source_locator='§2',route_url='evaluation-1.html')]
sample_html=render_page(sample)
assert '&lt;示例&gt;' in sample_html and '<示例>' not in sample_html
assert 'https://example.org/paper' in sample_html and '结果及条件' in sample_html
assert '&lt;重点&gt;' in sample_html and '综合判断' in sample_html and '具体动作' in sample_html
assert sample_html.index('本期综合判断') < sample_html.index('id="domain-evaluation"')
invalid_summary=copy.deepcopy(sample)
invalid_summary['takeaways'][0]['href']='javascript:alert(1)'
try:
    render_page(invalid_summary)
except ValueError:
    pass
else:
    raise AssertionError('Summary must link to a known domain anchor')
target['events'][0]['source_url']='javascript:alert(1)'
try:
    render_page(sample)
except ValueError:
    pass
else:
    raise AssertionError('Unsafe source URL accepted')
with TemporaryDirectory() as tmp:
    dest=Path(tmp)
    (dest/'research/ai-infra').mkdir(parents=True)
    (dest/'dist/ai-infra').mkdir(parents=True)
    (dest/'content').mkdir()
    (dest/'research/ai-infra/november_2026.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    shutil.copy(ROOT/'content/infra-monthly.css',dest/'content/infra-monthly.css')
    (dest/'dist/ai-infra/index.html').write_text('<html><head></head><main><section class="map-intro"><h1>地图</h1></section>本轮聚焦目录与技术内容预览，没有新增月度论文统计</main></html>',encoding='utf8')
    for domain in data['domains']:
        for topic in domain['subtopics']:
            if topic['status'] != 'canonical':
                (dest/'dist/ai-infra'/topic['topic_url']).write_text('<html><head></head><main><h1>专题</h1></main></html>',encoding='utf8')
    (dest/'dist/ai-infra/operators.html').write_text('canonical sentinel', encoding='utf8')
    build(dest); build(dest)
    index=(dest/'dist/ai-infra/index.html').read_text(encoding='utf8')
    assert index.count('class="im-map-entry"')==1 and 'november-2026.html' in index
    assert '11月进展见本期审阅' in index and '没有新增月度论文统计' not in index
    assert (dest/'dist/ai-infra/november-2026.html').is_file()
    for domain in data['domains']:
        for topic in domain['subtopics']:
            if topic['status'] == 'canonical':
                continue
            text=(dest/'dist/ai-infra'/topic['topic_url']).read_text(encoding='utf8')
            assert text.count('class="im-topic-monthly"') == 1
            assert 'november-2026.html#topic-'+domain['id']+'-'+topic['id'] in text
    assert (dest/'dist/ai-infra/operators.html').read_text(encoding='utf8') == 'canonical sentinel'
    # Exercise both entry points in the isolated fixture, retaining the standalone Agent card.
    for name in ('sections.json','entries.json'):
        shutil.copy(ROOT/'content'/name, dest/'content'/name)
    december=Path('research/ai-infra/december_2026.json')
    shutil.copy(ROOT/december,dest/december)
    edition=json.loads((dest/december).read_text(encoding='utf8'))
    for domain in edition['domains']:
        for topic in domain['subtopics']:
            if topic['status']!='canonical':
                page=dest/'dist/ai-infra'/topic['topic_url'].split('#')[0]
                if not page.exists():
                    page.write_text('<html><head></head><main><h1>专题</h1></main></html>',encoding='utf8')
    from compression_store import rows
    report=latest_compression_link(rows('ic_monthly_scopes'))[1]
    archived=next(d['topic_url'] for d in edition['domains'] if d['id']=='compression')
    assert 'month=2026-12&scope=ic-2026-12-reviewed-' in archived and archived.endswith('#view-home')
    agent='/business_insight/cloud_core/agent_orchestration/#analysis'
    card=next(x['row']['url'] for x in json.loads((dest/'content/entries.json').read_text(encoding='utf8'))['rows'] if x['row']['id']=='agent')
    render_home(dest)
    build(dest); build(dest)
    for path in ('index.html','ai-infra/index.html'):
        page=DOM()
        page.feed((dest/'dist'/path).read_text(encoding='utf8'))
        assert page.hrefs.count(report)==page.hrefs.count(agent)==1, path
        if path=='index.html':
            assert card in page.hrefs
        else:
            assert 'december-2026.html' in page.hrefs and 'november-2026.html' in page.hrefs
    assert '阅读推理压缩月报' in (dest/'dist/ai-infra/december-2026.html').read_text(encoding='utf8')
print('PASS: six domains, topic links, visible evidence, canonical boundaries, escaping, source URL and idempotent root entry')
