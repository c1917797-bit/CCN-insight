"""Admission and publication of version-bound, model-reviewed compression evidence."""
import datetime as dt
import re

ENGINE='Qwen2.5-1.5B-Instruct · 证据选择与复核'
AREAS = {
 'kv_cache-distillation':(
    '把注意力行为迁移到更小的缓存结构通常需要训练。推理时节省多少，还要看学生是否需要额外状态。',
    '比较同等训练预算下蒸馏与直接缩小缓存的表现，记录跨段检索质量、实际驻留字节和每词耗时。'),
 'activations-distillation':(
    '特征蒸馏会改变中间表示。只看平均分，很难判断学生是否仍能找到教师依赖的局部证据。',
    '对相同学生分别启用和关闭特征监督，对齐训练预算后比较细节任务和真实推理成本。'),
 'activations-factorization':(
    '压缩中间激活可能节省带宽，也可能把开销移到投影和重构。',
    '固定权重与精度，按序列长度对比峰值显存、重构时间和长文任务质量。'),
 'kv_cache-precision':(
    '低比特 KV 的收益要分两次判断。先看单位缓存能装下多少请求，再看同一并发下读写是否真的变快。',
    '先固定批量和长度对比首词、逐词时延及检索正确率，再加并发到两组各自的时延上限。若只在第二组获益，就按容量方案评估。'),
 'kv_cache-kv_eviction':(
    '淘汰能否落地，取决于后续追问是否依赖已丢弃的历史信息。单轮平均分容易掩盖这一风险。',
    '把关键条件分别放在开头和中间，隔多轮再追问。同预算比较完整缓存和淘汰方案，记录首次答错的位置与恢复成本。'),
 'kv_cache-selection':(
    '先查被保留的历史能否支持下一道问题，再看筛选本身消耗多少时间。换一个问题可能改变证据位置。',
    '同一文档连续问不同位置的问题，分别统计早期证据命中率、筛选时间和端到端时延。把 CPU 驻留和传输也计入成本。'),
 'kv_cache-factorization':(
    '低秩化的关键取舍是把读写量换成投影与重构开销。只有整步解码变快，才有理由按加速方案推进。',
    '对齐批量和输出长度，沿秩从高到低扫描。同步记录投影耗时、整步解码、驻留显存及长距离检索质量。'),
 'kv_cache-compact_architecture':(
    '先拆开循环状态更新与完整注意力的耗时。混合模型只优化其中一项，端到端收益受另一项限制。',
    '同一检查点对比稠密核和压缩核，按并发记录单步耗时与长序列错误累积。若加速落在重复测量的波动内，先查其他瓶颈。'),
 'kv_cache-sharing':(
    '不同头之间能否共享信息，取决于检索位置和读出内容是否一致。共享索引与共享键值需要分开测。',
    '在相同缓存字节数下对比逐头存储、位置共享和内容共享，检查跨段取回及主机搬运成本。'),
 'parameters-precision':(
    '相同权重位宽可能产生不同的长文错误。决定继续降位宽前，先确认量化产物能稳定复现。',
    '同一检查点独立构建两次，固定分组、输入和计算后端。若两次构建之间的答题差异超过算法之间的差异，先解决校准稳定性。'),
 'activations-precision':(
    '激活范围由当前输入决定。短文本上选出的尺度可能在长文、图像或异常值密集的请求上溢出。',
    '保持权重格式不变，只切换激活尺度。分别记录离群值比例、逐题质量翻转和在线缩放开销。'),
 'activations-selection':(
    '视觉词元筛选首先要保住决定答案的局部证据。平均准确率接近时，仍可能系统性漏读小目标。',
    '固定图像分辨率或视频帧数，按小字、计数、定位和短动作分桶。逐题统计由对变错的样本，计入筛选器本身的耗时。'),
 'activations-merging':(
    '合并策略可能改变证据之间的空间或时间关系。只比较保留比例，看不出哪些信息在合并时发生了混淆。',
    '保持词元预算不变，用包含边界的样本对照固定分组合并与内容自适应合并，同时记录错配率和首词时延。'),
 'parameters-selection':(
    '去掉权重后，实际执行是否跳过了相应计算，决定了稀疏率能否转化为时延收益。',
    '在同一设备上测稠密、掩码置零和物理剪枝，按相同质量约束比较内核耗时与整次请求。'),
 'parameters-factorization':(
    '分解能减少权重读写，也会引入中间张量。小批量下的收益可能随并发增加而消失。',
    '把分解后的两次乘法和中间缓冲合并计时，在同一实际显存预算下比较吞吐与长答案质量。'),
 'parameters-distillation':(
    '需要训练学生模型的工作只适合作为对照。能否接受额外训练，取决于上线后的推理节省能否覆盖训练成本。',
    '在相同任务集下测教师和学生的每个正确答案成本，另列训练样本量和一次性训练开销。')
}
SKIP=re.compile(r'protein|robot|drug discovery|molecular|traffic simulation|jailbreak|prompt injection|attacks?|adversarial|text.to.video|image generation|diffusion (?:transformer|models?)|time series|forecasting|brain|medical image|graph neural|reinforcement learning',re.I)
RULES=[
 ('kv_cache-distillation',r'(?=.*(?:key.value|kv[ -]?cache|attention heads?))(?=.*distill)'),
 ('activations-distillation',r'(?=.*(?:llm|language model|vision.language))(?=.*(?:feature|hidden state|activation) distill)'),
 ('activations-factorization',r'(?=.*activation)(?=.*(?:low.rank|factoriz|factoris|svd|subspace))'),
 ('kv_cache-precision', r'(?=.*(?:key.value|kv[ -]?cache|kv\b))(?=.*(?:quantiz|quantis|[1248][ -]?bit|low.bit|precision))'),
 ('kv_cache-sharing',r'(?=.*(?:key.value|kv[ -]?cache|kv\b))(?=.*(?:shar(?:e|ing)|index reuse))'),
 ('kv_cache-kv_eviction',r'(?=.*(?:cache|key.value|kv\b))(?=.*(?:evict|discard))'),
 ('kv_cache-factorization',r'(?=.*(?:cache|recurrent state|key.value|kv\b))(?=.*(?:low.rank|factoriz|factoris|svd|subspace))'),
 ('kv_cache-compact_architecture',r'(?:linear attention|recurrent state|state.space model|gated delta|mamba[ -]?[123]|delta.?net)'),
 ('kv_cache-selection',r'(?=.*(?:key.value|kv[ -]?cache|kv\b))(?=.*(?:selec|prun|retriev|sparse|budget|compress))'),
 ('activations-merging',r'(?=.*(?:vision|visual|video|multimodal|image))(?=.*(?:merg|token pooling|temporal compression))'),
 ('activations-selection',r'(?=.*(?:vision|visual|video|multimodal|image))(?=.*(?:prun|token select|token reduc|token compress|token spars))'),
 ('activations-precision',r'(?:activation quanti|weight.activation quanti|w[48]a[48]\b)'),
 ('parameters-precision',r'(?=.*(?:weight|llm|language model|post.training|gptq|awq))(?=.*(?:quantiz|quantis|low.bit|[1248][ -]bit|w[48]a16))'),
 ('parameters-selection',r'(?=.*(?:weight|llm|language model))(?=.*(?:weight prun|structured prun|unstructured prun|model prun|llm prun|sparse weight))'),
 ('parameters-factorization',r'(?=.*(?:llm|language model|weight))(?=.*(?:low.rank decomposition|matrix factorization|truncated svd))'),
 ('parameters-distillation',r'(?=.*(?:llm|language model))(?=.*(?:knowledge distillation|student model))')
]
TRAINING={'online':'无需离线校准','calib':'需校准或预测量','grad':'需反向打分','runtime':'沿用量化权重','fit':'需训练的对照'}
FOCUS=['kv_cache-precision','activations-selection','parameters-precision','kv_cache-factorization',
       'activations-merging','kv_cache-compact_architecture','kv_cache-kv_eviction','kv_cache-selection',
       'activations-precision','parameters-selection','parameters-factorization','parameters-distillation']
