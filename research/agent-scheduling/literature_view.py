"""Render one normalized literature collection into updates, topics and recommendations."""
from html import escape as e
from datetime import date
from decision_map import read, BASE
from source_registry import directory, origin
from report_contract import CUTOFF, REVIEWED_THROUGH, START
from research_gates import gate_fields
from team_strategy import evidence_index, portfolio
from architect_view import evidence_lens, updates_lens, decision_review
from weekly_view import weekly_digest
from insight_cycle import decision_changes, discovery_note
from monthly_report import month_guide, monthly_synthesis, evidence_basis


def period_kind(p):
    # A revised older paper is not a newly published paper. Partial dates stay partial.
    if any(p[k] and p[k] > CUTOFF for k in ('published','revised')):
        raise ValueError('Publication date exceeds report cutoff')
    if any(p[k] == START[:7] for k in ('published','revised')):
        return '日期待核'
    if p['published'] and START <= p['published'] <= CUTOFF:
        return '本期首发'
    if p['revised'] and START <= p['revised'] <= CUTOFF:
        return '本期修订'
    return '历史补录' if p['published'] or p['revised'] else '能力资料'


def review_note(p):
    r=next(r for r in read('evidence-reviews.csv') if r['publication_id']==p['id'])
    if all(r[a] == p[b] for a,b in [('reviewed','checked'),('scope','checked_sections'),('finding','result'),('limit','boundary')]):
        return ''
    r={k:v.rstrip('。') for k,v in r.items()}
    return f'<p class="review-note"><strong>核验记录 · {e(r["reviewed"])}：</strong>{e(r["scope"])}。{e(r["finding"])}。<br><strong>尚未确认：</strong>{e(r["limit"])}。</p>'


def model():
    pubs=read('research-publications.csv')
    facts=read('research-findings.csv')
    links=read('research-publication-links.csv')
    byid={r['id']:dict(r) for r in pubs}
    assert len(byid)==len(pubs) and len({f['publication_id'] for f in facts})==len(pubs)
    routes={r['id']:r for r in read('research-routes.csv')}
    for f in facts:
        assert f['publication_id'] in byid
        byid[f['publication_id']].update(f)
    for p in byid.values():
        assert p['url'].startswith('https://') and p['full_url'].startswith('https://')
        assert all(p[k] for k in ('summary','challenge','mechanism','result','boundary','insight','coffee','experiment','checked_sections'))
        for field in ('published','revised','checked'):
            if p[field]:
                assert p[field] <= (REVIEWED_THROUGH if field == 'checked' else CUTOFF),(p['id'],field)
                date.fromisoformat(p[field]+'-01' if len(p[field])==7 else p[field])
    for l in links:
        assert l['publication_id'] in byid and l['route_id'] in routes
        assert routes[l['route_id']]['area_id']==l['area_id']
        assert l['relevance'].strip()
    assert {l['publication_id'] for l in links}==set(byid)
    assert len({(l['publication_id'],l['area_id'],l['route_id']) for l in links})==len(links)
    return byid,links,routes


def external(url,label):
    return f'<a class="source-link" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)} ↗</a>'


def date_label(p):
    dates=f'首发 {p["published"]}' if p['published'] else '发布日期未标注'
    if p['revised']: dates+=f' · 修订 {p["revised"]}'
    return f'{dates} · {p["version"]} · {p["status"]}'


def associations(key):
    _,links,routes=model()
    names={r['id']:r['title'] for r in read('research-areas.csv')}
    return '<div class="literature-tags">'+''.join(
        f'<a href="{BASE}research-{l["area_id"]}.html#route-{l["route_id"]}">{e(names[l["area_id"]])} · {e(routes[l["route_id"]]["title"])} / {e(l["role"])}</a>'
        for l in links if l['publication_id']==key)+'</div>'


def evidence_meta(p):
    basis = evidence_basis(p)
    tag = f'<span class="evidence-basis">{e(basis)}</span>' if basis else ''
    return f'<p class="literature-meta">{tag}<span>{e(date_label(p))}</span></p>'


