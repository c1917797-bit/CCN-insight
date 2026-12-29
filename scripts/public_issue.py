"""Portable Chinese monthly reader. The digest is the only content source."""
from datetime import date
from html import escape
from math import isfinite
import re
from urllib.parse import urlsplit
from scripts.site_freshness import stamp


def h(value):
    return escape(str(value), quote=True)


def _source(pair):
    label, url = pair
    parts = urlsplit(url)
    if (parts.scheme != 'https' or not parts.hostname or parts.username is not None
            or parts.port == 0 or not re.fullmatch(r'[A-Za-z0-9.-]+', parts.hostname)
            or re.search(r'[\x00-\x20\x7f\\<>"\']', url) or not label.strip()):
        raise ValueError(f'Invalid public issue reference: {label}')
    return (f'<li><a href="{h(url)}" target="_blank" rel="noopener noreferrer">'
            f'{h(label)} <small>{h(parts.hostname)} ↗</small></a></li>')


def _table(t):
    header, *rows = t['v']
    if not rows or not header or any(len(row) != len(header) for row in rows):
        raise ValueError('Missing or inconsistent comparison fields')
    top = ''.join(f'<th scope="col">{h(cell)}</th>' for cell in header)
    values = []
    for i, row in enumerate(rows, 1):
        cls = ' class="hi"' if i == t.get('hi') else ''
        cells = ''.join(f'<td>{h(cell)}</td>' for cell in row[1:])
        values.append(f'<tr{cls}><th scope="row">{h(row[0])}</th>{cells}</tr>')
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="数据对照表">'
            f'<table><thead><tr>{top}</tr></thead><tbody>{"".join(values)}</tbody></table></div>')


def _graph(g):
    cats, series = g['cats'], g['s']
    digits = str(g.get('fmt', '0')).split('.', 1)[-1] if '.' in str(g.get('fmt', '0')) else ''
    stop = float(g['max'])
    if not (isfinite(stop) and stop > 0 and series and cats and len(digits) <= 8
            and all(len(values) == len(cats) for _, values, _ in series)):
        raise ValueError('Invalid comparison scale or series')
    groups = []
    for i, cat in enumerate(cats):
        lines = []
        for label, values, color in series:
            n = float(values[i])
            if not 0 <= n <= stop:
                raise ValueError(f'Value outside chart scale: {cat}')
            ink = color if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(color)) else '#007467'
            lines.append(f'<div class="bar"><span>{h(label)}</span><i aria-hidden="true">'
                         f'<b style="width:{100*n/stop:.3f}%;background:{ink}"></b></i>'
                         f'<strong>{n:.{len(digits)}f}</strong></div>')
        groups.append(f'<div class="group"><div>{h(cat)}</div>{"".join(lines)}</div>')
    return f'<figure><figcaption>{h(g["label"])}</figcaption>{"".join(groups)}</figure>'


def _estimate(config):
    share, speed = config['share'], config['speed']
    if not (type(share) is int and 0 <= share <= 100 and type(speed) in (float, int)
            and isfinite(speed) and 1 <= speed <= 5 and round(speed, 2) == speed):
        raise ValueError('Check the time fraction and local speedup')
    return f"""
    <section class="estimate" aria-label="整步解码加速估算" hidden>
      <div class="head"><b>换成你的负载，整步能快多少？</b><button type="button">恢复论文参数</button></div>
      <label>优化前，注意力占整步耗时的比例 <b></b>
        <input type="range" min="0" max="100" step="1" value="{share}"></label>
      <label>注意力内核的加速倍数 <b></b>
        <input type="range" min="1" max="5" step="0.01" value="{speed}"></label>
      <output aria-live="polite"></output>
      <small>按阿姆达尔定律估算，假设其他耗时不变、各段没有重叠。结果只适用于单步解码，服务吞吐还受排队和调度影响。</small>
    </section>"""


