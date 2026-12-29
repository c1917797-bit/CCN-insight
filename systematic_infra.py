"""Enrich existing AI Infra research pages from structured, cited material."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import shutil

EXPECTED = {'evaluation-1', 'hardware-1', 'hardware-2', 'iteration-1', 'iteration-2', 'iteration-3', 'scheduling-1', 'scheduling-2', 'scheduling-3', 'scheduling-4'}


def link(url):
    p = urlsplit(url)
    if not ((p.scheme == 'https' and p.netloc) or (not p.scheme and not p.netloc and not url.startswith(('//', '\\')))):
        raise ValueError('Invalid research evidence URL: ' + url)
    return escape(url, quote=True)


def check_text(row, fields):
    for field in fields:
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError('Missing research field: ' + field)


def render_topic(topic):
    check_text(topic, ('id', 'title', 'question', 'boundary', 'judgment'))
    routes, evidence, plans = topic.get('routes'), topic.get('evidence'), topic.get('validation')
    if not all(isinstance(x, list) and len(x) >= 2 for x in (routes, evidence, plans)):
        raise ValueError('Each topic requires at least two routes, sources, and validation plans')
    overview = ('<div class="sys-overview"><p class="sys-meta">基础研究 · 核对至 2026-11-24</p><p><strong>研究问题：</strong>'+escape(topic['question'])+'</p>'
                '<p><strong>研究边界：</strong>'+escape(topic['boundary'])+'</p></div>')
    cards = []
    for item in routes:
        check_text(item, ('name', 'mechanism', 'tradeoff', 'when'))
        cards.append('<article class="sys-route"><h3>'+escape(item['name'])+'</h3><dl><dt>技术机制</dt><dd>'+escape(item['mechanism'])+'</dd><dt>适用条件</dt><dd>'+escape(item['when'])+'</dd><dt>主要代价</dt><dd>'+escape(item['tradeoff'])+'</dd></dl></article>')
    sources = []
    for item in evidence:
        check_text(item, ('title', 'date', 'type', 'finding', 'conditions', 'limitation', 'url'))
        sources.append('<article class="sys-evidence"><h4><a href="'+link(item['url'])+'">'+escape(item['title'])+'</a></h4>'
                       '<p class="sys-meta">'+escape(item['date'])+' · '+escape(item['type'])+'</p>'
                       '<p><strong>证据：</strong>'+escape(item['finding'])+'</p><p><strong>条件：</strong>'+escape(item['conditions'])+'</p>'
                       '<p><strong>边界：</strong>'+escape(item['limitation'])+'</p>'+(('<p class="sys-meta">核对范围：'+escape(item['locator'])+'</p>') if item.get('locator') else '')+'</article>')
    route_section = ('<section class="prose" id="routes"><p class="eyebrow">02 / ROOT TECHNOLOGIES</p><h2>技术路线与取舍</h2>'
                     '<p class="note">沿技术机制比较适用条件与代价；作者结果与本站判断分开。</p><div class="sys-route-grid">'+''.join(cards)+'</div>'
                     '<h3>关键证据与进展</h3><div class="sys-evidence-grid">'+''.join(sources)+'</div></section>')
    validations = []
    for item in plans:
        check_text(item, ('name', 'compare', 'observe', 'decision'))
        validations.append('<article class="sys-plan"><h4>'+escape(item['name'])+'</h4><p><strong>对照：</strong>'+escape(item['compare'])+'</p>'
                           '<p><strong>记录：</strong>'+escape(item['observe'])+'</p><p><strong>判断：</strong>'+escape(item['decision'])+'</p></article>')
    questions = topic.get('open_questions', [])
    if not isinstance(questions, list) or any(not isinstance(x, str) or not x.strip() for x in questions):
        raise ValueError('Invalid open questions')
    unknowns = ('<div class="sys-unknowns"><h3>仍待回答</h3><ul>'+''.join('<li>'+escape(x)+'</li>' for x in questions)+'</ul></div>') if questions else ''
    plans_html = '<div class="sys-plans"><h3>具体如何验证</h3>'+''.join(validations)+'</div>'+unknowns
    return overview, route_section, plans_html


def build(root):
    root = Path(root)
    directory = root/'research'/'ai-infra'/'systematic'
    files = [directory/'evaluation-hardware.json', directory/'iteration-scheduling.json']
    if not all(path.is_file() for path in files):
        return
    entries = [entry for path in files for entry in json.loads(path.read_text(encoding='utf-8'))['topics']]
    ids = [item['id'] for item in entries]
    if set(ids) != EXPECTED or len(ids) != len(set(ids)):
        raise ValueError('Systematic insight topics do not match the ten existing research entries')
    target = root/'dist'/'ai-infra'
    for topic in entries:
        overview, routes, plans = render_topic(topic)
        page = target/(topic['id']+'.html')
        html = page.read_text(encoding='utf-8')
        if 'class="sys-overview"' in html:
            raise ValueError('Systematic projection must run after regenerating base topic pages')
        html, count = re.subn(r'(<section class="verdict"><span class="tag">核心判断</span><h2>).*?(</h2></section>)', lambda m: m.group(1)+escape(topic['judgment'])+m.group(2), html, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Missing verdict in '+topic['id'])
        html, count = re.subn(r'(<section class="prose" id="context">.*?<h2>.*?</h2>).*?(</section>)', lambda m: m.group(1)+overview+m.group(2), html, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Missing context in '+topic['id'])
        html, count = re.subn(r'<section class="prose" id="routes">.*?</section>', lambda m: routes, html, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Missing routes in '+topic['id'])
        html, count = re.subn(r'(<section class="prose action-panel" id="action">.*?)(</section>)', lambda m: m.group(1)+plans+m.group(2), html, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Missing action in '+topic['id'])
        html, count = re.subn(r'(<section class="prose" id="references">.*?)(</section>)', lambda m: m.group(1)+'<p><a href="source-audit-20261124.html">查看 11 月 24 日的来源与候选</a></p>'+m.group(2), html, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Missing source section in '+topic['id'])
        html = html.replace('</head>', '<link rel="stylesheet" href="systematic-infra.css"></head>', 1)
        page.write_text(html, encoding='utf-8')
    shutil.copy2(root/'content'/'systematic-infra.css', target/'systematic-infra.css')
    print('Systematic research projected into ten existing AI Infra topics')
