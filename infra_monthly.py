"""Project a local monthly overview from maintained, attributed research."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import shutil

LABELS = {'pending': '待核查', 'partial': '部分核查', 'reviewed': '已核查所列材料', 'canonical': '查看既有专题'}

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
    if data.get('schema_version') != 1 or data.get('review_status') != 'local_draft':
        raise ValueError('Renderer requires an explicitly local-draft monthly review')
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
        groups += ('<section class="im-domain" id="domain-'+escape(row['id'],quote=True)+'"><header><div>'
                   '<span class="im-status im-status--'+status+'">'+LABELS[status]+'</span><h2>'+escape(row['title'])+'</h2>'
                   '<p>'+escape(row['intro'])+'</p></div><a href="'+safe_href(row['topic_url'])+'">查看方向专题</a></header>'
                   '<div class="im-subtopics">'+''.join(render_subtopic(item, row['id']) for item in children)+'</div></section>')
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>AI Infra 11月洞察</title>'
            '<link rel="stylesheet" href="infra-monthly.css"></head><body class="im-page">'
            '<a class="im-skip" href="#main">跳到正文</a><header class="im-header"><a href="/ai-infra/">极智 · AI Infra</a>'
            '<span>2026 年 11 月</span><a href="/ai-infra/">返回技术地图</a></header><main id="main">'
            '<div class="im-hero"><span class="im-eyebrow">AI INFRA / MONTHLY REVIEW</span><h1>11月 AI Infra 洞察</h1>'
            '<p>'+escape(data['scope'])+'</p><div class="im-meta"><span>研究月份 '+escape(data['month'])+'</span>'
            '<span>核对日期 '+escape(data['reviewed_at'])+'</span><span>专题研究与本期进展</span></div></div>'
            +summary+'<div class="im-guide"><strong>按研究方向查看</strong><p>先看每个二级专题的覆盖状态，再进入原专题或查阅已核对的证据。<a href="source-audit-20261124.html">查看本轮信息源覆盖</a></p>'
            '<nav aria-label="按方向跳转">'+nav+'</nav></div>'+groups+'</main>'
            '<footer>本页是研究审阅稿。公开材料、研究判断与设备实测应分别核验。</footer></body></html>')

def build(root):
    root = Path(root)
    source = root/'research'/'ai-infra'/'november_2026.json'
    if not source.is_file():
        return
    data = json.loads(source.read_text(encoding='utf-8'))
    target = root/'dist'/'ai-infra'
    target.mkdir(parents=True, exist_ok=True)
    (target/'november-2026.html').write_text(render_page(data), encoding='utf-8')
    shutil.copy2(root/'content'/'infra-monthly.css', target/'infra-monthly.css')
    map_file = target/'index.html'
    html = map_file.read_text(encoding='utf-8')
    html = html.replace('本轮聚焦目录与技术内容预览，没有新增月度论文统计', '11月进展见本期审阅，证据范围与未实测边界见各条记录')
    if 'class="im-map-entry"' not in html:
        html = html.replace('</head>', '<link rel="stylesheet" href="infra-monthly.css"></head>', 1)
        entry = ('<div class="im-map-entry"><div><strong>11月 AI Infra 洞察</strong>'
                 '<span>六个方向的研究覆盖与专题入口</span></div>'
                 '<a href="november-2026.html">查看本期审阅</a></div>')
        html, count = re.subn(r'(<section class="map-intro">.*?</section>)',lambda m:m.group(1)+entry,html,count=1,flags=re.S)
        if count != 1:
            raise ValueError('AI Infra root-map introduction was not found')
    map_file.write_text(html, encoding='utf-8')
    for domain in data['domains']:
        for item in domain['subtopics']:
            if item['status'] == 'canonical':
                continue
            filename = item['topic_url']
            if not re.fullmatch(r'[a-z0-9-]+\.html', filename):
                raise ValueError('Monthly topic must point to a local topic page: '+filename)
            topic_file = target/filename
            topic_html = topic_file.read_text(encoding='utf-8')
            if 'class="im-topic-monthly"' not in topic_html:
                topic_html = topic_html.replace('</head>', '<link rel="stylesheet" href="infra-monthly.css"></head>', 1)
                link = '<p class="im-topic-monthly"><a href="november-2026.html#'+subtopic_anchor(domain['id'], item['id'])+'">查看11月本专题动态 →</a><span>2026 年 11 月</span></p>'
                topic_html, count = re.subn(r'(<main\b[^>]*>.*?<h1\b[^>]*>.*?</h1>)', lambda m:m.group(1)+link, topic_html, count=1, flags=re.S)
                if count != 1:
                    raise ValueError('Topic heading not found: '+filename)
                topic_file.write_text(topic_html, encoding='utf-8')
    print('AI Infra November draft generated; coverage statuses and canonical links preserved')
