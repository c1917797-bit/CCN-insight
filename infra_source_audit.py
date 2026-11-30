"""Render a transparent public source coverage ledger for the local review."""
from html import escape
from pathlib import Path
import json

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
    for name in ['infra-source-audit.css','infra-source-audit.js']:
        (out/name).write_text((root/'content'/name).read_text(encoding='utf-8'),encoding='utf-8')
    print('AI Infra source coverage generated:',len(rows),'addresses;',len(candidates),'unreviewed candidates')
