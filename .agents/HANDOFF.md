# 逐篇全文研读 · 2026 年 12 月 29 日

本期洞察与专题共用按论文版本关联的关键实验。维护方法见 docs/PUBLISHING.md 的全文研读与续跑小节。检查手机上的问题切换、各指标口径、原文页码、训练条件筛选及月报与专题之间的往返。复核数据和实验解读分开维护，补充新版本不能沿用旧数值。全文记录优先于摘要，正文中已有的同版案例也要同步修正。

以 [发布说明](../docs/PUBLISHING.md) 的全文队列流程为准。技术专题和月报共用按版本保存的正文证据，原先按摘要或方法选段整理的文章只在对应层级显示。全文复核应核对所有正文块、具体页码、训练条件、对照与局限。候选数、已核数与可用全文数分开统计，遇到图像页、版本或证据问题保留缺口。修改研读器时检查续读兼容性与版本隔离。

# 自动复核与上线 · 2026 年 12 月 29 日

GitHub 月度任务把通过复核的证据存入当月云端数据的 ai_review 字段。本期洞察与技术专题按论文版本共用该记录，历史月份保持隔离。模型复核到原文选段或摘要。结果数字只来自相同版本的研究对照，未经本地复现。参照 [发布说明](../docs/PUBLISHING.md) 检查自动发布回执与线上记录，勿将关键词摘录写入复核区。

# 免训练推理压缩研究对照 · 2026 年 12 月 29 日

在 `data/compression/tables/ic_monthly_scopes/rows.jsonl` 对应月份的 `digest_json.training_free` 维护研究对照。原月刊采集至 12 月 27 日。12 月 29 日补查的工作最新首投至 28 日，未改变原始核查库的 665 篇计数。后续增补按论文编号去重，已进入原库的论文用 `candidate` 回链。未核实的相邻线索只进入 `watch`。升级为有原表的正式条目时从线索移除，保留原始链接、具体条件、反例及后续验证方案。免训练可含闭式校准，反向打分要单列，训练新模块归为对照。不能把不同实验的速度和质量拼成一项结果。

进入新月份保留历史报告，按新月的真实数据创建独立范围，更新关联专题与核查记录。构建会从最新有研究对照的月份生成信息来源与专题入口。运行 `scripts/test_monthly_digest.py` 和常规构建校验，在中文月报检查研究检索、切换、手机端单项链接及历史月份。最后核对主仓提交与线上版本，遵循下方发布流程。

# GitHub 主分支自动发布 · 2026 年 12 月 29 日

CCN v62 和 Agent v43 已接入主仓发布服务。日常修改合并到 main 后由 GitHub Actions 自动构建、检查并发布两个原网址，按[发布说明](../docs/PUBLISHING.md)核对两站 /__ccn/status 和提交号。不要再按旧记录人工同步静态目录。Irigit 独立服务不变。此流程优先于下方历史记录。

# CCN v61 与 Agent 独立站 v42 已上线 · 全站自动检查更新

2026 年 12 月 29 日已在原网址发布，主仓库提交 562f26f。见[发布记录](../deployment/ccn-platform-freshness-v61.json)与[后续发布步骤](../docs/PUBLISHING.md)。主站 105 个网页中，5 个推理压缩数据页保留原检查机制，其他 100 页按页面版本检查。首页两个 Agent 入口保持原址，独立站 23 个研究页也已核对。自动检查只对已发布的内容生效。

本次补回主仓构建缺失的线上算子动态和基础研究标注，保留 12 月内容和 11 月补审结果。未调整推理压缩资料截止日。比较正式站和主仓时注意 3 个历史迁移页面共用 4 个已核实的附件地址。若地址不同，发布包需重算这些页面的版本和清单。下次发版须保留缓存验证并核对两个 Agent 入口。

# CCN v60 已上线 · 推理压缩阅读器自动更新

2026 年 12 月 29 日已发布到 CCN 原网址。GitHub 提交为 660b644，详见[发布记录](../deployment/ccn-reader-auto-refresh-v60.json)。本次只更新阅读器与版本选择逻辑，月刊内容仍截至 12 月 27 日。

