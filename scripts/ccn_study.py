"""One source for measured studies and falsifiable, version-bound comparisons."""
from collections import defaultdict
from datetime import date, datetime, timezone, timedelta
import json
import re

from ccn_cloud_month import FORBIDDEN, TOPICS
import ccn_algorithm

POLICY='study-v3'
# Bump when retrieval changes. Reopen unresolved evidence only, without retrying
# network failures early or invalidating already-published five-part reviews.
READER=3
RETRIEVABLE={'prep_conflict','prep_unconfirmed','no_measurement','weak_limit','algorithm_unconfirmed',
             'method_unconfirmed','experiment_unconfirmed','measurement_unconfirmed','limit_unconfirmed',
             'weak_evidence','evidence_mismatch','invalid_title','scope_uncertain'}
FOCUS_ENGINE='Qwen2.5-7B · 独立原文复核'
AXES={'latency':'时延','throughput':'吞吐','memory':'容量','quality':'任务表现','other':'效率'}
LOCATORS=('method_page','prep_page','experiment_page','limit_page')
AUTOMATED={'direct','calibration','gradient'}
STUDY_FIELDS={'setup','finding','boundary','axis',*LOCATORS}


def text(value,max_length=500):
    if (not isinstance(value,str) or not 3<=len(value.strip())<=max_length or
            FORBIDDEN.search(value) or re.search(r'[<>]|https?://',value)):
        raise ValueError('Unsafe or empty study field')
    return value


def validate_measurement(study,record):
    if (set(study)!=STUDY_FIELDS or study['axis'] not in AXES or record['status']!='complete'
            or record.get('prep') not in AUTOMATED or record.get('modality') not in ('vision','text')
            or not record.get('topics') or not record['chunks'] or record['chunks']!=record['checked_chunks']):
        raise ValueError('Unverified study')
    for field in ('setup','finding','boundary'):
        text(study[field])
    if not re.search(r'\d',study['finding']):
        raise ValueError('Missing measured result')
    if not all(type(study[k]) is int and 1<=study[k]<=record['pages'] for k in LOCATORS):
        raise ValueError('Bad result locator')
    if study['prep_page']!=record.get('prep_page') or set(record.get('ocr_pages',[])).intersection(
            study[k] for k in LOCATORS):
        raise ValueError('Uncertain evidence page')


def validate_study(study,record):
    if not isinstance(study,dict) or 'algorithm' not in study:
        raise ValueError('Detailed review requires an algorithm')
    validate_measurement({k:v for k,v in study.items() if k!='algorithm'},record)
    ccn_algorithm.validate(study['algorithm'],record)


def assessed_record(record):
    """Keep first-pass labels intact. Use the checked preparation only on the matching PDF."""
    data=record.get('assessment',{})
    patch=data.get('preparation')
    if patch is None:
        return record
    if (data.get('policy')!=POLICY or not isinstance(patch,dict)
            or set(patch)!={'modality','prep','prep_page'}
            or patch['prep'] not in AUTOMATED|{'trained'} or patch['modality'] not in ('vision','text')
            or type(patch['prep_page']) is not int or not 1<=patch['prep_page']<=record['pages']
            or patch['prep_page'] in record.get('ocr_pages',())
            or (patch['prep']=='trained')!=(data['reason']=='training_required')
            or data.get('sha256')!=record['sha256'] or data.get('version')!=record['version']):
        raise ValueError('Unverified second-pass preparation')
    return dict(record,**patch)


