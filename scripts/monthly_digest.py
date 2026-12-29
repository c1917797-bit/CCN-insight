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
import re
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


def validate_training_free(d, materials, topics):
    """Keep the research reading list independent of the historical screening decisions."""
    f = d['training_free']
    period = d['period_id']
    reviewed = date(f['reviewed'])
    if reviewed < d['cutoff'] or not f.get('coverage') or not d.get('candidate_audit'):
        raise ValueError('Missing research coverage or invalid review date')
    pool = {r['paper_id']: r for r in materials if r['review_status'] != 'discovery_only'}
    if f['first_published'] != sum(r['verified_first_published'].startswith(period) for r in pool.values()):
        raise ValueError('Incorrect submission-month count')
    if [t['id'] for t in f['tracks']] != ['vision', 'text', 'control']:
        raise ValueError('Study tracks must separate modalities from trained controls')
    entries, seen = {}, set()
    for e in f['entries']:
        for k in ('id', 'name', 'locator', 'tag', 'question', 'metric', 'setup', 'mechanism', 'result', 'caveat', 'test'):
            if not isinstance(e.get(k), str) or not e[k].strip():
                raise ValueError('Missing study field: ' + k)
        if e['id'] in entries or not re.fullmatch('[a-z0-9-]+', e['id']) or date(e['date']) > reviewed:
            raise ValueError('Invalid or duplicate study')
        entries[e['id']] = e
        if e['track'] not in {'vision','text','control'} or e['prep'] not in {'online','calib','grad','runtime','fit'} or (
                (e['prep'] == 'fit') != (e['track'] == 'control')):
            raise ValueError('Parameter fitting must be a separate control')
        if not e['topics'] or not set(e['topics']) <= topics:
            raise ValueError('Unknown study topic')
        u = urlsplit(e['url'])
        paper = e.get('paper')
        if paper:
            if not re.fullmatch(r'\d{4}\.\d{4,5}v[1-9]\d*', paper) or u.netloc != 'arxiv.org' or u.path not in ('/pdf/'+paper, '/html/'+paper):
                raise ValueError('Study must cite its exact arXiv revision')
            key = paper.split('v')[0]
            if key in pool and (e.get('candidate') != key or pool[key]['verified_first_published'] != e['date']):
                raise ValueError('Study does not match the discovery ledger')
            if key not in pool and 'candidate' in e:
                raise ValueError('Extra source included in original ledger count')
        else:
            key = e['url']
            if 'candidate' in e:
                raise ValueError('Engineering records are not paper candidates')
        if key in seen:
            raise ValueError('Duplicate study source')
        seen.add(key)
    for day, paper, name, question in f.get('watch', []):
        key = paper.split('v')[0]
        if (not re.fullmatch(r'\d{4}\.\d{4,5}v[1-9]\d*', paper) or key in seen
                or date(day) > reviewed or not name.strip() or not question.strip()):
            raise ValueError('Invalid or duplicate follow-up reference')
        seen.add(key)
    for t in f['tracks']:
        if entries[t['first']]['track'] != t['id'] or not all(t.get(k) for k in ('lead','label','why')):
            raise ValueError('Invalid study track')
    if not f['protocols'] or not f['links']:
        raise ValueError('No experimental protocols or implementation references')
    for row in f['protocols']:
        if len(row) < 6 or not all(row[:5]) or not set(row[5:]) <= entries.keys():
            raise ValueError('Incomplete study protocol or unknown study')
    urls = [e[k] for e in f['entries'] for k in ('url','code') if k in e] + [url for name,url,note in f['links']]
    for url in urls:
        u = urlsplit(url)
        if u.scheme != 'https' or u.netloc not in {'github.com', 'arxiv.org', 'docs.vllm.ai'}:
            raise ValueError('Invalid study reference')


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
    if d.get('public_issue'):
        from scripts.issue_links import validate_issue
        validate_issue(d, tables)
    if d['window_start'] != period + '-01' or cutoff != scope['window_end'] or not cutoff.startswith(period):
        raise ValueError('Digest window mismatch')
    year, month = map(int, period.split('-'))
    if cutoff > f'{period}-{calendar.monthrange(year, month)[1]:02d}':
        raise ValueError('Digest extends outside its month')
    if 'source_review_url' in d and d['source_review_url'] != '/ai-infra/source-review-' + calendar.month_name[month].lower() + '.html':
        raise ValueError('Invalid source review ledger link')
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
    if 'reading_groups' in d:
        groups = d['reading_groups']
        ids = [key for group in groups for key in group['themes']]
        if (len(ids) != len(seen) or set(ids) != seen or
                any(not g['themes'] or not g['label_zh'] or not g['label_en'] for g in groups)):
            raise ValueError('The reading groups must cover every monthly theme exactly once')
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
    if 'training_free' in d:
        validate_training_free(d, materials, topics)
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
    if 'candidate_audit' in d:
        audit = d['candidate_audit']
        mapping = audit['mapping']
        previous = {r['paper_id'] for r in tables[MATERIAL_TABLE]
                    if r['scope_id'] == audit['previous_scope'] and r['review_status'] != 'discovery_only'}
        checked = {r['paper_id'] for r in materials if r['review_status'] != 'discovery_only'}
        candidates = {r['paper_id'] for r in materials if r['keyword_candidate']}
        added = [r for r in materials if r['paper_id'] in candidates - previous]
        if (checked != set(mapping) or not candidates <= checked or not previous <= checked
                or len(candidates & previous) != audit['initial_candidates']
                or len(added) != audit['additional_candidates']
                or sum(r['review_status']=='method_results_checked' for r in added) != audit['added_sections']
                or sum(r['selection_status'] in SELECTION_TIERS for r in added) != audit['added_topics']):
            raise ValueError('Incomplete candidate audit or incorrect carry-over counts')
        for r in materials:
            if r['paper_id'] not in checked:
                continue
            if (not r['decision_zh'].strip() or not r['observed_version'] or r['verified_first_published'] > cutoff
                    or (r['selection_status']=='prior_period') != (r['verified_first_published'] < period)
                    or not set(mapping[r['paper_id']]) <= topics | {'kv-systems'}):
                raise ValueError('Invalid audit record: ' + r['paper_id'])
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
    if any(t['name'] == 'ic_paper_rechecks' for t in manifest()['tables']):
        names.append('ic_paper_rechecks')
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


