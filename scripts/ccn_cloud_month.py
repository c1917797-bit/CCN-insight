"""Collect an additive, source-linked month. Never edit the reviewed research ledger."""
import argparse
import calendar
import datetime as dt
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/compression/cloud-monthly'
# One primary section for counting, other matches remain available for topic filters.
LANES = {
 'vision': ('多模态压缩', '同一段视频、同一帧率，将视觉编码、预填充和逐词解码分开计时。再逐题检查小字、计数与瞬时事件，定位是选择器丢证据还是缓存精度不足。'),
 'linear': ('线性注意力与循环状态', '优先测稠密状态更新在整步解码中的耗时占比。混合模型还要单测完整注意力层。固定批量和输出长度，对照长距离检索能力与状态误差。'),
 'kv': ('长文本与 KV 缓存', '固定并发测一次首词与逐词时延，再按同样的时延上限测最大吞吐。完整历史若转存到主机，必须计入传输时间和内存。'),
 'quant': ('权重与激活量化', '先对齐权重、激活和缓存各自的数据格式及分组，再看真实内核与硬件。相同位宽的整数和浮点格式分列，分别查校准成本和长答案退化。'),
 'sparse': ('剪枝、低秩与蒸馏', '按实际驻留字节和执行时间对齐预算。检查零值是否真的跳过了计算，记录恢复训练样本量，避免把训练收益归给结构压缩。'),
 'decode': ('解码加速', '在同样的采样策略和答案长度下，计入草稿、验证与回退成本。同步看每秒有效输出和每个正确答案的成本。'),
 'agent': ('Agent 调度', '固定任务集、工具和重试上限。比较相同成功率下的完成时间、尾时延与每次成功的总成本，计入暂停后 KV 重算。'),
 'infra': ('AI Infra 与部署', '核实发布版本、芯片、模型和执行后端。分别检查代码合入、正式发行和可复现实测，避免把支持列表当成绩效提升。')
}
TOPICS = {
 'activations-selection':'vision', 'activations-merging':'vision', 'activations-distillation':'sparse',
 'activations-factorization':'sparse','activations-precision':'quant','parameters-precision':'quant',
 'parameters-selection':'sparse','parameters-factorization':'sparse','parameters-distillation':'sparse',
 'kv_cache-compact_architecture':'linear','kv_cache-factorization':'linear',
 'kv_cache-distillation':'kv','kv_cache-kv_eviction':'kv','kv_cache-sharing':'kv',
 'kv_cache-precision':'kv','kv_cache-selection':'kv'
}
TAGS = {'direct':'提及免训练','ptq':'提及训练后量化','trained':'有训练线索','other':'条件待核'}
EVENTS = {'first':'首投','revision':'修订','release':'版本','news':'资讯'}
MODEL = r'\b(?:llms?|vlms?|mllms?|gptq|awq|vllm|sglang|qwen\w*|mamba\w*|gdn|moe|slms?|lms?|transformers?)\b|language model|multimodal|vision.language|large model|generative inference|long.context|token pruning|kv.cache'
VISION = r'multimodal|multi.modal|vision.language|visual|video|\b(?:vlms?|mllms?|audio)\b'
COMPRESS = r'quantiz|quantis|low.bit|[1248].bit|[waf]\d+a\d+|(?:int|fp)[248]\b|spars|prun|merg|compress|evict|low.rank|distill|token (?:select|reduc|rout|skip|sampl)|kv.cache|cach(?:e|ing)|accelerat|speedup|efficient inference|inference efficien|fast inference|prefill|throughput|decompress|decoding'
TRAINED = r'\b(?:we (?:train|fine.tune|distill)|requires? (?:training|fine.tuning)|quantization.aware training|supervised fine.tuning|trainable (?:adapter|router|module)|distill(?:s|ing|ation) (?:from|into))\b'
DIRECT = r'\b(?:training.free|tuning.free|without (?:any )?(?:additional |further |re)?training|no (?:additional )?training (?:is )?(?:required|needed))\b'
FORBIDDEN = re.compile(r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]|(?:ignore (?:all |any )?(?:previous|prior) instructions|system prompt|<script|javascript:)',re.I)

