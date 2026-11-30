#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Idempotently add one reviewed historical paper to a long-lived topic.

This script does not edit corpus snapshots, monthly scopes, or frozen reports.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data' / 'compression' / 'tables'
SOURCE = 'source-research-tokengate-261026754'
CARD = 'activations-selection__tokengate_2026'
REF = CARD + '__primary'
URL = 'https://arxiv.org/abs/2610.26754'

source = {
    'source_id': SOURCE, 'business_id': 'cloud-core',
    'batch_id': 'compression-topic-review-20261124', 'canonical_url': URL,
    'external_id': '2610.26754v1', 'last_checked_at': '2026-11-24',
    'provider': 'arxiv.org', 'source_kind': 'paper',
    'title': 'TokenGate: Adapting LLMs for Fast and Memory-Efficient Prefill with Learned Token Pruning',
    'update_policy': 'follow_original_url_record_versions',
    'verification_status': 'primary_selected_sections_checked',
}
card = {
    'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'activations-selection', 'card_id': CARD,
    'title_zh': 'TokenGate：通过可学习门控裁剪长输入',
    'title_en': 'TokenGate: learned pruning for long-context prefill',
    'body_zh': ('研究问题：长文本中哪些 token 必须继续经过后续层，才能减少首字等待并维持任务质量？\n'
                '方法：在模型中插入可训练门控，以注意力得分加权辅助端到端训练；推理时按 top-K 保留 token，后续层处理更短序列。它需要训练门控及 LoRA 适配，不是任意冻结模型的免训练开关。\n'
                '原文条件与效果：2026 年 10 月论文图 3 使用 Qwen3-1.7B BF16、单张 A100、batch 1；对照同样经 LoRA 微调的全上下文模型，作者在所测任务等质量点报告 TTFT 提升 1.4–11.3 倍、prefill 峰值显存减少至原来的约 1/1.5–1/3.4；不同任务和预算对应不同效果。作者也比较 FastKV 等，并使用同样的 LoRA 配置。\n'
                '边界：实验关闭 TokenGate 和 FastKV 的额外历史 KV 裁剪，以隔离 prefill 优化；不能将这些数字视作 KV 驱逐、TPOT 或整条生成服务的收益。质量结论限于论文评测；没有证明 Qwen3.8-27B 或昇腾设备支持和效果。'),
    'body_en': ('Question: which long-context tokens should reach later layers to improve prefill without losing task quality?\n'
                'Method: train a gate with token-gated attention and LoRA; select top-K tokens for later layers at inference. This requires adaptation.\n'
                'Conditions and results: October 2026, Figure 3 uses Qwen3-1.7B BF16, one A100, batch size 1; versus a LoRA-tuned full-context model, the authors report 1.4–11.3x TTFT speedup and 1.5–3.4x lower peak prefill memory at matched task quality, with different points across tasks and budgets. FastKV and other LoRA-matched baselines are also compared.\n'
                'Limits: extra historical KV pruning is disabled for both TokenGate and FastKV to isolate prefill. These results do not establish KV eviction, TPOT, end-to-end serving gains, Ascend support or Qwen3.8-27B performance.'),
    'position': 90, 'reviewed_at': '2026-11-24', 'section_kind': 'papers',
    'card_kind': 'case', 'claim_kind': 'author_result',
}
ref = {
    'reference_id': REF, 'business_id': 'cloud-core', 'topic_id': 'cloud_core',
    'compression_topic_id': 'activations-selection', 'card_id': CARD,
    'source_id': SOURCE, 'checked_at': '2026-11-24', 'review_depth': 'section_review',
    'observed_version': 'arXiv:2610.26754v1 (2026-10-19)',
    'locator_zh': '第4节方法；第5.1节图3及基线；附录C.2–C.3（单卡A100、KV裁剪关闭、训练配置）；附录D.2完整图。',
    'locator_en': 'Section 4, Section 5.1 Figure 3, Appendix C.2–C.3 (one A100 and extra KV pruning disabled), Appendix D.2 full plots.',
}

pending = []
for table, row, field in [
    ('cloud_core_sources', source, 'source_id'),
    ('ic_compression_topic_cards', card, 'card_id'),
    ('ic_compression_topic_card_refs', ref, 'reference_id'),
]:
    path = BASE / table / 'rows.jsonl'
    entries = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]
    index = {entry['key']: entry for entry in entries}
    if len(entries) != len(index):
        raise ValueError(f'duplicate keys in {table}; refusing to edit')
    key = row[field]
    existing = index.get(key)
    if existing and (existing.get('deleted') or existing.get('row') != row):
        raise ValueError(f'conflicting existing entry {table}/{key}')
    if table == 'cloud_core_sources':
        duplicates = [entry['key'] for entry in entries if not entry.get('deleted')
                      and entry['row'].get('canonical_url') == URL and entry['key'] != key]
        if duplicates:
            raise ValueError(f'source already registered as {duplicates}; reuse existing source')
    pending.append((table, path, None if existing else {
        'deleted': False, 'key': key, 'row': row, 'row_version': 1, 'text_match': None,
    }))

for table, path, entry in pending:
    if entry:
        with path.open('a', encoding='utf-8', newline='\n') as out:
            out.write(json.dumps(entry, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{table}: added {int(entry is not None)}')