def export_candidates(output, tables, digest, materials):
    audit = digest['candidate_audit']
    agent_path = Path(__file__).resolve().parents[1] / 'research/agent-scheduling/research-publications.csv'
    agent_by_url = {}
    if agent_path.is_file():
        with agent_path.open(encoding='utf-8-sig', newline='') as stream:
            agent_by_url = {a['url']: a for a in csv.DictReader(stream)
                            if a['kind']=='academic' and digest['window_start'] <= a['published'] <= digest['cutoff']}
    labels = {t['compression_topic_id']: t['title_zh'] for t in tables['ic_compression_topics']}
    labels['kv-systems'] = '系统研究 · KV 复用与传输'
    names = {'key_progress': '重点进展', 'technical_watch': '专题跟踪', 'boundary_case': '专题边界案例',
             'adjacent_reviewed': '相邻研究', 'topic_abstract': '相关摘要', 'adjacent_screened': '相邻线索',
             'outside_scope': '范围外', 'prior_period': '往期首发'}
    prior = {r['paper_id'] for r in tables[MATERIAL_TABLE]
             if r['scope_id'] == audit['previous_scope'] and r['review_status'] != 'discovery_only'}
    matrix = [['arXiv 编号','论文标题','原始首投日','版本','核对批次','阅读深度','结论','方向或相关专题','取舍理由与边界','核对位置','原文','Agent 调度核对状态','Agent 调度核对位置']]
    keywords = [matrix[0]]
    papers = []
    for r in materials:
        if r['review_status'] == 'discovery_only':
            continue
        pid, version = r['paper_id'], r['observed_version']
        status = r['selection_status']
        papers.append(dict(id=pid, title=r['title'], date=r['verified_first_published'], version=version,
                           targeted=not r['keyword_candidate'], first=pid in prior and r['keyword_candidate'],
                           deep=r['review_status']=='method_results_checked', status=status,
                           topics=audit['mapping'][pid], reason=r['decision_zh'], locator=r['review_locator']))
    papers.sort(key=lambda p: (p['first'], list(names).index(p['status']), not p['deep'], p['id']))
    for p in papers:
        agent = agent_by_url.get('https://arxiv.org/abs/'+p['id']+p['version'])
        if agent:
            p.update(agent=agent['id'], agent_status=agent['status'], agent_locator=agent['checked_sections'])
        batch = '定向补充' if p['targeted'] else ('首轮' if p['first'] else '补查')
        matrix.append([p['id'],p['title'],p['date'],p['version'],batch,
                       '正文指定章节' if p['deep'] else '原始摘要', names[p['status']],
                       ' / '.join(labels[t] for t in p['topics']),p['reason'],p['locator'],
                       'https://arxiv.org/abs/'+p['id']+p['version'],p.get('agent_status',''),p.get('agent_locator','')])
        if not p['targeted']:
            keywords.append(matrix[-1])
    prefix = digest['scope_id']
    if digest.get('recheck'):
        from scripts.judgment_report import attach_reviews
        attach_reviews(output, tables, digest, papers, labels, csv_text)
    (output / (prefix+'-candidates.csv')).write_bytes(csv_text(keywords).encode('utf-8'))
    (output / (prefix+'-reviewed.csv')).write_bytes(csv_text(matrix).encode('utf-8'))
    (output / (prefix+'-review.json')).write_text(json.dumps(dict(labels=labels, names=names, papers=papers),
        ensure_ascii=False, separators=(',',':')), encoding='utf-8')