def check_assessment(data,record):
    if (not isinstance(data,dict) or not {'policy','reason','checked','attempts'} <= set(data)
            or set(data)-{'policy','reason','checked','attempts','study','measurement','preparation','sha256','version','progress','reader'}
            or data['policy'] not in (POLICY,'study-v2','study-v1') or type(data['attempts']) is not int or data['attempts']<1
            or not re.fullmatch('[a-z0-9_]{1,48}',data['reason'])
            or (data['reason']=='verified')!=('study' in data)
            or (data['reason']=='algorithm_unconfirmed')!=('measurement' in data)
            or not date.fromisoformat(record['checked'])<=date.fromisoformat(data['checked'])<=datetime.now(timezone.utc).date()):
        raise ValueError('Invalid second-pass record')
    if data['policy']==POLICY:
        if (type(data.get('reader',1)) is not int or not 1<=data.get('reader',1)<=READER
                or data.get('sha256')!=record['sha256'] or data.get('version')!=record['version']
                or ('preparation' in data and not isinstance(data['preparation'],dict))
                or (data['reason'] in ('verified','training_required','algorithm_unconfirmed') and not data.get('preparation'))
                or ('progress' in data)!=(data['reason']=='interrupted')):
            raise ValueError('Missing PDF identity or training decision')
        if 'progress' in data:
            parts=data['progress']
            if (not isinstance(parts,dict) or len(parts)>10000 or any(
                    not re.fullmatch('[a-f0-9]{64}',k) or not re.fullmatch('[A-Z]',v)
                    for k,v in parts.items())):
                raise ValueError('Invalid confirmation cache')
        record=assessed_record(dict(record,assessment=data))
    elif set(data)&{'preparation','sha256','version','progress','reader'}:
        raise ValueError('Unexpected legacy fields')
    if 'measurement' in data:
        validate_measurement(data['measurement'],record)
    if 'study' in data:
        if data['policy']=='study-v1':
            validate_measurement(data['study'],record)
        else:
            validate_study(data['study'],record)
            ccn_algorithm.validate_automatic(data['study']['algorithm'])


def retry_date(check):
    # Every unresolved paper stays visible and eligible, including uncertain training labels.
    # Avoid consuming the whole review pool on identical evidence in successive waves.
    revised=check['reason'] in RETRIEVABLE and check.get('reader',1)<READER
    delay=0 if revised or check['reason']=='interrupted' else min(28,2**min(5,check['attempts']-1))
    return date.fromisoformat(check['checked'])+timedelta(days=delay)


def needs_focus(record,day):
    if record.get('status')!='complete' or record.get('protocol')!='pdf-v2':
        return False
    check=record.get('assessment')
    if check and check.get('study') and check['policy'] in ('study-v2',POLICY):
        return False
    if not check or check['policy']!=POLICY:
        return True
    return check['reason']!='training_required' and day>=retry_date(check)


def notes(root,period,name,default):
    path=root/'data/compression/cloud-review-notes'/(period+'-'+name+'.json')
    return json.loads(path.read_text('utf8')) if path.is_file() else default


def apply_recheck(item, visible, record, note, labels):
    """Keep the original scan, overlay only the annotated edition of this PDF."""
    if not note or note['sha256']!=record['sha256']:
        return False
    expected={'sha256','name','checked','prep','prep_page','pages','reason','topics','modality','study','kind'}
    if (set(note)!=expected or note['prep'] not in labels
            or note['modality'] not in ('vision','text','other')
            or note['kind'] not in ('method','evaluation','reference')
            or bool(note['study'])!=(note['kind']!='reference')
            or not note['topics'] or not set(note['topics'])<=set(TOPICS)
            or len(set(note['topics']))!=len(note['topics'])
            or not date.fromisoformat(record['checked'])<=date.fromisoformat(note['checked'])<=datetime.now(timezone.utc).date()):
        raise ValueError('Invalid recheck metadata')
    pages=note['pages']
    if (not pages or len(set(pages))!=len(pages)
            or (not note['prep_page'] and note['prep']!='unknown')
            or any(type(p) is not int or not 1<=p<=record['pages'] or p in record.get('ocr_pages',[])
                   for p in pages+([note['prep_page']] if note['prep_page'] else []))):
        raise ValueError('Unverified recheck page')
    text(note['name'],220)
    text(note['reason'])
    focus=note['study']
    if focus:
        validate_study(focus,dict(record,prep=note['prep'],prep_page=note['prep_page'],
                                  modality=note['modality'],topics=note['topics']))
    # A previous model guess or excerpt must not contradict the newer reading.
    for key in ('prep_page','observed','takeaway','metric','question','setup','result','boundary',
                'focus','focus_checked','focus_engine','algorithm_pending','measurement'):
        item.pop(key,None)
    summary=dict(checked=note['checked'],prep=note['prep'],topics=note['topics'],priority=note['modality'],
                 reason=note['reason'],recheck=dict(pages=pages,kind=note['kind']))
    visible.update(summary)
    item.update(summary,name=note['name'],modality=note['modality'],training=labels[note['prep']],
                judgment=note['reason'],engine='Codex · 同版原文复核',
                method=focus['algorithm']['principle'] if focus else note['reason'],
                test=focus['algorithm']['idea'] if focus else '',
                limit=focus['boundary'] if focus else note['reason'])
    if note['prep_page']:
        item['prep_page']=note['prep_page']
    if focus:
        item.update(focus=focus,focus_checked=note['checked'],focus_engine='Codex · 算法与实验核对')
    return True


