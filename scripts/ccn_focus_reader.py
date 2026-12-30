"""Second, extractive review of training-free papers.

An additional model vote never invents text, a number, a baseline or a page.
Only promote a result when the source itself connects the setting, measure
and outcome. Ambiguous table cells are left for a page review.
"""
import re

if __package__:
    from . import ccn_fulltext_reader as reader
    from .ccn_table_evidence import table_candidates
else:
    import ccn_fulltext_reader as reader
    from ccn_table_evidence import table_candidates

_rx = reader._rx
_PREP = dict(reader._PREP)
_PREP_CHECK = {
    'direct': 'explicitly requires no training or fine-tuning',
    'calibration': 'uses calibration data or statistics for the proposed method',
    'gradient': 'uses gradients to score or select, without training new parameters',
}
_MODEL = _rx(r'\b(?:llama|qwen|mistral|llava|gemma|deepseek|opt|falcon|phi|mamba|internvl|olmo|ui-tars)'
             r'[\w.-]{0,20}[- ]\d+(?:\.\d+)?B(?:-[\w.]+){0,3}\b')
_DEVICE = _rx(r'\b(?:A100|H100|H20|H200|B200|A800|H800|A6000|L40S|L40|RTX[- ]?(?:3090|4090|5090))\b')
_BENCH = _rx(r'\b(?:Video-MME|DocVQA|TextVQA|POPE|RULER|LongBench|MMLU-Pro|MMLU|GSM8K|WikiText-2|'
             r'ImageNet|VQAv2|MMBench|MMMU|MME|C4|HumanEval|ScienceQA|MathVista|CNN/DM|XSum|'
             r'AgentNetBench|ChartQA|VideoMME|GQA|OCRBench|MMVet|AIME[- ]?202[456]|AIME|'
             r'HellaSwag|LLaVA-Bench|MATH-500|MATH500|MT-Bench|MMLongBench|MileBench|'
             r'MTBench|ShareGPT|EchoMind-Human|FiQA2018)'
             r'(?:[-.][A-Z0-9]{1,24}){0,3}(?: Level-\d{1,2}| v\d{1,2}(?:\.\d{1,2})?)?\b')
_WORKLOAD = _rx(r'(?<![\d.,–−-])\b(?:[1-9]\d{0,6}[KM]? (?:tokens|frames|images|requests|KV budget)(?!/| per\b)|'
                r'[1-9]\d{0,6}[KM]?[- ]token context|[1-9]\d{0,4} requests/s|'
                r'[1-9]\d?(?:\.\d+)?% (?:retention|keep rate)|batch (?:size )?(?:of )?[1-9]\d{0,4})\b(?!\.\d)')
_BASE = _rx(r'\b(?:FP16|BF16|full[- ]precision|uncompressed|dense baseline|full KV cache|full KV|'
            r'full cache|full attention|vanilla attention|original model|autoregressive decoding|'
            r'full[- ]prompt prefill|full[- ]token baseline|full[- ]context baseline|'
            r'KIVI|AWQ|GPTQ|H2O|SnapKV|StreamingLLM|HERMES|FlashVID|FlashAttention[- ]?[23]?|'
            r'FastV|PyramidKV|Quest|DuoAttention|SparseGPT|Wanda|vLLM|SGLang|EAGLE[- ]?[23]?|'
            r'target-only inference|dense generation without caching|standard ViT|official MTP|'
            r'draft-model baseline|full-prompt prefill|naive decoding|standard decoding|'
            r'baseline decoding|FlashInfer|full model|autoregressive baseline)\b')
_REFERENCE = _rx(r'\b(?:baseline|against|compared (?:to|with)|relative to|over|versus|vs\.?)\s+'
                 r'(?:(?:the|a|an|our) )?(?P<base>'+_BASE.pattern+r')|\b(?P<name>'+_BASE.pattern+r') baseline\b')
