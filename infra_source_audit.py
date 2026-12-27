"""Render a transparent public source coverage ledger for the local review."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json

def render_november_recheck(data):
    return render_recheck(data, '11 月', 'november-2026.html', '证据窗口 2026 年 11 月 1—30 日，入口于 12 月 2 日复查。')

def render_recheck(data, month, report, period):
    def endpoint_link(url, label):
        parsed = urlsplit(url)
        if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Invalid source review URL')
        return '<a href="'+escape(url,quote=True)+'" target="_blank" rel="noopener noreferrer">'+label+'</a>'

    rows = []
    for row in data['endpoints']:
        collected = '已取得响应' if row['status'] == 'fetched' else '未取得响应'
        if row['truncated']:
            collected += ' · 响应截断'
        detail = row['outcome'] + (' · 含 '+month+'日期线索' if row['dated_leads'] else '')
        cells = ''.join('<td>'+escape(str(value))+'</td>' for value in (row['name'],row['scope'],collected,detail))
        links = endpoint_link(row['url'], '原登记入口' if row.get('replacement_url') else '入口')
        if row.get('replacement_url'):
            links += ' · '+endpoint_link(row['replacement_url'], '已核实替代入口')
        for related in row.get('related_links', []):
            links += ' · '+endpoint_link(related['url'], '相关入口 '+escape(related['label']))
        rows.append('<tr>'+cells+'<td>'+links+'</td></tr>')
    summaries = ''.join('<div><strong>'+str(n)+'</strong><span>'+label+'</span></div>' for n,label in [
        (len(rows),'原登记地址（去重）'), (data['responses'],'原地址取得响应'),
        (sum('replacement_url' in row for row in data['endpoints']),'已核实替代入口'),
        (sum(row['status']=='failed' and 'replacement_url' not in row for row in data['endpoints']),'仍待核实'),
        (data['arxiv']['unique'],'arXiv 目录去重条目'), (len(data['arxiv']['candidates']),'标题筛选线索')])
    scans = []
    pages = data['arxiv']['pages']
    for category in sorted({p['category'] for p in pages}):
        selected = [p for p in pages if p['category'] == category]
        total = selected[0].get('total', '—')
        count = sum(p['count'] for p in selected)
        coverage = '目录分页齐全' if count == total and all('error' not in p for p in selected) else '目录待补'
        scans.append('<tr><th scope="row">'+escape(category)+'</th><td>'+str(count)+' / '+str(total)+'</td><td>'+coverage+'</td></tr>')
    candidates = []
    for item in data['arxiv']['candidates']:
        if not item['id'].replace('.','').isdigit():
            raise ValueError('Invalid arXiv identifier')
        candidates.append('<li><a href="https://arxiv.org/abs/'+item['id']+'" target="_blank" rel="noopener noreferrer">'+escape(item['title'])+'</a> · '+escape('、'.join(item['classes']))+'</li>')
    return ('''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>'''+escape(month)+'''来源核查台账</title><link rel="stylesheet" href="infra-source-audit.css"></head><body>
<header><a href="index.html">极智 · AI Infra</a><a href="'''+escape(report,quote=True)+'''">返回 '''+escape(month)+'''洞察</a></header><main>
<h1>'''+escape(month)+'''来源核查台账</h1><p class="intro">'''+escape(period)+'''台账覆盖 AI Infra 信息源目录、推理压缩常设引文与 Agent 调度登记入口。</p>
<div class="numbers">'''+summaries+'''</div><p class="note">响应成功表示取得入口或文档。标题筛选和页面日期用于发现线索。原文事实和具体实验条件在各专题和月报中逐条引用。</p>
<section><h2>arXiv 月度分类目录</h2><p>同一论文跨分类只计一次。目录记录是当月刊载条目，首发或修订日期以论文版本历史为准。</p>
<div class="table-wrap"><table><thead><tr><th>分类</th><th>读取条目 / 目录总数</th><th>分页状态</th></tr></thead><tbody>'''+''.join(scans)+'''</tbody></table></div>
<details><summary>查看标题筛选清单</summary><ul>'''+''.join(candidates)+'''</ul></details></section>
<section><h2>公开来源入口</h2><div class="filters"><label>搜索来源 <input id="source-search" type="search"></label>
<label>获取状态 <select id="source-status"><option value="">全部</option><option>已取得响应</option><option>未取得响应</option><option>响应截断</option></select></label><span id="source-count" role="status"></span></div>
<div class="table-wrap"><table><thead><tr><th>来源</th><th>登记位置</th><th>状态</th><th>响应与线索</th><th>链接</th></tr></thead><tbody id="source-rows">'''+''.join(rows)+'''</tbody></table></div></section>
<p><a href="source-audit-20261124.html">查看 11 月 24 日的历史核查记录</a></p></main><script src="infra-source-audit.js" defer></script></body></html>''')

def build(root):
    root=Path(root); source=root/'research/ai-infra/source-audit-20261124.json'
    if not source.is_file(): return
    data=json.loads(source.read_text(encoding='utf-8'))
    out=root/'dist/ai-infra';out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for x in data['entries']:
        state='已取得响应' if x['status']=='fetched' else '未取得响应'
        if x['truncated']: state+=' · 截断'
        detail=escape(str(x.get('http_status') or x.get('error') or '—')[:140])
        rows.append('<tr><td>'+escape(x['name'])+'</td><td>'+escape(x['priority'])+'</td><td>'+escape(state)+'</td><td>'+detail+'</td><td><a rel="noopener noreferrer" target="_blank" href="'+escape(x['url'],quote=True)+'">打开来源</a></td></tr>')
    topic_names={'evaluation-1':'性能评测','hardware-1':'硬件增强','hardware-2':'虚拟化复用','iteration-1':'缓存代计算','iteration-2':'数据稀疏化','iteration-3':'迭代次数压缩','operators-1':'计算算子','operators-2':'通信算子','scheduling-1':'异构调度','scheduling-2':'单模型多卡','scheduling-3':'业务感知','scheduling-4':'多模型多卡'}
    candidates=[]
    for x in data['candidates']:
        tags='、'.join(topic_names.get(k,k) for k in x['matched_topics'])
        candidates.append('<tr><td>'+escape(x['title'])+'</td><td>'+escape(tags)+'</td><td>词表发现 · 需核对去重</td><td><a rel="noopener noreferrer" target="_blank" href="'+escape(x['canonical_url'],quote=True)+'">原文</a></td></tr>')
    page='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Infra 信息源覆盖</title><link rel="stylesheet" href="infra-source-audit.css"></head><body><header><a href="index.html">极智 · AI Infra</a><span>核对至 2026-11-24</span><a href="november-2026.html">返回本期洞察</a></header><main><p class="eyebrow">SOURCE COVERAGE / 2026-11-24</p><h1>信息源覆盖与候选线索</h1><p class="intro">'''+escape(data['scope'])+'''</p><div class="numbers"><div><strong>'''+str(data['channel_count'])+'''</strong><span>登记入口</span></div><div><strong>'''+str(data['unique_entrypoints'])+'''</strong><span>去重地址</span></div><div><strong>'''+str(data['response_count'])+'''</strong><span>取得响应</span></div><div><strong>'''+str(data['failed_count'])+'''</strong><span>未取得响应</span></div><div><strong>'''+str(data['truncated_count'])+'''</strong><span>响应截断</span></div></div><p class="note">取得响应只证明入口返回内容；可能存在登录墙、动态页面、首屏和截断。采集不会访问私人地址或绕过访问限制。</p><section><h2>登记入口</h2><div class="filters"><label>搜索名称或地址 <input id="source-search" type="search" placeholder="输入来源名称或网址"></label><label>获取状态 <select id="source-status"><option value="">全部</option><option value="已取得响应">已取得响应</option><option value="未取得响应">未取得响应</option><option value="截断">响应截断</option></select></label><span id="source-count" role="status"></span></div><div class="table-wrap"><table><thead><tr><th>信息源</th><th>优先级</th><th>本轮状态</th><th>响应或原因</th><th>入口</th></tr></thead><tbody id="source-rows">'''+''.join(rows)+'''</tbody></table></div></section><section><h2>历史发现池重新筛选</h2><p>'''+escape(data['discovery_scope'])+'''</p><p class="note">多标签可能对应多个专题；关键词命中不是相关性结论。只有专题中的原文核对记录可作为证据。</p><div class="table-wrap"><table><thead><tr><th>候选论文</th><th>关键词关联方向</th><th>当前状态</th><th>链接</th></tr></thead><tbody>'''+''.join(candidates)+'''</tbody></table></div></section></main><footer>逐条原文核验与设备复现分别记录，不根据采集成功数推断内容已读完。</footer><script src="infra-source-audit.js" defer></script></body></html>'''
    (out/'source-audit-20261124.html').write_text(page,encoding='utf-8')
    dec=root/'research/ai-infra/december-source-sweep-20261227.json'
    if dec.exists():
        review=json.loads(dec.read_text(encoding='utf-8'))
        assert review['window_end']=='2026-12-27'
        (out/'source-review-december.html').write_text(render_recheck(review,'12 月','december-2026.html','证据窗口 2026 年 12 月 1—27 日。12 月 28—31 日尚未纳入。'), encoding='utf-8')
    recheck=root/'research/ai-infra/november-source-sweep-20261202.json'
    if recheck.is_file():
        latest=json.loads(recheck.read_text(encoding='utf-8'))
        (out/'source-review-november.html').write_text(render_november_recheck(latest),encoding='utf-8')
    for name in ['infra-source-audit.css','infra-source-audit.js']:
        (out/name).write_text((root/'content'/name).read_text(encoding='utf-8'),encoding='utf-8')
    print('AI Infra source coverage generated:',len(rows),'addresses;',len(candidates),'unreviewed candidates')