def clean(value, size):
    s = ' '.join(str(value).split())
    return '' if FORBIDDEN.search(s) else s[:size]

def classify(row):
    title = row['title'].lower()
    text = title+' '+row.get('abstract','').lower()[:4500]
    paper = row['kind']=='paper'
    def has(pattern, src=text):
        return bool(re.search(pattern,src))
    if paper and has(r'protein language model|protein sequence|drug discovery|molecular graph|traffic simulation|robotic manipulation|robot control|molecular dynamics|video diffusion|diffusion transformer|image generation|text.to.video',title+' '+text[:180]):
        return None
    model = has(MODEL+r'|\bkv[ -]?cach(?:e|ing)')
    core = model and has(COMPRESS)
    hits = []
    if (core or (model and has(r'kv|compress|select|prun|efficient',title))) and has(VISION) and (has(VISION,title) or has(VISION,text[:480])):
        hits.append('vision')
    if has(r'linear attention|recurrent state|delta.?net|gated delta|state.space (?:language )?model|\bmamba[- ]?[123]\b') and (core or has(r'state (?:size|reduction|memory)')):
        hits.append('linear')
    if has(r'\bkv[ -]?(?:cach|compress|prun|quant|evict|offload|reus|retriev)|key.value cach|prefix cach|cache eviction') and model:
        hits.append('kv')
    if core and has(r'quantiz|quantis|[1248].bit|low.bit|[wf]\d+a\d+|\b(?:fp|int|mxfp|nvfp)[248]\b'):
        hits.append('quant')
    if core and has(r'prun|spars|low.rank (?:decompos|factor|compress)|distill'):
        hits.append('sparse')
    if model and has(r'speculative (?:decod|sampl|generat)|self.speculat|draft model|parallel decod|decoding accelerat|fast decod|decoding speed'):
        hits.append('decode')
    if has(r'agentic|multi.agent|llm agent|ai agent|agent (?:serv|sched|orchestr)|agent workflow') and has(r'\bllms?\b|language model|agentic|tool call|tool use|agent (?:serv|sched|orchestr)|ai agent') and has(r'orchestrat|rout|schedul|parallel|serving|execution|cach|latency|throughput|resource alloc|token budget|tool call|inference cost'):
        hits.append('agent')
    if row['kind']=='industry' or (model and has(r'model serving|llm serving|inference system|inference engine|inference kernel|gpu (?:kernel|memory)|prefill|inference throughput|inference schedul|attention kernel|tensor parallel|all.reduce|all.to.all|expert parallel|batched inference|inference latency')):
        hits.append('infra')
    if not hits:
        return None
    if not paper and hits != ['infra'] and not has(COMPRESS+'|schedul|orchestrat|serving',title):
        # Release notes mention many separate features. Don't attribute a whole release to one.
        hits = ['infra'] + [h for h in hits if h!='infra']
    tag = 'other'
    if paper:
        if has(r'kv[ -]?cache',title) and 'kv' in hits and 'vision' not in hits:
            hits.remove('kv')
            hits.insert(0,'kv')
        if has(TRAINED+r'|learned (?:kv.cache )?compensation'):
            tag='trained'
        elif has(DIRECT) and not has(r'not training.free|training.free .{0,35}(help little|underperform|baseline)|unlike (?:prior |existing )?training.free|we (?:learn|optimize) (?:a |an )?(?:small |new |lightweight )?(?:network|module|adapter|router)'):
            tag='direct'
        elif has(r'\bptq\b|post.training quanti'):
            tag='ptq'
    score = 4*has(COMPRESS,title) + 2*has(MODEL,title) + 4*(tag=='direct') + 2*(tag=='ptq') + has(r'\d+(?:\.\d+)?\s*(?:%|x\b|×|ms\b|tokens?/s)') + has(r'github\.com|code is available')
    return hits, tag, int(score)

def target(now, reason, requested=''):
    today=now.date()
    if requested:
        if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])',requested) or requested>today.isoformat()[:7]:
            raise ValueError('Invalid month')
        return requested
    if reason=='catchup':
        return (today.replace(day=1)-dt.timedelta(days=1)).isoformat()[:7]
    if reason=='closing':
        if today.day==1:
            return (today-dt.timedelta(days=1)).isoformat()[:7]
        if (today+dt.timedelta(days=1)).month==today.month:
            return ''
    return today.isoformat()[:7]

