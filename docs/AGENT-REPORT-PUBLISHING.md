# Agent 报告的源码与发布关系

统一主仓库：https://github.com/c1917797-bit/CCN-insight 。
既有只读站：https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/business_insight/cloud_core/agent_orchestration/ 。

## 单一维护源

修改 `research/agent-scheduling/`，运行 `python scripts/build_agent_report.py` 和 `python scripts/verify_agent_report.py`。独立部署产物在 `research/agent-scheduling/outputs/isolated-preview/`，同一路径模块同时写入仓库 `dist/`。两份报告都需要更新时，运行 `python scripts/build.py` 做全站构建。

CCN 首页与 AI Infra 月度栏可站内直达 `/business_insight/cloud_core/agent_orchestration/#analysis`。首页原有 Agent 入口保留独立站地址。两站均需验证分析结论、原文链接和 `#publication-…` 定位。

构建不需要凭据、原 LRIGIT 服务或旧工作区文件。没有复制个人密码、Git 凭据、运行日志、临时截图或浏览器状态。仅迁移 Agent 模块；不替代推理压缩的数据维护流程。

## GitHub 自动发布

向主仓库 `main` 推送或合并后，GitHub Actions 自动构建站内与独立两个入口，校验后分发两套产物。独立站只接收独立报告目录和入口。不要以人工上传静态目录覆盖现有发布服务。

在 [发布记录](https://github.com/c1917797-bit/CCN-insight/actions/workflows/build.yml) 检查最新主分支的 `release`。确认 [独立站版本](https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site/__ccn/status) 和 [CCN 版本](https://ccn-insight-four.sunshinepmy.chatgpt.site/__ccn/status) 的 `sha` 与主仓一致。故障重试和服务升级见 [发布说明](PUBLISHING.md)。

报告页内链接仍在同一域名和路径下。数据来自构建时的只读快照。旧 LRIGIT 站单独维护。