def attach(item,record,authored):
    # A revision, a SHA mismatch or a changed preparation assessment invalidates the conclusion.
    if item['prep']!=record['prep']:
        return
    entry=authored.get(item['paper'])
    if entry and entry.get('sha256')==record['sha256'] and record['protocol']=='page-review-v1':
        study={k:v for k,v in entry.items() if k!='sha256'}
        validate_study(study,record)
        item.update(focus=study,focus_engine='Codex · 逐页原文核对')
    elif record.get('assessment',{}).get('study'):
        check=record['assessment']
        check_assessment(check,record)
        if check['policy'] not in (POLICY,'study-v2'):
            return
        item.update(focus=check['study'],focus_engine=FOCUS_ENGINE,focus_checked=check['checked'])
        item['checked']=check['checked']
    elif record.get('assessment',{}).get('measurement'):
        check=record['assessment']
        check_assessment(check,record)
        item.update(measurement=check['measurement'],algorithm_pending=True,checked=check['checked'])


def validate_pair(case,papers):
    if (set(case)!={'id','topic','question','judgment','condition','test','revise','sources'}
            or not re.fullmatch(r'[a-z0-9_-]{1,96}',case['id']) or case['topic'] not in TOPICS
            or len(case['sources'])!=2):
        raise ValueError('Invalid paired judgment')
    for k in ('question','judgment','condition','test','revise'):
        text(case[k],350)
    ids=set()
    for source in case['sources']:
        row=papers[source['paper']]
        if (set(source)!={'paper','page','note'} or not row.get('focus') or row['level']!='fulltext'
                or row['prep'] not in ('direct','calibration') or case['topic'] not in row['topics']
                or type(source['page']) is not int or not 1<=source['page']<=row['pages']
                or source['page'] in row.get('ocr_pages',[])):
            raise ValueError('Incompatible comparison or page')
        text(source['note'],500)
        ids.add(row['id'])
    if len(ids)!=2:
        raise ValueError('Two independent papers required')


