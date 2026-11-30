# AI Infra 根技术系统洞察 · 本地审阅

截至 2026-11-24 的本地研究与信息源入口核查。当前仅为本地审阅，未推送或发布；保留原公开站的状态和访问权限。

## 内容与维护源

- 性能评测、硬件加速：`research/ai-infra/systematic/evaluation-hardware.json`。
- 迭代算法加速、组合调度加速：`research/ai-infra/systematic/iteration-scheduling.json`。
- 推理压缩：继续使用 `data/compression/tables/`，11 月补查版 scope 为 `ic-2026-11-reviewed-20261124-v2`；不覆盖既有 v1 或其历史下载清单。
- 算子定制加速：继续使用 `research/ai-infra/operator*.json`。11 月事件的 `related_topics` 显式引用相关机制，正文仍只维护一份。
- 六方向 11 月总览：`research/ai-infra/november_2026.json`。该文件中的事实与已维护的压缩、算子月报区分，具体详情以各自来源为准。

`systematic_infra.py` 在原有研究页的章节内投影结构化判断、路线、证据、验证和待回答问题；`publish_infra.py` 在原构建链中调用。参考文献按原文版本及各条说明使用，厂商和作者结果不代表昇腾复现。

## 登记信息源与覆盖边界

- 来源清单以压缩专题现有登记表为准：282 个来源族、332 个启用渠道、330 个去重地址。`scripts/audit_ai_infra_source_pool.py` 对所有地址尝试获取入口页，并对失败项重试；300 个地址返回响应，30 个未取得响应，19 个响应因体积上限截断。
- 返回响应只代表入口请求有结果，可能是登录页或动态页面，不代表正文已完整读取；入口抓取也不代表收录站点的所有论文或历史内容均已遍历。原始响应保留在本地临时目录，不进入发布产物。
- 既有发现池中的 649 条推荐线索按根技术重新检索，得到 62 条关键词候选；其为待核验线索，并不等于 62 篇已审读论文或 11 月新增。筛选后仅将核对过的论文与官方资料写入各专题，注明条件及局限。
- `research/ai-infra/source-audit-20261124.json` 保存入口状态和候选元数据，`scripts/prepare_ai_infra_source_audit.py` 生成该快照；`infra_source_audit.py` 输出可搜索的覆盖清单。遇到不可访问或不适用来源，不将其解释为没有相关进展。
- 历史论文补充长期知识，不改写 11 月冻结统计；算子 FastKVComp 则按一条 11 月事件关联多个子专题。新增材料不证明具体昇腾型号已支持或实际业务已获得同样收益。

## 本地验证

运行 `python -X utf8 scripts/build.py`，然后执行 `scripts/test_ai_infra_source_audit.py`、`scripts/verify_systematic_infra.py`、`scripts/verify_operator_research.py`、`scripts/verify_operator_november.py`、`scripts/verify_compression.py`、`scripts/verify.py`。用户审阅和明确授权前，不推送公开仓库、不发布 CCN，也不修改原 TableGit 站点。