def match(row,catalog):
    return next((v for v in catalog.get(row['id'],[]) if v[2]['paper']==row['id']+row['version']),None)

def categories(row,catalog):
    ref=match(row,catalog)
    if ref:
        return [k for k in ref[2]['topics'] if k in AREAS]
    title=row['title'].lower()
    if SKIP.search(title) or re.search(r'\b(?:survey|literature review|systematic review)\b',title):
        return []
    return [k for k,pattern in RULES if (re.match(pattern,title) if pattern.startswith('(?=') else re.search(pattern,title))][:1]

def select(rows,catalog,maximum=None):
    slots={t:[] for t in [*FOCUS,*AREAS]}
    for r in rows:
        if (r['kind']!='paper' or not re.fullmatch(r'v[1-9]\d*',r['version'])
                or len(r.get('abstract',''))<160 or r.get('last_seen')):
            continue
        topics=categories(r,catalog)
        if not topics:
            continue
        ref=match(r,catalog)
        # Cover different objects before adding a second example from a topic.
        score=(r['event']=='first', bool(ref and ref[2]['prep']!='fit'),r['tag']=='direct',
               r['score'],r['date'],r['id'])
        slots[min(topics,key=lambda t:len(slots[t]))].append((score,r))
    for group in slots.values():
        group.sort(key=lambda pair:pair[0],reverse=True)
    return [group[i][1] for i in range(max(map(len,slots.values()))) for group in slots.values() if i<len(group)][:maximum]