def export_ledgers(output):
    tables = canonical_tables()
    guides = []
    legacy_periods = set()
    for scope in tables['ic_monthly_scopes']:
        if not scope.get('digest_json'):
            continue
        validate_digest(scope, tables)
        digest = json.loads(scope['digest_json'])
        if digest.get('training_free'):
            guides.append(dict(period_id=digest['period_id'], scope_id=digest['scope_id'],
                               reviewed=digest['training_free']['reviewed'],
                               tracks=[{k:t[k] for k in ('first','label')} for t in digest['training_free']['tracks'][:2]]))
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
        if digest.get('public_issue'):
            from scripts.public_issue import render
            from scripts.issue_links import validate_issue
            history = validate_issue(digest, tables)
            (output / (scope['scope_id']+'-issue.html')).write_bytes(render(digest).encode('utf-8'))
            if history:
                (output / (scope['scope_id']+'-history.json')).write_text(
                    json.dumps(history, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        if digest.get('candidate_audit'):
            export_candidates(output, tables, digest, materials)
        for name, data in [('materials', matrix), ('coverage', coverage)]:
            blob = csv_text(data).encode('utf-8')
            # Multiple immutable reviews of the same month must not overwrite
            # one another. Keep the original period-only path for old links.
            (output / f'{scope["scope_id"]}-{name}.csv').write_bytes(blob)
            if scope['period_id'] not in legacy_periods:
                (output / f'{scope["period_id"]}-{name}.csv').write_bytes(blob)
        legacy_periods.add(scope['period_id'])
    if guides:
        last = max(guides, key=lambda x: (x['period_id'],x['reviewed'],x['scope_id']))
        (output / 'training-free-index.json').write_bytes(json.dumps(last, ensure_ascii=False).encode())


if __name__ == '__main__':
    print(json.dumps(validate_canonical(), ensure_ascii=False))