def reference(p):
    label = '发布说明' if p['kind']=='industry' and '发布说明' in p['status'] else '原文'
    return f'<p class="literature-check">{external(p["full_url"],label)} <span>{e(p["checked_sections"])}</span> <small>核对于 {e(p["checked"])}</small></p>'


def entry(p):
    deep_link = f'<p><a class="source-link" href="{BASE}reading-murakkab.html">原文深读：机制、原图与比较条件 →</a></p>' if p['id']=='murakkab' else ''
    area_ids=' '.join(dict.fromkeys(l['area_id'] for l in model()[1] if l['publication_id']==p['id']))
    current=period_kind(p) in ('本期首发','本期修订')
    result_label='版本变化' if p['kind']=='industry' else '结果与条件'
    brief=''.join(f'<dt>{label}</dt><dd>{e(p[field])}</dd>' for field,label in (
        ('result',result_label),('mechanism','关键机制'),('boundary','适用边界')))
    summary = '' if p['summary']==p['insight'] else f'<p class="literature-summary">{e(p["summary"])}</p>'
    lens = next(r for r in read('architecture-evidence-links.csv') if r['publication_id']==p['id'])
    impact = '' if all(lens[a]==p[b] for a,b in [('decision','challenge'),('impact','insight'),('boundary','boundary')]) else evidence_lens(p['id'])
    destination, label = ('current-agent-insight','看本月判断') if current else ('archive','查看洞察归档')
    return f'''<article class="literature-entry" id="publication-{p['id']}" data-update-areas="{area_ids}" data-update-current="{str(current).lower()}">
<div class="entry-line"><strong>{e(p['short'])} · {period_kind(p)}</strong><a class="publication-return" href="#{destination}">{label} ↑</a></div>
<h4>{e(p['headline'])}</h4>{evidence_meta(p)}{summary}
<dl class="literature-brief">{brief}</dl>{reference(p)}{deep_link}
<aside class="evidence-use"><strong>研究判断</strong><p>{e(p['insight'])}</p></aside>
<details class="literature-details"><summary>验证方案、关联路线与来源记录</summary>
<h5>要解决的问题</h5><p>{e(p['challenge'])}</p><h5>建议对照 · 尚待验证</h5><p>{e(p['experiment'])}</p>
{associations(p['id'])}{impact}{relevance(p['id'],skip_insight=p['insight'])}
<p class="literature-original">{external(p['url'],p['title'])}</p>
<p class="publication-origin">{origin(p['id'])}</p>{discovery_note(p['id'])}{review_note(p)}
<p class="coffee-analogy"><strong>教学示例</strong>　{e(p['coffee'])}</p></details></article>'''


