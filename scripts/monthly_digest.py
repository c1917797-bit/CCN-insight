"""Validate a dated monthly synthesis and export its public discovery ledger.

The ledger stores publication metadata and review decisions, never acquired
abstracts or a claim that a recommendation list is a field-wide paper census.
"""
from __future__ import annotations
import calendar
import csv
import datetime as dt
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compression_store import rows, manifest

MATERIAL_TABLE = 'ic_monthly_materials'
ROOT_IDS = {'precision', 'selection', 'distillation', 'factorization'}
SELECTION_TIERS = {'key_progress', 'technical_watch', 'boundary_case'}


def date(value):
    if not isinstance(value, str) or dt.date.fromisoformat(value).isoformat() != value:
        raise ValueError('Invalid calendar date')
    return value


def validate_editorial_chain(scope_id, period, cutoff, tables, materials):
    """Reconcile the published story, its paper/version, and each topic placement."""
    stories = {r['story_id']: r for r in tables['ic_monthly_route_insights'] if r['scope_id'] == scope_id}
    material = {r['source_id']: r for r in materials if r['selection_status'] in SELECTION_TIERS}
    refs = [r for r in tables['ic_monthly_route_evidence'] if r['scope_id'] == scope_id]
    summaries = {r['summary_id']: r for r in tables['ic_paper_summaries']}
    events = {r['evidence_id']: r for r in tables['ic_evidence_items']}
    summary_events = {r['evidence_id']: r for r in tables['ic_paper_summary_events']}
    mapped = {(r['evidence_id'], r['source_id'], r['compression_topic_id'])
              for r in tables['ic_compression_topic_events']
              if r['scope_id'] == scope_id and r['period_id'] == period and r['review_status'] == 'primary_review'}
    sources_by_story = {}
    placements = set()
    for ref in refs:
        story_id, source_id = ref['story_id'], ref['source_id']
        evidence_id, version = ref['evidence_id'], ref['observed_version']
        placement = (evidence_id, source_id, ref['compression_topic_id'])
        if ref['period_id'] != period or story_id not in stories or source_id not in material:
            raise ValueError('Monthly route is outside its editorial selection')
        if placement in placements or placement not in mapped:
            raise ValueError('Missing or duplicate reviewed topic placement')
        placements.add(placement)
        story, picked = stories[story_id], material[source_id]
        if story['period_id'] != period or story['selection_tier'] != picked['selection_status']:
            raise ValueError('Story and discovery ledger disagree on selection tier')
        sources_by_story.setdefault(story_id, set()).add(source_id)
        summary_id = ref['summary_id']
        summary, event, binding = summaries.get(summary_id), events.get(evidence_id), summary_events.get(evidence_id)
        identity = (source_id, version)
        if not (summary and event and binding and
                all((r['source_id'], r['observed_version']) == identity for r in (summary, event, binding, picked)) and
                binding['summary_id'] == summary_id and binding['period_id'] == period and
                summary['review_status'] == picked['review_status']):
            raise ValueError('Missing or inconsistent primary-evidence version for a monthly route')
        event_date = date(event['event_date'])
        if not period + '-01' <= event_date <= cutoff:
            raise ValueError('Selected paper event is outside the edition window')
        if event['date_kind'] == 'first_submission' and event_date != picked['verified_first_published']:
            raise ValueError('Ledger first-publication date disagrees with primary evidence')
    if set(stories) != sources_by_story.keys() or any(len(ids) != 1 for ids in sources_by_story.values()):
        raise ValueError('Every monthly story must link to exactly one reviewed paper')
    selected = set().union(*sources_by_story.values())
    if selected != material.keys() or len(stories) != len(selected):
        raise ValueError('The monthly selection must retain one story per reviewed paper')
    return selected


