"""Project a local monthly overview from maintained, attributed research."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import shutil

LABELS = {'pending': '待核查', 'partial': '部分核查', 'reviewed': '已核查所列材料', 'canonical': '查看既有专题'}

def latest_compression_link(scopes):
    """Resolve the current entry at build time. Dated archive links stay pinned."""
    reviewed = [s for s in scopes if s['status']=='reviewed_sample' and s.get('digest_json')]
    if not reviewed:
        raise ValueError('No reviewed compression issue')
    newest = max(reviewed, key=lambda s: (s['period_id'], s['window_end'], s['collected_at'], s.get('position', 0)))
    month, scope = newest['period_id'], newest['scope_id']
    if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month) or not re.fullmatch('ic-'+month+'-reviewed-[a-zA-Z0-9-]+', scope):
        raise ValueError('Invalid reviewed compression issue')
    for path in sorted((Path(__file__).parent/'data/compression/cloud-monthly').glob('????-??.json'), reverse=True):
        if path.stem<=month:
            break
        issue=json.loads(path.read_text(encoding='utf8'))
        if issue['period']==path.stem and any(r.get('ai_review') and not r.get('last_seen') for r in issue['rows']):
            return (f'{int(path.stem[-2:])} 月推理压缩洞察',
                    f'/business_insight/cloud_core/index.html?reviewMonth={path.stem}#view-updates')
    return (f'{int(month[-2:])} 月推理压缩洞察',
            f'/business_insight/cloud_core/index.html?month={month}&scope={scope}#view-home')

def report_links(data):
    """The compression and agent calendars can advance independently."""
    from compression_store import rows
    result = (latest_compression_link(rows('ic_monthly_scopes')),)
    if data['month'] == '2026-12':
        result += (('12 月 Agent 调度洞察', '/business_insight/cloud_core/agent_orchestration/#analysis'),)
    return result

def safe_href(value):
    parsed = urlsplit(value)
    if parsed.scheme not in ('', 'https') or parsed.netloc and parsed.scheme != 'https':
        raise ValueError('Invalid monthly link: '+value)
    if not parsed.scheme and (value.startswith('//') or value.startswith('\\')):
        raise ValueError('Invalid local monthly link: '+value)
    return escape(value, quote=True)

def render_event(row):
    required = ('title','date','kind','mechanism','result','boundary','judgment','source_url','source_locator','route_url')
    for key in required:
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError('Monthly evidence requires '+key)
    if not row['source_url'].startswith('https://'):
        raise ValueError('Monthly evidence needs a primary source URL')
    fields = [('关键技术','mechanism'),('原始结果与条件','result'),('适用边界','boundary'),('研究判断','judgment')]
    facts = ''.join('<div><h5>'+label+'</h5><p>'+escape(row[key])+'</p></div>' for label,key in fields)
    return ('<article class="im-event"><div class="im-event-meta"><span>'+escape(row['date'])+'</span><span>'+escape(row['kind'])+'</span></div>'
            '<h4>'+escape(row['title'])+'</h4><div class="im-event-grid">'+facts+'</div><div class="im-links">'
            '<a href="'+safe_href(row['source_url'])+'" target="_blank" rel="noopener noreferrer">原始资料</a>'
            '<a href="'+safe_href(row['route_url'])+'">关联专题</a></div><p class="im-source-scope">核对范围：'+escape(row['source_locator'])+'</p></article>')

def subtopic_anchor(domain_id, subtopic_id):
    if not re.fullmatch(r'[a-z0-9-]+', subtopic_id):
        raise ValueError('Invalid subtopic ID')
    return 'topic-'+domain_id+'-'+subtopic_id

def render_subtopic(row, domain_id):
    status = row['status']
    if status not in LABELS:
        raise ValueError('Unknown monthly coverage status: '+status)
    if status == 'canonical' and row.get('events'):
        raise ValueError('Canonical compression/operator evidence stays at its original source')
    entries = ''.join(render_event(item) for item in row.get('events', []))
    return ('<article class="im-subtopic" id="'+subtopic_anchor(domain_id, row['id'])+'"><header><div><span class="im-status im-status--'+status+'">'+LABELS[status]+'</span>'
            '<h3>'+escape(row['title'])+'</h3></div><a href="'+safe_href(row['topic_url'])+'">进入原专题</a></header>'
            '<p>'+escape(row['coverage_note'])+'</p>'+entries+'</article>')

def render_summary_section(data, key, heading, valid_anchors):
    rows = data.get(key, [])
    if not isinstance(rows, list):
        raise ValueError(key+' must be a list')
    if not rows:
        return ''
    items = []
    for row in rows:
        if not isinstance(row, dict) or any(not isinstance(row.get(field), str) or not row[field].strip() for field in ('label', 'body', 'href')):
            raise ValueError(key+' entries require label, body and href')
        if row['href'] not in valid_anchors:
            raise ValueError(key+' entries must link to a known domain anchor')
        items.append('<li><a href="'+safe_href(row['href'])+'">'+escape(row['label'])+'</a><p>'+escape(row['body'])+'</p></li>')
    return '<section class="im-summary" aria-labelledby="'+key+'-title"><h2 id="'+key+'-title">'+heading+'</h2><ol>'+''.join(items)+'</ol></section>'

def render_page(data):
    if data.get('schema_version') != 1 or data.get('review_status') not in ('local_draft','month_to_date'):
        raise ValueError('Unknown monthly review schema or status')
    if data['review_status']=='month_to_date' and not data['reviewed_at'].startswith(data['month']+'-'):
        raise ValueError('Invalid month-to-date window')
    domains = data.get('domains', [])
    if {row['id'] for row in domains} != {'evaluation','hardware','compression','iteration','operators','scheduling'} or len(domains) != 6:
        raise ValueError('Expected exactly six confirmed AI Infra domains')
    if any(not re.fullmatch(r'[a-z0-9-]+',row['id']) for row in domains):
        raise ValueError('Invalid domain ID')
    valid_anchors = {'#domain-'+row['id'] for row in domains}
    summary = (render_summary_section(data, 'takeaways', '本期综合判断', valid_anchors)
               + render_summary_section(data, 'priorities', '优先验证', valid_anchors))
    nav = ''.join('<a href="#domain-'+escape(row['id'],quote=True)+'">'+escape(row['title'])+'</a>' for row in domains)
    groups = ''
    for row in domains:
        children = row.get('subtopics', [])
        ids = [item['id'] for item in children]
        if not children or len(ids) != len(set(ids)):
            raise ValueError('Each domain needs uniquely identified subtopics')
        status = row['status']
        if status not in LABELS:
            raise ValueError('Unknown monthly domain status: '+status)
        action = '阅读推理压缩月报' if row['id']=='compression' and row['topic_url'].endswith('#view-home') else '查看方向专题'
        groups += ('<section class="im-domain" id="domain-'+escape(row['id'],quote=True)+'"><header><div>'
                   '<span class="im-status im-status--'+status+'">'+LABELS[status]+'</span><h2>'+escape(row['title'])+'</h2>'
                   '<p>'+escape(row['intro'])+'</p></div><a href="'+safe_href(row['topic_url'])+'">'+action+'</a></header>'
                   '<div class="im-subtopics">'+''.join(render_subtopic(item, row['id']) for item in children)+'</div></section>')
    number=int(data['month'][5:])
    year=data['month'][:4]
    previous='<a href="november-2026.html">11 月历史洞察</a>' if data['month']=='2026-12' else '<a href="december-2026.html">12 月最新洞察</a>'
    audit_href=data.get('source_review_url','source-audit-20261124.html')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>AI Infra {number}月洞察</title>'
            '<link rel="stylesheet" href="infra-monthly.css"></head><body class="im-page">'
            '<a class="im-skip" href="#main">跳到正文</a><header class="im-header"><a href="/ai-infra/">极智 · AI Infra</a>'
            f'<span>{year} 年 {number} 月</span>{previous}<a href="/ai-infra/">返回技术地图</a></header><main id="main">'
            f'<div class="im-hero"><span class="im-eyebrow">AI INFRA / MONTHLY REVIEW</span><h1>{number}月 AI Infra 洞察</h1>'
            '<p>'+escape(data['scope'])+'</p><div class="im-meta"><span>研究月份 '+escape(data['month'])+'</span>'
            '<span>核对日期 '+escape(data['reviewed_at'])+'</span><span>专题研究与本期进展</span></div></div>'
            +summary+'<div class="im-guide"><strong>按研究方向查看</strong><p>按专题查看核对范围和原始证据。<a href="'+safe_href(audit_href)+'">查看来源核查台账</a></p>'
            '<nav aria-label="按方向跳转">'+nav+'</nav></div>'+groups+'</main>'
            '<footer>本页是研究审阅稿。公开材料、研究判断与设备实测应分别核验。</footer></body></html>')

def build(root):
    root=Path(root)
    target=root/'dist/ai-infra'
    issues=[]
    for stem, page in [('november_2026','november-2026'),('december_2026','december-2026')]:
        path=root/'research/ai-infra'/(stem+'.json')
        if not path.exists():
            continue
        data=json.loads(path.read_text(encoding='utf-8'))
        if any(not entry['date'].startswith(data['month']) or entry['date']>data['reviewed_at']
               for g in data['domains'] for sub in g['subtopics'] for entry in sub.get('events', [])):
            raise ValueError('Evidence date outside the monthly report')
        issues.append((data,page+'.html'))
        (target/issues[-1][1]).write_text(render_page(data), encoding='utf-8')
    if not issues:
        return
    shutil.copy2(root/'content'/'infra-monthly.css',target/'infra-monthly.css')
    latest,link=issues[-1]
    number=int(latest['month'][5:])
    def insert(filename, pattern, block):
        path=target/filename
        text=path.read_text(encoding='utf-8')
        text=text.replace('本轮聚焦目录与技术内容预览，没有新增月度论文统计',f'{number}月进展见本期审阅，证据范围见各条记录')
        text=re.sub(r'<div class="im-map-entry"[^>]*>.*?</div>.*?</div>|<p class="im-topic-monthly">.*?</p>', '', text, flags=re.S)
        if 'infra-monthly.css' not in text:
            text=text.replace('</head>','<link rel="stylesheet" href="infra-monthly.css"></head>',1)
        text,count=re.subn(pattern,lambda m:m.group(0)+block,text,count=1,flags=re.S)
        if count!=1:
            raise ValueError('Missing monthly entry target '+filename)
        path.write_text(text,encoding='utf-8')
    archive=''.join(f'<a href="{fn}">{int(d["month"][5:])} 月归档</a>' for d,fn in reversed(issues[:-1]))
    reports=''.join(f'<a href="{safe_href(href)}" style="border:1px solid #47777e;border-radius:8px;padding:10px 12px">{label}</a>'
                    for label,href in report_links(latest))
    count=sum(len(d['subtopics']) for d in latest['domains'])
    insert('index.html',r'<section class="map-intro">.*?</section>',
           f'<div class="im-map-entry" style="flex-wrap:wrap;gap:12px 18px"><div><strong>{number} 月 AI Infra 洞察</strong>'
           f'<span>{len(latest["domains"])} 个方向 · {count} 个子技术 · 截至 {latest["reviewed_at"]}</span></div>'
           f'<a href="{link}">本期总览</a>{reports}{archive}</div>')
    for domain in latest['domains']:
        for row in [domain]+domain['subtopics']:
            page=row['topic_url'].split('#')[0]
            if row.get('status')=='canonical' or not re.fullmatch(r'[a-z0-9-]+\.html',page) or page=='operators.html' or row==domain and not (target/page).exists():
                continue
            anchor='domain-'+domain['id'] if row==domain else subtopic_anchor(domain['id'],row['id'])
            actions=''.join(f'<a href="{fn}#{anchor}">{int(d["month"][5:])} 月进展</a>' for d,fn in reversed(issues))
            insert(page,r'<main\b[^>]*>.*?<h1\b[^>]*>.*?</h1>',f'<p class="im-topic-monthly">{actions}</p>')
    print('AI Infra monthly pages', [x[1] for x in issues])