def updates():
    pubs,_,_=model()
    academic=[p for p in pubs.values() if p['kind']=='academic']
    industry=[p for p in pubs.values() if p['kind']=='industry']
    news=[p for p in pubs.values() if p['kind']=='news']
    sort=lambda rows:sorted(rows,key=lambda p:p['revised'] or p['published'],reverse=True)
    current=[p for p in pubs.values() if period_kind(p) in ('本期首发','本期修订')]
    earlier=[p for p in academic if period_kind(p)=='历史补录']
    dated_industry=[p for p in industry if period_kind(p)=='历史补录']
    dated_news=[p for p in news if period_kind(p)=='历史补录']
    capabilities=[p for p in industry if period_kind(p)=='能力资料']
    groups=[('updates-new','本期发表与修订',current),('updates-recent','历史补录 · 学术论文',earlier),
            ('updates-industry','历史补录 · 产业进展',dated_industry),
            ('updates-news-history','历史补录 · 热点事件',dated_news),
            ('updates-ascend','能力资料 · 昇腾生态',[p for p in capabilities if p['ecosystem']=='昇腾生态']),
            ('updates-capabilities','能力资料 · 通用调度生态',[p for p in capabilities if p['ecosystem']!='昇腾生态'])]
    pending=[p for p in pubs.values() if period_kind(p)=='日期待核']
    if pending: groups.append(('updates-date-pending','日期待核 · 不计入本期事件',pending))
    groups=[(key,label,rows) for key,label,rows in groups if rows or key=='updates-new']
    tabs='<nav class="literature-jumps" aria-label="历史资料索引">'+''.join(f'<a href="#{key}" data-count-for="{key}">{label} · <span>{len(rows)}</span></a>' for key,label,rows in groups if key!='updates-new')+'</nav>'
    body=''
    for k,label,rows in groups:
        if k=='updates-new':
            blocks=[]
            for kind,title in [('academic','学术论文'),('industry','工程发布'),('news','热点资讯')]:
                records=sort([p for p in rows if p['kind']==kind])
                if not records: continue
                cards=''.join(entry(p) for p in records)
                blocks.append(f'<div id="updates-{kind}-current" data-update-kind><h3 class="current-kind-heading">{title} · <span data-update-count>{len(records)}</span> 项</h3>{cards}</div>')
            body+=f'<div id="{k}" class="literature-group" data-update-group><p data-update-group-empty hidden>此方向本期未收录新条目，可查看历史资料或切换方向。</p>{"".join(blocks)}</div>{tabs}'
        else:
            content=''.join(entry(p) for p in sort(rows))
            body+=f'<details id="{k}" class="literature-group history-group" data-update-group><summary><span>{label}</span><small data-update-count>{len(rows)} 项</small></summary><p class="history-reminder">历史资料和既有实现单独列出，不计入本期新增。</p>{content}</details>'
    filters='<div class="update-filter" id="update-filters"><label for="update-area">按研究方向筛选</label><select id="update-area"><option value="">全部方向</option>'+''.join(f'<option value="{a["id"]}">{e(a["title"])}</option>' for a in read('research-areas.csv'))+f'</select><button type="button" id="update-reset">显示全部</button><p id="update-filter-status" role="status">本期 {len(current)} 项 · 累计 {len(pubs)} 项（含历史和能力资料）</p></div>'
    return f'''<section id="updates"><p class="eyebrow">03 / 本期动态</p><h2>{int(START[5:7])} 月调度进展</h2>
{month_guide()}{weekly_digest()}{filters}
<details class="scope-index"><summary>指标与术语 · KV、prefill、decode、TTFT、JCT</summary><p>KV 缓存保存已计算的上下文。prefill 是处理输入，decode 是逐步生成输出。TTFT 衡量首个 token 的等待时间，JCT 衡量从任务到达到完成的全部时间。</p></details>{body}{evidence_index()}</section>'''


def topic_recent(area_id):
    pubs,links,_=model()
    ids=list(dict.fromkeys(l['publication_id'] for l in links if l['area_id']==area_id))
    blocks=[]
    for kind,title in [('industry','产业界：现有实现与适用边界'),('academic','学术界：新方法与实验依据'),('news','热点追溯：需求变化与业务约束')]:
        selected=sorted((pubs[k] for k in ids if pubs[k]['kind']==kind),key=lambda p:p['revised'] or p['published'],reverse=True)
        if not selected: continue
        current, previous=[], []
        for p in selected:
            recent=period_kind(p) in ('本期首发','本期修订')
            cards=current if recent else previous
            result=f'<p>{e(p["result"])}</p>' if recent else ''
            cards.append(f'''<article class="recent-paper" id="recent-{p['id']}"><h4>{e(p['short'])} · {e(p['headline'])}</h4>{evidence_meta(p)}{result}
{relevance(p['id'],area_id)}<p class="recent-boundary"><strong>适用边界</strong>　{e(p['boundary'])}</p>{reference(p)}
<a class="source-link" href="{BASE}#publication-{p['id']}">看机制与验证方案 →</a></article>''')
        past=f'<details class="recent-history"><summary>过往资料与既有能力 · {len(previous)} 项</summary>{"".join(previous)}</details>' if previous else ''
        blocks.append(f'<div class="recent-group"><h3>{title}</h3>{"".join(current)}{past}</div>')
    return f'<div id="recent-evidence" class="recent-evidence"><p class="note">{START} — {CUTOFF} · 先看本期证据，过往资料按类别展开。<a href="{BASE}#analysis-{area_id}">查看该方向的研究判断与验证方案 →</a></p>'+''.join(blocks)+'</div>'