_REPORTED = _rx(r'\b(?:measure[sd]?|obtain(?:ed|s)?|report(?:ed|s)?|achieve[sd]?|'
                r'reduc(?:e[sd]?|ing)|improve[sd]?|increase[sd]?|observe[sd]?|yield(?:ed|s)?|'
                r'decrease[sd]?|record(?:ed|s)?|deliver(?:ed|s)?|attain(?:ed|s)?)\b')
_UNCERTAIN = _rx(r'\b(?:could|would|may|might|can|aim|expect\w*|estimated?|'
                 r'projected?|predict\w*|hypothetical|simulation|theoretical|ideal|at most|'
                 r'prior|previous\w*|unlike|respectively|varies|ranges?|approx\w*|about|'
                 r'do(?:es)? not|not|never|instead|should|future|roughly|e\.g\.|et al)\b|[~≈±]')
_FIELDS = {
    'prefill latency': ('latency', '预填充时延'),
    'decode latency': ('latency', '解码时延'),
    'decoding latency': ('latency', '解码时延'),
    'end-to-end latency': ('latency', '端到端时延'),
    'time to first token': ('latency', '首词时延'),
    'ttft': ('latency', '首词时延'),
    'tpot': ('latency', '每个输出词元耗时'),
    'throughput': ('throughput', '吞吐量'),
    'peak memory': ('memory', '峰值显存或内存占用'),
    'memory footprint': ('memory', '存储占用'),
    'kv cache size': ('memory', 'KV 缓存大小'),
    'peak gpu memory': ('memory', 'GPU 峰值显存'),
    'decode peak memory': ('memory', '解码峰值内存'),
    'time per output token': ('latency', '每个输出词元耗时'),
    'inference latency': ('latency', '推理时延'),
    'latency': ('latency', '时延'),
    'end-to-end throughput': ('throughput', '端到端吞吐量'),
    'decoding throughput': ('throughput', '解码吞吐量'),
    'accuracy': ('quality', '准确率'),
    'recall': ('quality', '召回率'),
}
_FIELD = '(?P<field>'+'|'.join(map(re.escape,_FIELDS))+')'
_NUMBER = r'\d{1,7}(?:\.\d{1,5})?'
_UNIT = r'(?:GB|MB|ms|seconds?|tokens/s|%)'
_QUALIFIER = r'(?P<stat>(?:median |average |mean |peak |p50 |p90 |p95 |p99 ){0,2})'
_VALUE = _rx(r'\b'+_QUALIFIER+_FIELD+r'(?: \((?:TTFT|TPOT)\))? (?:of |is |was |to |by )(?P<upper>up to )?(?P<value>'+_NUMBER+r')\s*'
             r'(?P<unit>'+_UNIT+r')(?![\w/%])')
_STAGE = r'(?P<stage>prefill |decoding |decode |TTFT |attention |inference |model-time |end-to-end )?'
_SPEED = _rx(r'(?<![\d.,–−-])(?P<upper>up to (?:a |an )?)?(?P<value>'+_NUMBER+r')\s*(?:×|x)\s+'
             +_QUALIFIER+_STAGE+r'speedup\b')
_SPEED_OF = _rx(r'\b'+_QUALIFIER+_STAGE+r'speedup (?:of|to) (?P<upper>up to )?(?P<value>'+_NUMBER+r')\s*(?:×|x)')
_SCORE = _rx(r'(?<![\d.,–−-])(?P<value>'+_NUMBER+r')\s*%\s+(?P<field>accuracy|recall)\b')
_DIRECTION = _rx(r'\b(?P<direction>reduce[sd]?|increase[sd]?|decrease[sd]?|improve[sd]?) '
                 r'(?:the )?'+_QUALIFIER+_FIELD+r'(?: \((?:TTFT|TPOT)\))? by\b')
