"""Read-only integrity check for a reviewed edition's chart evidence.

Run from the repository root with python -B -X utf8 scripts/audit_insight_evidence.py
[--scope ID] [--static]. --candidate prints a proposed, edition-specific regression
snapshot to stdout. Check the linked primary tables before accepting a new snapshot
in docs/qa/<scope>-charts.json. Never refresh it just to clear a mismatch.
No browser, deployment, remote PDF retrieval or independent reproduction is implied.
"""
import argparse
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from compression_store import rows
import judgment_report

DIST = ROOT / 'dist/business_insight/cloud_core/local-content/monthly-digests'
QA = ROOT / 'docs/qa'
INVALID = (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError)


def load(scope_id=None):
    scopes = [s for s in rows('ic_monthly_scopes') if s.get('digest_json')
              and (scope_id is None or s['scope_id'] == scope_id)]
    if not scopes:
        raise ValueError('没有匹配的月报版本')
    scope = max(scopes, key=lambda s: (s['window_end'], s['position']))
    sid = scope['scope_id']
    if not re.fullmatch(r'[\w-]+', sid):
        raise ValueError('月报版本标识不合法')
    digest = json.loads(scope['digest_json'])
    if 'recheck' not in digest:
        raise ValueError(f'{sid} 没有判断复核数据')
    materials = [m for m in rows('ic_monthly_materials') if m['scope_id'] == sid
                 and m['review_status'] != 'discovery_only']
    reviews = [r for r in rows('ic_paper_rechecks') if r['scope_id'] == sid]
    labels = {t['compression_topic_id']: t['title_zh'] for t in rows('ic_compression_topics')}
    labels['kv-systems'] = '系统研究 · KV 复用与传输'
    return scope, digest, materials, reviews, labels


def fingerprint(case, record):
    # Bind numbers to their denominators and original PDF. Editorial prose is independent.
    fields = ('series', 'values', 'setting', 'topic', 'theme', 'date')
    payload = {k: case[k] for k in fields}
    payload['pdf_sha256'] = record['sha256']
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                         allow_nan=False).encode()
    return dict(metric=case['metric'], unit=case['unit'].strip(), locator=case['locator'],
                url=f"https://arxiv.org/pdf/{case['source']}{case['version']}#page={case['page']}",
                sha256=hashlib.sha256(encoded).hexdigest())


def check_source(inputs, findings):
    scope, d, materials, reviews, labels = inputs
    rev = d['recheck']
    sid = scope['scope_id']
    period = scope['period_id']
    if (sid != d['scope_id'] or d['period_id'] != period or d['window_start'] != period + '-01'
            or scope['window_start'] != d['window_start']
            or scope['window_end'] != d['cutoff'] or not d['cutoff'].startswith(period)
            or not date.fromisoformat(d['cutoff']) <= date.fromisoformat(rev['date'])):
        raise ValueError('月报、统计窗口与复核日期不一致')
    material = {m['paper_id']: m for m in materials}
    records = {r['paper_id']: r for r in reviews}
    if len(material) != len(materials):
        raise ValueError('初筛清单的论文编号重复')
    papers = [dict(id=m['paper_id'], version=m['observed_version'], title=m['title'],
                   deep=m['review_status'] == 'method_results_checked',
                   status=m['selection_status'], reason=m['decision_zh']) for m in materials]
    judgment_report.validate(d, reviews, papers, labels)
    focus = {h['paper']: h for h in rev['focus']}
    themes = {t['id']: set(t['topic_ids']) for t in d['themes']}
    charts = {}
    if not rev['cases']:
        raise ValueError('缺少对照图表')
    for c in rev['cases']:
        key, pid = c['key'], c['source']
        m, rec, h = material[pid], records[pid], focus[pid]
        def issue(rule, reason):
            findings.append(dict(id=f'{sid}/{key}/{rule}', stage='source', target=key,
                                 evidence=pid, problem=reason))
        if (m['canonical_url'] != f'https://arxiv.org/abs/{pid}'
                or not re.fullmatch(r'\d{4}\.\d{4,5}', pid)
                or not re.fullmatch(r'v[1-9]\d*', c['version'])
                or any(r['period_id'] != period or r['scope_id'] != sid for r in (rec, m))):
            issue('identity', '来源链接、版本或所属月份不匹配')
        if (c['date'] != m['verified_first_published']
                or date.fromisoformat(c['date']) > date.fromisoformat(d['cutoff'])):
            issue('date', '图表标注日期须与论文首投日一致且不晚于截止日')
        if (c['topic'] != rec['subject'] or c['name'] != h['name']
                or not themes[c['theme']].intersection([c['topic'], *c['related']])):
            issue('topic', '复核记录、论文简称或主题关联不一致')
        if (not c['locator'].strip() or c['locator'] != h['locator']
                or type(c['page']) is not int):
            issue('locator', '图表引用位置与精选记录不一致')
        if c['status'] not in {'修正', '补充', '收窄'}:
            issue('status', '未说明本次判断如何变更')
        # A unitless metric such as perplexity uses an explicit empty string.
        if not c['metric'].strip() or not isinstance(c['unit'], str):
            issue('metric', '指标名称或单位缺失')
            continue
        for entries in (c['series'], [row[0] for row in c['values']]):
            if any(not label.strip() for label in entries) or len(set(entries)) != len(entries):
                issue('labels', '对照组或行名空缺、重复')
                break
        for row in c['values']:
            if any(type(x) not in (int, float) or not math.isfinite(x) or x < 0
                   or (c['unit'].strip() == '%' and x > 100) for x in row[1:]):
                issue('numbers', '数值类型或范围异常')
                break
        charts[key] = fingerprint(c, rec)
    return dict(scope=sid, charts=charts), papers


