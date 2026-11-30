"""Correct RoCoKV's route and materialize the November month-end edition."""

import json
import sys
from pathlib import Path

from prepare_monthly_review import Changes, short
from monthly_digest import validate_digest
from supplement_compression_november_20261124 import NEW as SUPPLEMENT
from supplement_compression_november_20261124 import PAPERS, RUN, add_paper, clone_scope

ROOT = Path(__file__).resolve().parents[1]
DATE = '2026-11-30'
SCOPE = 'ic-2026-11-reviewed-20261130-v3'
EVICTION = 'kv_cache-kv_eviction'
ROCO = '2611.25433'


def remove(c, table, key):
    if c.tables[table].pop(key, None):
        c.changed[table] = True


def update(c, table, key, **fields):
    existing = c.tables[table][key]['row']
    c.put(table, {**existing, **fields})


def recompute_cells(c, scope):
    tables = c.values()
    placements = [r for r in tables['ic_monthly_evidence_cells'] if r['scope_id'] == scope]
    for r in tables['ic_monthly_cell_reviews']:
        if r['scope_id'] != scope:
            continue
        related = sorted((p for p in placements if p['cell_id'] == r['cell_id']), key=lambda p: p['position'])
        updates = {'sample_count': len({p['evidence_id'] for p in related})}
        if related:
            updates.update(status='reviewed_sample', change_kind='new_evidence',
                           highlight='；'.join(p['mechanism_summary'] for p in related[:2]))
        elif r['sample_count']:
            updates.update(status='sample_gap', change_kind='collection_gap',
                           highlight='本轮尚未取得可归入此组合的已核实进展。')
        c.put('ic_monthly_cell_reviews', {**r, **updates})


def correct_rocokv(c):
    paper = next(p for p in PAPERS if p['id'] == ROCO)
    paper = {**paper, 'evidence_url': 'https://arxiv.org/html/2611.25433v1#S2.SS4'}
    evidence = 'evidence-2026-11-2611.25433-v1'
    remove(c, 'ic_compression_topic_events', f'{SUPPLEMENT}__{EVICTION}__{evidence}')
    remove(c, 'ic_monthly_route_evidence', f'{SUPPLEMENT}__2611-25433__{EVICTION}')
    remove(c, 'ic_monthly_evidence_cells', f'{SUPPLEMENT}__{evidence}__K_S')
    source = add_paper(c, paper, 17)
    remove(c, 'ic_paper_summary_keywords', f'{source}__v1__1')
    update(c, 'ic_monthly_materials', f'{SUPPLEMENT}__{ROCO}',
           decision_zh='11月24日原文定向补查。11月30日核对§2.4后归入注意力筛选：缓存仍驻留。')
    recompute_cells(c, SUPPLEMENT)
    scope = c.tables['ic_monthly_scopes'][SUPPLEMENT]['row']
    digest = json.loads(scope['digest_json'])
    for ref in digest['citations']:
        if ref['source_id'] == source:
            ref['evidence_url'] = paper['evidence_url']
    note = ' 11月30日订正：RoCoKV 归入每步注意力筛选，缓存仍驻留。'
    if note not in digest['coverage_zh']:
        digest['coverage_zh'] += note
        digest['coverage_en'] += ' November 30 correction: RoCoKV selects active attention pages while retaining the resident cache.'
    save_digest(c, scope, digest)


def save_digest(c, scope, digest):
    scope = {**scope, 'digest_json': json.dumps(digest, ensure_ascii=False, separators=(',', ':')),
             'coverage_note': digest['coverage_zh']}
    validate_digest(scope, c.values())
    c.put('ic_monthly_scopes', scope)


def primary_paper(c, record, position, question, mechanism, insight, tier='key_progress'):
    paper = dict(id=record['id'].removeprefix('arxiv-'), date=record['first_published_date'],
                 title=record['title_en'], title_zh=record['title_zh'], topics=record['topic_ids'],
                 evidence_url=record['evidence_url'], locator=record['evidence_locator'], tier=tier,
                 question=question[0], question_en=question[1], mechanism=mechanism[0], mechanism_en=mechanism[1],
                 insight=insight[0], insight_en=insight[1], result=record['summary_zh'] + ' ' + record['conditions_zh'],
                 result_en=record['summary_en'] + ' ' + record['conditions_en'],
                 boundary=record['boundary_zh'], boundary_en=record['boundary_en'])
    return add_paper(c, paper, position, scope_id=SCOPE, checked_at=DATE,
                     decision_prefix='11月30日原文定向补查。')


