"""Monthly editorial synthesis over normalized primary-source records."""
from html import escape as e
from decision_map import read, BASE
from report_contract import START, CUTOFF


def selection():
    pubs = {r['id']: r for r in read('research-publications.csv')}
    rows = [r for r in read('monthly-selection.csv') if r['period'] == START[:7]]
    assert rows and len({r['publication_id'] for r in rows}) == len(rows)
    assert all(START <= pubs[r['publication_id']]['published'] <= CUTOFF for r in rows)
    return pubs, rows


# Labels describe the cited comparison, not every experiment in the paper.
EVIDENCE_BASIS = {
    'dec-tandem': '作者实机回放 · BeyondSWE',
    'dec-toolkv': '作者实测 · 单卡 H200',
    'dec-rampmeter': '轨迹仿真 · 恢复与等待时间',
    'dec-symbiosys': '作者消融 · 重载组',
    'dec-cokv': '作者实测 · 同系统路由消融',
    'dec-urgency': '作者实测 · 单卡 A100',
    'dec-peakshift': '作者实验 · 工具进程内存',
    'dec-uvac': '作者实验 · 大规模扩展用仿真',
}


def evidence_basis(p):
    if p['id'] in EVIDENCE_BASIS:
        return EVIDENCE_BASIS[p['id']]
    if p['kind'] == 'industry' and '发布说明核对' in p['status']:
        return '工程发布 · 功能与版本'
    return ''


def month_guide():
    pubs, rows = selection()
    counts = {k:sum(pubs[r['publication_id']]['kind']==k for r in rows) for k in ('academic','industry','news')}
    nav = ''.join(f'<a href="#updates-{kind}-current" data-count-for="updates-{kind}-current">{name} · <span>{counts[kind]}</span> 项</a>' for kind,name in [('academic','学术论文'),('industry','工程进展'),('news','热点发布')] if counts[kind])
    return f'''<div class="month-guide" id="month-reading"><span class="eyebrow">{START} — {CUTOFF} · 已核对 {len(rows)} 项</span>
<h3>模型服务提速，用户能少等多久？</h3>
<p>在 <a href="#publication-dec-toolkv">ToolKV 的 24 个任务</a>中，模型服务时间平均缩短 34%–48%，整项任务只缩短约 3%–11%。读其他结果时，先看它测的是首词、整项任务，还是系统恢复。</p>
<nav aria-label="本月阅读目录"><a href="#current-agent-insight">查看三项调度判断 →</a>{nav}</nav>
<details class="month-selection"><summary>入选依据与覆盖范围</summary><p>从推理压缩候选中选出 6 篇调度论文，再从多智能体与操作系统目录补入 PeakShift、Uvac。10 个项目的 59 条发布记录含预览与日构建，选取 5 条核对版本与机制。本期未单列媒体消息。</p><p>按原始发布日期和修订日期归期。各信源的实际核对日期见<a href="#sources">信息来源</a>。论文数字来自作者，工程发布说明功能范围，尚无云核实测结论。</p></details></div>'''


def monthly_synthesis():
    return f'''<div class="month-report" id="current-agent-insight"><span class="eyebrow">{START} — {CUTOFF} · 论文与工程发布 · 尚无云核实测</span>
<h3>ToolKV 让模型服务时间缩短 34%–48%，整项任务只缩短约 3%–11%</h3>
<p class="month-thesis"><a href="#publication-dec-toolkv">ToolKV 图 6</a> 中，作者在单张 H200 上用 Qwen3-32B 跑了 24 个任务。相对 Continuum，四档到达率下，预取缓存让平均模型服务时间缩短 34.06%–47.87%，平均任务完成时间只缩短 2.84%–10.54%。工具本身仍要运行。判断预取价值，先量出工具等待期间能提前完成多少缓存搬运。</p>
<div class="month-judgments">
<article id="judgment-workflow"><span>01 · 依赖感知排程 · 轨迹回放</span><h4>按整项任务调度，在高并发下更有价值</h4><p>两张 H100 回放 BeyondSWE 六小时。并发 80 时，Tandem 完成 1,864 个程序，MORI 为 1,129 个。并发 20 时只差 15 个，两者都略低于原生 vLLM。完成数量不反映代码正确率。</p><div><a href="#publication-dec-tandem">Tandem 表 1</a> · <a href="#publication-dec-symbiosys">工作流消融</a></div><a class="judgment-action" href="#analysis-workflow">看跨轮预取如何验证 →</a></article>
<article id="judgment-mapping"><span>02 · 状态感知映射 · 实机消融</span><h4>改派要省时，取页成本得低于排队差额</h4><p>8 卡 B200、192 并发会话。CoKV 在同一系统内把粘性路由改成负载均衡后，P95 首词时间下降 72%，请求吞吐提高 16.5%。昇腾的同步回载修复没有给出同条件性能数字。</p><div><a href="#publication-dec-cokv">CoKV 图 7</a> · <a href="#publication-dec-ascend-load">昇腾修复范围</a></div><a class="judgment-action" href="#analysis-mapping">看改派条件 →</a></article>
<article id="judgment-sharing"><span>03 · 干扰感知分配 · 轨迹仿真</span><h4>延后新会话能帮助恢复，代价是首轮等待</h4><p>两组突发仿真里，RampMeter 让存量会话继续执行。新会话等待中位数从约 1 分钟增至 22–35 分钟。验收时应给首次调用单独设上限，并把超时和放弃计入分母。</p><div><a href="#publication-dec-rampmeter">RampMeter 图 16</a> · <a href="#publication-dec-llmd-flow">队列上限</a></div><a class="judgment-action" href="#analysis-sharing">看新旧会话对照 →</a></article>
</div>
<div id="judgment-memory"><h4>主机内存紧张时，错峰与放置解决不同问题</h4>
<p><a href="#publication-dec-peakshift">PeakShift 图 4</a> 将工具调用错峰。相比立即启动，工具进程内存峰值平均降低 24.6%，P90 延迟平均增加 3.3%。<a href="#publication-dec-uvac">Uvac 图 9–10</a> 按未来内存曲线放置沙箱。五类负载、5 倍时延目标下，相比 Task-P95+Suspend+SLO，达标吞吐平均提高 43%。两项研究的对象和指标不同，收益不能相加。</p></div>
<p class="note"><a href="#month-reading">阅读本月新增依据</a> · <a href="#november-insight">回看 11 月对活跃缓存的判断</a> · <a href="https://ccn-insight-four.sunshinepmy.chatgpt.site/">返回 CCN 首页</a></p></div>'''


