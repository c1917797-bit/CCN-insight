# GitHub 主仓库自动发布

## 无人值守的月度追踪

[月度工作流](https://github.com/c1917797-bit/CCN-insight/actions/workflows/monthly.yml) 在 GitHub 托管的 Linux 机器运行。北京时间月末最后一天 23:30 启动，次月 4 日 11:17 按 UTC 事件日期补查上个月。定时执行可能排队，首次部署和修改该工作流时也会触发当月运行。需要补跑时选择 Run workflow，在 main 输入 YYYY-MM。主站的[月度追踪](https://ccn-insight-four.sunshinepmy.chatgpt.site/monthly/)保留历史月份。

### 全文研读与续跑

在 `data/compression/cloud-review-notes/YYYY-MM-decisions.json` 维护当月关键实验。每个问题关联一个带版本的 `paper`，只引用全文已核、页码可查的结果。填写基线、变体、实验设置、核心发现、适用边界和会改变判断的验证。两行 `pairs` 各含指标、单位、基线值、变体值、改善方向（`up` 或 `down`）和原文页码。每行从零开始绘制，不能把不同实验条件下的数字拼为同一对照。归一化的基线应明确注明。切换版本后旧对照自动退出首屏。

云端续读自动把新论文投到月报与匹配专题。新月份尚未编写关键实验时，阅读器从已有全文复核中选择带结果的多模态与文本论文，展示可核对的结论。无实验数据时只显示已有证据，不生成对比数值。校准、调参、局部梯度、训练模块应依论文方法区分。队列中断按已保存进度继续，暂停续读、等待重试和需另行核查可分别筛选。

仅在推送新版 `monthly.yml` 时替换仍在执行的旧版研读任务。例行更新与补查排队执行。拉取源码超时会单独重试一次，已保存的论文进度随主仓恢复。自动提取成对的实验指标要求原句包含具体环境、基线、同单位和方向，并需模型确认。缺少明确对照时保留原文页码。

- 月内 3、8、13、18、23、27 日北京时间 11:17 增量采集。保留月末总查和次月 4 日的补查。北京时间每个偶数小时的第 37 分钟检查队列，有到期论文才处理。定时触发可能延迟。相邻月份轮换，仍需重试的旧论文不会挤掉全部新论文。
- 以 `cloud-monthly/YYYY-MM.json`、原月刊候选清单及免训练研究对照为输入。按论文编号合并，复核绑定具体版本。云端专属 Agent 或部署线索只有出现压缩信号才入队。对所有候选优先交替研读免训练多模态和文本模型，校准、反向打分与有训练对照分别标注。优先级只影响顺序。
- 每轮锁定主仓版本、来源清单和 UTC 日期。最多 12 路逐篇筛读，另按需启用最多 4 路复核。依据已知页数、分块数与断点估算工作量。每路只预取下一篇，全部任务在 UTC 时间轴上错开 5 秒发起 PDF 请求，优先使用 [arXiv 程序访问入口](https://info.arxiv.org/help/bulk_data.html)。遇到拒绝或持续限流暂停该路。定时续读每路最多 100 分钟，采集来源时先读 15 分钟。工作流更新后试跑 6 分钟，发布回读通过后自动启动常规续读。手动选择 resume 可只续读积压。队列为空即停止。
- 第一级覆盖所有入队的推理压缩候选。Qwen2.5 1.5B 按页分块筛读可提取的正文。读完全文与通过证据核对分别计数。通过须核实版本、页数、文件指纹、方法、实验对照、局限及所属专题。最多尝试修复三页扫描文本，首张身份页和核心证据页禁止依靠 OCR 放行。正文不上传，只保留短引、页码和进度。图片和复杂表格仍可能漏读。
- 第二级优先处理免训练多模态与文本模型。Qwen2.5 7B 复核存在争议的归因，并对已通过的论文另核训练依赖、实验条件、量化结果与限制。未确认免训练的退出该筛选。对照必须保留基线和指标单位，表格须有同页标题、明确列名与完整行。条件不清的保留原状态。原文比对通过后才计入重点精读。逐页核对的补录放在 `data/compression/cloud-review-notes/YYYY-MM-focus.json`，绑定编号、版本与 PDF 摘要值。切换版本后不得沿用。
- 重点精读采用 `study-v2`。每篇必须写清核心算法原理、数学公式与符号、伪代码、时间与空间复杂度、可借鉴的创新点和验证方法。绑定同一 PDF 的正文页码。逐篇整理标记为 `source`，算法步骤的简化推导标记为 `derived`。复杂度和迁移建议须与原作者的实验数据分开。算法资料不足时保留已核实的实验，标记 `algorithm_unconfirmed`，不计入重点精读。旧版记录按新标准重查。
- 自动研读先核对作者归属和核心运算。已有推导须逐项符合原文。遇到新方法，从正文中选取关联片段，由同一 7B 模型生成结构受限的草稿，并分四次核对公式、步骤、复杂度和验证方案。任一项缺乏依据就不展示推导。这些检查不能替代独立复现。月报的 `#algorithms` 目录、当期页面和技术专题复用同一记录。专题链接带 `reviewMonth`、`reviewPaper` 和 `algorithm=1` 可直接展开。
- 第三级将同一专题下的两项精读结果关联起来。编辑对照保存在 `YYYY-MM-synthesis.json`。自动建议限于同一模态、不同论文、有互补实测指标的组合，至少一篇须经过自动定量复核。明确列出验证方案和什么结果会推翻判断。原文结果不能写成本地实测，不能跨配置合并加速比。旧版论文的判断不会自动迁移到新版。
- 全文初筛后在 `data/compression/cloud-review-notes/YYYY-MM-rechecks.json` 补记逐篇复核结果。按 arXiv 版本和 PDF 内容指纹同时匹配，保留初读记录。填写训练条件、核对页码、判断依据、所属专题和日期。方法与评测均须有完整实验和五项算法说明，评测单独标识。对照阅读需要说明未入选原因。重新发布或继续云端队列时，同版已复核论文不重复占用二次研读名额，换版后重新核对。月报 `#rechecks`、本期洞察和专题共用同一份记录。
- 每轮通过后，`ccn_cloud_render.py` 将同一份记录送到本期洞察和技术专题。按版本检查精读清单、专题计数、跨论文页码与链接，再核对两个站点的发布版本。可运行 `node scripts/test_ccn_period.cjs` 检查跨月跳转。
- 每篇写出独立进度。复用同一 PDF、解析文本和程序版本下的分段判断，二次复核扩大候选范围并加入同页上下文。汇总只合并所属任务的相应版本和轮次，拒绝越界、重复和过期结果。某路失败时保留其余任务的有效结果，缺失部分由后续队列重新分配。统一构建校验后同步到本期洞察和对应专题，再回读线上版本、逐篇索引和专题链接。
- 从 `data/compression/fulltext/YYYY-MM.json` 生成逐篇状态、研究判断及专题入口。网络暂错按退避间隔重试。连续两次遇到相同的缺页识别、归因或证据问题，转为待核，避免同一模型反复阅读相同输入。更换论文版本或升级协议可重新处理。核到证据但无法归类的论文保留三条依据，在 `data/compression/cloud-review-notes/YYYY-MM.json` 以含版本的编号补入 `topics` 即可重新归类。已确认范围外的记录留在清单中。同版全文通过后替代摘要。来源抓取日期和研读日期分开记录。
- `pdf-v1` 按原始 PDF 的文本分块执行自动检查。`page-review-v1` 用于单篇逐页研读，必须保留原始文件摘要值、版本和原文页码，阅读单元数与 PDF 实际页数相同。单篇补录须核对全文、三处短引、对照条件及研究局限。无论哪种方式，页面都标注实际复核方式，不将论文结论标成本地实测。仅解析文字无法保证读懂所有图表。
- 发布仅提交当月的来源文件和研读进度文件，自动调用 build.yml。发布后按主仓提交号验证两站，再逐项核对线上月报、专题与清单。运行 `python -m unittest discover -s scripts -p 'test_ccn_cloud_*.py'` 和 `node scripts/test_cloud_review.cjs` 验证。失败可在 Actions 针对相应月份补跑。每次编辑前同步远端。

需要补充论文判断或纠正归类时，写入 `data/compression/cloud-review-notes/YYYY-MM.json`。以完整的论文版本为键，并核对方法代码。只有已有复核记录、论文版本和方法都匹配才会采用。月末重跑保留这些批注。

维护入口包括 `scripts/ccn_cloud_academic.py`、`scripts/ccn_cloud_industry.py`、`scripts/ccn_cloud_month.py`、`scripts/ccn_cloud_analysis.py` 与 `scripts/ccn_cloud_render.py`。运行 `python -m unittest discover -s scripts -p 'test_ccn_cloud_*.py'` 进行离线回归。自动更新会向 main 增加内容提交，下一次本地编辑前先同步远端。

主仓库为 [c1917797-bit/CCN-insight](https://github.com/c1917797-bit/CCN-insight)。自 2026 年 12 月 29 日起，向 `main` 推送或合并网站内容、数据和前端改动后，GitHub Actions 自动发布 [CCN 主站](https://ccn-insight-four.sunshinepmy.chatgpt.site/) 与 [Agent 调度独立站](https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/business_insight/cloud_core/agent_orchestration/)。运行在云端，维护者无需保持电脑开机。其他分支和拉取请求仅构建与校验。Irigit 的独立服务和资料采集任务保持原状。

## 日常维护

1. 在主仓修改原稿。推理压缩的数据在 `data/compression/`，阅读器在 `original-reader/site/`，AI Infra 原稿在 `research/ai-infra/`，Agent 原稿在 `research/agent-scheduling/`。生成页会在构建中重写。完整保留仓库跟踪的 `dist/` 静态资源，包括首页的 CSS 和 JS。
2. 可在本地运行 `python scripts/build.py` 和 `python scripts/verify.py` 预览。构建先生成最新数据视图，再生成 AI Infra、主站与 Agent 独立版本。
3. 合并或推送到 `main`。打开 [Actions 发布记录](https://github.com/c1917797-bit/CCN-insight/actions/workflows/build.yml) 查看对应提交。正常情况下无需再操作 Sites。检查 `release` 成功，且 [CCN 状态](https://ccn-insight-four.sunshinepmy.chatgpt.site/__ccn/status) 和 [Agent 状态](https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/__ccn/status) 中的 `ready` 均为 `true`，`sha` 均与主分支最新提交一致。

## 发生失败时

- 构建、校验或任一站点准备失败时，两站保留原版。先看失败步骤。修复源文件后推送新提交，临时网络错误可在 Actions 重跑当前主分支任务，也可以在主分支使用 Run workflow。
- 同一时间只有一个发布任务。准备完成后再次核对主分支，已过时的任务跳过。两个站点依次切换，切换中断或回读失败时先看两站的状态，再重跑最新任务。需撤回内容时，在 GitHub 还原对应改动并提交到 `main`，触发新一次发布。
- 任务先校验打包内容，两个站点都准备好才切换。上线后检查实际提交号、版本清单摘要与页面标记。托管平台可能向 HTML 添加脚本，因此不以整个网页的字节相同为验收条件。

## 发布程序维护

`.github/workflows/build.yml` 将构建与发布分开。只有主仓 `main` 的发布任务可以请求短期身份凭证。服务核对仓库与所有者编号、工作流、分支、提交、事件和目标站点。服务只接受已检查的静态文件类型。两个站点各自保存文件包及当前版本索引，访客访问原网址即可。请保护主分支写权限，评审发布工作流的修改，避免将令牌或本地配置提交到仓库。

网站内容的版本以 GitHub 提交和两站的状态为准。Sites 的部署版本只记录发布服务升级，日常发布不创建新 Sites 版本。若需变更 `deployment/auto/worker.mjs` 等服务器逻辑，单独通过对应 Sites 项目升级，保留其存储绑定和上线内容。不要用静态目录覆盖发布服务。初次接入记录见 [发布服务版本](../deployment/ccn-automatic-publication.json)。

## 读者如何获得新版本

全站构建最后由 `scripts/site_freshness.py` 为普通页面及其本地样式、脚本和数据链接生成版本号。每个目录的 `ccn-versions.json` 只记录本目录各页的版本。Agent 调度在生成独立预览时就写入版本号。月刊和复核报告自带检查逻辑，下载到本地后仍可离线阅读。推理压缩五个数据入口沿用 `compression-release.json`，避免同一页面执行两套更新检查。

打开页面或切回标签页时，浏览器联网核对当前页的版本。只在版本不同的情况下重新载入，保留用户指定的查询参数和章节。部署时同时更新 HTML、依赖文件和版本清单。首次接入前已经打开的旧页需要普通重开一次。

发布前运行 `python scripts/verify.py`、`node scripts/test_page_freshness.cjs` 和 `node scripts/test_reader_freshness.cjs`。保留缓存验收首页、AI Infra、站内及独立 Agent 调度、月刊和历史深链接。独立站校验范围见 [Agent 发布说明](AGENT-REPORT-PUBLISHING.md)。
