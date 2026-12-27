"""Reader-facing overview computed from the same curated records as the report."""
from decision_map import read
from report_contract import START, CUTOFF

def report_header():
    from literature_view import model, period_kind
    from source_registry import registry
    pubs=model()[0]
    current=sum(period_kind(p) in ('本期首发','本期修订') for p in pubs.values())
    return f'''<header class="hero report-hero" id="report-top">
<div class="report-kicker"><a class="ccn-home" href="https://ccn-insight-four.sunshinepmy.chatgpt.site/">← CCN 首页</a><span>研究预览 · 截至 {CUTOFF}</span></div>
<h1>Agent 调度研究报告</h1>
<p class="report-question">模型跑得更快，为什么用户还在等？</p>
<p class="report-intro">从任务排队、缓存搬运到工具返回，分开看每一步节省的时间和整项任务的收益。同样的调度策略，在低负载与高并发下可能得出相反结论。</p>
<nav class="arch-hero-links" aria-label="架构师阅读入口"><a href="#current-agent-insight">本月关键判断</a><a href="#month-reading">核对论文与版本</a><a href="#research-directions">按技术方向查找</a></nav>
<div class="report-metadata"><a href="#sources"><b>{len(registry()[0])}</b> 持续信源</a><a href="#research-directions"><b>{len(read('research-areas.csv'))}</b> 核心技术</a><a href="#updates"><b>{len(pubs)}</b> 累计资料</a><a href="#updates-new"><b>{current}</b> 本期首发／修订</a></div>
<div class="report-opening"><small>观察期 {START}—{CUTOFF} · 论文数据来自作者，工程发布说明功能范围。云核实验尚待开展。</small></div>
</header>'''