_NUMERIC = _rx(r'\d+(?:\.\d+)?\s*(?:'+_UNIT+r'|×|x\b)(?!\w)')
_RANGE = _rx(r'\d\s*[–—-]\s*\d+(?:\.\d+)?\s*(?:%|×|x\b|ms\b|GB\b|MB\b)|\d+\.\d+\.\d+')
_CONTEXT = _rx(r'\b(?:we (?:evaluate|tested|test|benchmark|run|measure)|evaluation on|'
               r'our (?:experiments|results)|experiment[s]? (?:on|use)|we use)\b')
_FINDINGS = re.compile(r'\b(?P<actor>[A-Z0-9][A-Za-z0-9._-]{1,28}|our (?:method|approach|model)) (?:also )?'
                       r'(?:achieves|delivers|reports|obtains|reduces|improves|increases|yields)\b')
_STAT = {'median':'中位数', 'mean':'平均', 'average':'平均', 'peak':'峰值',
         'p50':'P50', 'p90':'P90', 'p95':'P95', 'p99':'P99'}
_EXPLICIT_STAT = _rx(r'\b(?:p\d{1,3}(?:\.\d+)?|percentile|median|average|mean|avg|geomean|'
                     r'maximum|minimum|worst[- ]case|best[- ]case|tail)\b')
_BEFORE_PAIR = _rx(r'\b'+_QUALIFIER+r'$')
_BASIS = _rx(r'\bper[- ](?:output[- ])?token\b|/(?:(?:output[- ])?token|tok)\b')
_OTHER_BASIS = _rx(r'\bper[- ](?!output[- ]token\b|token\b|second\b)|'
                   r'\b(?:ms|seconds?|GB|MB|tokens/s)\s*/(?!token\b|tok\b)')
_LIMITS = [
    (_rx(r'\b(?:long[- ]context|long sequences?|long[- ]range)\b'), '长上下文下的适用范围'),
    (_rx(r'\b(?:resolution|ocr|fine[- ]grained details?|small objects?|visual details?)\b'),
     '视觉细节或识别能力'),
    (_rx(r'\b(?:overhead|memory|cost|latency|runtime)\b'), '额外资源或时间开销'),
    (_rx(r'\b(?:calibration|distribution shift|out.of.domain)\b'), '校准或数据分布的影响'),
    (_rx(r'\b(?:accuracy|quality|perplexity|performance|recall|scores?)\b'), '质量退化风险'),
    (_rx(r'\b(?:hardware|device|gpu|kernel|batch size|support)\b'), '设备或执行环境限制'),
]
_DOWNSIDE = _rx(r'\b(?:fails?|failure|cannot|degrad\w*|drops?|underperform\w*|struggl\w*|'
                r'limited to|only (?:evaluate|tested|test|consider|support)\w*|sensitive to|'
                r'less effective|slower|not (?:yet |always )?(?:support\w*|evaluate\w*|generaliz\w*)|'
                r'(?:additional|extra|significant|higher) (?:\w+ ){0,2}(?:cost|overhead))\b')
_EXCLUSION = _rx(r'\b(?:no|never|without|avoid\w*|overcom\w*|mitigat\w*|no longer|does not)'
                 r' (?:\w+ ){0,3}(?:fail\w*|degrad\w*|drop\w*|overhead|struggl\w*)\b')


def _safe(text):
    return not any(p.search(text) for p in (reader._BLOCK,reader._CMD,reader._INJECT))


def _names(pattern, text):
    return list(dict.fromkeys(pattern.findall(text)))


def _qualify(line,stat,label,axis):
    """Do not silently turn a percentile or a normalized measure into a total."""
    words=stat.lower().split()
    if any(w.lower() not in words for w in _EXPLICIT_STAT.findall(line)):
        return None
    if _OTHER_BASIS.search(line):
        return None
    if _BASIS.search(line):
        if axis!='latency':
            return None
        if '词元' not in label:
            label=('每个输出词元' if 'output' in line.lower() else '每个词元')+label
    return ''.join(_STAT[token] for token in words)+label


