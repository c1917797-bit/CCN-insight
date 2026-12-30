"""Versioned full-text reading queue. Source PDFs and prompts never enter Git or the reader."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time

from ccn_cloud_month import ROOT,DATA,TOPICS,FORBIDDEN,validate
from ccn_inference_review import categories,match,TRAINING
import ccn_study as study_rules
import ccn_fulltext_followup as followup

ENGINE='Qwen2.5-1.5B · PDF 全文分块研读'
PROTOCOL='pdf-v2'
PAGE_PROTOCOL='page-review-v1'
PROTOCOLS={PROTOCOL:ENGINE,'pdf-v1':ENGINE,PAGE_PROTOCOL:'Codex · PDF 逐页研读'}
DIRECTORY='data/compression/fulltext'
LABELS={'direct':'未发现新增训练要求','calibration':'需要校准','gradient':'需要反向计算','trained':'需要额外训练','unknown':'训练依赖待核'}
STATUS=('complete','queued','pending','unavailable','out_of_scope')
REASON={'queued':'等待下载并逐页处理','partial':'本轮时间已到，已保存进度','source':'原文暂时无法访问','pending':'正文证据不足，待复核',
        'no_topic':'已读正文，尚不能可靠对应具体专题','complete':'正文分块及三类证据已核对','out_of_scope':'正文与研究范围不符',
        'model':'模型输出未通过检查','version':'论文版本不一致','invalid_evidence':'引文或页码待核对',
        'page_gap':'部分页面缺少可读文本','unavailable':'全文暂时不可用','text':'正文暂时无法解析',
        'experiment':'实验对照证据不足','method':'方法依据不足','limit':'适用边界依据不足','rate':'来源限流，稍后重试'}
PAPER=re.compile(r'\d{4}\.\d{4,5}')
VER=re.compile(r'v[1-9]\d*')
VISION=re.compile(r'vision.language|video|visual|multimodal|multi.modal|\b(?:m?vlms?|mllms?)\b|omni.model|audio.language',re.I)
TEXT=re.compile(r'\b(?:llms?|gdn|mamba|transformers?|gptq|slms?)\b|language model|linear attention|recurrent state|kv.cache|delta.?net|text generation',re.I)
RELATED=re.compile(r'quantiz|quantis|compress|prun|low.bit|low.rank|kv[ -]?(?:cache|compress|quant)|state.space model|distill|spars|token (?:reduc|budget|select|merg)|linear attention|speculative (?:sampl|decod)',re.I)
HINTS=[
 ('kv_cache-compact_architecture',r'linear attention|recurrent state|delta.?net|mamba|state.space model'),
 ('kv_cache-precision',r'(?:kv|key.value).{0,55}(?:quantiz|low.bit|precision)|(?:quantiz|low.bit).{0,55}(?:kv|key.value)'),
 ('kv_cache-kv_eviction',r'(?:kv|cache).{0,45}(?:evict|discard)'),
 ('kv_cache-selection',r'(?:kv|cache).{0,55}(?:select|prun|retriev|compress)|(?:select|prun|compress).{0,55}(?:kv.cache|key.value)'),
 ('activations-merging',r'token (?:merg|pool)|merg\w* (?:visual|image|video) tokens'),
 ('activations-selection',r'(?:visual|vision|video|multimodal|image).{0,48}(?:token|prun|compress)|token (?:pruning|reduction|selection)'),
 ('activations-precision',r'activation quant|w[48]a[48]\b'),
 ('parameters-precision',r'weight.only|weight quant|post.training quant|quantiz\w* (?:large language models|llms)|gptq|\bawq\b'),
 ('parameters-selection',r'weight (?:spar|prun)|structured pruning|(?:pruning|sparsifying) (?:llms|large language models)'),
 ('parameters-distillation',r'knowledge distillation|student (?:llm|model)'),
 ('parameters-factorization',r'(?:weight|parameter).{0,45}(?:svd|low.rank|factorization)')]
def route(text):
    return [t for t,pattern in HINTS if re.search(pattern,text,re.I)][:1]

def prep_rank(value,external=False):
    if external:
        value={'online':'direct','calib':'calibration','grad':'gradient','fit':'trained'}.get(value,'unknown')
    return ('unknown','direct','calibration','gradient','trained').index(value)

def rescued_topic(title,proof):
    """Require agreement between a specific workload and its verified method, never a title alone."""
    for topic,task,action in (
        ('activations-selection',r'\b(?:video|vlm|mllm)\b',r'\bkey[- ]?frame selection\b'),
        ('activations-selection',r'\bprompt compression\b',r'\b(?:segment|template|token) pruning\b'),
        ('kv_cache-compact_architecture',r'\bkv[- ]?cach(?:e|ing)\b',r'\breuses? (?:\S+ ){0,3}(?:entries|keys|prefixes|blocks)\b'),
        ('kv_cache-compact_architecture',r'\bkv[- ]?cache (?:reuse|construction)\b',r'\bconstructs? the kv cache\b'),
        ('parameters-selection',r'\b2:4 (?:sparsity|pruning)\b',r'\b2:4 pruning\b')):
        if re.search(task,title,re.I) and re.search(action,proof,re.I):
            return [topic]
    return []

def method_topics(sentence,code):
    specific={
        'spectral-tail':'activations-selection','visual-budget':'activations-selection',
        'visual-selection':'activations-selection','visual-merge':'activations-merging',
        'probe-correction':'kv_cache-selection','kv-index':'kv_cache-selection',
        'kv-eviction':'kv_cache-kv_eviction','kv-selection':'kv_cache-selection',
        'kv-precision':'kv_cache-precision','weight-only':'parameters-precision',
        'state-rank':'kv_cache-factorization','linear-state':'kv_cache-compact_architecture'}
    if code in specific:return [specific[code]]
    for topic,pattern in (
        ('kv_cache-factorization',r'(?:key.value|kv cache|recurrent state).{0,70}(?:low.rank|factoriz|singular value)'),
        ('kv_cache-sharing',r'(?:share|sharing|reuse).{0,40}(?:kv heads|key.value heads)'),
        ('activations-precision',r'quantiz\w* (?:the )?activations?'),
        ('parameters-precision',r'quantiz\w* (?:the )?(?:model )?weights?'),
        ('parameters-selection',r'prun\w* (?:the )?(?:model )?(?:weights?|channels?|experts?)')):
        if re.search(pattern,sentence,re.I):return [topic]
    return route(sentence)

def table(root,name):
    f=root/'data/compression/tables'/('ic_'+name)/'rows.jsonl'
    if f.exists():
        for v in map(json.loads,f.read_text('utf8').splitlines()):
            if not v.get('deleted'):
                yield v['row']

@lru_cache(maxsize=6)
def historical(root,period):
    scopes=[s for s in table(root,'monthly_scopes') if s['period_id']==period and s.get('digest_json')]
    if not scopes:
        return []
    hints=defaultdict(list)
    for s in scopes:
        for i,topics in json.loads(s['digest_json']).get('candidate_audit',{}).get('mapping',{}).items():
            hints[i]=[t for t in topics if t in TOPICS]
    for e in table(root,'monthly_route_evidence'):
        if e['period_id']==period and e['compression_topic_id'] in TOPICS:
            for i in re.findall(r'\d{4}\.\d{4,5}',e['evidence_id']):
                hints[i].append(e['compression_topic_id'])
    pool={}
    for m in table(root,'monthly_materials'):
        if m['period_id']!=period or not (m.get('keyword_candidate') or m['review_status']!='discovery_only'):
            continue
        i,v=m['paper_id'],m.get('observed_version','')
        if not PAPER.fullmatch(i):
            continue
        if not VER.fullmatch(v):
            v=''
        published=m.get('verified_first_published') or ''
        day=next((x for x in json.loads(m['discovery_dates_json']) if x.startswith(period+'-')),'')
        if i not in pool or int(v[1:] or 0)>int(pool[i]['version'][1:] or 0):
            pool[i]=dict(id=i,version=v,title=m['title'],kind='paper',tag='other',lanes=[],
                         event='first' if published.startswith(period+'-') else 'discovery',
                         date=published if published.startswith(period+'-') else day,
                         hints=list(dict.fromkeys(hints[i])),legacy=True)
    return list(pool.values())

def inventory(root,d,catalog):
    """Union of detected compression candidates, the original ledger and referenced papers."""
    old={x['id']:x for x in historical(root,d['period'])}
    pool=dict(old)
    for r in d['rows']:
        if r['kind']!='paper':
            continue
        i=r['id']
        if not PAPER.fullmatch(i) or (r['version'] and not VER.fullmatch(r['version'])):
            raise ValueError('Unsafe source identity')
        if not (set(r['lanes'])-{'infra','agent'} or i in old or i in catalog or RELATED.search(r['title']) or r.get('compression_hint')):
            continue
        if not r['version'] and i in old and old[i]['version']:
            r=dict(r,version=old[i]['version'])
        pool[i]=r
    for i,entries in catalog.items():
        for _,_,study in entries:
            if i in pool or not study.get('date','').startswith(d['period']+'-'):
                continue
            pool[i]=dict(id=i,version=study['paper'][len(i):],date=study['date'],event='first',kind='paper',
                         title=study['name'],tag='other',lanes=[])
    rechecks=defaultdict(dict)
    assignments=defaultdict(dict)
    assignments_file=root/'data/compression/cloud-review-notes'/(d['period']+'.json')
    if assignments_file.is_file():
        for paper,note in json.loads(assignments_file.read_text('utf8')).items():
            number,sep,suffix=paper.partition('v')
            if note.get('topics') and set(note['topics'])<=set(TOPICS):
                assignments[number][sep+suffix]=note['topics']
    for paper,note in study_rules.notes(root,d['period'],'rechecks',{}).items():
        number,sep,suffix=paper.partition('v')
        if (not PAPER.fullmatch(number) or not VER.fullmatch(sep+suffix)
                or not re.fullmatch('[a-f0-9]{64}',note['sha256'])):
            raise ValueError('Invalid recheck edition')
        rechecks[number][sep+suffix]=note['sha256']
    batch=[]
    for i,r in pool.items():
        if r.get('date','')>d['cutoff'] and r.get('legacy'):
            continue
        ref=match(r,catalog)
        title=r['title']
        topics=categories(r,catalog) or old.get(i,{}).get('hints') or route(title)
        if r.get('ai_review'):
            topics=r['ai_review']['topics']
        tag=r['tag']
        if ref:
            tag={'online':'direct','calib':'ptq','fit':'trained','grad':'ptq'}.get(ref[2]['prep'],tag)
        vision=VISION.search(title) or 'vision' in r['lanes']
        text=TEXT.search(title) or set(r['lanes']) & {'kv','quant','linear','decode'}
        priority='vision' if vision else 'text' if text else 'other'
        direct=(tag=='direct' or re.search(r'(?:training|tuning).free|without (?:re)?training',title,re.I))
        tier=0 if direct and priority!='other' else 1 if tag=='ptq' else 2 if priority!='other' and tag!='trained' else 3
        batch.append(dict(id=i,title=title,version=r['version'],date=r.get('date') or d['cutoff'],event=r['event'],
                          url='https://arxiv.org/abs/'+i+r['version'],topics=topics,priority=priority,
                          tier=tier,prior=i in old,tag=tag,known=bool(ref)))
        # A recheck is authoritative only for the exact edition and PDF bytes.
        if i in rechecks:
            batch[-1]['reviewed_versions']=rechecks[i]
        if i in assignments:
            batch[-1]['assigned_topics']=assignments[i]
        if i in catalog:
            batch[-1]['catalog_prep']={s['paper'][len(i):]:s['prep'] for _,_,s in catalog[i]}
    return sorted(batch,key=lambda r:(r['tier'],not bool(r['topics']),not r['known'],r['event']!='first',r['id']))

def load_state(root,month):
    if not re.fullmatch(r'20\d\d-(?:0[1-9]|1[0-2])',month):
        raise ValueError('Invalid month')
    path=root/DIRECTORY/(month+'.json')
    s=json.loads(path.read_text('utf8')) if path.exists() else dict(period=month,records={})
    if s['period']!=month:raise ValueError('Invalid queue')
    for key,v in s['records'].items():
        validate_record(key,v)
    return s

def validate_record(key,r):
    if not re.fullmatch(r'\d{4}\.\d{4,5}(?:v[1-9]\d*)?',key) or r['status'] not in STATUS or r['status']=='queued':
        raise ValueError('Bad checkpoint')
    if not isinstance(r['attempts'],int) or r['attempts']<1 or date.fromisoformat(r['checked'])>datetime.now(timezone.utc).date():
        raise ValueError('Bad attempt')
    if 'retained_scan' in r and (r['retained_scan'] is not True or r['status'] not in ('pending','unavailable')
            or not scan_complete(r) or not re.fullmatch('[a-f0-9]{64}',r.get('sha256',''))
            or not VER.fullmatch(r.get('version','')) or ('v' in key and not key.endswith(r['version']))):
        raise ValueError('Invalid earlier scan')
    if 'challenge' in r and (r['protocol']!=PROTOCOL or r['challenge'] is not True):
        raise ValueError('Unexpected second reader')
    if 'followup' in r and (type(r['followup']) is not int or not 1<=r['followup']<=followup.EDITION
                            or r.get('protocol')!=PROTOCOL or not scan_complete(r)):
        raise ValueError('Invalid alternate evidence pass')
    if 'retry_gap' in r and (type(r['retry_gap']) is not bool or r.get('protocol')!=PROTOCOL
                             or r['status'] not in ('pending','unavailable')):
        raise ValueError('Invalid alternate pass checkpoint')
    if 'assessment' in r:
        if r['status']!='complete' or r['protocol']!=PROTOCOL:
            raise ValueError('Unconfirmed paper assessment')
        study_rules.check_assessment(r['assessment'],r)
    if r.get('ocr_pages'):
        if not all(type(p) is int and 1<p<=r['pages'] for p in r['ocr_pages']):
            raise ValueError('Bad OCR locator')
        if r['status']=='complete' and relied_on_ocr(r):
            raise ValueError('Unverified OCR evidence')
    if 'roles' in r and (not re.fullmatch('[MELTX]{0,30000}',r['roles']) or
                         not re.fullmatch('[a-f0-9]{64}',r['parser'])):
        raise ValueError('Bad reading cache')
    if not re.fullmatch(r'[a-z0-9_-]{1,60}',r['reason']) or not set(r.get('topics',[]))<=set(TOPICS):
        raise ValueError('Bad classification')
    if 'partial' in r and (len(r['partial'])>10000 or any(not re.fullmatch('[a-f0-9]{64}',k) or
            not re.fullmatch('[A-Za-z0-9]{1,4}',v) for k,v in r['partial'].items())):
        raise ValueError('Bad model checkpoint')
    awaiting=r['status']=='pending' and r['reason']=='no_topic' and bool(r.get('evidence'))
    if r['status']!='complete' and not awaiting:
        return
    if (not VER.fullmatch(r['version']) or 'v' in key and not key.endswith(r['version']) or
        not re.fullmatch('[0-9a-f]{64}',r['sha256']) or r['pages']<1 or r['checked_chunks']!=r['chunks'] or
        r['chunks']<1 or (not awaiting and not r['topics']) or r['prep'] not in LABELS or
        r['modality'] not in ('vision','text','other') or r['protocol'] not in PROTOCOLS or
        (r['protocol']==PAGE_PROTOCOL and r['chunks']!=r['pages'])):
        raise ValueError('Incomplete body review')
    if {e['kind'] for e in r['evidence']}!={'method','experiment','limit'} or len(r['evidence'])!=3:
        raise ValueError('Missing research evidence')
    if 'prep_page' in r and (type(r['prep_page']) is not int or not 0<=r['prep_page']<=r['pages']):
        raise ValueError('Invalid preparation source')
    if sum(len(e['text'].split()) for e in r['evidence'])>25:
        raise ValueError('Excess quote')
    for e in r['evidence']:
        if not isinstance(e['page'],int) or not 1<=e['page']<=r['pages']:
            raise ValueError('Invalid page')
    fields=[r[k] for k in ('judgment','method','test','limit')]
    fields.extend(r[k] for k in ('observed','takeaway') if k in r)
    for text in fields+[e['text'] for e in r['evidence']]:
        if not isinstance(text,str) or not 3<len(text.strip())<=500 or FORBIDDEN.search(text) or re.search(r'[<>]|https?://',text):
            raise ValueError('Unsafe field')

def lookup(key,state):
    """A later source refresh can supply a version missing from the original listing."""
    records=state['records']
    if key in records:
        return records[key]
    number,marker,suffix=key.partition('v')
    old=records.get(number,{})
    if marker and old.get('version')=='v'+suffix and re.fullmatch('[a-f0-9]{64}',old.get('sha256','')):
        return old
    return {}

def existing(row,state):
    rec=lookup(row['id']+row['version'],state)
    # A repaired topic must reach the reader as well as the website.
    if rec.get('status')=='pending' and rec.get('reason')=='no_topic' and rec.get('evidence'):
        topics=row.get('assigned_topics',{}).get(rec['version']) or row.get('topics')
        if not topics:
            topics=rescued_topic(row['title'],next(e['text'] for e in rec['evidence'] if e['kind']=='method'))
        if topics:
            rec=dict(rec,status='complete',reason='verified',topics=topics)
            validate_record(row['id']+rec['version'],rec)
    return rec


def focus_due(row,state,day):
    record=existing(row,state)
    if record.get('sha256') and row.get('reviewed_versions',{}).get(record.get('version'))==record['sha256']:
        return False
    return study_rules.needs_focus(record,day)

def scan_complete(record):
    return (all(type(record.get(k)) is int and record[k]>0 for k in ('pages','chunks','checked_chunks'))
            and record['chunks']==record['checked_chunks'])

def retain_scan(previous,result):
    """A failed retry must not erase a verified scan or transfer it across PDF revisions."""
    if (scan_complete(previous) and previous.get('sha256') and previous.get('sha256')==result.get('sha256')
            and previous.get('version')==result.get('version') and result['status'] in ('pending','unavailable')):
        result.update({k:previous[k] for k in ('pages','chunks','checked_chunks','ocr_pages') if k in previous})
        result['retained_scan']=True
    return result

def relied_on_ocr(record):
    support={r['page'] for r in record.get('evidence',[])}|{record.get('prep_page')}
    return bool(support.intersection(record.get('ocr_pages',[])))

def alternate_due(rec):
    return (rec.get('protocol')==PROTOCOL and rec.get('status')=='pending' and
            rec['reason'] in followup.GAPS and scan_complete(rec) and
            rec.get('followup',0)<followup.EDITION and
            (rec.get('consecutive',1)>=2 or rec.get('body_attempts',0)>=2 or 'followup' in rec))

def due(row,state,today):
    rec=existing(row,state)
    if not rec or rec.get('protocol') not in PROTOCOLS:return True
    if rec['status'] in ('complete','out_of_scope'):return False
    if alternate_due(rec):return True
    if rec.get('followup') and rec['reason'] in followup.GAPS:return False
    if rec['reason']=='invalid_title' and not rec.get('body_attempts') and rec.get('attempts',1)<4:
        return True
    if rec['reason']=='ocr_evidence':return False
    if rec.get('retry_gap') and rec['status']=='unavailable':
        return (today-date.fromisoformat(rec['checked'])).days>=min(28,2**min(5,rec['attempts']-1))
    if rec['reason']=='no_topic' and rec.get('evidence'):return False
    if rec.get('consecutive',1)>=2 and rec['reason'].startswith(('missing_method','missing_limit','missing_experiment',
            'unsupported_','inconsistent_evidence','needs_ocr','scope_uncertain','insufficient_body','unverified_version')):
        return False
    if rec.get('reason') in ('partial','recheck'):return True
    if rec.get('body_attempts',0)>=3:return False
    if rec.get('body_attempts') and rec['status']=='pending':
        return today>=date.fromisoformat(rec['checked'])
    return (today-date.fromisoformat(rec['checked'])).days>=min(28,2**min(5,rec['attempts']-1))

def order(batch,state,today):
    """Alternate modalities, resume interrupted reads and rotate retries behind unseen work."""
    ready=[r for r in batch if due(r,state,today)]
    partial,recheck,untouched,retry=[],[],defaultdict(list),[]
    for r in ready:
        rec=existing(r,state)
        if rec.get('reason')=='partial':partial.append(r)
        elif rec.get('reason')=='recheck':recheck.append(r)
        elif rec:retry.append(r)
        else:untouched[r['tier'],r['priority']].append(r)
    work=[]
    # Continue alternating across job boundaries, including one-paper runs.
    seen=Counter((r['tier'],r['priority']) for r in batch if existing(r,state))
    for tier in sorted(set(k[0] for k in untouched)):
        modes=['vision','text'] if seen[tier,'vision']<=seen[tier,'text'] else ['text','vision']
        slots=[untouched[tier,k] for k in [*modes,'other']]
        work.extend(g[i] for i in range(max(map(len,slots))) for g in slots if i<len(g))
    retry.sort(key=lambda r:(existing(r,state)['checked'],existing(r,state)['attempts']))
    mixed=list(partial)
    while work or retry or recheck:
        if recheck:
            mixed.extend(recheck[:3]);del recheck[:3]
        mixed.extend(work[:6]);del work[:6]
        if retry:mixed.append(retry.pop(0))
    return mixed

REASON.update(recheck='原证据待重新核对，暂不计入通过。',verified='已逐块检查正文，核对方法、实验对照和局限。',other_domain='全文核对后判定不属于模型推理压缩。',
              ocr_evidence='关键证据位于文字识别页，需要对照原图。',
              insufficient_body='正文过短，需核对是否有缺页。',scope_uncertain='与推理压缩的关联需要再核对。',
              rate_limited='全文来源暂时限流。',missing_pages='页数校验未通过。',needs_ocr='存在图片页，需文字识别或人工核对。',
              invalid_reply='模型回复格式异常。',inference_failed='模型本轮未能完成处理。',
              inconsistent_evidence='方法、对照和局限未能对应同一研究。',unverified_version='无法核实原文版本。',
              version_mismatch='原文版本与记录不符。',network='全文来源网络暂不可用。',timeout='下载超时。')
for k,label in [('method','方法'),('experiment','实验对照'),('limit','局限或反例')]:
    REASON['missing_'+k]='尚未找到能定位的'+label+'证据。'
    REASON['unsupported_'+k]=label+'的证据未通过归因核对。'

GAPS={
    'prep_conflict':'正文对训练依赖的描述仍有冲突，需区分主方法与对照实验。',
    'catalog_conflict':'本次判断与同版专题记录的训练要求不同。',
    'prep_unconfirmed':'尚未确认是否需要校准、反向打分或额外训练。',
    'scope_uncertain':'正文尚不能确认模型类型与推理任务。',
    'interrupted':'本轮时限已到，已保存进度。',
    'algorithm_unconfirmed':'实验数据已核，核心运算、公式或复杂度仍需补证。',
    'no_measurement':'尚未提取到能与实验条件对应的定量结果。',
    'measurement_unconfirmed':'实验条件、对照或指标数值仍需交叉核对。',
    'weak_limit':'需定位作者方法的适用边界或失败案例。',
    'limit_unconfirmed':'尚不能确认负面结果属于作者方法。',
    'method_unconfirmed':'需区分作者的核心方法、基线与消融设置。',
    'source_mismatch':'复读版本、文件或页数不一致。',
    'evidence_mismatch':'原引文和正文位置无法一一对应。',
    'incomplete_body':'原文分段发生变化，待重新核对。',
    'weak_evidence':'尚未找到能同时支持方法和对照的原文。',
}


def study_status(item,record):
    """Every verified edition has one disposition. Never count an open case as a rejection."""
    audit=record.get('assessment',{})
    if item.get('focus'):
        return dict(state='detailed')
    if item.get('recheck'):
        return dict(state='reference')
    if record['protocol']!=PROTOCOL:
        return dict(state='legacy',detail='旧版研读记录需另行核对原文。')
    if audit.get('policy')!=study_rules.POLICY:
        return dict(state='waiting',detail='等待独立复核训练条件与实验。')
    if audit['reason']=='training_required':
        return dict(state='reference',detail='正文确认该方案依赖额外训练或参数优化，保留作对照。',
                    page=audit['preparation']['prep_page'])
    issue=audit['reason']
    if issue=='verified':
        raise ValueError('Detailed review disappeared during projection')
    detail=GAPS.get(issue,REASON.get(issue,'本轮未能完成独立复核。'))
    return dict(state='retry',detail=detail,reason=issue,attempts=audit['attempts'],
                next=study_rules.retry_date(audit).isoformat())


def stats(rows):
    c=Counter(x['status'] for x in rows)
    return dict(total=len(rows),complete=c['complete'],queued=c['queued'],pending=c['pending'],
                scanned=sum(scan_complete(x) for x in rows),
                focused=sum(x.get('focused') is True for x in rows),
                references=sum(x.get('study_status',{}).get('state')=='reference' for x in rows),
                awaiting_focus=sum(x.get('study_status',{}).get('state') in ('waiting','retry','legacy') for x in rows),
                interrupted=sum(x.get('stage')=='resume' for x in rows),
                needs_review=sum(x.get('stage')=='manual' for x in rows),
                unavailable=c['unavailable'],excluded=c['out_of_scope'])

def project(root,d,catalog,review,notes):
    """Keep prior excerpt cards visible but separate; only accepted full reads replace them."""
    month=d['period']
    state=load_state(root,month)
    rows=inventory(root,d,catalog)
    authored=study_rules.notes(root,month,'focus',{})
    rechecks=study_rules.notes(root,month,'rechecks',{})
    entries,ledger=[],[]
    old={x['id']:x for x in review['items']}
    for row in rows:
        rec=existing(row,state)
        status=rec.get('status','queued')
        version=rec.get('version') or row['version']
        if not VER.fullmatch(version) and version:raise ValueError('Bad ledger version')
        key=row['id']+version
        assigned=notes.get(key,{}).get('topics') or row['topics']
        if status=='pending' and rec.get('reason')=='no_topic' and rec.get('evidence') and assigned:
            rec=dict(rec,status='complete',reason='verified',topics=assigned)
            validate_record(key,rec)
            status='complete'
        visible={k:row[k] for k in ('id','title','priority','date','event')}
        stage=status
        if status in ('pending','unavailable'):
            if rec['reason']=='partial':stage='resume'
            elif not due(row,state,date.max):stage='manual'
            else:stage='retry'
        if status=='complete':visible['priority']=rec['modality']
        if rec.get('ocr_pages'):visible['ocr_pages']=rec['ocr_pages']
        visible.update(stage=stage, saved_calls=max(len(rec.get('partial',{})),len(rec.get('roles',''))))
        visible.update(version=version,url='https://arxiv.org/abs/'+key,status=status,topics=rec.get('topics',row['topics']),
                       reason=REASON.get(rec.get('reason',status),REASON.get(status,'待复核')),checked=rec.get('checked',''),
                       pages=rec.get('pages',0),chunks=rec.get('chunks',0),checked_chunks=rec.get('checked_chunks',0),
                       attempts=rec.get('attempts',0),prep=rec.get('prep','unknown'))
        if key in notes and notes[key].get('topics'):
            visible['topics']=notes[key]['topics']
        if not set(visible['topics'])<=set(TOPICS):raise ValueError('Unknown review topic')
        ledger.append(visible)
        if status=='out_of_scope':
            old.pop(row['id'],None)
        if status!='complete':
            continue
        first=rec
        rec=study_rules.assessed_record(first)
        audit=rec.get('assessment',{})
        current=audit.get('policy')==study_rules.POLICY
        if current:
            visible.update(prep=rec['prep'],priority=rec['modality'],checked=audit['checked'])
        item=dict(visible,level='fulltext',paper=key,engine=PROTOCOLS[rec['protocol']],protocol=rec['protocol'],
                  name=row['title'].split(': ')[0],training=LABELS[rec['prep']])
        if rec.get('challenge'):
            item['engine']='Qwen2.5 · 7B 复核争议证据'
        item.update({k:rec[k] for k in ('method','judgment','limit','test','evidence','sha256','modality')})
        if rec.get('observed'):item['observed']=rec['observed']
        previous=old.pop(row['id'],{})
        ref=match(item,catalog)
        if ref:
            day,link,study=ref
            item.update(name=study['name'],question=study['question'],result=study['result'],setup=study['setup'],
                        source=study['url'],locator=study['locator'],metric=study['metric'],boundary=study['caveat'],
                        study=link,study_checked=day)
            # A frozen backbone can still need calibration or a separately trained selector.
            requires={'online':'direct','calib':'calibration','grad':'gradient','fit':'trained'}.get(study['prep'],'unknown')
            order=['unknown','direct','calibration','gradient','trained']
            if order.index(requires)>order.index(item['prep']):
                item.update(prep=requires,training=TRAINING[study['prep']])
            if study.get('mechanism'):item['mechanism']=study['mechanism']
        issue=rec.get('assessment',{}).get('reason')
        if issue in ('prep_conflict','prep_unconfirmed','catalog_conflict','scope_uncertain'):
            warning=('二次核对发现训练依赖的证据相互矛盾。' if issue=='prep_conflict' else
                     '二次核对未能确认原文中的训练条件。')
            if issue=='scope_uncertain':
                warning='尚未确认论文是否评测了文本或多模态语言模型推理。'
                item.update(priority='other',modality='other')
                visible['priority']='other'
            item.update(prep='unknown',training=LABELS['unknown'],judgment=warning+'暂不纳入免训练比较。')
            visible['reason']=item['reason']=warning
        if item['prep']==rec['prep'] and rec.get('prep_page'):item['prep_page']=rec['prep_page']
        visible['prep']=item['prep']
        if rec.get('takeaway'):item['metric']=rec['takeaway']
        if not study_rules.apply_recheck(item,visible,first,rechecks.get(key),LABELS):
            study_rules.attach(item,rec,authored)
            if current and audit.get('preparation'):
                from ccn_inference_review import AREAS
                label={'trained':'正文确认需要训练或参数优化。','direct':'复核未发现训练或校准要求。',
                       'gradient':'需要反向计算打分，未更新参数。','calibration':'需要校准或调参，未见新增训练。'}
                guidance,test=AREAS[item['topics'][0]]
                item.update(judgment=label[rec['prep']]+guidance,test=test)
                if item.get('focus'):
                    detail=item['focus']
                    item.update(method=detail['algorithm']['principle'],limit=detail['boundary'],
                                test=detail['algorithm']['idea'],judgment=label[rec['prep']]+detail['boundary'])
                if first['prep']!=rec['prep']:
                    item.pop('observed',None)
                    item.pop('metric',None)
            elif current and not audit.get('preparation'):
                # Do not advertise a first-pass estimate as an independently checked training claim.
                visible['prep']=item['prep']='unknown'
                item.update(training=LABELS['unknown'],judgment='训练条件还需结合正文与对照实验确认，暂不纳入免训练比较。')
                item.pop('prep_page',None)
        item['study_status']=visible['study_status']=study_status(item,first)
        if 'focus' in item:
            visible.update(focused=True,checked=item['checked'])
        compatible=not current or (audit.get('preparation') and rec['prep']==first['prep'])
        if (not item.get('recheck') and compatible and previous.get('editorial')
                and previous.get('paper')==key and issue not in ('prep_conflict','prep_unconfirmed')):
            item['judgment']=previous['judgment']+' '+item['judgment']
            item['editorial']=True
        entries.append(item)
    if ledger:
        review['deep']={**stats(ledger),'ledger':'fulltext-'+month+'.json','by_topic':{
            t:stats([r for r in ledger if t in r['topics']]) for t in TOPICS}}
        review['items']=entries+list(old.values())
    return {'period':month,'rows':ledger}

class CarryForward(RuntimeError):
    pass

def process(row,previous,doc,infer,deadline,today):
    from ccn_fulltext_reader import read_paper
    v=doc['version']
    if row['version'] and v!=row['version']:
        from ccn_fulltext_sources import SourceError
        raise SourceError('version_mismatch')
    common=dict(checked=today.isoformat(),attempts=previous.get('attempts',0)+1,sha256=doc['sha256'],
                protocol=PROTOCOL,version=v)
    same=previous.get('version')==v and previous.get('sha256')==doc['sha256'] and previous.get('protocol')==PROTOCOL
    saved=dict(previous.get('partial',{})) if same else {}
    legacy=(previous.get('partial',{}) if previous.get('protocol')=='pdf-v1' and previous.get('version')==v
            and previous.get('sha256')==doc['sha256'] else {})
    # Bind the short role vector to the exact inputs and reader implementation.
    # Partial papers additionally keep checked prompt hashes, never PDF content.
    reader=Path(__file__).with_name('ccn_fulltext_reader.py')
    signature=hashlib.sha256(reader.read_bytes()+json.dumps([row['title'],doc['pages']],ensure_ascii=False).encode()).hexdigest()
    cached=previous.get('roles','') if same and previous.get('parser')==signature else ''
    roles=[]
    attempt=previous.get('body_attempts',0) if same else 0
    common.update(body_attempts=attempt)
    retry=attempt>0 or previous.get('reason')=='recheck' or previous.get('retry',False)
    def resume(prompt,grammar):
        classify=grammar=='root ::= "M" | "E" | "L" | "T" | "X"'
        if classify and len(roles)<len(cached):
            roles.append(cached[len(roles)])
            return roles[-1]
        h=hashlib.sha256((PROTOCOL+'\0'+grammar+'\0'+prompt).encode()).hexdigest()
        old_key=hashlib.sha256(('pdf-v1\0'+grammar+'\0'+prompt).encode()).hexdigest() if legacy and classify else ''
        if h in saved:answer=saved[h]
        elif old_key in legacy:answer=legacy[old_key]
        else:
            if time.monotonic()>=deadline:raise CarryForward
            answer=infer(prompt,grammar)
        if re.fullmatch('[A-Za-z0-9]{1,4}',answer):
            saved[h]=answer
        if classify and answer in list('MELTX'):roles.append(answer)
        return answer
    try:
        # A title is only a hint. Omit instruction-like metadata, never feed it to the model.
        from ccn_fulltext_reader import _INJECT, _CMD, _clean
        read_row=dict(row,version=v,retry=retry)
        if _INJECT.search(_clean(row['title'])) or _CMD.search(_clean(row['title'])):
            read_row['title']='Paper '+row['id']
        result=read_paper(read_row,doc,resume)
        if (row.get('_challenge') and same and result.get('reason') in followup.GAPS
                and scan_complete(result) and (alternate_due(previous) or attempt>=2 or previous.get('retry_gap'))):
            result=followup.revisit(read_row,doc,result,roles,resume)
            common['followup']=followup.EDITION
    except CarryForward:
        return retain_scan(previous,dict(common,status='pending',reason='partial',partial=saved,pages=len(doc['pages']),
                    parser=signature,roles=''.join(roles),calls=max(len(roles),len(saved)),retry=retry,
                    retry_gap=bool(same and (alternate_due(previous) or previous.get('retry_gap')))))
    if doc.get('ocr_pages'):
        result['ocr_pages']=doc['ocr_pages']
        if result['status']=='complete' and relied_on_ocr(result):
            return dict(common,status='pending',reason='ocr_evidence',pages=len(doc['pages']),
                        ocr_pages=doc['ocr_pages'],chunks=result['chunks'],checked_chunks=result['checked_chunks'])
    if result['checked_chunks']==result['chunks'] and result['chunks']>0:
        common['body_attempts']+=1
        if result['status']=='pending' and (common['body_attempts']<3 or common.get('followup')):
            result.update(parser=signature,roles=''.join(roles))
    if result['status']=='complete':
        inferred=result.pop('method_topics',[])
        topics=row['topics'] if row.get('known') else inferred or row['topics']
        proof=next(e['text'] for e in result['evidence'] if e['kind']=='method')
        topics=topics or route(read_row['title']+' '+proof) or rescued_topic(read_row['title'],proof)
        if not topics:
            result.update(status='pending',reason='no_topic',topics=[])
        else:
            result['topics']=topics
    if result['reason'] in ('invalid_reply','inference_failed','timeout'):
        return retain_scan(previous,dict(common,**result))
    return dict(common,**result)

def execute(d,state,batch,today,infer,fetch,seconds,*,assigned=None,save=None):
    deadline=time.monotonic()+seconds
    ready=order(batch,state,today) if assigned is None else assigned
    print(f"::notice::{d['period']} candidates {len(batch)}, due {len(ready)}",flush=True)
    counts=Counter()
    for r in ready:
        if time.monotonic()>=deadline:break
        key=r['id']+r['version']
        previous=existing(r,state)
        try:
            from ccn_fulltext_sources import SourceError
            doc=fetch(r)
            result=process(r,previous,doc,infer,deadline,today)
            validate_record(key,result)
        except (SourceError,TimeoutError,ConnectionError) as e:
            reason=e.code if isinstance(e,SourceError) else 'timeout' if isinstance(e,TimeoutError) else 'network'
            result=dict(status='unavailable',reason=reason,checked=today.isoformat(),protocol=PROTOCOL,
                        attempts=previous.get('attempts',0)+1,version=r['version'])
            if previous.get('partial') or previous.get('roles') or scan_complete(previous):
                result.update({k:previous[k] for k in ('version','sha256','partial','roles','parser','body_attempts','retry') if k in previous})
                if alternate_due(previous) or previous.get('retry_gap'):
                    result['retry_gap']=True
                retain_scan(previous,result)
        except (ValueError,TypeError,KeyError,OSError) as exc:
            print('::warning::Review failed validation',key,type(exc).__name__)
            result=dict(status='pending',reason='invalid_evidence',checked=today.isoformat(),protocol=PROTOCOL,
                        attempts=previous.get('attempts',0)+1,version=r['version'])
        validate_record(key,result)
        if result['reason']==previous.get('reason') and result['status']!='complete':
            result['consecutive']=previous.get('consecutive',1)+1
        state['records'][key]=result
        if save:save(key,result)
        counts[result['reason']]+=1
        print(key,result['status'],result['reason'],result.get('pages',0),result.get('checked_chunks',0),flush=True)
        if result['reason'] in ('rate_limited','http_403','missing_poppler','partial'):break
        if sum(counts.get(c,0) for c in ('inference_failed','invalid_reply'))>=3:break
    print('::notice::Full text outcomes '+json.dumps(counts,sort_keys=True),flush=True)

def read_month(root,period):
    d=json.loads((root/'data/compression/cloud-monthly'/(period+'.json')).read_text('utf8'))
    validate(d)
    if d['period']!=period:raise ValueError('Month mismatch')
    return d

def todo(root,today,slot):
    from ccn_cloud_render import reviewed_index
    catalog=reviewed_index(root)
    backlog=[]
    for f in sorted((root/'data/compression/cloud-monthly').glob('????-??.json'),reverse=True):
        st=load_state(root,f.stem)
        batch=inventory(root,read_month(root,f.stem),catalog)
        if any(due(r,st,today) or focus_due(r,st,today) for r in batch):backlog.append(f.stem)
    if not backlog:return ''
    # Reserve capacity for older months even as new sources keep arriving.
    return backlog[0] if not slot%2 else backlog[(slot//2)%len(backlog)]

def main():
    from ccn_cloud_render import reviewed_index
    p=argparse.ArgumentParser()
    p.add_argument('--month',default='')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--validate',action='store_true')
    p.add_argument('--seconds',type=int,default=3600)
    args=p.parse_args()
    now=datetime.now(timezone.utc)
    if args.plan:
        print(todo(ROOT,now.date(),now.date().toordinal()*12+now.hour//2))
        return
    state=load_state(ROOT,args.month)
    d=read_month(ROOT,args.month)
    catalog=reviewed_index(ROOT)
    batch=inventory(ROOT,d,catalog)
    if args.validate:
        print('Queue checked',len(batch))
        return
    from ccn_cloud_analysis import _engine
    from ccn_fulltext_sources import fetch
    if any(due(r,state,now.date()) for r in batch):
        folder=Path(os.environ['CCN_ANALYSIS_DIR'])
        if not folder.is_absolute():raise ValueError('Model directory required')
        with tempfile.TemporaryDirectory() as temp,_engine(folder) as infer:
            execute(d,state,batch,now.date(),infer,lambda r:fetch(r,Path(temp)),args.seconds)
    out=ROOT/DIRECTORY/(args.month+'.json')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(state,ensure_ascii=False,indent=1,sort_keys=True)+'\n',encoding='utf8')
    # Include any later editorial topic assignment, as the reader does.
    from ccn_cloud_render import review_data
    counts=review_data(ROOT,d,catalog).get('deep',stats([]))
    print(counts)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as fp:
            fp.write(f"### {args.month} 全文研读\n\n已核 {counts['complete']} / {counts['total']}，排队 {counts['queued']}，待复核 {counts['pending']}，原文不可用 {counts['unavailable']}，范围外 {counts['excluded']}。\n")

if __name__=='__main__':
    main()