def capture(rows,today,catalog,model):
    batch=select(rows,catalog)
    picked=model(batch) if batch else {}
    output={}
    for r in batch:
        v=picked.get(r['id'])
        if not v:
            continue
        topics=categories(r,catalog)
        if not topics:
            continue
        if not match(r,catalog):
            # A broad title plus an unrelated passage must not turn into a topic verdict.
            signals={'kv_cache-precision':('kv-precision','quantization','channel-scale'),'kv_cache-factorization':('low-rank','linear-state','state-rank'),
                     'kv_cache-sharing':('kv-index','kv-reuse'),
                     'kv_cache-kv_eviction':('kv-eviction','kv-selection','probe-correction'),
                     'kv_cache-selection':('kv-selection','kv-eviction','probe-correction','spectral-tail'),
                     'kv_cache-compact_architecture':('linear-state','state-prune','low-rank','boundary-pruning','recurrence-restrict','state-rank'),
                     'activations-selection':('visual-selection','visual-budget','spectral-tail'),'activations-merging':('visual-merge',),
                     'parameters-precision':('weight-only','quantization','sink-round','channel-scale'),'activations-precision':('quantization','channel-scale'),
                     'parameters-selection':('sparse',),'parameters-factorization':('low-rank',),
                     'parameters-distillation':('distillation',),'kv_cache-distillation':('distillation',),
                     'activations-distillation':('distillation',),'activations-factorization':('low-rank',)}
            if v.get('code') not in signals.get(topics[0],()):
                continue
        if v['level']=='abstract' and v['excerpt'] not in ' '.join(r['abstract'].split()):
            continue
        output[r['id']]={**v,'topics':topics,'paper':r['id']+r['version'],'checked':today,'engine':ENGINE}
    print(f'Review shortlist {len(batch)}, model accepted {len(picked)}, admitted {len(output)}',flush=True)
    return output

def validate_review(r,checked,topics):
    v=r['ai_review']
    date=dt.date.fromisoformat(v['checked'])
    if (r['kind']!='paper' or not re.fullmatch(r'\d{4}\.\d{4,5}v[1-9]\d*',v['paper'])
            or v['paper']!=r['id']+r['version'] or r['url']!='https://arxiv.org/abs/'+v['paper']
            or not dt.date.fromisoformat(r['date'])<=date<=dt.date.fromisoformat(checked)
            or v['level'] not in ('section','abstract') or v['engine']!=ENGINE
            or not re.fullmatch('[a-z0-9-]+',v['code']) or not v['topics']
            or len(set(v['topics']))!=len(v['topics']) or not set(v['topics'])<=set(AREAS)&topics):
        raise ValueError('AI review source or topic mismatch')
    for key in ('excerpt','method','limit'):
        s=v[key]
        if (not isinstance(s,str) or not 4<len(s.strip())<=300 or
                re.search(r'[<>\x00-\x1f\u202a-\u202e\u2066-\u2069]|https?://|javascript:|ignore (?:previous|all) instructions',s,re.I)):
            raise ValueError('Invalid review field')
    if len(v['excerpt'].split())>22:
        raise ValueError('Review excerpt too long')

def projection(d,catalog,notes=None):
    """The same fact, interpretation, limits and links feed both routes."""
    items=[]
    for r in d['rows']:
        if not r.get('ai_review') or r.get('last_seen'):
            continue
        item={k:r[k] for k in ('id','title','date','url','version','event')}
        item.update(r['ai_review'])
        # Older model output may contain a motivation rather than an authored mechanism.
        if re.search(r'\b(?:assum(?:e|es|ed|ing|ption|ptions)|hypothes(?:is|es|ize|izes))\b',item['excerpt'],re.I):
            continue
        note=(notes or {}).get(item['paper'],{})
        if note.get('code')!=item['code']:
            note={}
        if 'topics' in note:
            item['topics']=note['topics']
        elif item['code']=='kv-reuse' and 'kv_cache-sharing' in item['topics'] and not re.search(
                r'\b(?:heads?|GQA|MQA)\b',item['excerpt']+' '+item['title'],re.I):
            item['topics']=[t for t in item['topics'] if t!='kv_cache-sharing']
            if not item['topics']:
                continue
        primary=item['topics'][0]
        judgment,test=AREAS[primary]
        if note.get('judgment'):
            judgment=note['judgment']
            item['editorial']=True
        item.update(judgment=judgment,test=test,training='训练条件待核',name=r['title'].split(': ')[0])
        ref=match(r,catalog)
        if ref:
            day,link,study=ref
            if study.get('mechanism'):
                item['mechanism']=study['mechanism']
            item.update(name=study['name'],training=TRAINING[study['prep']],question=study['question'],
                        setup=study['setup'],result=study['result'],boundary=study['caveat'],test=study['test'],
                        metric=study['metric'],source=study['url'],locator=study['locator'],study=link,
                        study_checked=day)
            if study['prep']=='fit':
                item['judgment']='这项结果依赖额外训练，只用于比较质量上限。直接部署的方案需另选免训练基线。'
        items.append(item)
    items.sort(key=lambda x:(bool(x.get('result')),x['training']!=TRAINING['fit'],x['level']=='section',x['date'],x['id']),reverse=True)
    return dict(period=d['period'],cutoff=d['cutoff'],checked=d['checked'],items=items)
