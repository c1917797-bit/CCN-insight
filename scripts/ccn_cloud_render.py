"""Build the searchable machine-sourced annex, separate from reviewed conclusions."""
from collections import Counter
import html
import math
import json
from pathlib import Path
from urllib.parse import urlencode
from ccn_cloud_month import EVENTS, LANES, TAGS, TOPICS, validate
from ccn_inference_review import projection

BASE='/business_insight/cloud_core/'
CSS="""
:root{color-scheme:light;--text:#142f42;--soft:#516a7b;--green:#00695f;--border:#d9e3ea}
*{box-sizing:border-box}body{margin:0;background:#f4f7f9;font:16px/1.7 system-ui,"Microsoft YaHei",sans-serif;color:var(--text);overflow-wrap:anywhere}
main,nav{max-width:1160px;margin:auto;padding:20px 4%}nav,aside,.filters{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav a:first-child{margin-right:auto;font-size:18px;font-weight:750}a{color:var(--green);text-decoration:none}a:hover{text-decoration:underline}
header{background:linear-gradient(115deg,#112c44,#005b5c);color:white;padding:28px 4%;border-radius:16px}header b{font-size:14px;color:#95efe0}
h1,h2,h3{line-height:1.35;letter-spacing:-.02em}h1{font-size:clamp(24px,4vw,36px);margin:10px 0}h2{font-size:23px;margin:28px 0 12px}
h3{margin:8px 0}p{margin:9px 0}header p{max-width:54em}small,summary,.meta{font-size:14px;color:var(--soft)}
article,section,details,aside a{background:white;border:1px solid var(--border);border-radius:12px;padding:17px}
aside{margin:14px 0;gap:8px}aside a{font-size:14px;padding:5px 13px}aside .active,aside a:hover{color:white;background:var(--green)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(345px,100%),1fr));gap:12px}
.ai-focus{border-left:5px solid var(--green);background:#effaf8;margin:15px 0}
.ai-focus h2{margin:0 0 8px}.ai-focus aside{padding:0;margin-bottom:0}
.algorithm-index>details{border:none;border-top:1px solid var(--border);border-radius:0;padding:12px 0;overflow-wrap:anywhere}
.algorithm-index h2{margin-top:0}.algorithm-index h3{margin-top:17px;font-size:16px}
.algorithm-index pre,.algorithm-index .formula{white-space:pre-wrap;overflow-wrap:anywhere;border-radius:8px;padding:13px;font:15px/1.85 Consolas,"Microsoft YaHei",monospace;color:#e4f6fb;background:#122e41}
.algorithm-index .formula{font:17px/1.9 "Cambria Math","Segoe UI Symbol",sans-serif;background:#f1f6fc;color:#153a50}
article b,section b{color:var(--green)}blockquote{margin:10px 0;padding:6px 12px;border-left:3px solid #65bbb5;background:#f0f7f7;font-size:14px}
.filters>*{border:1px solid #adc1cb;min-height:44px;background:white;border-radius:8px;padding:9px;font:inherit;color:var(--text);min-width:0}
input{flex:1 1 270px}button{cursor:pointer}ol,ul{list-style:none;padding:0;margin:6px 0}li{padding:10px 0;border-top:1px solid var(--border)}
li a{display:block;font-weight:620}li[hidden],button[hidden]{display:none}summary{cursor:pointer;font-weight:700;color:var(--green)}
details{margin-top:15px}details summary~div{padding:10px 0;border-top:1px solid var(--border)}details p{color:var(--soft);font-size:14px}
footer{padding:24px 0;color:var(--soft)}#more{background:var(--green);color:white;border:0;border-radius:8px;padding:10px 18px;font:inherit}
@media(max-width:620px){main{padding-top:2px}.filters{gap:7px}.filters select{max-width:100%;flex:auto;font-size:14px}nav{font-size:14px;gap:9px}article,section,details{padding:13px}}
"""
JS="""
const q=document.querySelector('#q'),area=document.querySelector('#area'),type=document.querySelector('#type'),tag=document.querySelector('#tag'),more=document.querySelector('#more');
const rows=Array.from(document.querySelectorAll('#hits li'),li=>[li,li.textContent.toLowerCase()]);let limit=32;
function draw(){
 const words=q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);let n=0;
 for(const [li,s] of rows){
  const show=(!area.value||li.dataset.areas.split(' ').includes(area.value))&&(!type.value||li.dataset.type===type.value)&&(!tag.value||li.dataset.tag===tag.value)&&words.every(w=>s.includes(w));
  if(show)n++;li.hidden=!show||n>limit;
 }
 document.querySelector('#status').textContent='共 '+n+' 条 · 显示 '+Math.min(limit,n)+' 条';
 more.hidden=n<=limit;
}
for(const input of [q,area,type,tag])input.addEventListener('input',()=>{limit=32;draw()});
function route(){
 const lane=location.hash.slice(1);
 if(['reviewed','audit'].includes(lane)){
  const detail=document.getElementById(lane);if(detail)detail.open=true;
 }
 if([...area.options].some(o=>o.value===lane)){
   area.value=lane;type.value=tag.value=q.value='';limit=32;draw();
   if(lane)document.querySelector('#catalog').scrollIntoView();
 }
}
document.querySelector('#reset').onclick=()=>{area.value=type.value=tag.value=q.value='';history.replaceState(null,'',location.pathname);limit=32;draw()};
more.onclick=()=>{limit+=40;draw()};
window.addEventListener('hashchange',route);draw();route();
"""

