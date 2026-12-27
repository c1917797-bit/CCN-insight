"""Build the dated evidence supplement from the same records as the web reader."""
from collections import Counter
from html import escape as esc
import math
from pathlib import Path
import re
from urllib.parse import urlencode

DECISIONS = dict(promote='纳入专题', track='保留观察', exclude='不纳入本期', pending='待核')
DEPTH = dict(scan='全文文本筛查', sections='全文文本筛查及重点段落核对', full='逐页细读')
HOST = 'https://ccn-insight-four.sunshinepmy.chatgpt.site/business_insight/cloud_core/'


def validate(digest, records, papers, labels):
    rev = digest['recheck']
    cohort = {p['id']: p['version'] for p in papers if not p['deep']}
    by_id = {r['paper_id']: r for r in records}
    if (len(by_id) != len(records) or len(by_id) != rev['total'] or
            {i:r['version'] for i,r in by_id.items()} != cohort):
        raise ValueError('Recheck cohort must match all earlier abstract checks by ID and version')
    if sum(r['pages'] for r in records) != rev['pages'] or Counter(r['depth'] for r in records) != rev['depth']:
        raise ValueError('Review page/depth mismatch')
    topics = set(labels) | {'other'}
    for r in records:
        if not (r['subject'] in topics and r['pages'] > 0 and r['decision'] in DECISIONS
                and r['depth'] in DEPTH and r['checked_at'] == rev['date']
                and re.fullmatch('[a-f0-9]{64}', r['sha256'])
                and all(r[k].strip() for k in ('finding_zh','locator','limit_zh'))):
            raise ValueError(r['paper_id'])
    focus = {h['paper']:h for h in rev['focus']}
    if len(focus) != len(rev['focus']):
        raise ValueError('Duplicate highlight')
    if {pid for pid,r in by_id.items() if r['decision']=='promote'} != set(focus):
        raise ValueError('Featured studies must correspond to promoted records')
    if Counter(r['decision'] for r in records) != rev['by_decision']:
        raise ValueError('Incorrect totals')
    selected = {p['id'] for p in papers if p['status'] in {'key_progress','technical_watch','boundary_case'}}
    if set(rev['previously_selected']) != set(cohort) & selected:
        raise ValueError('Earlier selections are missing follow-up notes')
    for pid,h in focus.items():
        if (h['topic'] not in labels or h['existing'] != (pid in selected) or h['version'] != cohort[pid] or by_id[pid]['depth']=='scan'
                or not all(h[k].strip() for k in ('question','method','result','judgment','limit','locator'))):
            raise ValueError(pid)
    seen = set()
    for c in rev['cases']:
        pid = c['source']
        if (c['key'] in seen or not re.fullmatch('[a-z0-9-]+', c['key'])
                or c['theme'] not in {t['id'] for t in digest['themes']}
                or c['topic'] != focus[pid]['topic'] or set(c['related']) - set(labels)
                or c['version'] != cohort[pid] or not 1 <= c['page'] <= by_id[pid]['pages']
                or len(c['steps']) != 3 or not c['values'] or not 1 <= len(c['series']) <= 3
                or not all(c[k].strip() for k in ('challenge','verdict','setting','before','problem','mechanism'))):
            raise ValueError(c['key'])
        seen.add(c['key'])
        for row in c['values']:
            if len(row) != 1+len(c['series']) or not all(math.isfinite(x) and x >= 0 for x in row[1:]):
                raise ValueError('Bad chart values in ' + c['key'])
    return by_id


def attach_reviews(output, tables, digest, papers, labels, csv_text):
    prefix = digest['scope_id']
    records = [r for r in tables['ic_paper_rechecks'] if r['scope_id']==prefix]
    by_id = validate(digest, records, papers, labels)
    labels['other'] = '其他方向'
    matrix = [['论文编号','论文标题','版本','原文','核查日期','全文页数','核查方式','处理','归属','复核发现','证据位置','局限','初筛依据','PDF SHA-256']]
    for p in papers:
        if p['id'] not in by_id:
            continue
        r = by_id[p['id']]
        p['recheck'] = {k:r[k] for k in ('pages','depth','decision','subject','finding_zh','locator','limit_zh')}
        matrix.append([p['id'],p['title'],p['version'],'https://arxiv.org/pdf/'+p['id']+p['version'],
                       r['checked_at'],r['pages'],DEPTH[r['depth']],DECISIONS[r['decision']],labels[r['subject']],
                       r['finding_zh'],r['locator'],r['limit_zh'],p['reason'],r['sha256']])
    (output / (prefix+'-rechecks.csv')).write_bytes(csv_text(matrix).encode('utf-8'))
    (output / (prefix+'-report.html')).write_bytes(render(digest, labels).encode('utf-8'))