def november_synthesis():
    return '''<div class="month-report" id="november-insight"><span class="eyebrow">2026年11月调度洞察 / 研究判断，待实验检验</span>
<h3>研究重点：从单次调用提速，推进到多轮任务的稳定完成</h3>
<p class="month-thesis">本月材料共同提示：调度器需要知道任务进度、可复用状态和活跃工作集。建议先建立任务级观测与回放，再用缓存预算守住稳定性，随后比较排程与公平策略的净收益。</p>
<p><a href="#publication-js2-nov">JS²</a> 说明投机解码的开关要随可运行批量变化，长任务还需看尾时延。<a href="#publication-dynamo17-nov">Dynamo v1.7.0</a> 将请求期限、可用缓存源和 worker 组合成可配置的工程对照。<a href="#publication-uipath-maestro-flow-nov">UiPath Maestro</a> 的合并节点只等待已运行的分支，给多路条件分派提供了明确的等待语义。</p>
<div class="month-judgments">
<article><span>依赖感知排程</span><h4>工具槽位也要看整项任务</h4><p>CAAS把任务接纳和工具执行容量分开，在到达保护下推进已显露的长链。值得研究的是任务进度怎样跨模型与工具队列传递；在线业务仍需补测期限与浅链等待。</p><a href="#publication-caas">CAAS机制与单项对照</a></article>
<article><span>状态感知映射</span><h4>缓存更多，不等于净收益更大</h4><p>昇腾RC提供亲和与缓存配套候选，llm-d给出L2/L3不同取舍。应以排队、回载和恢复的净代价选副本，稳态性能与故障韧性分别付账。</p><a href="#publication-llmd-sglang-tiered-nov">分层缓存的正反证据</a></article>
<article><span>干扰感知分配</span><h4>先恢复稳定，再优化公平</h4><p>缓存亚稳态暴露“限新流量仍不恢复”的风险；Duru与Fairway进一步约束效率对长任务的伤害。先能控制活跃集合，再引入可信的公平信号，避免叠加多个未经归因的策略。</p><a href="#publication-prefix-metastability">过载恢复的对照依据</a></article>
</div>
<div class="month-priorities"><h4>建议的穿刺顺序 · 按已观测瓶颈选用</h4><ol>
<li><strong>先做工作集预算：</strong>若突发后缓存命中和积压不能恢复，优先验证缓存亚稳态论文；对照仅入口限流。</li>
<li><strong>再做任务链推进：</strong>若模型/工具交替等待主导批长尾，穿刺CAAS；容量解耦和排序分别消融。</li>
<li><strong>最后做跨层公平：</strong>若稳定后仍有长任务或租户明显受损，再研究Duru；Fairway作为实例队列对照，llm-d Async作为配额工程基线。</li>
</ol><p>以上是条件化研究顺序，不是论文质量排名。只有纯服务层排队问题时，可直接从Fairway开始；若瓶颈是工具不可用或用户授权，优先处理业务约束。</p></div>
<details class="month-boundaries"><summary>本月未形成结论的方向</summary><p>语义选模型、多模型共卡、跨设备放置仍保留在技术地图；本轮没有足够同条件的新证据更新其性能判断。元戎、工作流运行时及其他既有信源未完成11月逐项扫描，不把“本轮未入选”写成“本月没有进展”。</p><p>近七日精选与整月新增分开。厂商发布只确认事件或接口；GPU论文和项目基准均不能直接代表昇腾收益。所有本地性能建议仍需固定模型质量、轨迹、硬件和资源预算验收。</p></details></div>'''


def october_history():
    rows = read('history/2026-10/analysis-recommendations.csv')
    names = {'workflow':'依赖感知排程','mapping':'状态感知映射','sharing':'干扰感知分配'}
    cards = ''.join(f'<article><h4>{e(names[r["area_id"]])} · {e(r["title"])}</h4><p>{e(r["judgment"])}</p><p><strong>当时穿刺对象：</strong>{e(r["verification_subject"])}</p></article>' for r in rows)
    return f'''<article class="archive-record"><span class="eyebrow">{START} — {CUTOFF}</span><h3>本期调度洞察</h3><a href="#month-reading">阅读本月事实</a> · <a href="#current-agent-insight">阅读综合判断</a></article>
<details class="archive-record" id="november-archive"><summary>2026 年 11 月 · 5 篇预印本、6 项工程更新、1 项发布</summary><p>11 月 1—30 日，复核至 12 月 2 日。下文保留当月的判断。</p>{november_synthesis()}</details>
<details class="archive-record" id="october-judgments"><summary>2026 年 10 月 · 三项研究判断</summary>{cards}</details>'''
