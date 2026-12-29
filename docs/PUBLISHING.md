# GitHub 主仓库自动发布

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
