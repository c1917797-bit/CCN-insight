#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Register two reviewed papers in the long-lived topics; never edit monthly scopes.

Append only previously absent entries; reject conflicting keys instead of replacing
another editor's work. Re-running the script leaves existing records unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data' / 'compression' / 'tables'
CHECKED = '2026-11-24'
ATTENTION_SOURCE = 'source-48c4517ab46be7eb6dc60ac0'  # previously registered
GQA_SOURCE = 'source-research-align-heads-gqa-emnlp2025'

sources = [{
    'source_id': GQA_SOURCE, 'business_id': 'cloud-core',
    'batch_id': 'compact-attention-review-20261124',
    'canonical_url': 'https://aclanthology.org/2025.findings-emnlp.467/',
    'external_id': '2025.findings-emnlp.467', 'last_checked_at': CHECKED,
    'provider': 'acl_anthology', 'source_kind': 'paper',
    'title': 'Align Attention Heads Before Merging Them: An Effective Way for Converting MHA to GQA',
    'update_policy': 'follow_original_url_record_versions',
    'verification_status': 'primary_selected_sections_checked',
}]

cards = [{
    'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'kv_cache-distillation',
    'card_id': 'kv_cache-distillation__attention_editing_2026',
    'title_zh': 'Attention Editing：分阶段蒸馏转换注意力结构',
    'title_en': 'Attention Editing: progressive distillation for compact attention',
    'body_zh': ('研究问题：如何将已训练的 GQA 模型改为更紧凑的注意力结构，而不从头预训练？\n'
                '方法：先用教师隐藏状态逐层输入，让新注意力模块对齐教师输出；再用模型级 next-token KL 蒸馏恢复能力。论文分别尝试 MLA 与 GateSWA，这里只讨论 MLA 的紧凑 KV 转换。\n'
                '原文结果：表 3 的 Qwen3-8B 在 few-shot MMLU 上原模型为 74.47%，MLA 学生为 71.77%；C-Eval 为 77.04% 与 73.70%。差异说明“转换后质量无损”不能一概而论。\n'
                '执行边界：作者称训练在 910B 集群；图 5 的单卡 910B、vLLM/vLLM-Ascend 0.16.0 结果缺少 Qwen3-8B-MLA，作者归因于 MLA 核对参数配置的要求，因此不能据此宣称 MLA 在该环境已有吞吐提升。也不能外推到 Qwen3.8-27B 或其他昇腾型号。'),
    'body_en': ('Question: can pretrained GQA models be converted to compact attention without pretraining from scratch?\n'
                'Method: block-wise teacher-forced attention-output alignment followed by model-level next-token KL distillation; this card concerns the MLA target.\n'
                'Table 3: Qwen3-8B baseline vs MLA reports 74.47% vs 71.77% MMLU and 77.04% vs 73.70% C-Eval in few-shot evaluation.\n'
                'Training is reported on Ascend 910B. Figure 5 omits Qwen3-8B MLA in its single-910B vLLM/vLLM-Ascend 0.16.0 benchmark owing to MLA kernel configuration constraints; it cannot establish an MLA speedup or transfer to Qwen3.8-27B.'),
    'position': 90, 'reviewed_at': CHECKED, 'section_kind': 'papers',
    'card_kind': 'case', 'claim_kind': 'author_result',
}, {
    'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'kv_cache-sharing',
    'card_id': 'kv_cache-sharing__align_heads_2025',
    'title_zh': '头对齐后转换：减少 MHA 转 GQA 的精度损失',
    'title_en': 'Align heads before conversion from MHA to GQA',
    'body_zh': ('研究问题：从 MHA 合并 KV 头时，如何减小头之间差异造成的信息损失？\n'
                '方法：根据 KV 相似性组织头，用保持转换前运算等价的正交变换对齐，再进行 L0 正则化剪枝与蒸馏训练；这是有训练成本的结构转换，不是直接改配置。\n'
                '原文结果：在 LLaMA2-7B 与 Sheared-LLaMA-1.3B 上，作者分别研究最高 87.5% 和 75% 的 KV 头缩减；各任务仍有精度差异。附录 C 的对齐/转换时间在 1 张 A100 上测得，且不应与完整训练成本混同。\n'
                '应用边界：仅适用于有 MHA 源检查点且可承担转换训练的情况；已原生采用 GQA 的模型不能再次计入 MHA→GQA 的节省，也没有昇腾推理吞吐实测。'),
    'body_en': ('Question: how can MHA-to-GQA conversion reduce error caused by combining dissimilar KV heads?\n'
                'Method: group by KV similarity, align using an output-preserving orthogonal transform, and apply L0 pruning plus distillation-based training.\n'
                'The authors study up to 87.5% KV-head reduction on LLaMA2-7B and 75% on Sheared-LLaMA-1.3B; quality differs by task. Appendix C measures calibration/conversion on one A100, not complete training cost.\n'
                'This is a trained MHA checkpoint conversion, not an automatic saving for native GQA or an Ascend throughput measurement.'),
    'position': 121, 'reviewed_at': CHECKED, 'section_kind': 'papers',
    'card_kind': 'case', 'claim_kind': 'author_result',
}]