def _article(a, i, articles):
    extra = ''
    if a.get('graph'):
        extra += _graph(a['graph'])
    if a.get('table'):
        extra += _table(a['table'])
    if a.get('cols'):
        cells = ''.join(f'<div><strong>{h(n)}</strong><b>{h(method)}</b><span>{h(detail)}</span></div>'
                        for n, method, detail in a['cols'])
        extra += f'<div class="numbers">{cells}</div>'
    refs = ''.join(_source(pair) for pair in a['src'])
    if not refs or not a['body']:
        raise ValueError('Missing article body or primary source')
    rest = ''.join(f'<p>{h(p)}</p>' for p in a['body'][1:])
    prev = f'<a rel="prev" href="#{articles[i-1]["id"]}">← 上一篇</a>' if i else ''
    nxt = f'<a rel="next" href="#{articles[i+1]["id"]}">下一篇 →</a>' if i+1 < len(articles) else ''
    return f"""
<article id="{a['id']}" data-section="{h(a['section'])}" tabindex="-1">
  <div class="kicker">{i+1:02}　{h(a['section'])}</div>
  <h2>{h(a['title'])}</h2>
  <p class="intro">{h(a['intro'])}</p>
  <p>{h(a['body'][0])}</p>
  {extra}{rest}{_estimate(a['estimate']) if a.get('estimate') else ''}
  <div class="tip"><b>实践启示</b>{h(a['tip'])}</div>
  <div class="ref"><b>原始资料</b><button type="button" class="copy" hidden>复制引用</button>
    <ol>{refs}</ol><textarea hidden readonly aria-label="复制以下引用"></textarea></div>
  <nav aria-label="连续阅读">{prev}<a href="#issue-index">回目录</a>{nxt}</nav>
</article>"""


def render(digest):
    """Produce a standalone, printable issue with no dependency on the site runtime."""
    data = digest['public_issue']
    articles = data['articles']
    ids = [a['id'] for a in articles]
    if (not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r'[A-Za-z0-9_.-]+', k)
            or k.startswith('issue-') for k in ids)):
        raise ValueError('Public issue needs unique, stable article IDs')
    start, end = [date.fromisoformat(digest[k]) for k in ('window_start', 'cutoff')]
    dates = f'{start.year} 年 {start.month} 月 {start.day} 日至 {end.month} 月 {end.day} 日'
    title = h(data['title'])
    options = ''.join(f'<option>{h(name)}</option>' for name in dict.fromkeys(a['section'] for a in articles))
    toc = ''.join(f'<a href="#{key}"><span>{i+1:02}</span>{h(articles[i]["title"])}</a>'
                  for i, key in enumerate(ids))
    body = ''.join(_article(a, i, articles) for i, a in enumerate(articles))
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="referrer" content="no-referrer">
<style>{_CSS}</style></head>
<body>
<header><div class="wrap">
  <div class="brand">极智　/　AI Infra <span>技术月刊　{h(digest['period_id'])}</span></div>
  <h1>{title}</h1>
  <p>{h(data['lead'])}</p>
  <div class="period">资料覆盖 {dates}　·　{len(articles)} 篇精选</div>
</div></header>
<main class="wrap">
<aside id="issue-index">
  <div class="head"><h2>本期目录</h2><button id="issue-print" type="button" hidden>打印全刊</button></div>
  <div id="issue-tools" hidden>
    <select aria-label="按方向筛选"><option value="">全部方向</option>{options}</select>
    <input type="search" aria-label="搜索本期" placeholder="搜索论文、模型或技术">
    <div class="head"><output aria-live="polite"></output><button type="button" id="issue-reset">阅读全部</button></div>
  </div>
  <nav aria-label="本期目录">{toc}</nav>
