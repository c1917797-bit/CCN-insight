"""Run disjoint, version-bound slices of a frozen queue and combine only checked deltas."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import tempfile

import ccn_fulltext as queue
from ccn_cloud_render import reviewed_index, review_data

MAX_READERS = 8


def key(row):
    return row['id'] + row['version']


def plan(batch, state, day):
    ready = queue.order(batch, state, day)
    if len(set(map(key, ready))) != len(ready):
        raise ValueError('Duplicate paper version')
    # Rotate assignment each row of workers, so slow readers do not always
    # receive the same modality. Checkpoints sort first in the next wave.
    width = min(MAX_READERS, len(ready))
    parts = [[] for _ in range(width)]
    for position, row in enumerate(ready):
        wave, lane = divmod(position, width)
        parts[(lane + wave) % width].append(row)
    return parts


def binding(month, day, parts):
    body = [month, day.isoformat(), [[key(r) for r in lane] for lane in parts]]
    return hashlib.sha256(json.dumps(body).encode()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)+'\n', encoding='utf8')
    os.replace(tmp, path)


def worker(d, state, batch, day, parts, lane, seconds, folder):
    from ccn_cloud_analysis import _engine
    from ccn_fulltext_sources import fetch
    if not 0 <= lane < len(parts) or not 1 <= seconds <= 5400:
        raise ValueError('Invalid worker settings')
    os.environ.update(CCN_READERS=str(len(parts)), CCN_LANE=str(lane))
    dest = folder / f'part-{lane}.json'
    delta = dict(binding=binding(d['period'],day,parts), lane=lane, records={})
    def save(paper, record):
        delta['records'][paper] = record
        write(dest, delta)
    model = Path(os.environ['CCN_ANALYSIS_DIR'])
    if not model.is_absolute():
        raise ValueError('Model directory required')
    with tempfile.TemporaryDirectory() as temp, _engine(model) as infer:
        queue.execute(d, state, batch, day, infer, lambda r:fetch(r,Path(temp)),
                      seconds, assigned=parts[lane], save=save)
    if not delta['records']:
        raise RuntimeError('No paper progress')


def combine(state, day, parts, deltas):
    expected = binding(state['period'], day, parts)
    seen, changes = set(), {}
    for part in deltas:
        lane = part['lane']
        if (type(lane) is not int or not 0 <= lane < len(parts) or lane in seen
                or part['binding'] != expected or not part['records']):
            raise ValueError('Stale or repeated worker result')
        seen.add(lane)
        assigned = {key(r) for r in parts[lane]}
        if not part['records'].keys() <= assigned:
            raise ValueError('Worker wrote outside its slice')
        for paper, rec in part['records'].items():
            old = state['records'].get(paper,{})
            queue.validate_record(paper,rec)
            if (rec['protocol'] != queue.PROTOCOL or rec['checked'] != day.isoformat()
                    or rec['attempts'] != old.get('attempts',0)+1 or paper in changes
                    or old.get('status') in ('complete','out_of_scope')):
                raise ValueError('Conflicting checkpoint')
            changes[paper] = rec
    if parts and not changes:
        raise ValueError('All workers unavailable')
    state['records'].update(changes)
    return changes, sorted(set(range(len(parts))) - seen)


def merge(d, state, day, parts, folder, catalog):
    files = sorted(folder.glob('part-*.json'))
    changes, missing = combine(state,day,parts,[json.loads(f.read_text('utf8')) for f in files])
    if missing:
        print('::warning::Missing workers. Unfinished papers stay in the queue:',missing)
    month = d['period']
    write(queue.ROOT/queue.DIRECTORY/(month+'.json'), state)
    review = review_data(queue.ROOT,d,catalog)
    deep = review.get('deep',queue.stats([]))
    fresh = {k for k,r in changes.items() if r['status']=='complete'}
    projected = {r['paper'] for r in review['items'] if r['level']=='fulltext' and r['topics']}
    if fresh - projected:
        raise ValueError('Missing new topic or monthly entry')
    counts = Counter(v['reason'] for v in changes.values())
    lines = [f"### {month} 全文研读",
             f"本轮 {len(parts)-len(missing)}/{len(parts)} 路返回，处理 {len(changes)} 篇，新增通过 {len(fresh)} 篇。",
             f"累计通过 {deep['complete']} / {deep['total']}，未开始 {deep['queued']}，"
             f"待核 {deep['pending']}，原文不可用 {deep['unavailable']}，范围外 {deep['excluded']}。",
             " / ".join(f"{k} {v}" for k,v in sorted(counts.items()))]
    print('\n'.join(lines))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as fp:
            fp.write('\n\n'.join(lines)+'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['plan','read','merge'])
    parser.add_argument('--month',required=True)
    parser.add_argument('--day',required=True,type=date.fromisoformat)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--lane',type=int)
    parser.add_argument('--seconds',type=int)
    args = parser.parse_args()
    state = queue.load_state(queue.ROOT,args.month)
    data = queue.read_month(queue.ROOT,args.month)
    catalog = reviewed_index(queue.ROOT)
    batch = queue.inventory(queue.ROOT,data,catalog)
    parts = plan(batch,state,args.day)
    if args.action=='plan':
        print(json.dumps(list(range(len(parts))),separators=(',',':')))
    elif args.action=='read':
        worker(data,state,batch,args.day,parts,args.lane,args.seconds,args.folder)
    else:
        merge(data,state,args.day,parts,args.folder,catalog)


if __name__=='__main__':
    main()