def compare_snapshot(expected, actual, findings):
    if expected['scope'] != actual['scope']:
        raise ValueError('指纹所属月报不一致')
    for key in sorted(expected['charts'].keys() | actual['charts'].keys()):
        before, now = expected['charts'].get(key, {}), actual['charts'].get(key, {})
        changes = sorted(k for k in before.keys() | now.keys() if before.get(k) != now.get(k))
        if changes:
            findings.append(dict(id=f"{actual['scope']}/{key}/snapshot", stage='snapshot',
                                 target=key, evidence=before.get('url') or now.get('url'),
                                 fields=changes, problem='图表证据与归档指纹不一致，请核对原文',
                                 expected=before, observed=now))


def check_static(inputs, papers, directory):
    scope, d, materials, reviews, labels = inputs
    sid = scope['scope_id']
    html = (directory / f'{sid}-report.html').read_text('utf8')
    if html != judgment_report.render(d, labels, papers):
        raise ValueError(f'{sid}-report.html 与当前来源和模板不一致')
    exported = json.loads((directory / f'{sid}-review.json').read_text('utf8'))['papers']
    index = {x['id']: x for x in exported}
    if len(index) != len(exported) or index.keys() != {p['id'] for p in papers}:
        raise ValueError('静态论文索引遗漏或重复')
    records = {r['paper_id']: r for r in reviews}
    published = {m['paper_id']: m['verified_first_published'] for m in materials}
    for p in papers:
        pid = p['id']
        item = index[pid]
        rec = records.get(pid)
        fields = ('pages', 'depth', 'decision', 'subject', 'finding_zh', 'locator', 'limit_zh')
        if (item['date'] != published[pid] or any(item[k] != v for k, v in p.items())
                or item.get('recheck') != ({k: rec[k] for k in fields} if rec else None)):
            raise ValueError(f'{sid}-review.json 与 {pid} 的来源记录不一致')


def audit(inputs, snapshot, directory=None):
    sid = inputs[0]['scope_id']
    findings = []
    result = dict(scope=sid, source='not_checked', snapshot='not_checked',
                  static='not_checked', remote='not_checked', findings=findings)

    def report(stage, e):
        result[stage] = 'failed'
        findings.append(dict(id=f'{sid}/{stage}/invalid', stage=stage, target=sid,
                             problem=str(e), evidence=type(e).__name__))

    try:
        actual, papers = check_source(inputs, findings)
        result['chart_count'] = len(actual['charts'])
        result['source'] = 'failed' if findings else 'passed'
    except INVALID as exc:
        report('source', exc)
        return result
    try:
        n = len(findings)
        if snapshot is None:
            path = QA / (sid + '-charts.json')
            snapshot = json.loads(path.read_text('utf8'))
        compare_snapshot(snapshot, actual, findings)
        result['snapshot'] = 'failed' if len(findings) > n else 'passed'
    except INVALID as exc:
        report('snapshot', exc)
    if directory is not None:
        try:
            check_static(inputs, papers, directory)
            result['static'] = 'passed'
        except INVALID as exc:
            report('static', exc)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', help='默认选择最新一期，不回退至旧月份')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--static', action='store_true', help='同时核对本地静态报告和论文索引')
    mode.add_argument('--candidate', action='store_true', help='仅向标准输出打印待审指纹')
    args = parser.parse_args()
    try:
        inputs = load(args.scope)
        if args.candidate:
            issues = []
            proposal, _ = check_source(inputs, issues)
            result = dict(findings=issues) if issues else proposal
        else:
            result = audit(inputs, None, DIST if args.static else None)
    except INVALID as exc:
        result = dict(source='not_checked', snapshot='not_checked', static='not_checked',
                      remote='not_checked', findings=[dict(problem=str(exc), evidence=type(exc).__name__)])
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result.get('findings')))


if __name__ == '__main__':
    sys.exit(main())