def esc(value):
    return html.escape(str(value),quote=True)

def source(r):
    return f'<a href="{esc(r["url"])}" rel="noopener noreferrer" target="_blank">{esc(r["title"])} ↗</a>'

def select(key,name,opts):
    return '<select aria-label="'+name+'" id="'+key+'"><option value="">'+name+'</option>'+''.join(
        f'<option value="{esc(k)}">{esc(v)}</option>' for k,v in opts.items())+'</select>'

def reviewed_index(root):
    """Track the reviewed revision separately, even if a newer preprint exists."""
    catalog={}
    source=root/'data/compression/tables/ic_monthly_scopes/rows.jsonl'
    for line in source.read_text(encoding='utf8').splitlines():
        scope=json.loads(line)
        if scope.get('deleted') or not scope['row'].get('digest_json'):
            continue
        digest=json.loads(scope['row']['digest_json'])
        guide=digest.get('training_free')
        if not guide:
            continue
        for study in guide['entries']:
            if not study.get('paper'):
                continue
            number=study['paper'].split('v')[0]
            link=BASE+'index.html?'+urlencode({'month':digest['period_id'],'scope':digest['scope_id'],'study':study['id']})+'#view-updates'
            catalog.setdefault(number,[]).append((guide['reviewed'],link,study))
    return catalog

def decision_examples(root,review):
    """Keep authored comparisons attached to exactly one verified PDF revision."""
    path=root/'data/compression/cloud-review-notes'/(review['period']+'-decisions.json')
    if not path.is_file():return []
    current={x['paper']:x for x in review['items'] if x['level']=='fulltext'}
    chosen=[]
    seen=set()
    for row in json.loads(path.read_text('utf8')):
        if row['paper'] in seen:raise ValueError('Duplicate comparison')
        seen.add(row['paper'])
        paper=current.get(row['paper'])
        if not paper:continue  # a revision must be rechecked before it can inherit a conclusion
        for key in ('name','label','question','claim','setup','base','variant','exception','test'):
            if not isinstance(row[key],str) or not row[key].strip() or len(row[key])>250:
                raise ValueError('Missing comparison condition')
        if row['base']==row['variant'] or len(row['pairs'])!=2:
            raise ValueError('Invalid comparison baseline')
        for label,unit,a,b,direction,page in row['pairs']:
            if (not label or unit not in ('ms','s','PPL','分','%','×','GB','MB','tokens/s')
                or direction not in ('up','down') or type(page)!=int or not 1<=page<=paper['pages']
                or not all(type(v) in (float,int) and math.isfinite(v) and v>=0 for v in (a,b))
                or (unit=='%' and max(a,b)>100)):
                raise ValueError('Invalid comparison pair or page')
        chosen.append(row)
    return chosen