def validate_digest(scope, tables):
    d = json.loads(scope['digest_json'])
    if d.get('schema') != 'ccn.monthly-digest.v1':
        raise ValueError('Unknown monthly digest contract')
    period, cutoff = scope['period_id'], date(d['cutoff'])
    collected_at = date(scope['collected_at'])
    if collected_at < cutoff:
        raise ValueError('Collection cutoff cannot precede the evidence window')
    if d['period_id'] != period or d['scope_id'] != scope['scope_id']:
        raise ValueError('Digest does not belong to the scope')
    if d['window_start'] != period + '-01' or cutoff != scope['window_end'] or not cutoff.startswith(period):
        raise ValueError('Digest window mismatch')
    year, month = map(int, period.split('-'))
    if cutoff > f'{period}-{calendar.monthrange(year, month)[1]:02d}':
        raise ValueError('Digest extends outside its month')
    if 'recommendation_backfill' in d:
        days = set()
        for row in d['recommendation_backfill']:
            list_date = date(row['list_date'])
            count = row['count']
            if list_date in days or not d['window_start'] <= list_date <= cutoff or type(count) is not int or count < 0:
                raise ValueError('Invalid dated recommendation list receipt')
            days.add(list_date)
    source_ids = set(d['source_ids'])
    if len(source_ids) != len(d['source_ids']):
        raise ValueError('Duplicate digest source')
    sources = {r['source_id']: r for r in tables['cloud_core_sources']}
    topics = {r['compression_topic_id'] for r in tables['ic_compression_topics']}
    for source_id in source_ids:
        source = sources[source_id]
        u = urlsplit(source['canonical_url'])
        if u.scheme != 'https' or not u.hostname or u.username or u.password:
            raise ValueError('Invalid primary-source URL')
    citation_ids = set()
    for citation in d['citations']:
        sid = citation['source_id']
        if sid not in source_ids or sid in citation_ids or not citation['locator']:
            raise ValueError('Missing or duplicate citation provenance')
        publication = citation['publication_date']
        if publication and date(publication) > cutoff:
            raise ValueError('Digest citation is newer than its edition cutoff')
        citation_ids.add(sid)
        if 'arxiv.org/abs/' in sources[sid]['canonical_url']:
            summary = next((r for r in tables['ic_paper_summaries'] if r['summary_id'] == sid + '__' + citation['observed_version']), None)
            if not summary or summary['evidence_url'] != citation['evidence_url']:
                raise ValueError('Digest paper citation version mismatch')
    if citation_ids != source_ids:
        raise ValueError('Digest source without a citation record')
    for field in ['title', 'thesis', 'coverage', 'method', 'limits']:
        if any(not d.get(field + '_' + lang, '').strip() for lang in ['zh', 'en']):
            raise ValueError('Incomplete monthly synthesis: ' + field)
    seen = set()
    for theme in d['themes']:
        if theme['id'] in seen or theme['status'] not in ['reviewed_evidence', 'coverage_gap']:
            raise ValueError('Invalid monthly theme')
        seen.add(theme['id'])
        if not set(theme['source_ids']) <= source_ids or not set(theme['topic_ids']) <= topics:
            raise ValueError('Unresolved monthly theme reference')
        if theme['status'] == 'reviewed_evidence' and not theme['source_ids']:
            raise ValueError('An evidence-backed theme needs a primary source')
        if theme.get('overview_source_id') and theme['overview_source_id'] not in theme['source_ids']:
            raise ValueError('Monthly highlight lacks a matching source')
        for field in ['title', 'change', 'judgment', 'boundary', 'next_check']:
            if any(not theme.get(field + '_' + lang, '').strip() for lang in ['zh', 'en']):
                raise ValueError('Incomplete theme: ' + field)
    if not ROOT_IDS <= seen:
        raise ValueError('The four root techniques must be accounted for, including explicit gaps')
    if 'overview_theme_ids' in d:
        highlights = d['overview_theme_ids']
        evidence_themes = {t['id'] for t in d['themes'] if t['status'] == 'reviewed_evidence'}
        if len(highlights) != 3 or len(set(highlights)) != 3 or not set(highlights) <= evidence_themes:
            raise ValueError('Expected three distinct, evidence-backed monthly highlights')
    for item in d['comparisons']:
        if not set(item['source_ids']) <= source_ids:
            raise ValueError('Unresolved comparison source')
        for f in ['question_zh', 'question_en', 'answer_zh', 'answer_en']:
            if not item.get(f, '').strip():
                raise ValueError('Incomplete comparison')
    materials = [r for r in tables[MATERIAL_TABLE] if r['scope_id'] == scope['scope_id']]
    if len({r['paper_id'] for r in materials}) != len(materials):
        raise ValueError('Duplicate paper in the discovery ledger')
    for row in materials:
        if row['period_id'] != period or row['run_id'] != d['run_id']:
            raise ValueError('Material scope mismatch')
        dates = json.loads(row['discovery_dates_json'])
        # A month-end review can discover a November publication retrospectively.
        # validate_editorial_chain still binds every selected event to November.
        if not dates or any(not period + '-01' <= date(x) <= collected_at for x in dates):
            raise ValueError('Material discovered outside the recorded collection dates')
        if row['review_status'] not in ['discovery_only', 'primary_abstract_checked', 'method_results_checked']:
            raise ValueError('Unknown reading depth')
        if row['review_status'] != 'discovery_only':
            date(row['verified_first_published'])
            if not row['source_id'] or row['source_id'] not in sources or not row['review_locator']:
                raise ValueError('Reviewed material lacks original evidence')
        if row['selection_status'] in SELECTION_TIERS:
            if row['review_status'] == 'discovery_only' or not row['verified_first_published'].startswith(period):
                raise ValueError('Unverified or earlier paper promoted to this month')
    selected = validate_editorial_chain(scope['scope_id'], period, cutoff, tables, materials)
    eligible = [r for r in tables['ic_industry_updates'] if r['release_date'].startswith(period) and r['release_date'] <= cutoff]
    # Counts are independently recomputed; observations within one release do not
    # become additional publications, and list acquisition is not paper reading.
    expected = {
        'discovered': len(materials),
        'keyword_candidates': sum(r['keyword_candidate'] for r in materials),
        'primary_checked': sum(r['review_status'] != 'discovery_only' for r in materials),
        'section_checked': sum(r['review_status'] == 'method_results_checked' for r in materials),
        'curated_papers': len(selected),
        'industry_events': len({r['source_id'] for r in eligible}),
    }
    metrics = {m['key']: m['count'] for m in d['metrics']}
    if len(metrics) != len(d['metrics']):
        raise ValueError('Duplicate digest metric')
    for key, count in metrics.items():
        if key not in expected or type(count) is not int or count != expected[key]:
            raise ValueError(f'Unreconciled digest count: {key} = {count}, actual {expected.get(key)}')
    return {'period': period, 'scope': scope['scope_id'], **expected}