refs = [{
    'reference_id': 'kv_cache-distillation__attention_editing_2026__primary',
    'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'kv_cache-distillation',
    'card_id': 'kv_cache-distillation__attention_editing_2026',
    'source_id': ATTENTION_SOURCE, 'checked_at': CHECKED,
    'review_depth': 'section_review', 'observed_version': 'arXiv:2604.05688v1 (2026-04-07)',
    'locator_zh': '第4节分阶段蒸馏；第5.1节MLA；第6节表3及图5；910B MLA性能缺项见图5图注。',
    'locator_en': 'Sections 4 and 5.1, Table 3 and Figure 5, including the missing 910B MLA result in its caption.',
}, {
    'reference_id': 'kv_cache-sharing__align_heads_2025__primary',
    'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'kv_cache-sharing',
    'card_id': 'kv_cache-sharing__align_heads_2025',
    'source_id': GQA_SOURCE, 'checked_at': CHECKED,
    'review_depth': 'section_review', 'observed_version': 'EMNLP Findings 2025 published proceedings',
    'locator_zh': '摘要；第3–4节；表1–2；附录C表6（校准与转换时间，不含完整训练）。',
    'locator_en': 'Abstract, Sections 3–4, Tables 1–2 and Appendix C Table 6 (calibration and conversion only).',
}]

def read(table):
    path = BASE / table / 'rows.jsonl'
    return path, [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]

pending = {}
for table, items, id_field in [
    ('cloud_core_sources', sources, 'source_id'),
    ('ic_compression_topic_cards', cards, 'card_id'),
    ('ic_compression_topic_card_refs', refs, 'reference_id'),
]:
    path, entries = read(table)
    index = {entry['key']: entry for entry in entries}
    if len(index) != len(entries):
        raise ValueError(f'{table} contains duplicate keys; refusing to edit')
    new = []
    for row in items:
        key = row[id_field]
        if key in index:
            if index[key].get('deleted') or index[key].get('row') != row:
                raise ValueError(f'conflicting existing key {table}/{key}; refusing to overwrite')
        else:
            new.append({'deleted': False, 'key': key, 'row': row, 'row_version': 1, 'text_match': None})
    pending[table] = (path, new, index)

existing_source = pending['cloud_core_sources'][2].get(ATTENTION_SOURCE)
if not existing_source or existing_source.get('deleted') or existing_source['row'].get('canonical_url') != 'https://arxiv.org/abs/2604.05688':
    raise ValueError('existing Attention Editing source is absent or has changed; refusing to edit')

for table, (path, new, _) in pending.items():
    if new:
        with path.open('a', encoding='utf-8', newline='\n') as out:
            for entry in new:
                out.write(json.dumps(entry, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{table}: added {len(new)}')