def _measurement(line,previous='',title=''):
    """Keep every value in one sentence. Only an immediately preceding setup
    sentence can supply missing context, never a baseline, outcome or direction.
    """
    if (len(line)>480 or not _NUMERIC.search(line) or not _safe(line) or _UNCERTAIN.search(line)
            or _RANGE.search(line) or not _REPORTED.search(line)):
        return None
    # Refuse unknown suffixes instead of shortening a benchmark, hardware
    # variant, or named baseline to a different experiment.
    for pattern in (_MODEL,_DEVICE,_BENCH,_BASE):
        if any(re.match(r'[-+.][\w-]',s[m.end():]) for s in (line,previous) for m in pattern.finditer(s)):
            return None
    setting=[]
    for pattern in (_MODEL, _BENCH, _DEVICE, _WORKLOAD):
        names=_names(pattern,line)
        if len(names)>1:
            return None
        setting.extend(names)
    if previous:
        if (setting or not _CONTEXT.search(previous) or len(previous)>320 or not _safe(previous)
                or _UNCERTAIN.search(previous) or _BASE.search(previous) or _NUMERIC.search(previous)
                or re.search(r'\b(?:instead|next|another|separately|different|switch|however)\b',line,re.I)):
            return None
        for pattern in (_MODEL, _BENCH, _DEVICE, _WORKLOAD):
            names=_names(pattern,previous)
            if len(names)>1:
                return None
            setting.extend(names)
    refs={m['base'] or m['name'] for m in _REFERENCE.finditer(line)}
    if len(refs)>1 or len(_names(_BASE,line))>1 or (not setting and not refs):
        return None
    actor=_FINDINGS.search(line)
    if not (reader._AUTHOR.search(line) or actor or refs or _MODEL.search(line)):
        return None
    # A named comparison method can have the strongest result in a paper.
    # If the title identifies a different named system, fail closed before voting.
    name=title.partition(':')[0].strip()
    if re.search(r'\b(?:survey|systematic review|meta-analysis)\b',title,re.I):
        return None
    if actor and ':' in title and not actor['actor'].startswith('our '):
        prefix=re.findall('[A-Za-z0-9]+',name)
        initials=''.join(w[0] for w in prefix)
        if (re.fullmatch(r'[\w.-]{2,36}',name) or len(prefix) in (2,3,4)) and (
                actor['actor'].lower() not in (name.lower(),initials.lower())):
            return None
    setup=' · '.join(setting+['对照为 '+x for x in refs])
    if len(setup)<3:
        setup='测试集 '+setup
    # Workload figures (e.g. 10% retention) are not measured improvements.
    numbers=_NUMERIC.findall(_WORKLOAD.sub('',line))
    pair=reader._PAIR.search(line)
    if pair:
        key=pair['metric'].lower()
        if (key not in _FIELDS or not refs or not reader._measured(line) or 'up to' in line.lower()
                or len(numbers)!=1+bool(pair['u'])):
            return None
        a,b=float(pair['a']),float(pair['b'])
        if (re.search(r'\b(?:reduce[sd]?|decrease[sd]?|drops?|falls?)\b',line,re.I) and b>=a or
                re.search(r'\b(?:increase[sd]?|rises?)\b',line,re.I) and b<=a):
            return None
        axis,label=_FIELDS[key]
        if (re.search(r'\bimprove[sd]?\b',line,re.I) and
                (b>a)!=(axis in ('quality','throughput'))):
            return None
        qualifier=_BEFORE_PAIR.search(line[:pair.start()])
        label=_qualify(line,qualifier['stat'] if qualifier else '',label,axis)
        if not label:
            return None
        return 3,axis,setup,label+'从 '+pair['a']+pair['v']+' 变为 '+pair['b']+pair['v']
    if not numbers:
        return None
    # Multiple values are permitted only if all of them independently name
    # their metric in the same comparison against one unambiguous baseline.
    metrics=[m for rx in (_SPEED,_SPEED_OF,_VALUE,_SCORE) for m in rx.finditer(line)]
    if (len(metrics)!=len(numbers) or len({m['stage'] if m.re in (_SPEED,_SPEED_OF) else m['field'] for m in metrics})!=len(metrics)
            or (len(numbers)>1 and (not refs or len(list(_REFERENCE.finditer(line)))!=1))):
        return None
    speed=_SPEED.search(line) or _SPEED_OF.search(line)
    if speed and refs and float(speed['value'])>0:
        stage={None:'', 'prefill ':'预填充', 'decode ':'解码', 'decoding ':'解码',
               'inference ':'推理','ttft ':'首词时延','attention ':'注意力计算','model-time ':'模型计算',
               'end-to-end ':'端到端'}[(speed['stage'] or '').lower() or None]
        maximum='最高' if speed['upper'] else ''
        label=_qualify(line,speed['stat'],stage+'加速比','other')
        return (2,'other',setup,label+maximum+'为 '+speed['value']+'×') if label else None
    match=_VALUE.search(line) or _SCORE.search(line)
    if not match:
        return None
    axis,label=_FIELDS[match['field'].lower()]
    label=_qualify(line,match['stat'] if match.re is _VALUE else '',label,axis)
    if not label:
        return None
    unit='%' if match.re is _SCORE else match['unit']
    value=match['value']
    if ' by ' in match.group().lower():
        direction=_DIRECTION.search(line)
        if (not refs or not direction or direction['field'].lower()!=match['field'].lower()
                or axis=='quality' or unit!='%'):
            return None
        change=direction['direction'].lower()
        if change.startswith('improv') and axis!='throughput':
            return None
        lower=change.startswith(('reduc','decreas'))
        if lower and float(value)>100:
            return None
        return 2,axis,setup,label+('最高' if match['upper'] else '')+('降低 ' if lower else '提高 ')+value+unit
    if not setting or (axis=='quality' and float(value)>100) or 'up to' in line.lower():
        return None
    units={'latency':('ms','second','seconds'), 'throughput':('tokens/s',),
           'memory':('mb','gb'), 'quality':('%',)}
    if unit.lower() in units[axis]:
        return 1,axis,setup,label+'为 '+value+unit
    return None