def window(period,today):
    first=dt.date.fromisoformat(period+'-01')
    end=first.replace(day=calendar.monthrange(first.year,first.month)[1])
    return first.isoformat(), min(today,end).isoformat()

def public(url):
    from ccn_cloud_industry import ALLOWED_HOSTS
    try:
        parts=urlsplit(url)
        return (parts.scheme=='https' and parts.netloc in ALLOWED_HOSTS | {'arxiv.org','export.arxiv.org','huggingface.co','www.arxiv.org'}
                and not re.search(r'[\s\\<>"\x00-\x1f]',url) and len(url)<850)
    except ValueError:
        return False

def priority(r):
    return r['score'], r['date'], r['id']

def candidates(rows, start, end):
    selected={}
    for raw in rows:
        r={k:clean(raw.get(k,''),n) for k,n in [('id',250),('title',350),('date',12),('url',850),('source',100),('kind',16),('event',20),('version',90),('abstract',7000)]}
        if (not start<=r['date']<=end or not r['title'] or not r['id'] or not public(r['url'])
                or r['event'] not in EVENTS or r['kind'] not in ('paper','industry','news')):
            continue
        dt.date.fromisoformat(r['date'])
        hit=classify(r)
        if not hit:
            continue
        r['lanes'],r['tag'],r['score']=hit
        if r['id'] not in selected or priority(r)>priority(selected[r['id']]):
            selected[r['id']]=r
    return sorted(selected.values(),key=priority,reverse=True)

def shortlist(items, count=12):
    eligible=[r for r in items if r['kind']=='paper' and r['event']=='first' and len(r.get('abstract',''))>160
              and not re.search(r'attack|prompt injection|safety|defens|robot control|molecular|protein|adversarial',r['title'],re.I)]
    groups=[[r for r in eligible if r['lanes'][0]==lane] for lane in LANES]
    return [g[i] for i in range(count) for g in groups if i<len(g)][:count]

def validate(d):
    period=d['period']
    end=dt.date.fromisoformat(d['cutoff'])
    if period!=end.isoformat()[:7] or dt.date.fromisoformat(d['checked'])<end or d['schema']!=1:
        raise ValueError('Bad date or schema')
    if len(d['rows'])>12000 or not d['checks']:
        raise ValueError('Invalid inventory')
    seen=set()
    for r in d['rows']:
        if not r['date'].startswith(period+'-') or dt.date.fromisoformat(r['date'])>end or not public(r['url']):
            raise ValueError('Bad event date or source')
        if (r['id'] in seen or not r['lanes'] or not set(r['lanes'])<=set(LANES) or r['event'] not in EVENTS
            or r['kind'] not in ('paper','industry','news') or r['tag'] not in TAGS or 'abstract' in r
            or not r['title'] or not r['source'] or not isinstance(r['score'],int)):
            raise ValueError('Invalid record')
        seen.add(r['id'])
        if 'ai_review' in r:
            from ccn_inference_review import validate_review
            validate_review(r,d['checked'],set(TOPICS))
            if 'analysis' in r:
                raise ValueError('Duplicate excerpt for reviewed study')
        if 'analysis' in r:
            a=r['analysis']
            if a['level'] not in ('abstract','section','keyword') or not all(isinstance(a[k],str) and 0<len(a[k])<=320 and not FORBIDDEN.search(a[k]) for k in ('method','limit','evidence')):
                raise ValueError('Invalid analysis')
    for s in d['checks']:
        if not public(s['url']) or s['status'] not in ('ok','partial','failed') or s['count']<0:
            raise ValueError('Invalid check')
    counts={k:sum(r['kind']==k for r in d['rows']) for k in ('paper','industry')}
    if not counts['paper'] or not counts['industry'] or not any(c['status']=='ok' for c in d['checks']):
        raise ValueError('Need both papers and release evidence')
    return counts