def review_data(root,d,catalog,issues=None):
    from ccn_fulltext import project
    from ccn_study import synthesize
    path=root/'data/compression/cloud-review-notes'/(d['period']+'.json')
    notes=json.loads(path.read_text('utf8')) if path.exists() else {}
    review=projection(d,catalog,notes)
    ledger=project(root,d,catalog,review,notes)
    synthesize(root,review)
    decisions=decision_examples(root,review)
    if decisions:review['decisions']=decisions
    if issues is not None and ledger['rows']:
        (issues/review['deep']['ledger']).write_text(json.dumps(ledger,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    if review['items'] or review.get('deep'):
        table=root/'data/compression/tables/ic_compression_topics/rows.jsonl'
        topics=[v['row'] for v in map(json.loads,table.read_text('utf8').splitlines()) if not v.get('deleted')]
        review['topic_names']={t['compression_topic_id']:t['title_zh'] for t in topics}
        for item in review['items']:
            if not all(review['topic_names'].get(k) for k in item['topics']):
                raise ValueError('Missing review topic title')
    return review

def review_topic(month,item,topic):
    query=urlencode({'topic':topic,'reviewMonth':month,'reviewPaper':item['id']})
    return BASE+'topic.html?'+query+'#topic-monthly-review'

def recheck_index(month,items):
    rows=[r for r in items if r.get('recheck')]
    if not rows:return ''
    labels={'direct':'直接使用','calibration':'校准或调参','gradient':'涉及梯度',
            'trained':'需要训练','unknown':'训练依赖待核'}
    chosen=[r for r in rows if r.get('focus')]
    out=[f'<section id="rechecks" class="algorithm-index"><h2>逐篇复核 · {len(rows)} 篇</h2>',
         '<p>逐篇核对训练环节和可复用的计算步骤。校准、梯度打分和辅助模块训练单独标明。展开可查原文和专题。</p>']
    for title,subset in [('补齐算法详解',chosen),('未入选原因',[r for r in rows if not r.get('focus')])]:
        if not subset:continue
        out.append(f'<details><summary>{title} · {len(subset)} 篇</summary>')
        for r in sorted(subset,key=lambda r:(list(labels).index(r['prep']),r['paper'])):
            target=review_topic(month,r,r['topics'][0])
            if r.get('focus'):target=target.replace('#topic-monthly-review','&algorithm=1#topic-monthly-review')
            key=esc(r['paper'])
            role=' · 量化评测' if r['recheck']['kind']=='evaluation' else ''
            out.append(f'<article data-recheck="{key}"><a href="{esc(target)}"><b>{esc(r["name"])} ↗</b></a>'
                       f' · {labels[r["prep"]]}{role}<p>{esc(r["judgment"])}</p><small>{key}　</small>')
            for p in r['recheck']['pages']:
                out.append(f'<a href="https://arxiv.org/pdf/{key}#page={p}">PDF p.{p} ↗</a> ')
            out.append('</article>')
        out.append('</details>')
    return ''.join(out)+'</section>'


def review_queue(month,items):
    """Keep waiting or declined editions visible, independently of curated notes."""
    backlog=[r for r in items if r.get('study_status',{}).get('detail') and not r.get('recheck')]
    if not backlog:
        return ''
    out=['<section id="review-queue" class="algorithm-index"><h2>精读进度与对照论文</h2>']
    for label,states in [('等待独立复核',('waiting',)),('待补证',('retry','legacy')),('有训练成本的对照',('reference',))]:
        group=[r for r in backlog if r['study_status']['state'] in states]
        if not group:continue
        out.append(f'<details><summary>{label} · {len(group)} 篇</summary>')
        for r in group:
            status=r['study_status']
            target=review_topic(month,r,r['topics'][0])
            out.append(f'<article data-study-status="{esc(r["paper"])}"><a href="{esc(target)}">{esc(r["title"])}</a>'
                       f'<p>{esc(status["detail"])}</p>')
            if status.get('next'):
                out.append(f'<small>{status["next"]} 起可重试（UTC）</small>')
            if status.get('page'):
                out.append(f'<a href="https://arxiv.org/pdf/{esc(r["paper"])}#page={status["page"]}">训练依据 · 第 {status["page"]} 页</a>')
            out.append('</article>')
        out.append('</details>')
    return ''.join(out)+'</section>'


def algorithm_index(month,items,names=None):
    """Same version-pinned data as the interactive monthly and topic readers."""
    focused=[r for r in items if r.get('focus')]
    if not focused:
        return ''
    out=[f'<section class="algorithm-index" id="algorithms"><h2>重点论文算法详解 · {len(focused)} 篇</h2>',
         '<p class="meta">公式标出来源。伪代码和复杂度按所列条件整理，创新点是建议验证的问题。点击论文名展开。</p>']
    for row in focused:
        note=row['focus']['algorithm']
        origin='据原文等价改写' if note['basis']=='source' else '本站推导 · 核心步骤'
        version=esc(row['paper'])
        targets=[review_topic(month,row,t).replace('#topic-monthly-review','&algorithm=1#topic-monthly-review')
                 for t in row['topics']]
        label=' · 量化评测' if row.get('recheck',{}).get('kind')=='evaluation' else ''
        out.extend([f'<details data-algorithm="{version}"><summary>{esc(row["name"])}{label} · {version}</summary>',
                    f'<p class="meta">{esc(row["focus"]["setup"])}</p><p><b>{esc(row["focus"]["finding"])}</b></p>',
                    f'<p>{esc(row["focus"]["boundary"])}</p>',
                    f'<h3>核心算法原理</h3><p>{esc(note["principle"])}</p>',
                    f'<h3>数学公式 · {origin}</h3><div class="formula">{esc(note["formula"])}</div>',
                    f'<p>{esc(note["symbols"])}</p><small>{esc(note["locator"])}</small> '])
        for p in note['pages']:
            out.append(f'<a href="https://arxiv.org/pdf/{version}#page={p}">PDF p.{p} ↗</a> ')
        code='\n'.join(f'{i:02}  {line}' for i,line in enumerate(note['pseudocode'],1))
        out.extend([f'<h3>伪代码</h3><pre>{esc(code)}</pre>',
                    f'<h3>复杂度分析 · 本站推导</h3><p>{esc(note["complexity"])}</p>',
                    f'<h3>可借鉴的创新点</h3><p>{esc(note["idea"])}</p>',
                    '　'.join(f'<a href="{esc(link)}">{esc((names or {}).get(t,t))} · 实验与原文</a>'
                             for t,link in zip(row['topics'],targets))+'</details>'])
    return ''.join(out)+'</section>'


def render(d,months,catalog=None,review_data=None):
    month=d['period']
    rows=d['rows']
    checks=d['checks']
    current=[r for r in rows if 'last_seen' not in r]
    cross={}
    for r in rows:
        versions=(catalog or {}).get(r['id'],[])
        if versions:
            cross[r['id']]=max(versions,key=lambda v:(v[2]['paper']==r['id']+r['version'],v[0]))
    events=Counter(r['event'] for r in current)
    reviews=review_data or projection(d,catalog or {})
    by_id={item['id']:item for item in reviews['items']}
    highlights=[r for r in current if r.get('analysis') and r['id'] not in by_id]
    incomplete=sum(c['status']!='ok' for c in checks)
    title=month+' · 推理压缩与 AI Infra 追踪'
    out=[f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body>',
         f'<nav><a href="/">极智 · CCN</a><a href="{BASE}#view-updates">审阅版洞察</a><a href="{BASE}#view-library">技术专题</a><a href="#audit">来源核查</a></nav>',
         f'<main><header><b>月度追踪 · 自动初筛</b><h1>{title}</h1>',
         f'<p>UTC 事件窗口 {month}-01 至 {d["cutoff"]}，检索于 {d["checked"]}。按论文首投、往期修订、框架发行与行业动态分列。</p>',
         f'<p>本次命中 {events["first"]} 篇首投、{events["revision"]} 篇修订、{events["release"]} 项发布、{events["news"]} 条资讯。下方保留原始出处，自动筛选不能证明免训练条件或实测收益。</p></header>',
         '<aside aria-label="历史月份">'+''.join(f'<a href="{m}.html" class="{"active" if m==month else ""}">{m}</a>' for m in months)+'</aside>']
    if reviews.get('deep'):
        deep=reviews['deep']
        progress=(f'对照阅读 {deep.get("references",0)} 篇，等待精读或补证 {deep.get("awaiting_focus",0)} 篇。'
                  if 'awaiting_focus' in deep else '')
        out.append(f'<section class="ai-focus"><h2>推理压缩 · 逐篇全文研读</h2>'
                   f'<p>全文筛读 {deep["scanned"]} / {deep["total"]} 篇，证据通过 {deep["complete"]} 篇，其中重点精读 {deep["focused"]} 篇。{progress}</p>'
                   f'<p>未开始 {deep["queued"]}，待复核或续读 {deep["pending"]}，全文不可用 {deep["unavailable"]}，范围外 {deep["excluded"]}。已完成筛读的论文可能仍在等待证据核对。</p>'
                   f'<a href="{BASE}index.html?reviewMonth={month}#view-updates">查看本期判断与验证方案 →</a></section>')
    if reviews.get('synthesis'):
        full={entry['paper']:entry for entry in reviews['items'] if entry.get('focus')}
        out.append('<section><h2>跨论文判断</h2>')
        for case in reviews['synthesis']:
            label='待验证的对照建议' if case['kind']=='automatic' else '对照分析'
            out.append(f'<details><summary>{label} · {esc(case["question"])}</summary>'
                       f'<p><b>{esc(case["judgment"])}</b></p><p>{esc(case["condition"])}</p>')
            for ref in case['sources']:
                item=full[ref['paper']]
                link=review_topic(month,item,case['topic'])
                out.append(f'<p><a href="{esc(link)}">{esc(item["name"])}</a> · {esc(ref["note"])} '
                           f'<a href="https://arxiv.org/pdf/{esc(item["paper"])}#page={ref["page"]}">原文第 {ref["page"]} 页 ↗</a></p>')
                page=item['focus']['method_page']
                out.append(f'<details><summary>{esc(item["name"])} · 核心算法</summary><p>{esc(item["method"])} '
                           f'<a href="https://arxiv.org/pdf/{esc(item["paper"])}#page={page}">方法第 {page} 页 ↗</a></p></details>')
            out.append(f'<p><b>建议验证</b>　{esc(case["test"])}</p><p><b>何时改判</b>　{esc(case["revise"])}</p></details>')
        out.append('</section>')
    out.append(recheck_index(month,reviews['items']))
    out.append(algorithm_index(month,reviews['items'],reviews.get('topic_names')))
    out.append(review_queue(month,reviews['items']))
    if by_id:
        topics={}
        for item in by_id.values():
            for topic in item['topics']:
                topics.setdefault(topic,item)
        lead=next(iter(by_id.values()))
        out.append(f'<section class="ai-focus"><h2>推理压缩 · AI 复核重点</h2>'
                   f'<p><b>{esc(lead["name"])}</b>　{esc(lead["judgment"])}</p>'
                   f'<p class="meta">覆盖 {len(by_id)} 篇论文、{len(topics)} 个专题。全文、摘要及选段分开标注。实验数据取自作者。</p>'
                   f'<aside><a class="active" href="{BASE}index.html?reviewMonth={month}#view-updates">查看本期判断与验证方案 →</a>')
        for topic,item in topics.items():
            name=reviews.get('topic_names',{}).get(topic,LANES[TOPICS[topic]][0])
            out.append(f'<a href="{esc(review_topic(month,item,topic))}">{esc(name)} →</a>')
        out.append('</aside>')
        indexed={r['id'] for r in rows}
        historical=[item for i,item in by_id.items() if i not in indexed]
        if historical:
            out.append('<details><summary>从原月刊补入的研读记录</summary>')
            for item in historical:
                link=review_topic(month,item,item['topics'][0])
                out.append(f'<p><a href="{esc(link)}">{esc(item["title"])} · {esc(item["paper"])} →</a></p>')
            out.append('</details>')
        out.append('</section>')
    if cross:
        out.append(f'<aside><a href="#reviewed">专题对照 · {len(cross)} 篇</a><a href="#catalog">检索全部线索</a></aside>')
        out.append('<details id="reviewed"><summary>已核对的专题与实验条件</summary><p>按论文编号关联历次核对记录。链接标明所读版本。遇到新修订时，应重新对照实验条件。</p>')
        for day,url,item in cross.values():
            out.append(f'<div><a href="{esc(url)}"><b>{esc(item["name"])}</b> · {esc(item["metric"])} →</a><p>{esc(item["setup"])} · {esc(item["paper"])} · {esc(day)} 核对</p></div>')
        out.append('</details>')
    picks=[]
    for lane in ('vision','linear','kv','quant','sparse'):
        selected=next((r for r in sorted(current,key=lambda x:x['date'],reverse=True)
                       if r['lanes'][0]==lane and r['id'] in cross
                       and cross[r['id']][2]['paper']==r['id']+r['version']
                       and cross[r['id']][2].get('track') in ('vision','text')),None)
        if selected:
            picks.append(selected)
        if len(picks)==3:
            break
    if picks:
        out.append('<h2>值得复查的免训练方法</h2><p class="meta">关联同一版本的专题记录。以下数据来自原作者，尚未在本站复现。</p><div class="grid">')
        for r in picks:
            day,url,item=cross[r['id']]
            out.append(f'<article><small>{esc(item["tag"])} · {esc(item["name"])} · {r["date"]}</small><h3>{esc(item["question"])}</h3><p><b>{esc(item["metric"])}</b></p><p>{esc(item["setup"])}</p><p>{esc(item["caveat"])}</p><a href="{esc(url)}">看原表与验证方案 →</a></article>')
        out.append('</div>')
    if highlights:
        out.append(f'<details><summary>原文摘读 · {len(highlights)} 条待核查线索</summary><p class="meta">按方向抽样。以下为匹配的原文片段，可能只涉及背景或对照方法。中文提示仅用于核查。</p><div class="grid">')
        for r in highlights:
            a=r['analysis']
            where={'section':'模型选读 · 正文','abstract':'模型选读 · 摘要','keyword':'关键词定位 · 摘要'}[a['level']]
            out.append(f'<article><small>{LANES[r["lanes"][0]][0]} · {where} · {r["date"]}</small><h3>{source(r)}</h3><p>{esc(a["method"])}</p><blockquote>… {esc(a["evidence"])} …</blockquote><p><b>待核实　</b>{esc(a["limit"])}</p></article>')
        out.append('</div></details>')
    elif not by_id:
        out.append('<p>本次没有通过校验的自动摘读。以下为题录、原始链接与建议验证的问题。</p>')
    out.append('<h2>各方向有哪些新线索</h2><p class="meta">每条按主要方向计数。点进目录可交叉检索，数量多不代表收益更高。</p><div class="grid">')
    for key,(name,plan) in LANES.items():
        subset=[r for r in current if r['lanes'][0]==key]
        if not subset:
            continue
        lead=next((r for r in subset if r['event']=='first'),subset[0])
        counts=Counter(r['event'] for r in subset)
        stats=' · '.join(f'{EVENTS[k]} {counts[k]}' for k in EVENTS if counts[k])
        out.append(f'<article><h3><a href="#{key}">{name} →</a></h3><small>{stats}</small><p>{source(lead)}</p><p><b>怎么验证　</b>{plan}</p></article>')
    out.append('</div><h2 id="catalog">本月线索目录</h2><section><div class="filters"><input type="search" id="q" placeholder="查论文编号、方法、框架或版本" aria-label="查论文编号、方法、框架或版本">')
    out.extend([select('area','全部方向',{k:v[0] for k,v in LANES.items()}),select('type','全部事件',EVENTS),select('tag','训练条件',TAGS),
                '<button type="button" id="reset">重置</button></div><p id="status" role="status"></p><ol id="hits">'])
    for i,r in enumerate(rows):
        tag=TAGS[r['tag']] if r['kind']=='paper' else ''
        extra=' · 本轮未重获，留档于 '+esc(r['last_seen']) if r.get('last_seen') else ''
        ident=r['id'] if r['kind']=='paper' else ''
        meta=' · '.join(esc(s) for s in [r['date'],EVENTS[r['event']],r['source'],ident+r['version'],tag] if s)
        review=''
        if r['id'] in by_id:
            item=by_id[r['id']]
            link=review_topic(month,item,item['topics'][0])
            review=f'<a href="{esc(link)}">本期 AI 复核 · {esc(item["paper"])} →</a>'
        if r['id'] in cross:
            day,url,item=cross[r['id']]
            review+=f'<a href="{esc(url)}">专题 · {esc(item["name"])} · 查看实验与限制（{esc(item["paper"])}）→</a>'
        out.append(f'<li data-areas="{" ".join(r["lanes"])}" data-type="{r["event"]}" data-tag="{r["tag"]}"><small>{meta}{extra}</small>{source(r)}{review}</li>')
    out.append('</ol><button id="more" type="button">再看 40 条</button></section>')
    out.append(f'<details id="audit"><summary>来源核查 · {len(checks)} 个检索入口，{incomplete} 个不完整或失败</summary><p>使用 arXiv 多学科标题检索、Hugging Face 每日推荐、项目发行记录和公开订阅。先按编号去重，再按题名和摘要中的技术词筛选，优先保留直接涉及压缩、免训练与实测的信号。推荐日不代替论文日期。下列数量均为主题筛选前的记录，各入口可能重叠。订阅窗口、延迟收录和检索词都会造成遗漏。</p>')
    for c in checks:
        status={'ok':'已查询','failed':'未取到','partial':'部分覆盖'}[c['status']]
        out.append(f'<div><a href="{esc(c["url"])}" rel="noopener noreferrer" target="_blank">{esc(c["source"])} ↗</a> · {status} · {c["count"]} 条<p>{esc(c["note"])}</p></div>')
    out.append(f'</details><footer><a href="{BASE}#view-reports">返回审阅版洞察归档 →</a></footer></main><script>{JS}</script></body></html>')
    return ''.join(out)

def export_cloud(root,dist,issues):
    months=[]
    review_months=[]
    source=root/'data/compression/cloud-monthly'
    for p in sorted(source.glob('*.json'), reverse=True):
        d=json.loads(p.read_text('utf8'))
        validate(d)
        if p.stem!=d['period']:
            raise ValueError('Mismatched monthly report')
        months.append(p.stem)
    if not months:
        (issues/'cloud-index.json').write_text('{"months":[],"review_months":[]}',encoding='utf8')
        return
    folder=dist/'monthly'
    folder.mkdir(exist_ok=True)
    catalog=reviewed_index(root)
    for m in months:
        d=json.loads((source/(m+'.json')).read_text('utf8'))
        reviews=review_data(root,d,catalog,issues)
        if reviews['items'] or reviews.get('deep'):
            review_months.append(m)
            (issues/f'ai-review-{m}.json').write_text(json.dumps(reviews,ensure_ascii=False),encoding='utf8')
        page=render(d,months,catalog,reviews)
        (folder/(m+'.html')).write_text(page,encoding='utf8')
        if m==months[0]:
            (folder/'index.html').write_text(page,encoding='utf8')
    (issues/'cloud-index.json').write_text(json.dumps({'months':months,'topics':TOPICS,'review_months':review_months}),encoding='utf8')
    for path,marker,link in [
        (dist/'index.html','<a class="secondary" href="/business_insight/cloud_core/index.html?',f'<a class="secondary" href="/monthly/">{months[0]} 月度追踪</a>'),
        (dist/'ai-infra/index.html','<a href="methods.html">研究方法</a>','<a href="/monthly/">月度追踪</a>')]:
        s=path.read_text('utf8')
        if marker in s and link not in s:
            path.write_text(s.replace(marker,link+marker,1),encoding='utf8')
