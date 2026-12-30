"""Run disjoint, version-bound slices of a frozen queue and combine only checked deltas."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import ccn_study as study

import ccn_fulltext as queue
from ccn_cloud_render import reviewed_index, review_data

MAX_READERS = 12
MAX_FOCUS = 4


def key(row):
    return row['id'] + row['version']


def published_key(paper,record):
    return paper.split('v',1)[0]+record['version']


def fetch_target(row,state):
    # Keep the original queue key for checkpointing. Pin unversioned IDs to
    # the exact PDF already read during the first pass.
    if row.get('_focus') and not row['version']:
        version=queue.existing(row,state)['version']
        return dict(row,version=version,url='https://arxiv.org/abs/'+row['id']+version)
    return row


def estimated(row, state):
    """Approximate model work from measured pages / blocks, never from scientific merit."""
    rec=queue.existing(row,state)
    blocks=rec.get('chunks') or (rec.get('pages') or 20)*4
    if row.get('_focus'):
        return 12+min(25,blocks//12)
    return 12+max(0,blocks-max(len(rec.get('roles','')),len(rec.get('partial',{}))))


def balance(rows,width,state):
    width=min(width,len(rows))
    parts=[[] for _ in range(width)]
    loads=[0]*width
    for row in rows:
        lane=min(range(width),key=lambda n:(loads[n],len(parts[n]),n))
        parts[lane].append(row)
        loads[lane]+=estimated(row,state)
    return parts


def challenge(rec):
    """Recheck disputed evidence with the larger model using the saved page roles."""
    if queue.alternate_due(rec) or rec.get('retry_gap'):
        return True
    return (rec.get('protocol')==queue.PROTOCOL and rec.get('status') in ('pending','unavailable')
            and queue.scan_complete(rec) and len(rec.get('roles',''))==rec['chunks']
            and (rec.get('reason') in ('unsupported_method','unsupported_experiment','unsupported_limit',
                 'inconsistent_evidence','scope_uncertain') or rec.get('challenge') is True))


def focus_order(batch,state,day):
    """Include *every* verified PDF. First-pass predictions only affect the order.

    Alternate modalities within each queue, reserve space for uncertain and
    ostensibly trained papers, and advance old unresolved cases on each retry.
    """
    groups={k:{m:[] for m in ('vision','text','other')} for k in ('resume','free','audit','retry')}
    for row in batch:
        if not queue.focus_due(row,state,day):
            continue
        rec=queue.existing(row,state)
        last=rec.get('assessment',{})
        mode=rec.get('modality','other')
        if mode=='other':
            mode=row.get('priority','other')
        kind='free' if rec['prep'] in ('direct','calibration') else 'audit'
        if last.get('policy')==study.POLICY:
            upgraded=last.get('reader',1)<study.READER and last['reason'] in study.RETRIEVABLE
            kind='resume' if last['reason']=='interrupted' or upgraded else 'retry'
        stamp=last.get('checked') or rec.get('checked','')
        groups[kind][mode].append((stamp,rec['prep']!='direct',dict(row,_focus=True)))
    def alternate(group):
        sides=[sorted(rows,key=lambda x:x[:2]) for rows in groups[group].values()]
        return [s[i][-1] for i in range(max(map(len,sides))) for s in sides if i<len(s)]
    pending=alternate('resume')
    free,audit,retry=map(alternate,('free','audit','retry'))
    # 4:2:1, with empty slots immediately reused. No top-N or score cutoff.
    for n in range(max((len(free)+3)//4,(len(audit)+1)//2,len(retry))):
        pending.extend(free[4*n:4*n+4]+audit[2*n:2*n+2]+retry[n:n+1])
    return pending


def plan(batch, state, day):
    ready,disputed,stalled=[],[],[]
    for row in queue.order(batch,state,day):
        record=queue.existing(row,state)
        if challenge(record):
            target=stalled if queue.alternate_due(record) else disputed
            target.append(dict(row,_challenge=True,_focus=True))
        else:
            ready.append(row)
    disputed=[row for i in range(max(len(disputed),len(stalled)))
              for row in disputed[i:i+1]+stalled[i:i+1]]
    # A paper needs a verified first pass before the independent review.
    # Prioritize no-training/no-gradient work, rotating text and vision within each group.
    deep=focus_order(batch,state,day)
    # Give each lane a verified paper first. Then interleave first-pass disputes.
    front,deep=deep[:MAX_FOCUS],deep[MAX_FOCUS:]
    deep=front+[row for i in range(max((len(deep)+1)//2,len(disputed)))
          for row in deep[2*i:2*i+2]+disputed[i:i+1]]
    if len(set(map(key,ready+deep)))!=len(ready)+len(deep):
        raise ValueError('Duplicate paper version')
    # Only provision the large model if there is measured work in its queue.
    count=min(MAX_FOCUS,len(deep))
    parts=balance(ready,MAX_READERS,state)+balance(deep,count,state)
    verify_coverage(batch,state,day,parts)
    return parts


def verify_coverage(batch,state,day,parts):
    """Audit the final assignments without relying on selection/priority filters."""
    assigned=Counter(key(row) for part in parts for row in part if row.get('_focus') and not row.get('_challenge'))
    challenged=Counter(key(row) for part in parts for row in part if row.get('_focus') and row.get('_challenge'))
    for row in batch:
        rec=queue.existing(row,state)
        if queue.alternate_due(rec) and challenged[key(row)]!=1:
            raise ValueError('Missing or duplicated evidence follow-up: '+key(row))
        if rec.get('status')!='complete' or rec.get('protocol')!=queue.PROTOCOL:
            continue
        if rec.get('sha256') and row.get('reviewed_versions',{}).get(rec['version'])==rec['sha256']:
            continue
        review=rec.get('assessment',{})
        if review.get('policy') in (study.POLICY,'study-v2') and review.get('study'):
            continue
        if review.get('policy')==study.POLICY and (review['reason']=='training_required' or
                                                 study.retry_date(review)>day):
            continue
        if assigned[key(row)]!=1:
            raise ValueError('Missing or duplicated independent review: '+key(row))


def mode(part):
    return 'focus' if part[0].get('_focus') else 'screen'


def binding(month, day, parts):
    body = [study.POLICY,study.READER,queue.followup.EDITION,month,day.isoformat(),[[mode(lane),*[(key(r),bool(r.get('_challenge'))) for r in lane]] for lane in parts]]
    return hashlib.sha256(json.dumps(body).encode()).hexdigest()


@contextmanager
def prefetch(rows,fetch,deadline):
    """One bounded lookahead per worker. No parallel HTTP calls on one worker."""
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=None
        pos=0
        def get(row):
            nonlocal future,pos
            if key(row)!=key(rows[pos]):
                raise ValueError('Source queue out of order')
            pos+=1
            prev,future=future,None
            doc=prev.result() if prev else fetch(row)
            if pos<len(rows) and deadline-time.monotonic()>100:
                future=pool.submit(fetch,rows[pos])
            return doc
        yield get


class EndOfWave(RuntimeError):
    pass


def examine(row,doc,old,infer):
    """Return only source-validated, edition-specific facts. No drafts or full-text storage."""
    from ccn_focus_reader import assess, recover, clean_title
    from ccn_prep_audit import audit
    from ccn_algorithm import checked_algorithm
    if (doc['version']!=old['version'] or doc['sha256']!=old['sha256']
            or len(doc['pages'])!=old['pages'] or not queue.scan_complete(old)
            or (row['version'] and row['version']!=doc['version'])):
        return 'source_mismatch',{}
    prep,reason=audit(row,doc,old,infer)
    if prep is None:
        return reason,{}
    if (set(prep)!={'prep','prep_page','modality'} or type(prep['prep_page']) is not int
            or not 1<=prep['prep_page']<=old['pages']
            or prep['prep_page'] in set(doc.get('ocr_pages',()))|set(old.get('ocr_pages',()))
            or prep['modality'] not in ('vision','text')):
        return 'prep_unconfirmed',{}
    if reason=='training_required' and prep['prep']=='trained':
        return reason,dict(preparation=prep)
    if reason!='eligible' or prep['prep'] not in study.AUTOMATED:
        return 'prep_unconfirmed',{}
    # A same-edition editorial record documenting extra training must be reconciled.
    known=row.get('catalog_prep',{}).get(old['version'])
    if queue.prep_rank(known,external=True)>queue.prep_rank(prep['prep']):
        return 'catalog_conflict',{}
    current=dict(old,**prep)
    extra=dict(preparation=prep)
    title=clean_title(row['title'])
    clean=dict(row,title=title) if title else dict(row,title='Paper '+key(row))
    result,reason=assess(clean,doc,current,infer,audited=True)
    evidence={}
    if not result and reason in ('weak_limit','limit_unconfirmed','no_measurement','weak_evidence',
                                  'method_unconfirmed','measurement_unconfirmed','invalid_title',
                                  'experiment_unconfirmed','ocr_evidence'):
        result,reason=recover(clean,doc,current,infer,reason,evidence_out=evidence)
    if not result:
        return reason,extra
    if set(doc.get('ocr_pages',[])).intersection(result[k] for k in study.LOCATORS):
        return 'ocr_evidence',extra
    study.validate_measurement(result,current)
    if evidence.get('method'):
        current=dict(current,evidence=[evidence['method'] if e['kind']=='method' else e for e in old['evidence']])
    algorithm=checked_algorithm(clean,doc,current,infer)
    if algorithm is None:
        return 'algorithm_unconfirmed',dict(extra,measurement=result)
    detailed=dict(result,algorithm=algorithm)
    study.validate_study(detailed,current)
    return 'verified',dict(extra,study=detailed)


def run_focus(rows,state,day,infer,fetch,deadline,save):
    from ccn_fulltext_sources import SourceError
    def bounded(prompt,grammar):
        digest=hashlib.sha256(json.dumps([study.POLICY,study.READER,old['sha256'],old['version'],grammar,prompt]).encode()).hexdigest()
        if digest in progress:
            return progress[digest]
        if time.monotonic()>=deadline:
            raise EndOfWave
        answer=infer(prompt,grammar)
        if isinstance(answer,str) and len(answer)==1 and answer in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            progress[digest]=answer
        return answer
    for row in rows:
        if deadline-time.monotonic()<=10:
            break
        old=queue.existing(row,state)
        if row.get('_challenge'):
            if not challenge(old):
                raise ValueError('Not a disputed paper')
            def checkpoint(paper,rec):
                save(paper,dict(rec,challenge=True))
            queue.execute(dict(period=state['period']),state,[row],day,infer,fetch,
                          deadline-time.monotonic(),assigned=[row],save=checkpoint)
            if queue.existing(row,state).get('reason') in ('rate_limited','http_403','missing_poppler'):
                break
            continue
        if not queue.focus_due(row,state,day):
            raise ValueError('Unexpected independent review')
        prior=old.get('assessment',{})
        progress=dict(prior.get('progress',{}))
        changes={}
        try:
            reason,changes=examine(row,fetch(row),old,bounded)
        except EndOfWave:
            reason,changes='interrupted',dict(progress=progress)
        except SourceError as exc:
            reason=exc.code
        except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
            print('::warning::Independent review validation',key(row),type(exc).__name__)
            reason='focus_unavailable'
        assessment=dict(policy=study.POLICY,reader=study.READER,checked=day.isoformat(),reason=reason,
                        version=old['version'],sha256=old['sha256'],
                        attempts=prior.get('attempts',0)+1,**changes)
        study.check_assessment(assessment,old)
        print(key(row),'focus',reason,flush=True)
        save(key(row),dict(old,assessment=assessment))
        if reason in ('rate_limited','http_403','missing_poppler','interrupted'):
            break


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)+'\n', encoding='utf8')
    os.replace(tmp, path)


def worker(d, state, batch, day, parts, lane, seconds, folder):
    from ccn_cloud_analysis import _engine
    from ccn_fulltext_sources import fetch
    if not 0 <= lane < len(parts) or not 1 <= seconds <= 6000:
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
    deep=mode(parts[lane])=='focus'
    if os.getenv('REVIEW_MODE',mode(parts[lane]))!=mode(parts[lane]):
        raise ValueError('Wrong reviewer selected')
    def get(row):
        # Discard each PDF as soon as page extraction has finished.
        with tempfile.TemporaryDirectory() as temp:
            return fetch(fetch_target(row,state),Path(temp))
    with _engine(model,focus=deep) as infer:
        deadline=time.monotonic()+seconds
        with prefetch(parts[lane],get,deadline) as source:
            if deep:
                run_focus(parts[lane],state,day,infer,source,deadline,save)
            else:
                queue.execute(d,state,batch,day,infer,source,seconds,assigned=parts[lane],save=save)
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
        assigned = {key(r):r for r in parts[lane]}
        if not part['records'].keys() <= assigned.keys():
            raise ValueError('Worker wrote outside its slice')
        for paper, rec in part['records'].items():
            old = queue.existing(assigned[paper],state)
            queue.validate_record(paper,rec)
            dispute=bool(assigned[paper].get('_challenge'))
            if mode(parts[lane])=='focus' and not dispute:
                audit=rec.get('assessment',{})
                if (not queue.focus_due(assigned[paper],state,day) or audit.get('checked')!=day.isoformat() or audit.get('policy')!=study.POLICY
                        or audit.get('reader')!=study.READER or audit.get('attempts')!=old.get('assessment',{}).get('attempts',0)+1
                        or dict(old,assessment=audit)!=rec or paper in changes):
                    raise ValueError('Independent review changed the source record')
            elif (rec.get('challenge',False) is not dispute or (dispute and not challenge(old))
                    or rec['protocol'] != queue.PROTOCOL or rec['checked'] != day.isoformat()
                    or rec['attempts'] != old.get('attempts',0)+1 or paper in changes or 'assessment' in rec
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
    if deep['complete']!=deep['focused']+deep['references']+deep['awaiting_focus']:
        raise ValueError('Unaccounted completed papers')
    fresh = {published_key(k,r) for k,r in changes.items() if r['status']=='complete'}
    projected = {r['paper'] for r in review['items'] if r['level']=='fulltext' and r['topics']}
    if fresh - projected:
        raise ValueError('Missing new topic or monthly entry')
    measured={published_key(k,r) for k,r in changes.items() if r.get('assessment',{}).get('study')}
    if measured-{r['paper'] for r in review['items'] if r.get('focus')}:
        raise ValueError('Missing detailed study')
    counts = Counter('focus_'+v['assessment']['reason'] if v.get('assessment') else v['reason'] for v in changes.values())
    new=sum(1 for r in changes.values() if r['status']=='complete' and 'assessment' not in r)
    disputes=sum(1 for r in changes.values() if r.get('challenge') and 'assessment' not in r)
    scanned=sum(queue.scan_complete(r) and not r.get('retained_scan',False)
                for r in changes.values() if 'assessment' not in r)
    first=sum(1 for r in changes.values() if r['attempts']==1 and 'assessment' not in r)
    lines = [f"### {month} 全文研读",
             f"本轮 {len(parts)-len(missing)}/{len(parts)} 路返回，共处理 {len(changes)} 篇，首次尝试 {first} 篇，全文扫描完成（含复核）{scanned} 篇，新通过 {new} 篇，新增重点精读 {len(measured)} 篇。",
             f"复查争议证据 {disputes} 篇。累计扫描 {deep.get('scanned',0)} 篇，精读 {deep.get('focused',0)} 篇，跨论文判断 {len(review.get('synthesis',[]))} 项。",
             f"已通过的论文中，{deep['focused']} 篇精读，{deep['references']} 篇作对照，{deep['awaiting_focus']} 篇等待复核或补证。",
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
        print(json.dumps([dict(slot=i,kind=mode(part)) for i,part in enumerate(parts)],separators=(',',':')))
    elif args.action=='read':
        worker(data,state,batch,args.day,parts,args.lane,args.seconds,args.folder)
    else:
        merge(data,state,args.day,parts,args.folder,catalog)


if __name__=='__main__':
    main()
