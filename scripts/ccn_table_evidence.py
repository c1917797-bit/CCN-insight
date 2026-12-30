"""Conservative, page-local paper table candidates for an independent model check.

Accept a rectangular, single-level table only. PDF text may put each cell on
its own line; the ordered fields must still account for every value. Never
infer a missing unit or merge a caption from a different page.
"""
import re

_SECTION = re.compile(r'(?im)^[ \t]*(?:(?:\d+(?:\.\d+)*|[IVX]+)\.?[ \t]+)?'
                      r'(abstract|references|bibliography|introduction|experiments|'
                      r'methodology|methods|appendix|appendices|supplementary material)\b')
_TABLE = re.compile(r'(?im)^[ \t]*(Table[ \t]+(?:[A-Z]\.?)?(?:\d+(?:\.\d+)*|[IVX]+))(?=[.:]|[ \t]*$)')
_HEADER = re.compile(r'(?im)^(?:Method|Approach|System|Variant)\b')
_BASE = re.compile(r'(?:Full(?: Model| Attention| Cache)?|Dense(?: \(Full\))?|Uncompressed|'
                   r'Vanilla|Original|Baseline|FP16|BF16|Autoregressive)',re.I)
_LABEL = re.compile(r'^(?P<label>Full (?:Model|Attention|Cache)|[A-Za-z0-9][A-Za-z0-9._+-]{0,33}'
                    r'(?: \((?:ours|full|ref\.)\))?)(?:\s+(?P<data>.+))?$',re.I)
_CELL = re.compile(r'(?:\d{1,7}(?:\.\d{1,6})?|[-–—])')
_FIELDS = {
    'end-to-end latency': ('latency','端到端时延'), 'e2e': ('latency','端到端时延'),
    'total': ('latency','总耗时'), 'latency': ('latency','时延'),
    'ttft': ('latency','首词时延'), 'tpot': ('latency','每个输出词元耗时'),
    'prefill': ('latency','预填充耗时'), 'decode': ('latency','解码耗时'),
    'prefill latency': ('latency','预填充时延'), 'decode latency': ('latency','解码时延'),
    'comp.': ('latency','压缩耗时'), 'hot sel.': ('latency','筛选耗时'),
    'memory': ('memory','内存占用'), 'peak memory': ('memory','峰值内存占用'),
    'kv cache': ('memory','KV 缓存大小'), 'gpu memory': ('memory','显存占用'),
    'throughput': ('throughput','吞吐量'), 'accuracy': ('quality','准确率'),
    'acc.': ('quality','准确率'), 'recall': ('quality','召回率'),
}
_UNITS = {'latency':('ms','s','ms/tok','ms/token'), 'memory':('GB','MB','GiB','MiB'),
          'quality':('%',),'throughput':('tok/s','tokens/s')}
_COLUMN = re.compile(r'(?i:(?P<stat>p99 |p95 |mean |median )?(?P<field>'+
                     '|'.join(map(re.escape,_FIELDS))+r'))\s*\((?P<unit>[\w/%]+)\)\s*[↑↓]?(?=\s|$)')
_BAD = re.compile(r'(?i)\b(?:ignore|response|return|prompt|system message|author instructions?|'
                  r'execute|please|reply|choose|assistant|estimated|theoretical|projected|'
                  r'simulated|hypothetical|normalized|respectively|extrapolated|'
                  r'per (?:request|token|batch|video|sample|image))\b|https?://|[<>{}|$#@\\\x00-\x08]')
_EXTRA = re.compile(r'(?<![\d.,–−-])\b(?:[1-9]\d?% token retention|r = 0\.\d{1,4})\b')
_BENCH = re.compile(r'\b(?:MMStar|RefCOCOg|MVBench|EgoSchema|LVBench)\b')


def _sections(pages):
    body=True
    for page,text in enumerate(pages,1):
        start=0
        for match in _SECTION.finditer(text):
            if body:
                yield page,text[start:match.start()]
            body=match[1].lower() not in ('abstract','references','bibliography')
            start=match.end()
        if body:
            yield page,text[start:]


def _columns(header):
    tail=_HEADER.sub('',header,count=1).strip()
    columns=[]
    while tail:
        match=_COLUMN.match(tail)
        if not match:
            return []
        name=match['field'].lower()
        axis,label=_FIELDS[name]
        unit=match['unit']
        if unit not in _UNITS[axis] or (name=='tpot' and unit=='s'):
            return []
        stat=(match['stat'] or '').strip()
        columns.append((axis,stat+' '+label if stat else label,unit))
        tail=tail[match.end():].strip()
    return columns if 1<=len(columns)<=8 and len(set(columns))==len(columns) else []