def canonical_tables():
    names = ['ic_monthly_scopes', 'cloud_core_sources', 'ic_compression_topics',
             'ic_monthly_route_insights', 'ic_monthly_route_evidence',
             'ic_industry_updates', 'ic_channel_retrievals', 'ic_paper_summaries',
             'ic_compression_topic_events', 'ic_evidence_items', 'ic_paper_summary_events']
    if any(t['name'] == MATERIAL_TABLE for t in manifest()['tables']):
        names.append(MATERIAL_TABLE)
    return {name: rows(name) for name in names}


def validate_canonical():
    tables = canonical_tables()
    return [validate_digest(scope, tables) for scope in tables['ic_monthly_scopes'] if scope.get('digest_json')]


def csv_text(matrix):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    for values in matrix:
        writer.writerow(["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v for v in values])
    return '\ufeff' + stream.getvalue()


def export_ledgers(output):
    tables = canonical_tables()
    legacy_periods = set()
    for scope in tables['ic_monthly_scopes']:
        if not scope.get('digest_json'):
            continue
        validate_digest(scope, tables)
        digest = json.loads(scope['digest_json'])
        materials = [r for r in tables[MATERIAL_TABLE] if r['scope_id'] == scope['scope_id']]
        matrix = [['论文ID', '标题', '发现日期列表', '发现入口', '发现入口publishedAt（未核实原始首发）', '原文核实首发日期', '关键词命中', '阅读层级', '选择状态', '理由或核查边界', '原文', '版本', '核查定位']]
        for r in sorted(materials, key=lambda r: (not r['keyword_candidate'], r['paper_id'])):
            matrix.append([r['paper_id'], r['title'], '; '.join(json.loads(r['discovery_dates_json'])), r['discovery_url'], r['mirror_first_published'], r['verified_first_published'], r['keyword_candidate'], r['review_status'], r['selection_status'], r['decision_zh'], r['canonical_url'], r['observed_version'], r['review_locator']])
        coverage = [['信息入口', '状态', 'HTTP状态', '采集方式', '保留条目数', '核查时间', '覆盖边界']]
        sources = {r['source_id']: r for r in tables['cloud_core_sources']}
        for r in sorted((r for r in tables['ic_channel_retrievals'] if r['run_id'] == digest['run_id']), key=lambda r: r['position']):
            coverage.append([sources[r['source_id']]['canonical_url'], r['status'], r['http_status'], r['method'], r['received_count'], r['checked_at'], r['boundary_zh']])
        for r in digest.get('recommendation_backfill', []):
            coverage.append(['https://huggingface.co/api/daily_papers?date=' + r['list_date'], 'success', 200,
                             'dated_recommendation_list', r['count'], scope['collected_at'],
                             '按推荐列表日期登记，返回条数含 0 条。不能用于判断当天 arXiv 首发总量。'])
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        for name, data in [('materials', matrix), ('coverage', coverage)]:
            blob = csv_text(data).encode('utf-8')
            # Multiple immutable reviews of the same month must not overwrite
            # one another. Keep the original period-only path for old links.
            (output / f'{scope["scope_id"]}-{name}.csv').write_bytes(blob)
            if scope['period_id'] not in legacy_periods:
                (output / f'{scope["period_id"]}-{name}.csv').write_bytes(blob)
        legacy_periods.add(scope['period_id'])


if __name__ == '__main__':
    print(json.dumps(validate_canonical(), ensure_ascii=False))