def chart(case):
    upper = max(max(row[1:]) for row in case['values']) or 1
    legend = ''.join(f'<span class="c{i}">{esc(s)}</span>' for i,s in enumerate(case['series']))
    parts = [f'<figure><figcaption>{esc(case["metric"])}</figcaption><div class="legend">{legend}</div>']
    for label,*values in case['values']:
        parts.append(f'<div class="bars"><strong>{esc(label)}</strong><div>')
        for i,v in enumerate(values):
            parts.append(f'<div class="bar c{i}"><i style="width:{100*v/upper:.3f}%"></i>'
                         f'<b><span class="sr">{esc(case["series"][i])}</span>{v}{esc(case["unit"])}</b></div>')
        parts.append('</div></div>')
    return ''.join(parts)+f'<p class="note">{esc(case["setting"])}</p></figure>'


def render(digest, labels):
    rev = digest['recheck']
    cases = rev['cases']
    period = digest['period_id']
    links,slides=[],[]
    citations = {x['source_id']:x for x in digest['citations']}
    themes = {x['id']:x for x in digest['themes']}
    for n,c in enumerate(cases,1):
        key = c['key']
        links.append(f'<a href="#{key}"><b>{n:02}</b> {esc(c["name"])}</a>')
        steps = ''.join(f'<li>{esc(step)}</li>' for step in c['steps'])
        ref = c['source']+c['version']
        url = 'https://arxiv.org/pdf/'+ref+'#page='+str(c['page'])
        query = urlencode(dict(topic=c['topic'],month=period,scope=digest['scope_id'],paper=c['source']))
        topic = HOST+'topic.html?'+esc(query)+'#topic-monthly-review'
        refs = []
        for source in c['prior_sources']:
            cite = citations[source]
            refs.append(f'<a href="{esc(cite["evidence_url"])}" target="_blank" rel="noopener">{esc(cite["locator"])} ↗</a>')
        prior = ''.join(refs)
        tag = esc(c['category'])
        name = esc(c['name'])
        slides.append(f'''<article id="{key}" aria-labelledby="h-{key}">
<header><span>极智 &nbsp; / &nbsp; 推理压缩 &nbsp; · &nbsp; {period}</span><b>证据复核 &nbsp; {n:02} / {len(cases):02}</b></header>
<div class="slide">
<div class="tag"><b>{esc(c["status"])}</b> {tag} &nbsp; / &nbsp; {name}</div>
<h1 id="h-{key}">{esc(c["title"])}</h1>
<p class="previous">{esc(c["before"])}</p>
<div class="pair">
<div class="logic"><h2>瓶颈在哪</h2><p>{esc(c["problem"])}</p>
<h2>{name} 怎么做</h2><ol>{steps}</ol><p>{esc(c["mechanism"])}</p></div>
{chart(c)}</div>
<div class="judgments"><section><h2>我们的判断</h2><p>{esc(c["verdict"])}</p></section>
<section><h2>什么结果会改变判断</h2><p>{esc(c["challenge"])}</p></section></div>
<details class="earlier"><summary>回看月报相关判断与依据 &nbsp; · &nbsp; {esc(themes[c["theme"]]["title_zh"])}</summary>
<p>{esc(c["prior_judgment"])}</p>{prior}</details>
<footer><span>论文作者实验 · {esc(c["date"])} &nbsp; <a href="{url}" target="_blank" rel="noopener">{ref} ↗</a> &nbsp; {esc(c["locator"])}</span>
<a href="{topic}">{esc(labels[c["topic"]])} →</a></footer>
</div></article>''')
    shell = Path(__file__).with_name('judgment_report.html').read_text('utf8')
    return (shell.replace('@@NAV@@',''.join(links)).replace('@@SLIDES@@',''.join(slides))
            .replace('@@DATE@@',esc(rev['date'])).replace('@@PERIOD@@',esc(period)))