def _rows(lines,width):
    """Keep row boundaries even when the cells of a row span several lines."""
    parsed=[]
    for line in lines:
        cells=line.split()
        if not all(_CELL.fullmatch(c) for c in cells):
            m=_LABEL.fullmatch(line)
            if not m or (m['data'] and not all(_CELL.fullmatch(v) for v in m['data'].split())):
                # A normal prose paragraph can terminate a completed table.
                if (len(cells)>7 and not re.search(r'(?i)\bours\b|^[\d–—-]',line)
                        and parsed and len(parsed[-1][1])==width):
                    break
                return []
            if parsed and len(parsed[-1][1])!=width:
                return []
            parsed.append((m['label'],[]))
            cells=(m['data'] or '').split()
        if not parsed or len(parsed)>30:
            return []
        parsed[-1][1].extend(cells)
        if len(parsed[-1][1])>width:
            return []
    if not parsed or len(parsed[-1][1])!=width:
        return []
    return parsed


def _extract(page,tag,block):
    # Local import keeps this parser usable by ccn_focus_reader itself.
    if __package__:
        from . import ccn_focus_reader as focus
    else:
        import ccn_focus_reader as focus
    header=_HEADER.search(block)
    if not header or header.start()>440:
        return []
    caption=' '.join(block[:header.start()].split())
    if not focus._safe(caption) or _BAD.search(caption) or _TABLE.search(caption):
        return []
    names=[]
    for rx in (focus._MODEL,focus._BENCH,_BENCH,focus._DEVICE):
        found=focus._names(rx,caption)
        if len(found)>1 or any(re.match(r'[-+.][\w-]',caption[m.end():]) for m in rx.finditer(caption)):
            return []
        if rx is _BENCH and found and focus._BENCH.search(caption):
            return []
        if rx is focus._DEVICE and not names:
            return []
        names.extend(found)
    if not names:
        return []
    for rx in (focus._WORKLOAD,_EXTRA):
        found=focus._names(rx,caption)
        if len(set(re.sub(r'\d+','',v) for v in found))!=len(found):
            return []
        names.extend(found)
    lines=[' '.join(s.split()) for s in block[header.start():].splitlines() if s.strip()]
    start=next((i for i,line in enumerate(lines) if (m:=_LABEL.fullmatch(line))
                and _BASE.fullmatch(m['label'])),0)
    if not 1<=start<=20:
        return []
    heading=' '.join(lines[:start])
    columns=_columns(heading)
    if not columns:
        return []
    rows=_rows(lines[start:],len(columns))
    ours=[r for r in rows if re.search(r'(?i)(?:^ours$| \(ours\)$)',r[0])]
    if len(ours)!=1 or sum(bool(_BASE.fullmatch(label)) for label,_ in rows)!=1:
        return []
    base,target=rows[0],ours[0]
    # The model receives only bounded literal table metadata and the two rows.
    definitions=re.findall(r'(?i)\b(?:memory denotes peak allocated GPU memory|'
                           r'total denotes end-to-end latency)\b',caption)
    line='\n'.join([tag,*names,*definitions,heading,*(' '.join([name,*values]) for name,values in (base,target))])
    if len(line.encode())>=800 or not focus._safe(line) or _BAD.search(line):
        return []
    setup=' · '.join([tag,*names,'对照为 '+base[0],'方案为 '+target[0]])
    results=[]
    for j,(axis,label,unit) in enumerate(columns):
        values=[row[j] for _,row in rows]
        numbers=[float(v) for v in values if v not in ('-','–','—')]
        if unit=='%' and any(value>100 for value in numbers):
            return []
        a,b=base[1][j],target[1][j]
        if a in ('-','–','—') or b in ('-','–','—') or float(a)==float(b):
            continue
        if unit!='%' and min(float(a),float(b))<=0:
            continue
        if label=='内存占用' and any(d.lower().startswith('memory') for d in definitions):
            label='GPU 峰值分配显存'
        if label=='总耗时' and any(d.lower().startswith('total') for d in definitions):
            label='端到端时延'
        results.append((4,axis,setup,label+'从 '+a+unit+' 变为 '+b+unit,page,line))
    return results


