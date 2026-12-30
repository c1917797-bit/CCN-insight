"""Independent attribution for fully scanned papers stuck before training review.

Keep the classifier and its cached page roles intact. Only the larger reader
runs this pass. It must still find three distinct verbatim passages.
"""
from collections import defaultdict
import re
import ccn_fulltext_reader as reader

EDITION = 1
GAPS = {'scope_uncertain', 'inconsistent_evidence',
        *('unsupported_' + k for k in reader._BUDGET),
        *('missing_' + k for k in reader._BUDGET)}


def safe(line):
    return not any(p.search(line) for p in (reader._PRIOR, reader._CMD, reader._BLOCK, reader._INJECT))


def alternatives(pool, sentence, page):
    """Additional author-attributed adverse outcomes omitted by the first lexicon."""
    if not reader._AUTHOR.search(sentence) or not safe(sentence) or reader._POSITIVE_COST.search(sentence):
        return
    hit = re.search(r'\b(?:accuracy|recall|performance|quality|throughput|speedup) '
                    r'(?:decreases?|drops?|declines?|falls?|deteriorates?)\b|'
                    r'\b(?:latency|runtime|memory usage|perplexity) (?:increases?|rises?|grows?)\b',
                    sentence, re.I)
    if not hit or not re.search(r'\b(?:when|under|at|with|on|beyond|as|for)\b',sentence,re.I):
        return
    for pattern,label,test in reader._RISKS:
        if pattern.search(hit[0]):
            quote=reader._snippet(sentence,hit,reader._BUDGET['limit'])
            if quote:
                pool['limit'].append((8,page,sentence,quote,label,test))
            break


def revisit(row, doc, result, roles, infer):
    """Use a different scope passage and look beyond the six previous candidates."""
    from ccn_fulltext import method_topics
    blocks=list(reader._parts(doc['pages']))
    if not (len(roles)==len(blocks)==result['chunks']==result['checked_chunks']>0):
        return result
    title=reader._clean(row['title']).encode()[:190].decode('utf-8','ignore')
    if not (row.get('known') and row.get('topics')) and (
            reader._EXCLUDED.search(title) and not reader._LLM.search(title) or
            reader._TRAIN_ONLY.search(title) and not reader._TARGET.search(title)):
        return result
    pool=defaultdict(list)
    by_page=defaultdict(list)
    clues=[]
    omitted=set(doc.get('ocr_pages',()))
    for role,(page,mode,sentences) in zip(roles,blocks):
        if mode!='body' or page in omitted:
            continue
        by_page[page].extend(sentences)
        for sentence in sentences:
            reader._candidates(pool,sentence,page,role,title)
            alternatives(pool,sentence,page)
            if safe(sentence) and reader._LLM.search(sentence) and reader._TARGET.search(sentence):
                clues.append((bool(reader._AUTHOR.search(sentence)),role=='M',page,sentence))
    context={n:' '.join(parts) for n,parts in by_page.items()}
    if len(' '.join(context.values()).split())<70 or not clues:
        return result
    if any(not pool[k] for k in reader._BUDGET):
        return result
    clues.sort(key=lambda c:c[:2],reverse=True)
    examples={}
    for _,_,page,sentence in clues:
        examples.setdefault(page,sentence.encode()[:330].decode('utf-8','ignore'))
    sample='\n'.join(list(examples.values())[:3])
    scope=reader._ask(infer,'Identify the inference workload actually evaluated by the authors. '
                      'V=multimodal language model. T=text language model. '
                      'O=training only, a different domain, citations or inconclusive evidence.',
                      'Title: '+title+'\nBody passages: '+sample,'VTO')
    if scope=='O' or (scope=='V' and not reader._VISION.search(title+' '+sample)):
        return result
    selected={}
    for kind in reader._BUDGET:
        # Prioritize different sentences across pages. Revisit the old top six
        # only with a new, explicit check against the proposed mechanism.
        choices=reader._best(pool[kind],{c[2] for c in selected.values()},18)
        if result['reason'] in ('unsupported_'+kind,'inconsistent_evidence'):
            choices=choices[6:]+choices[:6]
        for item in choices[:8]:
            prompt='Title: '+title+'\nReading: '+item[4]+'\nTarget: '+item[2]+reader._surrounding(item,context)
            if kind!='method':
                prompt+='\nMethod excerpt: '+selected['method'][3]
            verdict=reader._ask(infer,'Does the target sentence itself establish '+reader._CHECKS[kind]+
                  ' for the main proposal evaluated at inference time? Verify actor, operation and attribution. '
                  'Y=explicitly supported. N=prior work, baseline, motivation, future work, citation, '
                  'scope mismatch or uncertain. Neighbours cannot supply missing facts.',prompt,'YN')
            if verdict=='Y':
                selected[kind]=item
                break
        if kind not in selected:
            return result
    material='Title: '+title+'\n'+'\n'.join(k+': '+(c[2] if len(c[2].encode())<=380 else c[3])
                                            for k,c in selected.items())
    if reader._ask(infer,'Does the same proposed model inference method link the experiment and the '
                   'limitation? Y=all three are linked. N=unrelated results, conflict or uncertainty.',
                   material,'YN')!='Y':
        return result
    evidence=[dict(kind=k,page=c[1],text=c[3]) for k,c in selected.items()]
    if sum(len(e['text'].split()) for e in evidence)>25 or not all(
            e['text'] in reader._clean(doc['pages'][e['page']-1]) for e in evidence):
        return result
    prep,page=reader._preparation(infer,title,pool,context)
    method,exp,limit=(selected[k] for k in ('method','experiment','limit'))
    code=next((k for k,_,label,_ in reader._BODY_RULES if label==method[4]),None)
    return dict(result,status='complete',reason='verified',prep=prep,prep_page=page,
                modality='vision' if scope=='V' else 'text',evidence=evidence,method=method[4],
                method_topics=method_topics(method[2],code),judgment=reader._PREP_LABEL[prep]+exp[5],
                limit='第 '+str(limit[1])+' 页提示需要核查'+limit[4]+'。'+limit[5],
                test='第 '+str(exp[1])+' 页可核对'+exp[4]+'的对照。'+method[5])