def _find(lines, page, quote):
    if not isinstance(quote,str) or len(quote.split())<4:
        return None
    candidates=[s for p,s in lines if page==p and quote in s]
    return candidates[0] if len(candidates)==1 else None


def _check(infer, title, claim, text):
    if len(text.encode())>1270 or not _safe(text):
        return False
    return reader._ask(infer, 'Independently audit the source. '+claim+
                       ' Y=explicitly supported. N=uncertain, prior work, caption only, or a different setting.',
                       'Title: '+title+'\nSource: '+text, 'YN')=='Y'


def _assess(row,doc,record,infer):
    pages=doc['pages']
    if (record.get('status')!='complete' or not record.get('topics') or
            record.get('modality') not in ('text','vision') or record.get('prep') not in _PREP_CHECK):
        return None,'not_eligible'
    if (not re.fullmatch(r'v[1-9]\d*',doc['version']) or doc['version']!=record['version'] or
            row.get('version') and row['version']!=doc['version'] or
            not re.fullmatch('[a-f0-9]{64}',doc['sha256']) or doc['sha256']!=record['sha256'] or
            not pages or len(pages)!=record['pages'] or not all(p.strip() for p in pages)):
        return None,'source_mismatch'
    title=reader._clean(row['title'])
    if not title or not _safe(title):
        return None,'invalid_title'
    title=title.encode()[:190].decode('utf-8','ignore')
    blocks=list(reader._parts(pages))
    if not blocks or len(blocks)!=record['chunks'] or record['chunks']!=record['checked_chunks']:
        return None,'incomplete_body'
    lines=[(p,reader._MARK.sub('',s,count=1).strip()) for p,section,sentences in blocks if section=='body'
           for s in sentences if _safe(s)]
    evidence={e['kind']:e for e in record['evidence']}
    if len(record['evidence'])!=3 or set(evidence)!={'method','experiment','limit'}:
        return None,'missing_evidence'
    passages={kind:_find(lines,e['page'],e['text']) for kind,e in evidence.items()}
    if not all(passages.values()) or len(set(passages.values()))!=3:
        return None,'evidence_mismatch'
    method=passages['method']
    experiment=passages['experiment']
    limit=passages['limit']
    if (not reader._ACTION.search(method) or reader._BACKGROUND_METHOD.search(method) or
            not reader._EXPERIMENT_ACTION.search(experiment)):
        return None,'weak_evidence'
    risk=next((msg for pattern,msg in _LIMITS if pattern.search(limit)),None)
    if not risk or not _DOWNSIDE.search(limit) or _EXCLUSION.search(limit) or reader._POSITIVE_COST.search(limit):
        return None,'weak_limit'
    prep=record['prep']
    candidates=[s for p,s in lines if p==record['prep_page'] and _PREP[prep].search(s)]
    if not candidates:
        return None,'no_preparation'
    measurements=table_candidates(pages,title)
    for p,section,sentences in blocks:
        if section!='body':
            continue
        previous=''
        for s in sentences:
            if s not in (method,limit):
                result=_measurement(s,title=title)
                if result:
                    measurements.append((*result,p,s))
                elif previous:
                    contextual=_measurement(s,previous,title)
                    if contextual:
                        measurements.append((*contextual,p,previous+' '+s))
            previous=s
    if not _check(infer,title,'Is this the actual proposed mechanism, rather than a motivation?',method):
        return None,'method_unconfirmed'
    if not any(_check(infer,title,'Confirm that this method '+_PREP_CHECK[prep]+'.',s)
               for s in candidates[:3]):
        return None,'prep_unconfirmed'
    # A frozen target may still require an auxiliary fitted module.
    order=['trained','gradient','calibration','direct']
    for kind in order[:order.index(prep)]:
        competing=[s for _,s in lines if reader._AUTHOR.search(s) and _PREP[kind].search(s)]
        if any(_check(infer,title,'Does this explicitly describe '+reader._PREP_CHECKS[kind]+'?',s)
               for s in competing[:2]):
            return None,'prep_conflict'
    if not _check(infer,title,'Is this an actual drawback of this method under an identifiable condition?',limit):
        return None,'limit_unconfirmed'
    if not measurements:
        return None,'no_measurement'
    # Prefer the end-to-end result to an isolated step, and keep the task-quality
    # change alongside a cost claim when the same table reports both.
    ordered=sorted(measurements,key=lambda x:(-x[0],'端到端' not in x[3],x[1]=='quality'))
    for score,axis,setup,finding,page,line in ordered[:5]:
        if page in doc.get('ocr_pages',[]):
            continue
        if score==4 and axis!='quality':
            outcomes=[other[3] for other in ordered if other[1]=='quality' and other[4:]==(page,line)]
            if outcomes:
                finding+='，'+outcomes[0]
        if not _check(infer,title,'Does this report a measured outcome of the proposed method? '
                      'Verify setting, baseline direction, value and unit: '+setup+' '+finding+'.',line):
            continue
        joint='\n'.join(dict.fromkeys([method,experiment,line,limit]))
        if not _check(infer,title,'Do the method, evaluation, measured result and limitation refer '
                      'to the same proposed system and compatible experiment?',joint):
            continue
        return dict(setup=setup,finding='作者实测，'+finding+'。',boundary='原文指出'+risk+'，需在相同条件下核查。',
                    method_page=evidence['method']['page'],prep_page=record['prep_page'],
                    experiment_page=page,limit_page=evidence['limit']['page'],axis=axis),'verified'
    return None,'measurement_unconfirmed'


def assess(row,doc,record,infer):
    """Fail closed on unavailable model or bad evidence; the original scan remains intact."""
    try:
        return _assess(row,doc,record,infer)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return None,'focus_unavailable'