def _caption_below(page,text,name):
    """Keep cost, quality, denominators and sampling notes together for caption-last tables."""
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9.-]{2,30}',name):
        return
    clean=' '.join(re.sub(r'(?<=\w)-\s*\n\s*(?=[a-z])','',text).split())
    header='Method Acc. Calls Comp. tok. PFLOPs Online (s) Index GPU s '
    if clean.count(header)==1:
        body=clean.split(header)[1]
        caption=re.search(r'Table (\d+): End-to-end cost on ([\w-]+) with ([A-Za-z][\w.-]*?\d+B)\. '
                          r'Accuracy is measured on all ([\d,]+) questions; costs are measured on a '
                          r'stratified ([\d,]+)-question sample and weighted by the full benchmark.s duration distribution\. '
                          r'Computed tokens subtract prefix-cache hits\. Online latency excludes reusable index construction;',body)
        if caption:
            row=re.compile(r'([A-Za-z][\w.-]*) (\d+\.\d+) (\d+\.\d+) (\d+\.\d+)k (\d+\.\d+) '
                           r'(\d+\.\d+) ([-–—]|\d+\.\d+) ')
            cells={}
            pos=0
            while pos<caption.start():
                m=row.match(body,pos)
                if (not m or m[1] in cells or not 0<float(m[2])<=100 or
                        min(float(m[j]) for j in (3,4,5,6))<=0):
                    break
                cells[m[1]]=m
                pos=m.end()
            anchors=[k for k in cells if re.fullmatch(r'Uniform-\d+',k)]
            if pos==caption.start() and len(anchors)==1 and name in cells and name!=anchors[0]:
                a,b=cells[anchors[0]],cells[name]
                if float(a[6])!=float(b[6]) and b[7] not in ('-','–','—'):
                    setup=(f'{caption[2]} · {caption[3]} · 表 {caption[1]} · {a[1]} → {name}，'
                           f'准确率覆盖 {caption[4]} 题，成本按 {caption[5]} 题分层抽样加权')
                    finding=(f'准确率从 {a[2]} 变为 {b[2]}，在线时延从 {a[6]} s 变为 {b[6]} s，'
                             f'不含可复用索引构建时间')
                    yield 5,'latency',setup,finding,page,header+body[:caption.end()]
    # Validate the average against every budget, separately for both rows.
    cell=r'([01]\.\d{3}) '
    table=re.search(r'Compression Ratio Method (\d+%) (\d+%) (\d+%) Average '
                    r'((?:[A-Za-z][\w.-]* \(Baseline\) (?:[01]\.\d{3} ){4}){1,8})'+
                    re.escape(name)+r' \(average across all variants\) '+cell*4+
                    r'Table (\d+): Comparison of '+re.escape(name)+
                    r' and token-level com(?:- )?pression methods on the ([\w-]+) dataset\.',clean)
    if table and len(set(table.group(1,2,3)))==3:
        def valid(values):
            scores=list(map(float,values))
            return max(scores)<=1 and abs(sum(scores[:3])/3-scores[3])<=0.001
        rows=re.findall(r'([A-Za-z][\w.-]*) \(Baseline\) '+cell*4,table[4])
        target=table.group(5,6,7,8)
        if (not valid(target) or not all(valid(r[1:]) for r in rows) or
                len({r[0] for r in rows})!=len(rows) or any(r[0]==name for r in rows)):
            return
        setup=f'{table[10]} · 表 {table[9]} · 压缩比列 '+ '、'.join(table.group(1,2,3))
        finding='，'.join(r[0]+' 平均分 '+r[4] for r in rows)+f'，{name} 各变体平均分 {table[8]}'
        yield 4,'quality',setup,finding,page,table[0]


def table_candidates(pages,title):
    """Return possible comparisons. The caller must independently verify each claim."""
    if not title or re.search(r'(?i)\b(?:survey|systematic review|meta-analysis)\b',title):
        return []
    results=[]
    for page,text in _sections(pages):
        starts=list(_TABLE.finditer(text))
        for i,stamp in enumerate(starts):
            end=starts[i+1].start() if i+1<len(starts) else len(text)
            block=text[stamp.end():end]
            if re.search(r'\bours\b',block,re.I):
                results.extend(_extract(page,stamp[1].strip(),block))
    return results