# Only compare complementary measurements. Never combine speedups or rank across experiments.
_PAIRS={
    ('latency','memory'):(
        '省下的空间能否缩短等待？',
        '先把缓存装得下和请求完成得快分开验收。若压缩发生在预填充之后，优先检查解码和并发容量。',
        '固定输入和输出长度、服务并发与模型，分别测峰值显存、首词和逐词时延，计入压缩以及恢复开销。',
        '如果同一批请求在不增加并发时也能稳定缩短首词和整题耗时，就把低时延服务纳入优先范围。'),
    ('latency','throughput'):(
        '高吞吐能否改善单请求体验？',
        '先用同批量的延迟判断交互性能，再用最大批量的吞吐判断服务容量。二者可能受不同瓶颈限制。',
        '固定设备、模型和请求集，在批量 1 与目标并发下记录每个请求的首词和逐词时延，再测达标吞吐。',
        '若吞吐优势只存在于高并发，而且单请求时延上升，就把方案限定在批处理场景。'),
    ('memory','throughput'):(
        '吞吐提升依赖更大的批量吗？',
        '优先验证释放的容量能否换来有效并发。上下文相同时，较小的常驻张量仍可能需要额外的索引和搬运。',
        '先固定批量和输出长度，再固定总显存和尾时延上限。分别报告两轮吞吐和实际驻留字节。',
        '若固定批量已得到相同的吞吐增幅，就把内核和访存路径列为主要解释。')
}
_QUALITY={
    'vision':('哪些视觉细节值得额外保留？',
        '先找出哪些题从答对变为答错，再决定删减预算。平均准确率可能掩盖极少出现的定位和时序错误。',
        '同一输入在相同分辨率、帧数与压缩预算下逐题配对，分开报告小字、计数和时序问题，耗时计入视觉编码。',
        '若局部错误与保留位置无关，而随数值精度变化，就优先排查量化误差。'),
    'text':('哪些长文本任务会抵消压缩收益？',
        '优先用长生成和远距离检索检查质量保持。困惑度、平均分和完整任务成功率回答的问题不同。',
        '固定模型、上下文、输出长度和采样策略，逐题记录检索失误与生成截断，再比较达到相同正确率的资源开销。',
        '若控制输出长度后，退化只发生在特定校准域，就优先检查数据分布和校准依赖。')
}


def auto_case(topic,a,b):
    if a['modality']!=b['modality'] or a['id']==b['id']:
        return
    axes=tuple(sorted([a['focus']['axis'],b['focus']['axis']]))
    if axes[0]==axes[1] or 'other' in axes:
        return
    rule=_QUALITY[a['modality']] if 'quality' in axes else _PAIRS.get(axes)
    if not rule:
        return
    question,judgment,test,revise=rule
    sources=[]
    for item in (a,b):
        study=item['focus']
        prefix='需校准' if item['prep']=='calibration' else '免训练'
        note=f"{prefix} · {study['setup'].rstrip('。')}。{study['finding']}"
        if len(note)>500:
            return
        sources.append(dict(paper=item['paper'],page=study['experiment_page'],note=note))
    return dict(id='pair-'+topic+'-'+a['id'].replace('.','')+'-'+b['id'].replace('.',''),topic=topic,
                question=question,judgment=judgment,test=test,revise=revise,sources=sources,
                condition=f"两项研究各自报告{AXES[a['focus']['axis']]}和{AXES[b['focus']['axis']]}，"
                          '未在统一基线上比较。以下为待验证的研究建议，不能从中推算组合收益。')


def synthesize(root,review):
    papers={r['paper']:r for r in review['items'] if r.get('level')=='fulltext' and r.get('focus')
            and r['prep'] in ('direct','calibration')}
    seen=set()
    results=[]
    for case in notes(root,review['period'],'synthesis',[]):
        if not all(src['paper'] in papers for src in case['sources']):
            continue
        if case['id'] in seen:
            raise ValueError('Duplicate judgment')
        validate_pair(case,papers)
        seen.add(case['id'])
        results.append(dict(case,kind='curated'))
    # Select the most recent new measurement for a question not covered by the curated pair.
    groups=defaultdict(list)
    for paper in sorted(papers.values(),key=lambda x:(x['checked'],x['paper']),reverse=True):
        for topic in paper['topics']:
            groups[topic].append(paper)
    used={frozenset(s['paper'] for s in x['sources']) for x in results}
    for topic,rows in groups.items():
        # One provisional comparison per topic. Anchor it to a new independently assessed result.
        for a in rows:
            if a['protocol']!='pdf-v2' or a.get('recheck'):
                continue
            for b in rows:
                if b.get('recheck',{}).get('kind')=='evaluation':
                    continue
                if frozenset([a['paper'],b['paper']]) in used:
                    continue
                case=auto_case(topic,a,b)
                if case:
                    validate_pair(case,papers)
                    results.append(dict(case,kind='automatic'))
                    used.add(frozenset([a['paper'],b['paper']]))
                    break
            else:
                continue
            break
    if results:
        review['synthesis']=results
