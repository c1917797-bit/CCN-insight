# 论文实验效果：唯一维护与阅读

唯一可编辑表：`data/compression/tables/ic_paper_experiments/rows.jsonl`。
阅读器在16个专题的比较章共用同一个组件，首屏和速览均提供“实验效果对照”入口。
表格、检索索引和静态读取包均为生成视图，不另行维护数值。

## 记录什么

一行对应同一论文、版本和条件下的一个实验。不同质量、计时负载或硬件拆行。
`experiment_id`保持稳定；同一论文可有多行。联合W/A/KV实验仅保存一份，
通过`topic_ids_json`关联已有专题；每个专题必须有指向该论文的显式来源引用。
`card_id`指向现有解读，用于从效果表返回机制与方法，不能把别篇论文的证据借给本条。

保留方法与首次发表年、PTQ/QAT等准备方式、实验层级、模型、W/A/K/V具体格式、
粒度与旁路、基线、任务/数据、硬件、运行栈、负载、校准/计时协议。
准备方式和压缩对象是不同维度。整数、浮点、非均匀码本不能仅按位宽合并。

质量、性能、内存各用一个指标数组。每项包含指标名、原基线、压缩结果、单位、
优劣方向和适用范围；不只保留一个倍数。页面计算`Δ = 结果 − 基线`，
准确率百分数之差显示为百分点，PPL保持PPL。驻留和峰值内存分别记录。
内核、完整模型系统实验分别标注，内核耗时不换名为TTFT/TPOT。

数组为空时必须给出`not_reported`（本实验未报告）、`not_checked`（尚未核对）
或`not_applicable`（不适用）。不得用零代替缺失，不得把同论文另一组实验填入空格。
有指标才可用`reported`。`review_depth=section_review`仅指指定方法/结果章节核对，
不升级旧卡的摘要审阅状态，也不表示全文阅读或独立复现。

## 2026-11-30 KV 服务证据补查

当前表覆盖 9 篇原文、13 条实验、5 个专题。本轮新增以下 5 条实验。

- B300 上的 Qwen3-4B-Thinking-2507 保留同一 BF16 KV 基线，分别列出 FP8 E4M3 KV 与 BitDecoding-NVFP4 的 256K TPOT。Qwen3-30B-A3B-Thinking-2507 的 NVFP4 TPOT 使用本模型自己的基线，作为另一条实验。表中 W/A 留为未单列，注意力的 FP4 Q/P 运算和 BF16 保留 token 记录在条件详情中。[BitDecoding-FP4 表 1 与 §5.3](https://arxiv.org/html/2611.09825v1#S5)
- Qwen3-4B 的质量另列一行，同时保留七项均分和 MRCR 的准确率变化。图 10 的吞吐实验有独立的上下文、并发及并行条件。[BitDecoding-FP4 表 1 与图 10](https://arxiv.org/html/2611.09825v1#S5)
- A40 的 RoCoKV 记录保留同一 AIME25、batch 16 与 Full-KV 对照的端到端耗时及输出吞吐。它在「KV Cache × 剪枝」作为历史 token 选择的服务证据。[RoCoKV §3.3 表 1](https://arxiv.org/html/2611.25433v1#S3.SS3)

昇腾 A2 候选版的 INT8 QSFA 和 950DT 的可选 FP8 索引缓存另外进入产业条件卡，910B 数字留待设备验证。[vLLM Ascend v0.32.0rc1 发布说明](https://github.com/vllm-project/vllm-ascend/releases/tag/v0.32.0rc1)

## 2026-11-13 首批记录

2026-11-13核对7篇原文、8条实验、13项数值指标，覆盖权重量化、激活量化、
KV精度和权重剪枝4个专题。其余专题显示尚未整理，不表示论文没有结果。
这批记录不等于604篇月内领域候选已完成筛选或阅读。

原文版本和表页见每条实验及`paper-experiment-evidence-20261113.md`。
新增两条章节引用将AlignQuant关联激活范围、QuaRot关联权重联合量化路线；
没有重复保存联合实验、没有更改原有研究结论或旧引用的审阅深度。

## 修改与检查

本地维护台新增“论文实验效果（唯一记录）”，可按关联专题筛选。
既有记录保存通过`compression_maintenance.apply_change`进行版本保护和关联校验。
JSON字段保存为JSON字符串；指标单位和缺失状态须同时修改。
首次登记脚本`scripts/register_paper_experiments.py`只用于创建表，
已登记后不允许通过重跑种子覆盖修订。

检查：`python scripts/paper_experiments.py`、
`python scripts/test_paper_experiments.py`、`node scripts/test_paper_effects.cjs`。
随后运行既有构建、主校验、原版阅读器校验与导航测试。
构建和测试通过不等于正式站已部署，正式状态仍以发布回执为准。