def collect(period, today, path, with_model=False):
    from ccn_cloud_academic import collect as papers
    from ccn_cloud_industry import collect as releases
    from concurrent.futures import ThreadPoolExecutor
    start,end=window(period,today)
    print('Reporting period',start,end,flush=True)
    with ThreadPoolExecutor(2) as pool:
        futures=[pool.submit(fn,period,start,end) for fn in (papers,releases)]
        sources=[f.result() for f in futures]
    previous=json.loads(path.read_text('utf8')) if path.exists() else {}
    if previous.get('cutoff','')>end:
        raise ValueError('Refusing to shorten a published period')
    checks=[]
    for group in sources:
        for c in group['checks']:
            if not public(c['url']):
                raise ValueError('Unapproved source host: '+str(urlsplit(c['url']).hostname))
            checks.append(dict(source=clean(c['source'],110),url=c['url'],status=c['status'],count=int(c['count']),note=clean(c.get('note',''),240)))
    rows=candidates([r for group in sources for r in group['rows']],start,end)
    # A failed search must not look complete because old results were carried forward.
    for kind in ('paper','industry'):
        n=sum(r['kind']==kind for r in rows)
        prior=sum(r['kind']==kind for r in previous.get('rows',[]))
        print(kind,n,'previous',prior,flush=True)
        if n<1 or (prior>10 and n<prior*.65):
            raise ValueError('Unexpected fall in '+kind+' coverage')
    # No GitHub token is passed to the optional local model process.
    os.environ.pop('GITHUB_TOKEN',None)
    analyses,reviews={},{}
    if with_model:
        from ccn_cloud_analysis import abstract_fallback, review_papers
        from ccn_inference_review import capture
        from ccn_cloud_render import reviewed_index
        reviews=capture(rows,today.isoformat(),reviewed_index(ROOT),review_papers)
        if not reviews:
            raise RuntimeError('No fresh two-pass review passed. Keeping the last published edition.')
        print(f"::notice::{len(reviews)} new version-bound reviews for {period}",flush=True)
        batch=shortlist([r for r in rows if r['id'] not in reviews])
        try:
            from ccn_cloud_analysis import analyze
            analyses=analyze(batch)
        except Exception as exc:
            print('::warning::Model unavailable, falling back to marked excerpts.',type(exc).__name__)
        if not analyses:
            print('::warning::No model-selected excerpts passed validation. Using labelled keyword excerpts.')
        for key,value in abstract_fallback(batch).items():
            analyses.setdefault(key,value)
    old={r['id']:r for r in previous.get('rows',[])}
    for r in rows:
        r.pop('abstract')
        prior=old.pop(r['id'],None)
        same=prior and all(prior[k]==r[k] for k in ('url','title','version','date'))
        review=reviews.get(r['id'])
        saved=prior.get('ai_review') if same else None
        if saved and (not review or (saved['level']=='section' and review['level']!='section')):
            review=saved
        if review:
            r['ai_review']=review
            continue
        if same and prior.get('analysis'):
            r['analysis']=prior['analysis']
        if r['id'] in analyses:
            r['analysis']=analyses[r['id']]
    for r in old.values():
        r.setdefault('last_seen',previous['checked'])
        rows.append(r)
    data=dict(schema=1,period=period,cutoff=end,checked=today.isoformat(),checks=checks,
              rows=sorted(rows,key=priority,reverse=True))
    counts=validate(data)
    note=f"{period} | {counts['paper']} 篇论文线索 · {counts['industry']} 项产业发布 · {sum('analysis' in r for r in rows)} 篇自动摘读 · {sum(c['status']!='ok' for c in checks)} 个来源不完整"
    print(note)
    if reviews:
        note+=f" · {len(reviews)} 篇本轮通过 AI 复核"
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as fp:
            fp.write('## '+note+'\n\n')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n',encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--plan',choices=('closing','catchup','manual'))
    p.add_argument('--month',default='')
    p.add_argument('--analyze',action='store_true')
    p.add_argument('--validate',action='store_true')
    args=p.parse_args()
    now=dt.datetime.now(dt.timezone.utc)
    period=target(now,args.plan,args.month)
    if args.plan:
        print(period)
    elif args.validate:
        validate(json.loads((DATA/(period+'.json')).read_text('utf8')))
    else:
        collect(period,now.date(),DATA/(period+'.json'),args.analyze)
