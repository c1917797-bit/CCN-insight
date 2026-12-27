"""Cross-page navigation, model and evidence contracts for the team report."""
from pathlib import Path
import re
from html import unescape
from decision_map import read,BASE
from literature_view import model,period_kind,CUTOFF
from report_contract import START
from monthly_report import selection
from team_strategy import capabilities
P=Path(__file__).parent
pages=list((P/'site'/BASE.lstrip('/')).glob('*.html'))
assert len(pages)==23
home=next(p for p in pages if p.name=='index.html').read_text(encoding='utf-8')
positions=[home.index(f'<section id="{k}"') for k in ('sources','map','updates','analysis','archive')]
assert positions==sorted(positions)
pubs,links,routes=model()
history=read('history/2026-11/research-publications.csv')
assert len(history)==37 and all(all(pubs[r['id']][k]==v for k,v in r.items()) for r in history)
assert {p['id'] for p in pubs.values()} == {r['publication_id'] for r in links}
assert len({(r['publication_id'],r['route_id']) for r in links})==len(links)
week=read('weekly-selection.csv')
assert week and len({r['publication_id'] for r in week})==len(week) and all(r['week_end']==CUTOFF for r in week)
assert all(r['week_start'] <= pubs[r['publication_id']]['published'] <= r['week_end'] for r in week)
assert period_kind(pubs['murakkab'])=='历史补录'
assert pubs['agentix']['checked']=='2026-10-13' # Migration must not fake re-review dates.
assert '尚无云核实测结论' in home
assert '主指标：端到端任务有效吞吐' in home
assert '同一到达批次' in home and '容量拒绝' in home
assert len({c['area_id'] for c in capabilities()})==3
for c in capabilities():
    text=(P/'site'/BASE.lstrip('/')/f'research-{c["area_id"]}.html').read_text(encoding='utf-8')
    for key in ('inputs','outputs','heuristic','optimization','learning','asset','acceptance','stop','gates'):
        assert c[key] in unescape(text),(c['area_id'],key)
    assert text.index('产业界：现有实现')<text.index('学术界：新方法')
sections=read('page-sections.csv')
for path in pages:
    text=path.read_text(encoding='utf-8');title=unescape(re.search(r'<title>(.*?) ·',text)[1])
    assert text.count('<h1')==1 and text.count('data-nav-scope="primary"')==5,path.name
    if path.name!='index.html':
        rows=[r for r in sections if r['page_title']==title]
        assert rows and '本页章节' in text,path.name
        pos=[text.index(f'<section id="{r["section_id"]}"') for r in rows]
        assert pos==sorted(pos)
    assert f'架构编排 · {CUTOFF}' in text and f'动态证据截至 {CUTOFF}' in text
assert pubs['strands-box-preview']['published']=='2026-10-07'
assert period_kind(pubs['temporal-queue-fairness'])=='能力资料'
assert period_kind(pubs['ray-node-affinity'])=='能力资料'
assert period_kind(pubs['yuanrong-session-affinity'])=='历史补录'
assert len(read('evidence-batch-20261023.csv'))==6
assert {r['publication_id'] for r in read('evidence-batch-20261023.csv')}<=set(pubs)
sources={r['id'] for r in read('source-channels.csv')}
from verification_registry import records, latest
audits=records()
assert set(latest())==sources, 'Missing source verification record'
assert home.count('class="verification-record"')==len(sources)
for audit in latest().values():
    assert f'id="verification-{audit["id"]}"' in home
    assert audit['observed_fact'] in unescape(home)
    assert audit['limitations'] in unescape(home)
    assert f'data-source-access="{audit["access_status"]}"' in home
assert 'channel-verification' in home
assert '信源核验留档' in home and '已收录研究依据' in home
assert len(sources)==29 and len(read('source-profile.csv'))==len(sources)
assert all(r['channel_id'] in sources for r in read('source-checks-20261023.csv'))
assert all(r['channel_id'] in sources and r['domain_id'] in {'workflow','mapping','sharing'} for r in read('source-domain-links.csv'))
assert {r['channel_id'] for r in read('source-domain-links.csv')}==sources
candidates=read('signal-candidates.csv')
assert len({r['id'] for r in candidates})==len(candidates)
assert all(not r['published'] and not r['revised'] for r in candidates if r['channel_id']=='arxiv'), 'Feed announcements cannot establish paper dates'
assert all(set(r['publication_ids'].split('|'))<=set(pubs) and r['review_due']>r['reviewed'] for r in read('decision-watchlist.csv'))
assert 'channel-area' in home and 'channel-evidence' in home and 'source-monitor' in home
monthly=selection()[1]
selected=[pubs[r['publication_id']] for r in monthly]
assert {p['id'] for p in selected}=={p['id'] for p in pubs.values() if period_kind(p)=='本期首发'}
assert all(START<=p['published']<=CUTOFF for p in selected)
assert {p['kind'] for p in selected}>={'academic','industry'}
assert len(re.findall(r'<article[^>]+data-update-current="true"', home))==len(selected)
assert len([r for r in read('monthly-selection.csv') if r['period']=='2026-11'])==12
if START=='2026-12-01' and CUTOFF=='2026-12-27':
    assert len(selected)==13 and sum(r['kind']=='academic' for r in selected)==8
    assert len(pubs)==50 and len(links)==78 and len(week)==3
    conclusions=home.split('<section id="analysis">')[1].split('<section id="archive">')[0]
    for p in selected:
        key=p['id']
        assert home.count(f'id="publication-{key}"')==1, key
        article=home.split(f'id="publication-{key}"',1)[1].split('</article>',1)[0]
        main=unescape(article.split('<details',1)[0])
        assert 'class="publication-return"' in main and 'class="evidence-basis"' in main, key
        assert p['full_url'] in main and p['checked_sections'] in main, key
        assert all(main.count(p[field])==1 for field in ('result','insight','boundary')), key
        assert f'href="#publication-{key}"' in conclusions, key
    assert 'id="updates-news-current"' not in home, 'Do not render an empty current-period headline'
    assert '轨迹仿真 · 恢复与等待时间' in home and '作者实机回放 · BeyondSWE' in home
    assert 'https://ccn-insight-four.sunshinepmy.chatgpt.site/' in home
assert 'id="current-agent-insight"' in home and START in home and CUTOFF in home
assert all(f'id="publication-{p["id"]}"' in home for p in pubs.values()), 'Historical items must remain reachable after the month changes'
assert '<a href="#month-reading">阅读本月新增依据</a>' in home
assert {r['channel_id'] for r in audits if r['reviewed']=='2026-11-24'}=={'arxiv','llmd','ascend','buoyant'}
assert 'id="november-insight"' in home and 'id="october-judgments"' in home
historical=read('history/2026-10/research-publications.csv')
assert len(historical)==25
assert all(all(pubs[r['id']][k]==v for k,v in r.items()) for r in historical), 'Do not relabel or rewrite prior evidence during a monthly refresh'
print(f'PASS: 23 page structures; 3 complete research contracts; {len(pubs)} evidence records; {len(links)} links; {len(week)} verified weekly selection; {len(selected)} monthly facts; preserved October evidence and judgment snapshot.')