def add_stable_release(c, record):
    old = 'industry-2026-11-52bc13fa42eb98a3'
    old_change = f'{old}__llamacpp-b12669-budget'
    old_link = f'{old_change}__parameters-precision'
    url = record['source_url']
    source = c.source(url, 'llama.cpp · v1.1.0', 'official_release', DATE, RUN)
    event = 'industry-2026-11-' + short(url)
    change, link = f'{event}__budget-stable', f'{event}__budget-stable__parameters-precision'
    published = record['first_published_date']
    locator = record['evidence_locator']
    localized = {}
    for lang in ('zh', 'en'):
        for target, field in [('title', 'title'), ('summary', 'summary'), ('scope', 'summary'),
                              ('dependencies', 'conditions'), ('boundary', 'boundary')]:
            localized[f'{target}_{lang}'] = record[f'{field}_{lang}']
    base = c.tables['ic_industry_updates'][old]['row']
    c.put('ic_industry_updates', {**base, **localized, 'update_id': event, 'source_id': source,
          'version_label': 'v1.1.0', 'release_date': published, 'platform_published_date': published,
          'release_date_kind': 'official_publication', 'release_kind': 'stable', 'checked_at': DATE,
          'date_locator': locator})
    base = c.tables['ic_industry_update_changes'][old_change]['row']
    c.put('ic_industry_update_changes', {**base, 'change_id': change, 'update_id': event, 'source_id': source,
          'checked_at': DATE, 'locator': locator, **{
              f'{field}_{lang}': record[f'{origin}_{lang}'] for lang in ('zh', 'en')
              for field, origin in [('title', 'title'), ('fact', 'summary'), ('conditions', 'conditions')]
          }})
    ids = {'link_id': link, 'update_id': event, 'change_id': change}
    c.put('ic_industry_change_topics', {**c.tables['ic_industry_change_topics'][old_link]['row'], **ids})
    base = c.tables['ic_industry_topic_assessments'][old_link]['row']
    c.put('ic_industry_topic_assessments', {**base, **ids, 'source_id': source, 'reviewed_at': DATE,
          'source_locator': locator, **{
              f'{field}_{lang}': record[f'{origin}_{lang}'] for lang in ('zh', 'en')
              for field, origin in [('title', 'title'), ('fact_focus', 'summary'), ('boundary', 'boundary'),
                                    ('impact', 'summary'), ('check', 'conditions')]
          }})
    return source


def cite(digest, record, source, version):
    digest['source_ids'].append(source)
    digest['citations'].append({
        'source_id': source, 'observed_version': version, 'evidence_url': record['evidence_url'],
        'locator': record['evidence_locator'], 'publication_date': record['first_published_date'], 'reviewed_at': DATE,
    })


