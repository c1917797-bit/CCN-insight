# 用一页说明一个可检验的判断

本规范适用于月报、专题补证和技术汇报。研究主题由技术问题驱动。读者先看哪些条件改变了结论，再按需查原始数据，最后决定是否采用。

## 选题与分工

1. **选一个会改变决定的问题。** 先记下已发布的判断、来源、对象和条件。在新研究中优先找结论反转、负面结果、对照更强、质量代价或工程约束。若只重复既有发现，留在核查表。
2. **先核版本，再看原文。** 针对每个编号保存版本、首投日、PDF 哈希、总页数与核对位置。分别记录全文文本筛查、重点段落核对、逐页精读。检查文字层不能代替图表核对。若图注与摘要不一致，回到正文和附录，保留分歧。标明作者测试与本站复现的区别。
3. **把判断当作可修订记录。** 用“补充”“收窄”“修正”说明本次动作。找不到反例时写明搜过的条件。在相同预算、模型、软件栈或硬件上做怎样的比较，出现什么结果会改判，必须写清楚。跨月重复使用稳定的问题标识，保留上期原文和来源。结论过期时新增修订，旧快照保持可查。
4. **一页只讲一件事。** 标题写能被质疑的一句话。先讲瓶颈和原因，再画三步机制图。对照图只比较同一指标，带上基线、实验条件、分母、单位和原文页码。最后分别写作者观察、本站判断和反证条件。图中同色同义，柱状图从零开始。对照表出自同一数据源，PPT 转述时仍保留可编辑数字、原文链接和脚注。
5. **一次维护，多处阅读。** 月报展示关键差异，技术专题放对应的根因和边界，汇报页提供图表，核查表保留全部筛选理由。独立的线上存档不包含下载的论文、运行缓存或账号信息。

## 用一个实验检查文案

以 MEMENTO 为例，固定单请求，词元吞吐从 181.5 降至 167.6。进程显存上限为 24 GiB 时，完整缓存只能运行 1 个请求，压缩后能运行 6 个，系统吞吐达到 574.5 词元每秒。两个结论可以同时成立。汇报时若只说“提速三倍”，就丢掉了决定选型的条件。后续用相同显存、请求分布和尾延迟约束测试有效吞吐，再决定是否采纳。[实验位置](https://arxiv.org/pdf/2612.10360v1#page=26)

## 本仓库的更新方法

- 在 `ic_paper_rechecks` 按审阅版本与论文编号追加覆盖记录。与 `ic_monthly_materials` 中同版的初筛结果关联。初筛记录只作历史依据。
- 在新一期 `ic_monthly_scopes.digest_json.recheck` 登记复核日期、页数、各类计数、旧选题补证、精选和图解案例。每个案例包含稳定的 key、对应专题与相关专题、变更类型、原论文编号与版本、方法步骤、实验设置、图中数字、判断和改判条件。案例引用的版本和页码必须能在核查表中找到。回看时按同篇论文的编号和版本取出当时的筛选理由。视觉词元剪枝和权重剪枝同属剪枝，但不能互当历史判断。
- 由 `scripts/monthly_digest.py` 和 `scripts/judgment_report.py` 生成一个版本的检索索引、CSV 和自包含 HTML。汇报版使用 `#key` 直达指定案例，可整份打印，原始数据保存在仓库。复核合并时按论文编号去重，已入选的论文补证不算新增。
- 运行 `python -X utf8 scripts/build.py`、`python -X utf8 scripts/test_december_evidence.py` 和 `python -X utf8 scripts/validate_insight_skills.py`。新月份新增对应测试。检查一个跨页案例、一次错误筛选、一个空专题和一次历史回看。发现的误读写成下次测试。

## 吸收的经验与取舍

- [Mozhi 工作区的汇报流程](https://github.com/MozhiJiawei/Mozhi-s-AgentWorkspace/blob/55c0b1002a871ac348a8782cf2582b928e0cfab5/loops/ccn-brief-report/LOOP.md)和[可编辑汇报入口](https://github.com/MozhiJiawei/Mozhi-s-AgentWorkspace/blob/55c0b1002a871ac348a8782cf2582b928e0cfab5/docs/prompts/one-sentence-editable-ppt.md)提供任务拆解、原文取证和交付检查的组织思路。CCN 保留自己的月报与专题结构。
- [单页技术汇报方法](https://github.com/Real-UtopiaNo/create-single-page-tech-report/tree/73d912fb95dabe5148a6faa8a07bac9b02578f95)强调问题、方法、效果。[研究流程](https://github.com/MozhiJiawei/ppt-deep-search/tree/3011f296ed54ac4d6670ff879272af0d3619727e)强调原始材料可追溯。
- [DualBandAttention 公开交付示例](https://github.com/MozhiJiawei/ccn-report/tree/0706f696728435f92d93fe7ced3144d812902c6e/03-AI推理与服务加速/模型计算/20261207-dual-band-attention-codex)启发了分长度展示效果的做法。本站进一步要求显示反转点、原判断及其复验条件。只借鉴可读方法与公开示例。当前生成器由本站实现，不调用外部工作区的发布脚本。

## 月刊与跨月对照

公开阅读从一项值得解释的变化开始。每篇给出读者能核实的实验条件、相同口径的比较、一条适用边界和一项实践建议。报告与专题共用 ic_monthly_scopes 的 digest_json.public_issue。站内本期、归档、相关专题和自包含月刊使用相同文章编号。网页正文不带内部汇报过程。对外版 PPT 是独立可编辑交付物，数据改动后需另行校对。

1. 选择有同条件对照或能纠正误解的新进展。每篇登记稳定 id、name、section、theme、topic、title、intro、body、tip、src。图表可选 graph、table、cols。论文写准确版本和图表号，项目测试写配置、发布版本与对应 PR。优先把直接包含数据的链接放在首位。
2. 有可以延续的判断时，填 previous_scope 与 changes。article 取本期文章编号，previous 取上期真实主题编号，question 给出读者关心的疑问，delta 写哪些结论改变，test 写能推翻当前判断的检验。上月原话由构建程序读取。没有共同专题就单独报道，不强行配对。上期引用和本月修订记录的性质不同。
3. 单步加速估算只在耗时可拆分、其余部分不变时使用。estimate.share 为原耗时百分数，estimate.speed 为局部加速倍数。更换实验时核对表中数值、估算默认值与原文。打印隐藏交互控件，原始数据与算例保留。
4. 先运行 python scripts/build.py 和 python scripts/verify.py，再运行 python scripts/test_public_issue.py、node scripts/test_revision_reader.cjs 与 python scripts/audit_insight_evidence.py --static。后者覆盖修订报告的图表、来源和静态文件。发现差异须先复读原图表与脚注，再决定是否更新快照。新月份沿用导出检查，并为当期特有的数值和反例添加测试。
5. 从本期打开对照，检查 compare=sealkv 能否回到上期 finding=kv_execution，核对月刊 #sealkv、#scaleshift、离线搜索和打印。只有在线版本、文章与深链接另行实测通过后，才能记录线上验收。

借鉴 [Mozhi 的资料质量守护](https://github.com/MozhiJiawei/Mozhi-s-AgentWorkspace/blob/6e1529a4bd8a4db732f52c03b8d02440282aeef7/loops/material-quality-guardian/policy.md)分开检查资料、生成结果与实际发布。参考[云核技术洞察](https://c1b3ie6ayp-sworks-lrigit-tpc.ru.yxsbase.win/business_insight/cloud_core?app=techInsight)逐篇阅读、原始来源与离线阅读的方式。本站保留独立数据、编辑判断和版本历史。
