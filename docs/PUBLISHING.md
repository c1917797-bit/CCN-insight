# 主仓库与发布

## 权威来源

- 主仓库：`c1917797-bit/CCN-insight`，网站源码与内容修改首先在这里提交。
- 正式站：`https://ccn-insight-four.sunshinepmy.chatgpt.site/`。
- Sites 项目：`appgprj_6ad8b74cbb048191b7b6aaf46ad43a89`，只作为发布镜像。
- TableGit 与 LRIGIT works：外部资料来源及旧应用，不是 CCN 网站主仓库。

## 发布步骤

1. 修改主仓库源码、内容或样式。根技术原稿在 `research/ai-infra/`，正式导航与整合逻辑在 `publish_infra.py`。
2. 若改动原稿生成程序，先运行 `python research/ai-infra/build.py`。
3. 运行 `python scripts/build.py` 和 `python scripts/verify.py`，检查实际页面。
4. 提交并推送主仓库，记录提交 SHA。
5. 将构建产物 `dist/` 同步到已绑定的 Sites 发布工作区，保留其 `.openai/hosting.json` 身份配置。使用 Sites 支持的源码同步与部署流程。
6. 部署成功后记录 GitHub 提交、Sites 源码提交、版本号及部署状态。不能把 GitHub 推送成功等同于网站发布成功。

目前没有设置 GitHub 到 Sites 的自动同步。账号、令牌、浏览器会话与 `.openai` 身份文件不得提交到公开主仓库。

## 读者如何获得新版本

全站构建最后由 `scripts/site_freshness.py` 为普通页面及其本地样式、脚本和数据链接生成版本号。每个目录的 `ccn-versions.json` 只记录本目录各页的版本。Agent 调度在生成独立预览时就写入版本号。月刊和复核报告自带检查逻辑，下载到本地后仍可离线阅读。推理压缩五个数据入口沿用 `compression-release.json`，避免同一页面执行两套更新检查。

打开页面或切回标签页时，浏览器联网核对当前页的版本。只在版本不同的情况下重新载入，保留用户指定的查询参数和章节。部署时同时更新 HTML、依赖文件和版本清单。首次接入前已经打开的旧页需要普通重开一次。

发布前运行 `python scripts/verify.py`、`node scripts/test_page_freshness.cjs` 和 `node scripts/test_reader_freshness.cjs`。保留缓存验收首页、AI Infra、站内及独立 Agent 调度、月刊和历史深链接。两个 Agent 入口分别部署，详见 [Agent 发布说明](AGENT-REPORT-PUBLISHING.md)。如托管端使用共享附件地址，先核对附件内容一致，再按托管页的实际链接重算该页及目录的版本。