def main():
    c = Changes()
    if SCOPE in c.tables['ic_monthly_scopes']:
        raise ValueError('Month-end scope already exists; use a new edition for further updates')
    correct_rocokv(c)
    clone_scope(c, SUPPLEMENT, SCOPE)
    baseline = c.tables['ic_monthly_scopes'][SUPPLEMENT]['row']
    scope = {**baseline, 'scope_id': SCOPE, 'position': 2, 'window_end': DATE, 'collected_at': DATE,
             'title_zh': '2026-11 月末审阅（截至11月30日）', 'title_en': 'November 2026 month-end review',
             'source_revision': 'version_bound_monthly_review_2026-11-30_v3'}
    digest = json.loads(baseline['digest_json'])
    digest.update(scope_id=SCOPE, cutoff=DATE, title_zh='11月推理压缩洞察',
                  title_en='November inference compression review',
                  thesis_zh='本月值得追踪三件事：一个权重检查点可切换多种位宽，视觉 KV 裁剪可能掩盖个体样本的质量变化，权重量化预算分配进入 llama.cpp 正式版。',
                  thesis_en='Three changes stand out: one checkpoint offers multiple bit widths, visual KV pruning can conceal per-example quality changes, and budgeted weight quantization ships in a stable llama.cpp release.')
    pack = json.loads((ROOT / 'research/ai-infra/compression-november-close-20261130.json').read_text(encoding='utf-8'))
    records = {r['id']: r for r in pack['records'] + pack['retrospective']}
    entries = [
        ('arxiv-2611.34402', ('能否用同一个权重检查点切换低比特配置？', 'Can one weight checkpoint offer several low-bit configurations?'),
         ('编码位平面共享一套权重表示和查找表，子集对应不同位宽。', 'Coded bit-planes share a weight representation and codebook across selectable rates.'),
         ('逐档比较任务质量和运行时的解码成本。', 'Compare task quality and runtime decoding overhead at each rate.')),
        ('arxiv-2611.37273', ('KV 头共享与滑窗分别如何改变缓存体积和长程检索？', 'How do head sharing and sliding windows affect cache bytes and retrieval?'),
         ('按模型结构核对 KV 头数和每 token 字节，再在同一权重上对照滑窗。', 'Compare KV heads and bytes per token by architecture and test the window using identical weights.'),
         ('记录 KV 头数、层数及头宽，分别比较有效检索距离与显存。', 'Record KV heads, layers and head dimensions and test retrieval distance separately from memory use.')),
        ('arxiv-2611.37419', ('剪掉视觉 KV 后，平均准确率会遮住多少个体样本的变化？', 'How much individual prediction drift can aggregate accuracy hide after visual KV pruning?'),
         ('预填充后按不同策略删减视觉 KV，保留文本 KV，再逐样本比较输出。', 'Prune visual KV after prefill, retain text KV and compare outputs per example.'),
         ('同时报告准确率、预测翻转率和实际常驻 KV 字节。', 'Report accuracy alongside prediction changes and actual resident KV bytes.')),
        ('arxiv-2611.29497', ('在长文本解码中，能否结合量化、合并与淘汰控制缓存增长？', 'Can quantization, merging and eviction jointly bound cache growth in long-text decoding?'),
         ('跨不同缓存层使用混合精度并合并或淘汰条目，控制常驻规模。', 'Use mixed precision across cache tiers and merge or evict entries to control residency.'),
         ('将作者模拟与真实服务测量分开，逐项检查淘汰对检索质量和常驻容量的影响。', 'Separate simulated and serving results and measure eviction effects on retrieval and residency.')),
    ]
    sources = {}
    for i, (key, question, mechanism, insight) in enumerate(entries, start=19):
        record = records[key]
        source = primary_paper(c, record, i, question, mechanism, insight,
                               tier='technical_watch' if key.endswith(('37273', '29497')) else 'key_progress')
        sources[key] = source
        cite(digest, record, source, 'v1')
    stable = records['llamacpp-v1.1.0']
    sources[stable['id']] = add_stable_release(c, stable)
    cite(digest, stable, sources[stable['id']], 'v1.1.0')
    highlights = [
        ('multi_rate', 'arxiv-2611.34402', '把位宽切换与质量、解码开销一起看。', 'Compare quality and decoding overhead across bit widths.',
         '同一模型、任务和运行时逐档对照。', 'Hold model, task and runtime fixed across rates.'),
        ('visual_kv', 'arxiv-2611.37419', '平均准确率接近时，逐样本结果仍可能明显变化。', 'Similar aggregate accuracy can conceal substantial per-example changes.',
         '记录逐样本翻转率和实际常驻字节。', 'Record per-example changes and measured resident bytes.'),
        ('budget_quant', stable['id'], '可以用同一目标模型按容量预算生成候选配方。', 'Generate candidate recipes against a size budget on the same model.',
         '固定模型、容量、评测集和后端，再比较质量与吞吐。', 'Fix model, size, evaluation data and backend to compare quality and throughput.'),
    ]
    digest['overview_theme_ids'] = [h[0] for h in highlights]
    for name, key, zh, en, next_zh, next_en in highlights:
        record, source = records[key], sources[key]
        digest['themes'].append({
            'id': name, 'status': 'reviewed_evidence', 'source_ids': [source], 'overview_source_id': source,
            'topic_ids': ['parameters-precision'] if key == stable['id'] else record['topic_ids'], 'title_zh': record['title_zh'], 'title_en': record['title_en'],
            'change_zh': record['summary_zh'], 'change_en': record['summary_en'],
            'judgment_zh': zh, 'judgment_en': en, 'next_check_zh': next_zh, 'next_check_en': next_en,
            'boundary_zh': record['boundary_zh'], 'boundary_en': record['boundary_en'],
        })
    digest['coverage_zh'] += ' 11月25—30日定向核查3篇新论文及1个正式发布，回补11月22日的 Gossamer。以下计数包含两轮补查。' + pack['coverage_limit_zh']
    digest['coverage_en'] += ' Month-end follow-up adds three Nov 25–30 papers, one stable release and Gossamer from Nov 22. Counts include both supplements. ' + pack['coverage_limit_en']
    digest['limits_zh'] += ' ' + pack['coverage_limit_zh']
    digest['limits_en'] += ' ' + pack['coverage_limit_en']
    increments = {'discovered': len(entries), 'primary_checked': len(entries), 'industry_events': 1}
    for metric in digest['metrics']:
        metric['count'] += increments.get(metric['key'], 0)
    recompute_cells(c, SCOPE)
    save_digest(c, scope, digest)
    result = validate_digest(c.tables['ic_monthly_scopes'][SCOPE]['row'], c.values())
    if '--apply' in sys.argv:
        c.write()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