</aside>
<div class="stories">
  <p id="issue-empty" hidden>没有匹配的文章。请更换关键词或选择“阅读全部”。</p>
{body}
</div>
</main>
<footer class="wrap">文中数据来自所列论文及项目公开材料。各项测试的模型、硬件和负载不同，结果应在对应条件下解读。</footer>
<script>{_JS}</script></body></html>"""
    return stamp(digest['scope_id'] + '-issue.html', page, inline=True)


_CSS = """
*{box-sizing:border-box}
[hidden]{display:none!important}
:root{--ink:#112f40;--mid:#496577;--line:#d7e3e5;--green:#00695e;--mint:#1fceae}
body{margin:0;color:var(--ink);font:17px/1.9 "PingFang SC","Microsoft YaHei",system-ui,sans-serif;overflow-wrap:anywhere}
.wrap{width:min(1180px,91%);margin:auto}
a,button{color:var(--green);text-decoration:none}
a:hover,button:hover{text-decoration:underline;text-underline-offset:.25em}
button,select,input{font:inherit;color:inherit}
button{padding:5px 0;background:none;color:var(--green);border:none;cursor:pointer;font-weight:600}
button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible,.scroll:focus-visible{outline:3px solid #009f87;outline-offset:3px}
header{background:linear-gradient(112deg,#0b2538 15%,#0d3d4d 76%,#075853);color:white;border-top:5px solid var(--mint)}
header .wrap{padding:24px 0 42px}
.brand,.head,article nav,.ref{display:flex;align-items:center;justify-content:space-between;gap:12px}
.brand{border-bottom:1px solid #ffffff38;padding-bottom:18px;font-size:15px;letter-spacing:.04em}
.brand span,.period{color:#b4e5e0;font-size:15px}
h1,h2,p,ol,figure{margin:0}
h1{font-size:clamp(34px,4vw,55px);line-height:1.28;letter-spacing:-.025em;margin:36px 0 18px;text-wrap:balance}
header p{max-width:52em;color:#e3f2f4;font-size:clamp(18px,1.7vw,21px);line-height:1.85;margin-bottom:24px}
main.wrap{display:grid;grid-template-columns:clamp(255px,26%,314px) minmax(0,1fr);gap:clamp(36px,6vw,80px);align-items:start}
aside{position:sticky;top:0;padding:32px 16px 15px 0;font-size:15px;max-height:100vh;overflow:auto;scrollbar-width:thin}
aside h2{font-size:19px}
select,input{display:block;width:100%;margin:12px 0;min-height:42px;padding:5px 10px;background:white;border:1px solid #b1c7ce;border-radius:6px}
output{color:var(--mid);font-size:14px}
aside nav{margin-top:10px}
aside nav a{display:flex;gap:12px;color:var(--ink);line-height:1.6;border-top:1px solid var(--line);padding:12px 0}
aside nav span,.kicker{color:var(--green);font:600 14px/1.75 ui-monospace,monospace}
aside nav [aria-current]{color:var(--green);font-weight:700}
article{padding:42px 0 48px;outline:none}
article+article{border-top:1px solid #aebfc5}
.kicker{letter-spacing:.085em}
article h2{font-size:clamp(26px,2.4vw,35px);line-height:1.45;margin:10px 0 14px;text-wrap:pretty}
article p,#issue-empty{margin:1em 0}
.intro{color:#245e69;font-size:1.12em;font-weight:600;margin-top:0}
.tip{border-left:4px solid #068776;background:#edf8f5;padding:16px 22px;margin-top:24px}
.tip b{display:block;font-size:.92em;color:var(--green)}
.ref{flex-wrap:wrap;font-size:15px;gap:6px;margin:24px 0 16px}
.ref ol{padding-left:1.5em;width:100%}
.ref small{font-size:13px;color:var(--mid)}
.ref textarea{width:100%;height:8em;font:inherit}
article nav{justify-content:flex-end;gap:1.7em;font-size:15px}
.scroll,figure,.numbers{margin:26px 0;font-size:16px}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--line);line-height:1.6;overflow-wrap:normal;min-width:6em;white-space:pre-line}
thead{background:#11354a;color:white}
.hi{color:#005d52;background:#e6f5f0;font-weight:600}
figure{border-block:1px solid var(--line);padding:16px 0}
figcaption,.group>div:first-child{font-weight:600}
.group{margin-top:14px}
.group>div:first-child{color:var(--mid)}
.bar{display:grid;align-items:center;grid-template-columns: minmax(5em,27%) 1fr 5em;gap:10px;line-height:1.45;margin:.45em 0}
.bar strong{text-align:right;font-variant-numeric:tabular-nums}
.bar i,.bar b{display:block;height:14px;background:#edf2f4}
.numbers{display:grid;gap:1.4em;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr))}
.numbers>div{border-top:2px solid #147d78;padding-top:12px;line-height:1.7}
.numbers strong{display:block;font-size:1.95em;color:var(--green);line-height:1.3}
.numbers b,.numbers span{display:block;margin-top:6px}
.numbers span{color:var(--mid)}
.estimate{margin-top:24px;padding:18px 22px;background:#f3f7fa;border:1px solid var(--line);font-size:16px}
.estimate .head{flex-wrap:wrap;line-height:1.55}.estimate button{font-size:14px}
.estimate label,.estimate small{display:block;color:var(--mid);margin-top:12px}
.estimate label b{color:var(--green);font-variant-numeric:tabular-nums}
.estimate input{accent-color:var(--green);margin:0;min-height:32px;padding:0;cursor:pointer}
.estimate output{display:block;color:var(--ink);font-weight:700;font-size:18px;line-height:1.5;margin:12px 0}
footer.wrap{padding:24px 0 40px;border-top:1px solid var(--line);color:var(--mid);font-size:14px}
@media(max-width:850px){
  main.wrap{display:block}aside{position:static;padding-right:0;max-height:none;overflow:visible}
  aside nav{max-height:36vh;overflow:auto;padding-right:4px}
  body{font-size:16px}article{padding:32px 0}article nav{justify-content:space-between}
  select,input{font-size:16px}.scroll,figure{font-size:14px}.bar{grid-template-columns:27% 1fr 4.5em;gap:7px}
  th,td{padding:8px;min-width:5.5em}.tip{padding:12px 16px}.brand,.brand span,.period{font-size:13px}
  .brand{flex-wrap:wrap}.wrap{width:90%}header .wrap{padding:18px 0 25px}h1{margin-top:26px}
}
@page{size:A4;margin:16mm}
@media print{
  body{font-size:10.5pt;line-height:1.65;color:#122d3a;print-color-adjust:exact;-webkit-print-color-adjust:exact}
  .wrap{width:100%}main.wrap{display:block}
  header{background:white;color:var(--ink);border-top:2pt solid var(--green)}
  .brand span,.period,header p{color:var(--ink)}header p{font-size:12pt}header .wrap{padding:10pt 0}
  h1{font-size:24pt;margin:12pt 0}article h2{font-size:18pt;margin:8pt 0}
  button,#issue-tools,article nav,.ref textarea,#issue-empty,.estimate{display:none!important}
  aside{position:static;max-height:none;padding:10pt 0;overflow:visible}
  aside nav{overflow:visible;max-height:none;columns:2;column-gap:20pt}
  aside nav a,aside nav a[hidden]{display:flex!important;font-size:9.5pt;padding:5pt 0;break-inside:avoid}
  article,article[hidden]{display:block!important;break-before:page;border:0;padding:0}
  .scroll,figure,.numbers{font-size:10pt;overflow:visible;margin:12pt 0}
  table{table-layout:fixed}td,th{min-width:0;overflow-wrap:anywhere;padding:5pt}
  figure,tr,.tip,.ref,.numbers{break-inside:avoid}
  .ref{font-size:9pt}.ref a:after{content:attr(href);display:block;font-size:8pt;color:#405761}
  .ref small{display:none}.tip{margin-top:12pt;padding:10pt}.group{margin-top:6pt}
  footer.wrap{font-size:9pt;padding:10pt 0}
}
"""

_JS = r"""
(() => {
  const all = selector => [...document.querySelectorAll(selector)];
  const docs = all('article'), items = all('aside nav a');
  const select = document.querySelector('select'), search = document.querySelector('#issue-tools input');
  const byId = id => document.getElementById('issue-' + id);
  const index = docs.map(d => d.textContent.toLowerCase() + ' ' + [...d.querySelectorAll('ol a')].map(a=>a.href.toLowerCase()).join(' '));
  function filter() {
    const terms = search.value.toLowerCase().trim().split(/\s+/);
    const list = docs.filter((d,i) => {
      const hide = (select.value && d.dataset.section !== select.value) || !terms.every(w=>index[i].includes(w));
      items[i].hidden = d.hidden = hide;
      return !hide;
    });
    list.forEach((d,i) => {
      for (const [rel,next] of [['prev',list[i-1]],['next',list[i+1]]]) {
        const a = d.querySelector('a[rel="'+rel+'"]');
        if (a) {
          a.hidden = !next;
          if (next) a.hash = next.id;
        }
      }
    });
    document.querySelector('output').textContent = '显示 ' + list.length + ' / ' + docs.length + ' 篇';
    byId('empty').hidden = !!list.length;
  }
  function reset() {select.value = search.value = ''; filter()}
  function locate() {
    const article = docs.find(d => d.id === location.hash.slice(1));
    if (article?.hidden) reset();
    items.forEach((a,i) => docs[i] === article ? a.setAttribute('aria-current','location') : a.removeAttribute('aria-current'));
    if (article) article.scrollIntoView();
  }
  function change() {
    filter();
    if (location.hash) location.replace('#issue-index');
    if (byId('index').getBoundingClientRect().top <= 0) document.querySelector('main').scrollIntoView();
  }
  select.onchange = search.oninput = change;
  byId('reset').onclick = () => {select.value = search.value = ''; change()};
  byId('tools').hidden = byId('print').hidden = false;
  byId('print').onclick = () => window.print();
  docs.forEach(d => {
    const btn = d.querySelector('.copy'), manual = d.querySelector('textarea');
    btn.hidden = false;
    btn.onclick = async () => {
      const cite = ['《'+document.title+'》 · '+document.querySelector('.period').textContent.split('　')[0],
        d.querySelector('h2').textContent + ' (#' + d.id + ')',
        ...[...d.querySelectorAll('ol a')].map(a=>a.firstChild.textContent.trim()+' '+a.href)].join('\n');
      try {await navigator.clipboard.writeText(cite); btn.textContent='已复制'; manual.hidden=true}
      catch {manual.hidden=false; manual.value=cite; manual.focus(); manual.select(); btn.textContent='请手动复制'}
      setTimeout(()=>btn.textContent='复制引用',2600);
    };
  });
  for (const box of all('.estimate')) {
    const [share,speed] = box.querySelectorAll('input');
    const [p,s] = box.querySelectorAll('label b');
    function compute() {
      const f = share.valueAsNumber/100, k = speed.valueAsNumber;
      const time = 1-f+f/k;
      p.textContent = share.value + '%';
      s.textContent = k.toFixed(2) + ' 倍';
      share.setAttribute('aria-valuetext',p.textContent);
      speed.setAttribute('aria-valuetext',s.textContent);
      box.querySelector('output').textContent = '预计整步速度为原来的 ' + (1/time).toFixed(2) +
        ' 倍，耗时缩短 ' + ((1-time)*100).toFixed(1) + '%。';
    }
    box.oninput = compute;
    box.querySelector('button').onclick = () => {
      share.value = share.defaultValue; speed.value = speed.defaultValue; compute();
    };
    compute(); box.hidden = false;
  }
  addEventListener('hashchange',locate);
  filter(); locate();
})();
"""