def route_reading(route_id):
    pubs,links,_=model()
    selected=[l for l in links if l['route_id']==route_id]
    if not selected:
        return '<p class="note">本轮未收录该路线的近期直接证据，方法依据见下方经典原文。这是资料缺口，不代表方向没有进展。</p>'
    selected.sort(key=lambda l:pubs[l['publication_id']]['revised'] or pubs[l['publication_id']]['published'],reverse=True)
    return '<div class="route-reading"><strong>关联资料与证据用途</strong>'+''.join(
        f'<a href="#recent-{l["publication_id"]}">{e(pubs[l["publication_id"]]["short"])} · {e(l["role"])} →</a>' for l in selected)+'</div>'


def relevance(key,area_id=None,skip_insight=None):
    _,links,routes=model()
    groups={}
    for l in links:
        if l['publication_id']!=key or (area_id and l['area_id']!=area_id) or l['relevance']==skip_insight:
            continue
        groups.setdefault((l['relevance'],l['role']),[]).append(routes[l['route_id']]['title'])
    if not groups: return ''
    items=''.join(f'<li><b>{e("、".join(names))} / {e(role)}</b>　{e(text)}</li>' for (text,role),names in groups.items())
    return f'<div class="evidence-relevance"><strong>路线判断</strong><ul>{items}</ul></div>'


def source_directory():
    return directory()


def cite(p):
    basis = evidence_basis(p)
    return f'<a class="source-link" href="#publication-{p["id"]}">{e(p["short"])}<small>{e(basis or p["status"])}</small></a>'


def analysis():
    from research_depth import research_agenda
    pubs,_,routes=model()
    areas={r['id']:r for r in read('research-areas.csv')}
    records=read('analysis-recommendations.csv')
    cards=[]
    for i,r in enumerate(records,1):
        assert routes[r['route_id']]['area_id']==r['area_id']
        citations=''.join(cite(pubs[key]) for key in r['publication_ids'].split('|'))
        fields=''.join(f'<dt>{label}</dt><dd>{e(r[field])}</dd>' for label,field in [('核心判断','judgment'),('验证对象','verification_subject'),('最小对照实验','next_step')])
        conditions=''.join(f'<dt>{label}</dt><dd>{e(r[field])}</dd>' for label,field in [('成立条件','condition'),('适用边界','boundary')])+gate_fields(r['area_id'])
        cards.append(f'''<article id="analysis-{r['area_id']}" class="structured-advice"><p class="analysis-path">0{i} / <a href="{BASE}research-{r['area_id']}.html#route-{r['route_id']}">{e(areas[r['area_id']]['title'])} · {e(routes[r['route_id']]['title'])}</a></p><h3>{e(r['title'])}</h3><dl>{fields}</dl><details class="decision-conditions"><summary>适用条件与继续／停止标准</summary><dl>{conditions}</dl></details><div class="analysis-evidence"><strong>依据与对照</strong>{citations}</div></article>''')
    overview='<nav class="analysis-overview" aria-label="按研究方向阅读判断">'+''.join(f'<a href="#analysis-{r["area_id"]}">{e(areas[r["area_id"]]["short"])}<small>{e(r["title"])}</small></a>' for r in records)+'</nav>'
    return f'''<section id="analysis"><p class="eyebrow">04 / 分析结论</p><h2>{int(START[5:7])} 月调度洞察 · 从模型等待到任务完成</h2>{monthly_synthesis()}<div class="analysis-section-head"><h3>如何验证这三项判断</h3><p>先固定负载、质量要求和资源预算，每轮只改一个调度策略。下列验证方案尚待实测。</p></div>{overview}<div class="analysis-cards">{''.join(cards)}</div>{decision_changes()}<details class="source-policy"><summary>长期架构决策与候选课题</summary>{decision_review()}{research_agenda()}{portfolio()}</details><p class="note">共同验收以端到端任务有效吞吐为主，达标完成率为护栏，容量拒绝、超时、预算与质量损失纳入统计。各条证据均保留原始日期。</p><div class="reading-next"><a href="#updates">回看本期事实与原文 →</a><a href="#archive">查看研究积累与归档状态 →</a></div></section>'''