对外分享[本期洞察](https://ccn-insight-four.sunshinepmy.chatgpt.site/business_insight/cloud_core/#view-updates)时省略月份与版本，便于读者跟随最新一期。回看历史结论时保留具体月份、版本和案例。旧版已开的标签页需普通刷新一次。此后在联网打开页面、返回标签页时检查版本，有变化再切换。

以后修改阅读器请运行 `node scripts/test_reader_freshness.cjs` 并重建。发布后保留浏览器缓存，核对最新入口、固定月份的深链接与月刊版本。不要依赖强制刷新完成验收。

# CCN v59 已上线 · 12 月推理压缩技术月刊与跨月对照

本次内容截至 2026 年 12 月 27 日。主数据仍在 ic_monthly_scopes 的 ic-2026-12-reviewed-20261227-v2，digest_json.public_issue 为中文外发月刊。10 篇文章、5 条对照与 9 个修订案例是不同集合。2026 年 12 月 29 日已发布至 CCN 原网址，保留公开访问。GitHub 内容提交为 3396acc，详见[发布记录](../deployment/ccn-december-public-issue-v59.json)。

公网页面实测了 SealKV 回看 11 月原文、12 月分享链接、ReBasis 搜索和整步加速估算。首次进入时浏览器保留了旧数据，右上角强制刷新后再次打开正常。Windows 上打包时使用随应用提供的 Node 24.19.0，系统默认的 24.14.1 在静态文件复制阶段异常退出。

下一期编辑先读 [月刊与跨月对照](../docs/judgment-report-playbook.md#月刊与跨月对照)。注意区分论文数据、作者代码、平台判断、估算与独立复测。5 条跨月对照按专题回看 11 月，案例中的 5 条同篇历史匹配回看的是 12 月早期筛选记录。旧版无同篇时只能打开当时的月报。变更需重建、核对快照和复验深链接。

# v40 十一月推理压缩综合洞察已上线（2026-11-24）

主仓内容61a3c8d472ea737a95413c0b244e09c57a7a99fc已推送；官方Sites helper推送并重开确认a58b01928f7e50a827edb8042911131ecea2f3ef。v40部署appgdep_6b05528a06f881918adf253c46fa9896于2026-11-24T09:02:22.799120+00:00返回succeeded，原网址和public权限保持。内容compression-2cd22a54d5aefdb636f4，UI 2d7d5c5e2f9580b015b2。

正式浏览器确认六主题、11月1—24日窗口、649/147/21/15计数，16篇学术卡与15个本月产业事件，所查导航无控制台错误；完整报告已打开。原始资料、发现池和章节审阅仍按下文限制，不声称全月穷尽或独立复现。合并保留了远端算子洞察、调度中英文地图和11月Agent研究；既有用户CSV换行变化未提交。

Windows官方helper打包失败后，使用同一已推送提交的LF静态Git归档，2533文件逐个匹配Git blob；本次152037426字节压缩归档原生保存成功，archive_storage非空，随后正式部署。不要套用v37“归档上传失败”的旧状态。回执deployment/compression-november-publication-20261124.json，采集审计docs/monthly-acquisition-review-20261124.json，验收docs/monthly-insight-local-qa-20261124.json；维护方法docs/MONTHLY-INSIGHT-UPDATE.md。

# Agent调度11月洞察已发布v39（2026-11-24）

内容主仓33ffe1a，镜像2ff3edf；部署appgdep_6b055181e0a481918dbcf43d5a51744e成功。窗口11月1—24日，9项新一手资料（4预印本/4工程/1事件），累计34项、50条路线关联。28个持续来源仅追加4项定点核查，其余保留原日期，不能宣称全源扫描。三项穿刺建议围绕CAAS、缓存亚稳态预算、Duru/Fairway及昇腾RC工程前提；无云核实测结论。

当前可编辑数据仍在research/agent-scheduling；monthly-selection.csv管理本月精选，monthly_report.py负责综合判断；history/2026-10保存旧表，网页归档保留当时建议。根构建、根校验、Agent校验和645条地图/页头英文契约通过。线上实点三个研究专题和来源→动态→综合判断链路；原网址公开权限保持。回执deployment/agent-november-20261124.json，详见docs/AGENT-NOVEMBER-2026.md。

Sites helper的归档使39个旧散列资源出现CRLF差异；从同一已推送镜像提交以core.autocrlf=false/core.eol=lf重打包后，83文件逐一匹配Git blob，再保存发布。保留这种字节核验，不能误把helper执行成功当成归档字节一致。

# 11月月内综合洞察已构建（2026-11-24，待正式发布回执）

本期窗口11月1—24日，scope `ic-2026-11-reviewed-20261124-v1`。75登记核心入口中70取得索引/发布列表，5个arXiv入口委托的批量API遇429；另取HF24个日期列表，649去重推荐、147关键词线索，不能称147篇当月相关首发。21篇回原文、12篇指定章节核查；16篇进入主研读（8重点/7观察/1边界，11章节+5摘要），5篇邻接；15个去重本月产业事件及2个无明确日期既有能力分开。

六主题综合判断、四个跨路线比较、精确版本引用和公开筛选CSV均来自唯一内容表。新增 `ic_monthly_materials` 和scope可选 `digest_json`，导入器整批预检、可重复执行无变化；默认读最新11月，10月scope/经典专题/七篇论文效果数据与旧报告不覆盖。KV低秩不填权重低秩缺口，跨请求缓存池不强归GQA/MQA。原始响应/全文留在ignored .tmp；不提交全文、凭据或独立演讲稿。

见 `docs/MONTHLY-INSIGHT-UPDATE.md`、采集审计与本地QA。真实浏览器查11月动态/报告/归档、10月历史附件、中文与英文、QDA笔记；390宽无整页横溢。检查通过不表示全领域穷尽检索或独立复现。用户scheduling-points.csv换行变化保留不提交；原站共源入口不回写。正式状态随后记录到本期deployment回执。

# v39 算子11月洞察已上线（2026-11-24）

GitHub内容 d2a53fa397109f0bce0eda16079ad48a9f329b9c；Sites源码 08f3f2006e3b9dc3f2567144d0c4a4b10ed5d42f，v39部署成功。12条定向核对的11月动态与4项验证方向已加入本期动态、长期专题和洞察报告；保留10月。线上确认12条动态及事件直达，未独立复现，非全量信息源扫描。维护源 research/ai-infra/operator-monthly-202611.json；详情见 deployment/operator-november-publication-20261124.json。Windows打包失败后使用仓库构建回退。

# v38 算子自动生成专题已上线（2026-11-24）

GitHub内容32c6d8d0ab8a8afa94f489e17711cae40c74c7c3已推送，保留同期Agent语言切换bbce695。Sites源码53263217347575d4adae0a5fefc5555074c8f618经官方helper推送并重开确认。v38部署appgdep_6b05486e8d5081919c4a440c543cfc00 succeeded；正式浏览器确认17条证据、10系统、2026-11-24核对日期、CAKE搜索定位，390px无整页溢出。

沿用七章和计算/通信根技术，增加生成/优化/交付、三维分类、挑战路线、四项对照方向及RMSNorm例子。新增ATRL、AscendEvolve、CAKE、KernelSeek、BIEvolve，分别保留分层指标、缺失SKU/预算、跨提交聚合、人工参与与可靠性边界。为指定一手章节复核，不是全网扫描或设备复现。只维护research/ai-infra/operator*.json与现有渲染器。

Windows官方归档步骤失败，使用同一已推送提交的原生仓库构建回退，archive_storage为空；不可宣称归档已上传。回执deployment/operator-codegen-publication-20261124.json，验收docs/operator-codegen-supplement-qa-20261124.json。公开权限和原网址保留。

# v37 论文效果对照已正式上线（2026-11-17）

GitHub内容提交9d6ed8d500515afaa0a09b5ff03f2646c8cfae3d已推送；Sites官方helper推送并重开确认9d3a0ba6a4c29b3e2dc14b349f196506d823681b。v37部署appgdep_6afbec5604ac8191b6e0b9ce38aceac1于2026-11-17T05:56:44.233263+00:00返回succeeded，原网址与public权限保留。正式内容compression-9c04cc6de7156010a5d6，UI ae62743fe7026e3f68b5。

新增7篇原文、8项实验、13数值指标，显式关联4专题；16专题共用效果对照组件。重新构建、四项主校验、13项效果交互与19项数据契约通过。本地1280×720实点表格快捷入口、AWQ搜索和条件展开；本轮未做窄屏或正式站逐页点击，原生部署成功是上线证据。不冒称604篇月内相关候选已全量精选或本站独立复现。

Windows官方打包步骤失败；从已推送提交生成LF静态Git归档，2525文件逐个匹配Git blob。151481913字节归档经原生工具上传超时，改用同一推送提交的Sites仓库构建回退；保存版本archive_storage为空，不能宣称归档已上传。回执deployment/paper-effects-publication-20261117.json，验收docs/paper-effects-publication-qa-20261117.json。旧站共源入口沿用，无需回写；既有scheduling-points.csv换行变化保留，不纳入提交。

# 论文效果对照本地修复（2026-11-13，尚未发布）

新增唯一表ic_paper_experiments：7篇原文、8实验、13数值指标，显式关联4专题；全16专题共用比较章表格和首屏快捷入口。按source分页、revision校验，不同实验分行、联合W/A/KV只存一次。方法按钮展开完整条件，模型/格式/文本筛选；检索复用可见原卡。新实验均指定章节核对，旧摘要层级不变；AlignQuant激活范围和QuaRot权重联合路线补两条真实来源引用。没有全量精选604篇或独立复现。维护规范见docs/PAPER-EXPERIMENTS.md，证据见paper-experiment-evidence-20261113.md。

本地构建、三项主校验、原16专题loader、15阅读器契约、13效果交互契约、19数据契约、导航和索引自检通过。无浏览器控制工具，本次未做真实页面点击/窄屏视觉验收。部署仍是v36；本轮不改旧正式回执。Sites首次409升级提示，重试拿到codex_auth，但本机Sites1.1.6 helper只接受work_proxy/http_extra_header，正式open在输入契约处拒绝，尚未写Sites源。GitHub fetch也连接失败，未完成远端对账、推送与部署。不要改授权类型骗过helper；修复客户端兼容后从正式open继续，并先核对远端。原站共源入口无需回写。既有scheduling-points.csv用户改动保留，不纳入本次内容。

# v35 月内计数与精选来源已上线（2026-10-30）

主仓内容 cf6a25a5177c2659ddc72ce8b11aaeef2cc2fbb2 已推送；Sites 镜像35a7967a7b1d456ff63022c5e39630875e43125e 经正式helper推送并重开核对。v35 部署appgdep_6ae43854def481919f2cf6f0e0fba9ac于2026-10-30T06:25:53.331323+00:00 succeeded，原网址和public权限保持。内容compression-6d3c3de69a99ce641d45，UI364f2344d8283c5a0f40，保留v34全部量化读者改进。发布前本地实点和窄屏已验收；发布后工具切换，Browser插件缺少browser-client.mjs，未做线上点击复测；匿名HTTP版本端点403不当作正文校验。原生发布成功是上线证据。详见deployment/monthly-corpus-reconciliation-publication-20261030.json与对应publication-qa，不能冒称本轮已在线逐页点击。两站既有共源入口沿用此次CCN发布，无需回写原站。

# 月内计数对账与精选来源纠正（2026-10-30，以下为过程）

用户追问463与422的差异及后续精选来源。旧数应解释为463＝422根技术并集＋41仅扩展；扩展并集59、与根技术重叠18。核对发现CSD被摘要分类排除、SpectrumQuant待核，与旧研读集合不一致。补查精确版本原文章节后，CSD归模型蒸馏，SpectrumQuant明确W4-A4-KV4并关联W/A/KV；两条均仅升至所列方法/结果章节核对，未宣称全文阅读或独立复现。

最新计数为1728＝465相关＋255邻接＋63待核＋945排除；465＝424根技术＋41仅扩展＝424＋59－18。采集截止仍Oct29，补查日期Oct30。明细与旧理由保留在docs/monthly-corpus-corrections-20261030.json，独立复算scripts/audit_monthly_corpus.py。决策哈希含阅读层级/定位/URL/日期，旧摘要重导在写入前拒绝覆盖已核对章节，测试加入CI。

16篇更名为前期研读集合，来源是此前路线覆盖缺口补选，并非从新1728候选全量排名。15首发+1旧文修订；当前6指定章节、10摘要。原有6重点/9观察/1边界为集合内编辑判断，逐篇理由与原文笔记保留；相关归类、优先研读、核实精选、长期专题采纳分开。450篇新相关论文的系统优先级比较仍未完成。不要把页面说明完善写成最终精选已经完成。

build、三项主校验、月度集合/矩阵/当前报告、导航与15项专题阅读器测试通过。本地浏览器实点41篇差集与两条章节记录；1280及390宽检查无整页横向溢出。保留v34全部权重量化改进。GitHub推送不等于Sites上线，正式状态以本轮发布回执为准。

# v34 权重量化三条主线与论文折叠已上线（2026-10-29）

主仓内容 c332bd371d3bd7f387eb6c3c336e9227b190ce8e 已推送；Sites 源 298fab9629bbc3ef7a80eab0e0cf09821ae9fa28 经官方 helper 推送并重开核对，v34 部署 appgdep_6ae38eb2fe148191a0f8396607e44371 succeeded。发布前完整合并 e4a6866 的月内论文总表和 2adecbc 的 v33 回执，保留1,728候选与研究原则；合并后构建、三项主校验、15项阅读器契约、导航和月度总表测试均通过。正式站实际检查三主线/七卡3-3-1、9案例默认关闭、无重复范围标题，并点击挑战→校准和AWQ展开原文证据。手机和部分视图在本地同一交付源验收。UI 23ddf1ba0280b9597fa7，内容 compression-1eecdf6824e0c5f6086c。回执 deployment/weight-quantization-pyramid-publication-20261029.json；线上QA docs/weight-quantization-pyramid-online-qa-20261029.json。原网址和公开权限保持，原站既有共源入口继续使用本次 CCN 内容；没有回写原站、上传私人资料或演讲稿。

# v33月内矩阵与研究原则已公开发布（2026-10-29）

主仓e4a686610e21a41d38c0819652b5e79dc55402a2，Sites源0b692345c15d6e644600bbd9f1cee984f45a8dc5；v33部署appgdep_6ae38c6477a0819197397cc6f537e893 succeeded。正式浏览器确认463归入16专题、四根技术去重422、64待核清单及逐条缺口，八项研究原则可从页脚打开，并要求摘要不足时补查原文；1280宽无全页横向溢出。回执deployment/monthly-paper-corpus-publication-20261029.json及在线QA。64篇原文核查、全新候选的最终精选和全来源覆盖仍未完成，不能因发布成功提升证据深度。

本次自动审批把主仓SHA与镜像opening base混淆而拒绝两次；未改写成错误SHA。先本地固化逐文件验证的镜像，正式helper重开得到新的0b692345 opening result后通过同一正式流程推送。Windows打包失败后对同一已推送提交做git archive；发现Git archive受core.autocrlf影响，使用 -c core.autocrlf=false -c core.eol=lf 后2524个归档文件全部匹配Git blob哈希，才保存并部署。后续不要省略这个一致性检查。

# 权重量化的挑战与路线重组过程（2026-10-29）

用户要求按金字塔原理对应关键挑战与技术路线。唯一源中frame改为表示与编码、误差与质量、执行协同三条主线；七张landscape卡以可选challenge_group字段分成3/3/1，按主要贡献归位，不宣称互斥。表示/准备/运行完整成本作为共同条件，保留原来额外信息计量内容。页面三组标题复用同一frame，挑战直达七个原卡锚点并可返回；部分background/mechanism视图自动切换到可见目标，保留month/scope。

同轮用户要求论文点击展开：9个学术案例默认折叠，一次展开一个，完整机制/结果/引用仍挂载；检索、待读、原card/route锚点、引用往返自动展开正确案例。移除可见的重复研究范围卡，旧scope锚点和联合量化/KV链接保留；搜索索引不再登记该未展示卡。原研究背景、收益和芯片表保留。构建及三项主校验、15项topic-reader契约、reader_journey/expert_navigation通过。实际浏览器检查3/3/1、双向定位、部分视图、AWQ完整展开，390px无全页溢出并修复新锚点被顶栏遮挡。QA docs/weight-quantization-pyramid-qa-20261029.json。待本轮正式回执覆盖发布状态；不回写原站或上传独立演讲稿。

# 月内论文数量矩阵与研究原则（2026-10-29）

唯一新表 ic_monthly_paper_corpus / ic_monthly_corpus_snapshots 记录已登记 arXiv 官方快照的1,728篇10月首发候选；全部按原始摘要归类。463篇对应16专题（含扩展），四类根技术矩阵去重422篇；255邻接、64待核、946不纳入，其中195篇生成式扩散。本月总量仅指这条已保存检索，不是全领域或所有已登记来源。原始26页XML、4,843条摘要/首发日期与哈希已验证，其中月内首发1,728条。

矩阵在本期洞察开头，点数字可查论文与归类理由，独立于下方旧16篇研读集合的scope筛选。新增runtime分页白名单仅限两张表，100行分页；读取失败不显示为零。信息来源页 research-principles 与阅读器页脚提供研究与编辑原则，包含来源、分类、计数、阅读深度、条件比较、精选、专题纳入和可纠错更新。摘要不足先补读原文，未核实不能自动入图。

64篇原文核查、本轮最终精选、全来源覆盖与设备复现均尚未完成，不得宣传为全部全文已读。详见 docs/MONTHLY-PAPER-CORPUS.md 与 docs/monthly-paper-corpus-qa-20261029.json。发布回执以 deployment/ccn-publication.json 为准。已保留远端24ad2aa之前的背景/原则/范围与报告改进。

# v32演讲准备关联修订已上线（2026-10-29）

最终内容主仓24ad2aa575840670b0db9ef9ea40ece696c746d3，Sites源d12256a58f5defa23dcb369444de658570972a0a，v32部署appgdep_6ae384ff2dfc8191bf203a9ec3e5a619 succeeded。原网址和public权限不变，原站已有共源入口沿用本次内容。HTTP确认三页200及UI af66302ceeeddd9a24fc、内容compression-651c78ddf90575395cd7。正式浏览器确认范围位于原理后且只一个标题、calibration为问题/做法/10月/判断、A100稠密峰值与W4A16边界、当前报告16条论证且不自动挂旧slides。独立演讲稿最终16页已核验，不在网站仓库和发布包。回执deployment/speech-flow-publication-20261029.json；QA docs/speech-flow-online-qa-20261029.json。下方待发布文字为本轮历史过程。

# 演讲准备的阅读与报告修订已发布v31，顺序与标题补丁待发布（2026-10-29）

追加反馈：研究范围已移到基本原理之后，与四类挑战同章，名称“研究问题与挑战”；背景仍保留意义/收益/芯片事实，芯片在范围前。部分视图的原理链接直达principles-brief、问题链接直达scope，旧锚点继续保留。ReQuant并入校准路线的做法，不再单列前期段落；中英文均先10月进展再研究判断。量化收益增加“权重读取流量”和“低比特算力”：A100 Jun20单GPU稠密INT8 624、INT4 1248 TOPS，明确原生操作数/内核条件和W4A16浮点反量化边界；渲染引用同一既有A100官方来源。独立稿同步补入[15]并重新渲染核验。

用户截图指出“研究范围”在章节与内卡重复。weightTopicCards沿用基本原理卡的已有去重方式，不再为 parameters-precision__insight_scope 输出内层h4；外层研究范围标题及三个研究问题正文、引用均保留，源卡名称不删。阅读器、导航与原版交付校验通过。独立演讲稿已完成五轮内容与表达迭代、技术/管理阅读双视角审查，最终16页均经PNG视觉检查；稿件和内部QA仍只在仓外deliverables。

v31部署appgdep_6ae37fa542b08191b365c6bc406fd934 succeeded，主仓945c490c5b2ff7cebfe1fbc022ee2fb54bb6497e，Sites源acea6ec56d5931f8e4b1d6e7df4ec053b21f9e81。正式浏览器已读取16篇当前报告、6/9/1分层、真实审阅深度和历史附件标记；实点CurveTQ论证锚点，目标位于视口top85px；权重量化页面确认“前期进展/10月进展”分别显示。上线检查又发现校准路线将10月段落放在研究判断之后；现已在唯一源改为前期→10月→研究判断，待本次增补发布。完整回执待最终部署统一记录。

独立演讲稿位于主仓外的 deliverables/推理压缩演讲稿-20261029，不放入网站或发布镜像。网站研究背景先解释权重量化的容量、搬运与有条件的执行价值，再给芯片事实和研究范围；保留原有背景说明。非权重专题返回技术专题目录，阅读指南与五个主入口一致。

当前月度报告直接复用已维护的 monthly_route_insights 与同版本事实引用，显示16篇、6重点/9观察/1边界及4关键章节/12摘要的实际审阅深度；旧PDF/PPT保留为历史附件，不自动当作当前精选报告。新增 scripts/test_current_report_synthesis.cjs 验证真实表关联、中英文、来源版本、锚点和历史隔离。

权重量化三张路线卡区分10月进展与前期工作：ReQuant为8月前期进展，XOR-Trellis按9月30日首投；Beyond 4 Bits、StagQ/CurveTQ、OSFP4的10月事件仍沿既有引用。10月29日是核对日期，不能将补读写成首发。未新造论文或宣称完成新一轮全网检索/全文研读。构建、主校验、压缩/原版阅读器校验及报告/归档/导航定向检查通过。此处待发布状态以最新正式回执替代。

# v30 芯片表稠密口径已发布（2026-10-29）

主仓 6bd13524fd5c25b5ab968e8a6a4c577c54f44bb6 已推送；Sites 源 3bd6594a94e990e0577c523464bfd00f4c89be28 经官方 helper 推送并重开核对。v30 部署 appgdep_6ae37b9bbe2081918ca516c164906559 succeeded。正式站浏览器确认 NVIDIA 表每种格式只有一个稠密峰值，A100 INT4 为1,248 TOPS；caption 明确排除结构化稀疏折算。对象矩阵和16专题对应关系仍在。截图及QA见 docs/dense-chip-peaks-online-qa-20261029.json；回执 deployment/dense-chip-publication-20261029.json。本次发布从已验收主仓提交读取不可变dist blobs，未包含同期尚未提交的 current-synthesis/focus-ui 编辑。

# 芯片峰值的展示口径（2026-10-29）

用户指出每种格式并列两个算力值容易混淆，要求统一数值。英伟达主表改为单 GPU、稠密 Tensor Core 理论峰值，每种格式仅列一个数字，不并列结构化稀疏折算峰值；不同格式仍分别列出。A100 INT4 主表为 1,248 TOPS，不使用 2,496 TOPS。已重新核对 NVIDIA A100 Jun20 数据手册 p1 SYSTEM SPECIFICATIONS：INT4 1,248 / 2,496 TOPS，后者脚注 Structural sparsity enabled；结构条件核对 NVIDIA Ampere 架构官方说明的 2:4 模式。原文和引用保留，两列表格不变。只是统一主表展示口径，没有重新测量算力或承诺实际推理加速。

# v29 压缩对象矩阵已发布（2026-10-29）

主仓 2d6de56737b1070a48a24f91d13dbaccfbe5acd1 已推送；Sites 源 c4cbe00fbd25b7473cbe77c8a1d6b8395ab63bb4 经官方 helper 推送并重开核对；v29 部署 appgdep_6ae378ff91f48191aef41b8bd414baad succeeded。原网址与 public 权限保留，原站已存在的共源入口沿用本次内容。3×4 对象矩阵与4个关联方向对应全部16专题。正式站浏览器已确认三行四列矩阵、16 个唯一专题名称、一个目录入口；实点进入专题目录，确认 16 项及权重量化链接保留 month/scope。 回执 deployment/map-object-publication-20261029.json。

# 技术地图增加压缩对象矩阵（2026-10-29）

用户要求地图能按压缩对象划分并对应技术专题。四条根技术说明保持，在下面增加“压缩对象 × 根技术”矩阵：权重/激活/KV 三行、量化/稀疏剪枝/蒸馏/低秩四列。名称与归属直接读取既有 ic_compression_topics、ic_map_terms，不建立第二份目录。12 个主矩阵专题和 4 个关联方向共覆盖现有全部 16 专题；地图仍只保留一个进入专题目录的链接。蒸馏边界直接读取已维护的 taxonomy，避免把特征监督等同直接张量压缩。真实浏览器已实点地图→目录→权重量化；390 窄屏没有全页横向溢出。验收 docs/map-object-matrix-qa-20261029.json 和截图；矩阵/归属/去重、旧锚点、reader_journey、expert_navigation、build、verify 与 original_reader 检查通过。发布状态以正式回执为准。

# v28 主导航顺序已发布（2026-10-29）

信息来源→技术地图→本期洞察→技术专题→洞察归档，已同步 index/topic/monthly 和基础原理页 fallback。中英文顺序一致，原有链接和选中状态保持。build、verify.py、verify_original_reader.py 与 reader_journey（含基础原理 fallback）通过。内容主仓 ecf02f32dc42718eab99413ade09d7f9d1089469 已推送；Sites 源 e963c1d4089954d3a6ac3ff5971bfb3dc6cdc056 经官方 helper 推送并重开核对；v28 部署 appgdep_6ae376ebc3688191b0aeea220ffd2342 succeeded。正式站 HTTP 200 验证三页 HTML、原理页备用导航和 UI 版本 056d45ef9a6a79715c17。使用 Sites 返回的验证凭据，仅在内存/隐藏 stdin，未持久化。未进行浏览器点击验收。回执 deployment/nav-order-publication-20261029.json；证据 docs/nav-order-online-qa-20261029.json。

# v27 已发布（2026-10-29）

主仓 be0a2ec 已推送；Sites 镜像 99d6879c1deb22bbf0763fa45b574c9eaf7e064b 经官方 helper 推送与重开核对；归档保存 v27，部署 appgdep_6ae374a726948191b260102a1d2f85a0 succeeded。月度 16 篇论文/5 项产业发布、分层筛选、地图精简与权重量化背景恢复均已交付。public 权限不变。直接匿名请求版本文件返回 403，本轮未完成浏览器点击验收；不要沿用旧 QA 冒称新版已逐页实测。正式回执 deployment/ccn-publication.json。

# 月度筛选与权重量化背景恢复待发布（2026-10-29）

用户明确要求合理筛选并上线。本轮已在唯一维护源完成实质采纳：月度论文从 6 到 16（15 首发、1 修订），产业发布从 2 到 5。论文分为 6 重点/9 观察/1 边界，原文深度为 4 关键章节/12 摘要；对象关联为权重 12、激活 1、KV 4，跨对象不重复计论文。新内容补充 DualQuant、CurveTQ、RoLaQ、CSD、BARQ、SpectrumQuant、BELT、DCKV、DropKV 和语音特征蒸馏；量化产物功能失败降为边界案例。新增 vLLM-Ascend rc1、NCNN 20261020、CUTLASS 4.8.1 官方发布，未把构建修复 rc2 另算算法进展。事实依据是当天既存的一手摘要和官方发布响应；不宣称本轮网络重抓成功、全部候选已重新研读或独立复现。

维护源保留入选层级、逐项理由、版本与条件。页面首屏仅展示重点进展，学术部分包含全部已选材料；统计与筛选更新保持一致。新增 `scripts/test_industry_reader.cjs` 对实际表数据运行真实阅读器契约，发现并修复新增产业审阅标记不匹配的问题。产业来源生态分类沿用原来源定义，不被单次发布覆盖。筛选说明见 `docs/MONTHLY-SELECTION-CURATION-20261029.md`，决定和哈希见 `docs/monthly-selection-curation-20261029.json`；之前审计明确标为补充前快照。

用户又指出权重量化研究背景只剩芯片表。当前代码原本把简写的 why 段放在两张芯片表之后；已按用户截图恢复完整三段说明，并单列“为什么研究权重量化”，顺序为背景说明→芯片支持格式与算力→研究范围→量化收益。正文默认展开，引用位于完整段落之后；部分视图的研究背景入口指向说明开头。原芯片表与研究范围锚点保留。`test_topic_reader_five_rounds.cjs` 增加真实背景渲染检查。

本次 build、verify、compression、original_reader、expert_index、inventory、月度组织、导航、报告、专题与采纳前置校验均通过；真实浏览器验收因自动审批服务超时未完成。Sites get_site/credential 多次 HTTP 连接失败；普通 Git fetch 报 getaddrinfo thread failed，升级网络命令的自动审批超时，未执行。不是安全拒绝，不需要再次索取发布授权。没有保存/部署新的 Sites 版本，不写成功回执，不使用旧地图归档假装当前内容已上线。发布仍要推送最新主仓、重开官方 Sites helper、同步镜像、核对精确 SHA、归档/保存/部署并检查线上。上次已确认成功仍是 v26。

# 技术地图精简与月度精选审计待发布（2026-10-29，以下为前一阶段）

地图已改为四条静态分支和一个技术专题入口；16 个完整专题、研究速查和旧锚点保留。GitHub 地图内容 29a7d39d4f6498f9a634867a1883b370db13a1e8 已推送。Sites 镜像 9bdb5adbea31e4312f84c9a8dba9e7f3e6278175 已经官方 helper 推送并重开核对远端；对应归档 ccn-simple-map-20261029.tar.gz 两次 native 保存上传失败，没有确认保存新版本，没有部署。随后 get_site 也出现传输连接失败。最后一次成功确认线上仍为 v26，不得将这些修改说成已上线。

用户随后质疑本月仅六篇且不具代表性。本轮审计确认这是首批采纳，并非全域候选排名：本地摘要快照 4,843 项，月度相关首发候选 656、修订候选 72；这些是既有分类判断，非独立验证的完整覆盖。当前六篇为五首发/一修订，四篇关键章节核对/两篇摘要；全部关联参数对象，激活和 KV Cache 未覆盖。BARQ、CurveTQ、SpectrumQuant 有本地摘要记录但未入当前精选，不能冒称已完成代表性补齐。

新增 docs/MONTHLY-SELECTION-AUDIT-20261029.md、可重算的 scripts/audit_monthly_selection.py 及统计 JSON。月度页统计改为“当前精选论文”，显示阅读深度；已有范围说明移至首屏；修复 2:4 标题截成 2。构建、verify.py、verify_original_reader.py、reader_journey 和 monthly_organization 检查通过。新增月度 UI 浏览验收两次因自动审批服务超时未完成；这是工具超时，不是对动作的安全拒绝。

这些月度修订晚于上述地图归档，下一次发布必须从最新主仓重建、推送并同步镜像，不能只上传旧地图包后称月度修订也已上线。未自动导入本地候选，不传原始私有资料，不写成功发布回执。后续需要按审计中的覆盖矩阵和技术增量规则继续实质筛选，而不是只增加免责声明。

# CCN v26 导航调整已上线（2026-10-29）

按维护者最终要求保留五个主入口：信息来源、技术地图、技术专题、本期洞察、洞察归档。技术专题是独立检索视图#view-library，16个专题支持问题搜索、压缩对象/技术路线筛选；地图仍一跳直达完整专题。研究速查复用原索引，移到专题目录下，不另建内容源。

本期洞察内只有本期动态#view-updates和洞察报告#view-home；归档#view-reports独立，不放在本期的子页签。旧hash、年月范围、PDF/PPT入口保留。index/topic/monthly及基础原理页头一致；详细页返回目录会清理topic参数。新增兼容、选中态及入口数量回归检查，浏览器已实点目录/地图到正文、筛选重置、本期两栏、归档独立及返回。

主仓内容f199e3533b9d5b0fafd61136bd5917beef6392b7；Sites源52ca42b10bd9870f19aeba4fcf0feb8c99157816；v26部署appgdep_6ae33c24178c81919a5a74535fb51ece succeeded。保留v25最新研读材料，内容版本compression-dbdb11902f6af265fc8d，UI版本50daeeb20f9e5e390238。回执deployment/ccn-publication.json及deployment/navigation-publication-20261029.json；验收docs/compression-navigation-qa-20261029.json。未重制PPT、未改原站入口或TableGit。

既有研究问题—挑战—路线映射整理不在本轮导航范围。

# CCN v24 已上线（2026-10-29，优先于下方记录）

信息源入口已紧凑化：主页保留完整地址，学科按短标签排列，RSS默认收起，其他多入口来源默认显示两个，其余在单层展开中保留。arXiv入口区在1280宽由605.1px缩至168.9px，全部12个链接（含17篇文献的记录入口）保留；RSS五个入口已实际展开核对。学术表按论文入口、评审与版本、学术会议三组稳定排列，核心组数2/1/9、全目录2/1/11；会议筛选实际返回9项。

内容主仓b5776fd75457f3453bb0c127079378844ec0469d；Sites源f7460ec8f0286b3fe946a55127e1864096f262cd已推送并核对。v24部署appgdep_6ae332ab4e248191b4db13c7f0d98b09 succeeded，网址与public权限不变。线上分组、arXiv入口与RSS操作已核验，无横向溢出；记录docs/source-links-compact-qa-20261029.json、deployment/ccn-publication.json。未改TableGit或原站入口。

研究问题—挑战—技术路线的主线映射仍待重构，不在本次信息源布局修改范围。

# CCN v23 已上线（2026-10-29，优先于下方故障记录）

用户要求重新发布。本次 Sites 源码服务已恢复；官方流程推送并核对远端源提交 0039c32dcc702f24520e949f48e996fedd3bb3f6。Windows 打包失败后，从同一干净已推送提交导出并校验 2265 文件归档，保存 v23 并部署 succeeded。原网址和 public 权限不变。GitHub 网站内容为 4f5cb353be9f7c9d29c853d4f57ae91adff375a1，内容版本 compression-1e2305465731f94c949a。

线上实测确认：信息源为学术/产业/热点三个独立表；1280 宽左边距约25.6px且无横向溢出；本期动态为速览/学术/产业/热点/补充资料；权重量化研究背景先芯片、再范围；昇腾顺序910B/950PR/950DT/310P，两列表格；技术进展先学术后业界。回执 deployment/ccn-publication.json；验收 docs/ccn-v23-online-qa-20261029.json。原站七入口此前已指向CCN，本次未重发原站或改TableGit。

仍待处理：用户提出研究问题—挑战—技术路线的主线映射不清，尚未重构，本次发布只含已确认的页面、排序和内容更新。直接Python获取发布标记返回403，网页浏览器内的公开阅读器已通过实际验收。下方500及待发布记录为历史。

## 线上发布源码服务故障已复核（2026-10-29）

用户要求完成线上更新。本轮确认账号为owner，站点public且最新已保存版本仍v22；GitHub主仓2da0546与远端一致，待发布2264个静态文件与已推送内容4f5cb35逐文件哈希一致。新凭据、官方打开流程、独立HTTP客户端均复现源码服务500；只读git-upload-pack / git-receive-pack握手错误请求编号a5216332a87ddbc9-FRA、a52163407f0e0db6-FRA。不是代码构建阶段的报错。

未伪造已推送SHA、未用旧源码SHA绑定新归档、未开始部署，现网仍保持v22。完整证据deployment/online-publish-diagnostics-20261029.json；待发布镜像本地0039c32与此前内容保留，服务恢复后核对远端再继续官方发布。凭据只在内存，不写Git或日志。

## 排序与来源页宽屏修订待上线（2026-10-29）

最新内容4f5cb35已推送：芯片表顺序910B/950PR/950DT/310P；技术进展先学术再业界（含格式对照表列顺序）；研究背景先芯片格式与算力、再研究范围、再容量收益。来源页宽屏双重居中已修复，1920宽浏览器实测左侧310px→32px；仅在云核无左目录的report页面解除Shell限宽，其他专题目录保留。构建与导航检查通过。

最新Sites镜像本地0039c32，远端仍2e147fd；官方推送依旧HTTP500，没有保存或部署未推送提交，现网仍v22。详见deployment/order-layout-publication-20261029.json。此前月度整理也包含于当前构建，后续从最新GitHub构建并统一发布，不能拿旧镜像覆盖新内容。

## 本期动态与芯片算力修订待上线（2026-10-29）

本期动态按本月速览、学术、产业、热点、补充资料重组；旧产业能力与本月发布分开，删除多专题重复正文，月度筛选不再途经地图启动器，论文冷加载不再显示无关摘要。权重量化两列硬件表补齐官网算力，950采用白皮书表3-1的Cube口径。主仓内容提交6822fdd已推送并通过检查、浏览器筛选归零/恢复及两列表验收。

Sites发布未完成：官方Git接收连续HTTP500，镜像本地60a4c2e尚未确认远端，重开读取的FETCH_HEAD仍为v22源2e147fd。没有保存或部署不匹配版本，现网仍v22。详见deployment/monthly-formats-publication-20261029.json。继续使用同一项目、同一镜像核对后续推送，禁止误称已上线。隔离本地预览端口8793为用户审阅暂留；若不再需要可停止此端口的自建Python服务。

# CCN 维护交接 · 2026-10-23

## CCN v19 门户标记已发布（2026-10-25）

推理压缩与算子统一使用data-research-status=detailed黄色标记；仅表示已有专题洞察。两个算子入口都为“查看专题洞察”，其他四类未升级。内容提交36439f43d9e221dbb90e0cf5a6d6e1e804e594e3、Sites源a772229975cfb5176c123834a228e50e2d0fb420，v19部署appgdep_6addcc5f9a688191b989f29fdb52ce75 succeeded。线上实际颜色完全一致，两入口进入对应七章专题。回执deployment/ccn-publication.json、docs/ccn-v19-atlas-qa-20261025.json；原TableGit未变。仍从隔离发布副本维护，保留共享旧工作目录未提交内容。


## CCN v18 已发布（2026-10-25）

用户授权更新Git并发布CCN；内容提交84acb546f3eba381ae219a4fa9b92e2411f8bd85已推送GitHub，官方Sites源b82f3e42a512cecdbd610b8c9687810a7ee6e4c1、v18部署appgdep_6addaaf920448191aada6aaa2113b3c0 succeeded。线上五栏目和十二专题、四项速览、共享CSS、锚点及筛选/检索实测通过；记录docs/ccn-v18-online-qa-20261025.json。以最新v17为基线选择合并，保留来源核对记录分离与Agent改动。原TableGit未变。共享主工作目录保留旧HEAD和未提交改动，不能拿它整体覆盖远端；发布使用local-releases/ccn-public-20261023隔离副本。回执deployment/ccn-publication.json。


## 算子专题格式发布准备（2026-10-25）

用户已授权更新Git并发布CCN。本次在最新main上选择性合入算子五栏目、十二专题七章、四项速览、证据导航/待读/检索及共用topic-studio.css；完整保留v17来源记录分离及Agent改动。维护入口和桌面验收见docs/OPERATOR-COMPRESSION-FORMAT-20261025.md和docs/OPERATOR-TOPIC-SHARED-FORMAT-20261025.md。部署结果以deployment/ccn-publication.json与后续发布回执为准，原TableGit不改。


## 当前状态

工作目录为CCN-insight，分支main，存在大量历史及本轮未提交改动；不能把工作树等同于已合入、已推送或已发布。用户要求当前迭代本地审阅。原站保留，未经新授权不发布。

## 已完成与入口

- 推理压缩平台继续全范围改造：见 `docs/COMPRESSION-EXPERT-PLATFORM-20261023.md`。16专题有三项判断/两项具体对照；15份挑战矩阵；8条空缺路线与17条同源案例绑定补齐。当前209卡、482有效引用、36路线、198索引条目。新增/复核材料为指定章节，未全量全文审阅；旧论证不相干/重复引用已软删除重绑。三表类型筛选、地图知识状态与30案例快捷入口、动态事实直显、报告三选择/六论证/紧凑原文索引、六版归档、基础速查均接通。浏览器记录在 `docs/compression-platform-browser-qa-20261023.json`；桌面截图独立复核。报告旧二维grid和点击冒泡重置已修复。PPT文件未重制，未推送/发布/回写原站。内容版本 `compression-6c9aee3faaebb982df29`，读取修订 `1f67815ded0b9185a001daad3270625b6af28073`。新回归 `test_compression_depth.cjs` / `test_report_archive.cjs` / `test_foundations_quickref.cjs`；`refine_reader_copy.rebuild()`现同时重建基础课bundle。后续仍先核对实际服务8787是否运行。

- 用户认为深色版不美观，本轮另做专题视觉修订：`topic-studio.css` 仅接入 `topic.html`，浅色阅读、紫蓝点缀、张量页首插画，取消正文与侧栏重复目录；权重页不再重复显示页首判断，并统一七章目录。KV 量化分镜明确标为 KIVI 示例，图示逐通道 K、逐 token V 与高精度 residual，未将 QJL 等路线拼接为一套流程。见 `docs/COMPRESSION-VISUAL-STUDIO-20261023.md`。仍仅本地、未推送或发布，视觉方向尚待用户反馈。
- 追加五轮推理压缩专题打磨（不是算子页）：`docs/COMPRESSION-FIVE-ROUNDS-20261023.md`。当前190卡、443引用、179个可定位检索条目。四张案例/工程卡由指定原文补强；DeltaLog作为状态写回的关联边界进入紧凑架构，没有归为量化或新架构。
- 论文盘点：16,148个按编号/链接去重的论文标识，含异常及尚未确认压缩相关记录；38篇有阅读摘要，61篇被专题引用（34含指定章节核对、27仅摘要）。这些来自不同维护记录，不是严格递减漏斗。不能说上万篇已吸收或全文读完。`scripts/audit_compression_inventory.py` 随reader构建输出公共汇总，完整本地审计见docs。
- 已有四步资料的11个通用专题增加SVG分镜，四步文字同时展示，带播放/暂停与步骤切换，尊重减少动态偏好。4个construction专题没有编造steps；权重量化继续使用共享基础课。深蓝/青色页首、清晰来源条、同页跳转及紧凑方法索引已接入。仍仅本地，未提交/推送/发布。
- 推理压缩唯一内容源：`data/compression/tables/`；阅读器：`original-reader/site/business_insight/cloud_core/`。
- 信息来源三张独立表，各自搜索/筛选，同主体多入口归一行。
- 16专题增加研究速览、证据导航与本浏览器待读；10条跨来源Flint定位修正。详见 `docs/EXPERT-QUALITY-20261023.md`。
- 仓库级skill入口：`.agents/skills.registry.json`，构筑/证据/经验三项。新领域模板和经验生命周期已加入，不需要复制个人skill库。
- 三条实践经验目前为proposed；自动验证不等于维护者接受。
- 技术地图新增跨16专题的资料检索，178条可定位资料；来源审阅范围、待读与打开后修订语义独立。索引由 `scripts/build_expert_index.py` 构建，不是编辑源。
- 洞察报告逐篇列出当前v6的三篇条件优先论文，六条论证及三份建议实验直接展示。保留原PPT与其他入选研究，不把借鉴技能记作已重做PPT。
- 方法借鉴与实际执行记录在 `docs/MOZHI-PRACTICES-20261023.md`、`.agents/skill-provenance.json`；网站Report与可编辑PPT的工具策略写入构筑skill参考。

## 证据与限制

逐页浏览器记录：`docs/expert-topics-browser-qa-20261023.json`。16页的速览、七章与案例锚点已检查；保存、刷新保持、筛选、直达已操作。移动视口请求未实际生效，因此移动端未验收。来源包为摘要级复核，不代表全文复现。全量189张卡片仍需要逐来源持续审阅。

新增 `docs/expert-library-browser-qa-20261023.json` 记录178个索引锚点及16个专题案例的实际滚动位置；节点存在不能代替定位验收。189张canonical卡片中11张未被当前阅读器渲染，索引明确排除并记录。已修复通用专题卡片hash未滚动和连续视图切换后检索入口缺失。内容修订筛选不是发表监测，未通过虚构未来版本作浏览器演示。

本轮最终整站构建与关联校验通过；原阅读器164个源文件、91张本地表及182个已登记资源一致。报告冷深链采用有界两帧恢复，避免shell布局完成前定位；实际标题最终距视口顶部85px。原文链接增大并换行，最终检索/报告截图经独立复核。截图在 `.tmp/expert-{library,report}-20261023.png`；未提交、未推送、未发布。

## 接手与下一步

先读AGENTS和注册表，运行 `git status --short --branch`，辨认并保留其他工作，尤其算子专题。按任务读取窄skill；新极稳课题先确定挑战与路线，使用insight_topic脚手架生成草稿，不继承压缩分类。

可在授权范围内继续补全文证据与移动端验收。候选经验验证后，待真实维护者决策再采用；不得伪造reviewed_by。不要重跑旧日期化润色脚本覆盖现有内容。

## 验证与恢复

```text
python -X utf8 scripts/validate_insight_skills.py
python -X utf8 scripts/insight_topic.py self-test
python -X utf8 scripts/test_insight_workbench.py
python -X utf8 scripts/insight_learning.py validate
python -X utf8 scripts/verify_expert_topics.py
python -X utf8 scripts/verify_expert_index.py --self-test
python -X utf8 scripts/audit_compression_inventory.py --self-test
node scripts/test_topic_reader_five_rounds.cjs
node scripts/test_report_reasoning.cjs
node scripts/test_expert_navigation.cjs
```

页面维护源改动后按build skill中的bundle/build/verify流程重建。预览端口8787需先确认仍监听；服务终止不能以缓存页面作为最新验收依据。单纯本地http.server不提供维护与发布API。Git推送与公开部署均未执行。


## 算子五轮迭代（2026-10-23）

算子13页本地完成五轮内容/证据/判断/视觉/实点验收，详见 `docs/OPERATOR-FIVE-ROUNDS-20261023.md`。新增维护源 `research/ai-infra/operator-expert-guide.json`，source累计67项、机制证据33条，代码生成仍为横向方法。保留计算/通信两分支，不导入旧expert快照覆盖当前正文。CSS/JS已按内容散列版本；浏览器旧资源缓存曾影响初检，最终复查已确认新版本。整站构建及原阅读器/压缩/地图验证通过；后续算子增量构建也通过。未推送、未发布、未改原站、未执行设备实验。当前可用预览8787，重新接手仍需确认服务。

## 算子平台结构与证据检索（2026-10-23）

13页本地结构更新完成，详见 docs/OPERATOR-PLATFORM-20261023.md。新增维护源 operator-research-structure.json、operator-judgment-log.json；派生索引 operator-evidence-index.json 只由构建生成。45条事实单源维护，20做法入口、27角色条目、五项真实编辑修订。各机制四主章，旧锚点保留为H3；生成仍是横向方法。浏览器13页、20做法实点、五判断回链、筛选/重置/刷新、390/1440排版已验收，记录 operator-platform-browser-qa-20261023.json。

两项算子验证均PASS。完整构建已运行；门户和技术地图PASS。压缩兼容渲染新增challenges/industry两类已有卡片，曾通过209卡片/617引用校验；随后并行内容编辑使最新全站校验再次不一致（原阅读器content_version、parameters-factorization__dossier_2正文）。不得覆盖其他任务的维护源，也不得声称最新全站已验收。待并行编辑稳定后完整重建复核。未提交、未推送、未发布、未改变原站、未运行设备实验。

## CCN v13 已发布（2026-10-23）
用户明确授权发布。GitHub 内容提交 a7a2dfcb55876afa91dbbe921a2a74a08a5757c3，Sites v13 部署 succeeded。回执 deployment/ccn-publication.json；线上实测 docs/ccn-v13-online-qa-20261023.json。公开站九机制、20做法、45记录、五修订及 INT4/GPU 检索、原始记录直达已核实；原站保持不变。
为避免干扰并行编辑，本次从 local-releases/ccn-public-20261023 隔离副本基于最新 origin/main 构建和推送，保留远端 Agent 提交。共享工作区的旧 HEAD 与未提交改动未重置；后续先比较远端和现有工作，勿以旧 HEAD 覆盖 main。


## CCN 公开发布 · v14

用户已授权本次发布。GitHub 内容提交 `0b5c0d8d478bdebedc483267ddc216762f1c191f`；Sites 源码 `e7b46894c0e5bb568e4fd61d416e096eef24c2f5`；v14 部署 `appgdep_6adba809a1c48191b25bcb8040e126b9` 已成功。公开网址保持不变，原 TableGit 站点未修改。发布回执在 `deployment/ccn-publication.json`，线上验收在 `docs/ccn-v14-online-qa-20261023.json`。统一文本换行后内容版本为 `compression-0c13ebb37577a4899c82`。原主工作目录的未提交内容被保留，发布通过独立 worktree 完成，不要直接重置原工作目录。

## CCN v14 核验完成（2026-10-23）
本轮已将新增报告布局和审阅记录合并入 GitHub main，整合提交 e6058b4。官方 Sites 状态确认并行发布的 v14 succeeded，版本源码 e7b46894c0e5bb568e4fd61d416e096eef24c2f5，故未重复部署。线上三张研究选择和三条原始文献标题均实测 display:block、宽度等于标题容器，记录 docs/ccn-v14-online-qa-20261023.json。回执区分独立验证的 GitHub 整合提交和实际 Sites 版本来源，不声称生成缓存标签逐字节相同。
CCN-insight-site 保存未推送的镜像提交 4727fe9，远端已由并行流程推进到 e7b4689。保留本地提交，不强推或重置；后续请用官方 source helper 在干净目录打开当前源码，或按合并规则处理分歧。共享主工作区仍保留旧HEAD和并行未提交改动。原站未改动。


## CCN v15 阅读链路已修复并发布

用户要求修复点击与阅读主线。基于最新 main 的隔离 worktree `ccn-navigation-20261023` 完成；未重置旧 CCN-insight 工作目录。GitHub 内容提交 `1f2915f81f4adcd5a9c5d0e3e709d7551b084d5d`，Sites 源码 `bfd0f6f5ae023df05fe271f7e4407b5898202849`，v15 部署 `appgdep_6adbbe38ab9c8191a95e5d8dccf91c14` succeeded。

主栏目跨页、HTML/clean URL识别、并排目录高亮、七章编号、整张方法卡片锚点、五类进展子目录与原理返回上下文已修复。首页AI Infra使用本站相对路径，总地图导航明确压缩范围。`scripts/test_reader_journey.cjs` 已加入CI。rebuild现统一刷新内联启动脚本及shell/CSS散列并以LF写入，勿运行旧日期化文案脚本覆盖现有内容。详见 `docs/READER-JOURNEY-REPAIR-20261023.md` 与 `docs/reader-journey-online-qa-20261023.json`。数据仍为209卡/482引用，PPT与原TableGit未改。移动视口和2秒目标未实测；本次自首页实点到课题、AWQ、动态、报告、原理返回和刷新。

## CCN v16 信息来源目录优化（2026-10-25）

用户要求优化来源表格外观。本轮使用隔离 worktree ccn-sources-20261025，保留主工作目录和其他任务。GitHub 内容提交 d91397dd42dd01f1757fd6aa91cc4a5050f585c3，Sites 源码 cf2c82ade1fd30d359b866411d0acaa3cc5cad2c；v16 部署 appgdep_6adda14abd108191a5dc6c50728d27c6 succeeded。回执 deployment/ccn-publication.json。

保留热点/产业/学术三张独立表，来源和链接合列，定位与关注点分列；产业生态仍独立。新增每表重置、字号和宽度优化、紧凑顶部及响应式样式。正文和链接保留，核对记录仍可见。样式源 source-directory.css 通过 refine_reader_copy.rebuild 刷新散列，仅主入口加载；不要运行旧日期化 main。

Chrome 首轮实点搜索、重置、核心/全部来源均通过，另两表筛选未受影响。最终放大字号与收紧顶部后，Computer Use 刷新时因无法确认网址而停止；未继续浏览器操作。最终线上视觉、移动端和产业生态/类型筛选尚未实点复核，不得声称全页视觉验收。构建、verify.py、verify_original_reader.py、verify_compression.py、test_reader_scan_integrity.cjs、test_reader_journey.cjs及JS语法检查通过。详细边界见 docs/source-directory-qa-20261025.json。

推送前已合并远端最新 Agent v35 相关修改，保留其发布文件；本轮未改原 TableGit。官方 Sites helper 已完成提交/推送/远端HEAD校验，但本机打包仍报无详情错误，使用校验后的 manifest+dist tar 包完成保存与发布。仅使用 source-origin.json 记录主源，凭据未落盘。

## CCN v17 核对记录移出来源正文（2026-10-25）

用户批准按建议移走来源页大块核对卡片。renderChannels不再生成source-register-notes；sourceRecordHref保留month/scope/lang，旧source-review与source-paper-entries锚点跳转到source-records.html对应记录。完整21条核对记录与17条文献入口从同一canonical表源派生，由scripts/build_source_records.py随原阅读器构建生成，不建立第二可编辑源，不把日志直接当成动态或技术结论。核对日期及小记录链接仍在来源表。verify_source_records.py已加入CI，检查记录文字、原始链接和记录锚点完整；整站/原阅读器/阅读链校验和旧链接VM检查通过。

CCN v17部署appgdep_6adda62f8ae8819194fe435df8fa39f1 succeeded；GitHub内容0be38e919de94044e306d08087b50070a13bf671，Sites源e09ba9d533e7483fca9b69d38401a32f09ce1977。回执deployment/ccn-publication.json，详情docs/SOURCE-RECORDS-SEPARATION-20261025.md。原站未改。本机记录页HTTP200；Computer Use导航时再次因无法确认网址而中断，未继续浏览器操作，视觉与实点待复核。本轮预览29336已核对命令行并关闭。


## CCN v21：推理压缩展示与统一入口候选（2026-10-28）

CCN v21 已公开发布，GitHub 内容提交 912bb417705b4ab449261dfca10922b76baaceb9，Sites 源 cc29009eaf7116d15c9e0e66f9c30875a7e326a7，部署 appgdep_6ae2597abadc8191950c871ede107fb1 succeeded。回执 deployment/ccn-publication.json，公网记录 docs/ccn-v21-online-qa-20261028.json。报告首屏、三项论文选择、栏目滚动复位、异步标题与中英文摘要、手机角标换行和锚点遮挡已修复。16 专题逐页加载/结构通过；未重新审阅全部论文事实、未重做 PPT、未运行设备实验。浏览器实际下载的 PPTX SHA 与登记一致。

原站仍未切换，不得声称两个公网入口已共源。统一入口配置 deployment/compression-entry.json、生成 scripts/build_original_entry.py；原站候选 Topic be5431cf-c315-4222-869c-1e6b94ca357b，候选修订 a74282fe3a94b066007883a6e1d4192d9c3294c0。两项额外修复分别得到用户明确授权：OCP 单处 Shell 引用、provider 测试四处模拟响应 matched_count。完整全局检查之后仍失败于旧 topic guard 签名检查，未扩大范围或绕过发布门槛；禁止上传私人校验数据仍有效。详见 docs/COMPRESSION-DEMO-20261028.md、docs/COMPRESSION-SOURCE.md。下一次继续必须先读这些记录，保留原站现状。

Sites 的 source 参数是官方工具此前打开仓库的结果，不是将要部署的提交；工具会 saveSource 后返回新的镜像 SHA。曾因基准 SHA 被自动审批误判，检查官方代码和镜像逐文件哈希后同一官方流程获准继续。最终只部署新返回的保存版本，不用 GitHub 的 SHA 替换不同仓库的镜像 SHA。


## 两个入口线上共源已完成（2026-10-29）

用户明确批准：仅发布七个推理压缩入口文件，接受已说明的原站既有全库校验失败，其他栏目不改。原站 works 基于最新 main 137a198（保留另一维护者的会议栏目更新）通过原生、精确路径和 revision fence 应用七文件；发布提交 09f4807303bf872a3f0dd05442f9e45f6ce284a0，归档落点修正 c85a4ef4c8f0d6400821c17b402eb69b6a29850c。随后另一维护者新增 Topic 元数据使 main 前进到 388da58；原生同步检查确认本地/远端一致且干净，七文件内容仍匹配。未强推、未修改全局校验或权限、未上传私人 TableGit 数据。

两个网站首页地址保持不变；原站的推理压缩入口转到 CCN 唯一阅读器。实际 c1b3ie6ayp URL 的来源页（有/无 month/scope）、AWQ 案例、月度证据、基础原理和当前报告均已在浏览器验证；旧 archive.html 最初落到未迁移完整的资料库，现已在同一七文件范围内改为 index.html#view-reports 并实测当前报告/历史版本可见。旧 CCN archive 资料库本身没有在本轮迁移，不要误报已修好该独立旧页。

唯一维护源仍是本仓 data/compression/tables 与 original-reader/site；构建并发布 CCN 一次后两个入口复用同一内容，不再复制正文到旧 TableGit。原站入口配置 deployment/compression-entry.json（archive 映射在 routes），生成器 scripts/build_original_entry.py，回归 scripts/test_compression_entry.cjs。不要把生成的原站入口安装进 CCN dist。CCN 阅读器仍为 v21，本轮不需要重发同一阅读器。回执 deployment/compression-shared-entry-publication.json；浏览器记录 docs/shared-compression-entry-online-qa-20261029.json。

旧 Topic be5431cf-c315-4222-869c-1e6b94ca357b 已仅为清理未提交反向改动而保存为 436e1469f72cdf3b93ace12ed67fc27f48fa5d6c；没有发布这个旧分支，后续禁止误用它覆盖当前 main。上述已发布状态优先于下方/此前“尚未共源”的历史记录。
