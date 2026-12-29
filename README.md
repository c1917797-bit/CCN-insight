# CCN Insight

原样迁移修正：默认推理压缩预览现使用原站完整界面，入口 `/business_insight/cloud_core/index.html#view-topics`。技术地图与16个专题正文已对照；之前重新排版的迁移页仅作辅助审阅。详见 [原样迁移说明](docs/ORIGINAL-READER-PARITY.md)。

推理压缩统一维护入口：本机运行 `python scripts/maintain_compression.py --port 8785`，打开 http://127.0.0.1:8785/ 。只编辑一份内容，校验后生成两站待发布文件；当前未切换公开站。详见 [统一维护源](docs/COMPRESSION-SOURCE.md)。

> 2026-10-22 本地待审阅变更：已补入推理压缩的 80 张 TableGit 表、63,810 条记录及 182 个校验附件。唯一维护源为 `data/compression/`。本地预览入口 `/ai-infra/compression-migration/`；尚未推送或发布，详见 [迁移说明](docs/TABLEGIT-MIGRATION.md)。

极智、极稳、极简、极优的独立内容仓库。首页源码、内容快照与 AI Infra 迁移资料均在此维护。

**本仓库是 CCN 网站的主仓库。** 推送或合并到 `main` 后，GitHub Actions 自动构建并检查，校验通过后发布到 [CCN 正式站](https://ccn-insight-four.sunshinepmy.chatgpt.site/) 与 [Agent 调度独立站](https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/business_insight/cloud_core/agent_orchestration/)。查看 [发布进度](https://github.com/c1917797-bit/CCN-insight/actions/workflows/build.yml) 和 [维护说明](docs/PUBLISHING.md)。

## 快速运行

需要 Python 3.10 或以上，不需要安装额外依赖。

```sh
python scripts/build.py
python -m http.server 8781 --directory dist
```

打开 http://localhost:8781。信息源表格位于 `/sources.html`，可下载 CSV。

## 仓库内容

| 目录或文件 | 内容 |
|---|---|
| `build.py`、`home_design.py` | CCN 首页及四大板块生成程序 |
| `dist/` | 可直接托管的首页、样式、动画和信息源表格 |
| `content/` | 首页板块和入口的 TableGit 发布快照 |
| `data/directory/` | 信息源目录及关联入口数据 |
| `data/tables/` | 此前导出的 16 张业务数据表；原有审核状态保留 |
| `vendor/ai-infra/` | AI Infra 应用源码副本、资源与维护工具 |
| `docs/` | 迁移范围、数据审计和文件清单 |
| `scripts/` | 构建与完整性检查 |
| `.github/workflows/` | 自动构建、验证，主分支通过后发布并核对线上版本 |

## 当前独立程度

**首页、信息源表格、AI Infra 根技术地图及本地推理压缩阅读器能够独立运行。** 推理压缩的16个专题、动态、报告与已登记附件通过本地数据适配读取，构建和阅读不需要连接原TableGit；外部论文链接仍保留为原始出处。

以 [主站版本](https://ccn-insight-four.sunshinepmy.chatgpt.site/__ccn/status) 和 [Agent 版本](https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/__ccn/status) 的 `sha` 核对已上线的提交。原站 Irigit 的运行服务、权限与账号独立维护。原版阅读器在 `original-reader/site/`，`vendor/ai-infra/` 是较早的应用副本。详见 [TableGit 迁移说明](docs/TABLEGIT-MIGRATION.md)。

## 如何维护

1. 修改首页板块和入口：编辑 `content/sections.json`、`content/entries.json` 中的 `rows[].row`，保留关联 ID。
2. 修改首页外观：编辑 `home_design.py` 等生成程序；不直接修改生成后的 `dist/`。
3. 修改推理压缩及其信息源：通过 `scripts/maintain_compression.py` 编辑 `data/compression/tables/*/rows.jsonl`，保持关联ID；`data/directory/` 是生成视图。阅读器外观在 `original-reader/site/business_insight/cloud_core/`。
4. 运行 `python scripts/build.py` 和 `python scripts/verify.py`，检查结果再提交。
5. 在 GitHub 仓库 Settings → Collaborators 邀请协作者；建议通过 Pull Request 审核修改。

所有内容来自已有项目及数据导出，复制不代表重新验证了论文结论或来源可靠性。未附加新的开源许可证，沿用原文件中的版权与许可证声明。

## 可复用洞察 Skill

见 [洞察构筑、进化与交接](docs/INSIGHT-MAINTENANCE.md)。维护者先读 `AGENTS.md`、`.agents/HANDOFF.md` 和 `.agents/skills.registry.json`；三项仓库级 skill 分别负责页面构筑、证据核对与经验进化。极稳等新领域可使用草稿脚手架复用方法，具体技术内容仍需研究。

本地专家阅读入口改造见 [检索与论证改造记录](docs/EXPERT-WORKBENCH-20261023.md)，第三方技能实际使用及借鉴范围见 [方法溯源](docs/MOZHI-PRACTICES-20261023.md)。


## Agent 调度报告（2026-10-23）

Agent 报告的唯一维护源为 `research/agent-scheduling/`。站内与独立入口使用同一次构建自动发布。可运行 `python scripts/build_agent_report.py` 和 `python scripts/verify_agent_report.py`。详见 [Agent 发布说明](docs/AGENT-REPORT-PUBLISHING.md)。
