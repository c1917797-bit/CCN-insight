"""Independent attribution of preparation costs for a version-pinned PDF.

Recall candidates in every body section, then check who actually ran that
procedure. A frozen backbone and a trained selector can coexist. Only enums
and a page number are returned. The first-pass record remains untouched.
"""
import re
from collections import defaultdict

if __package__:
    from . import ccn_fulltext_reader as reader
else:
    import ccn_fulltext_reader as reader

# Order by dependency, not by whether the first pass selected a paper.
_PRIORITY = ('trained', 'gradient', 'calibration', 'direct')
_CUES = {
    'trained': (
        r'(?:train(?:ed|ing)?|fit(?:ted|ting)?|learn(?:ed|ing)?|updat(?:e[sd]?|ing)|optimi[sz]\w*) '
        r'(?:(?:our|the|an?|small|lightweight|auxiliary|separate|additional|quantization|rounding|new|scale|student) ){0,4}'
        r'(?:router|gates?|selector|estimator|predictor|policy|adapters?|student|projector|head|offsets?|'
        r'parameters?|network|classifier|encoder|decoder|weights?|scales?|matri(?:x|ces)|model|modules?)|'
        r'(?:gates?|estimator|predictor|router|head|student|module|selector|framework|model|adapter|parameters?) '
        r'(?:(?:is|are|was|were|jointly|then|also|separately|subsequently|further) ){0,4}'
        r'(?:fit(?:ted)?|trained|fine.tuned|learned|optimi[sz]ed|updated)|'
        r'(?:training|distillation|learning) (?:objective|loss|steps?|epochs?)|'
        r'(?:AdamW?|back.propagat\w*|gradient descent|gradient updates?|learning rate|'
        r'trainable (?:parameters?|network|adapters?)|\d+ epochs?|we (?:also )?fine.?tune)'),
    'gradient': (r'(?:gradients?|backpropagation|backward passes?|first.order sensitivity|'
                 r'fisher (?:scores?|matri(?:x|ces)))'),
    'calibration': (
        r'calibrat\w*|(?:validation|held.out|development|probe|tuning) (?:split|sets?|subsets?|samples?|data\w*|sequences?|corpus|observations?|examples?)|'
        r'(?:offline|data.driven) (?:profiling|statistics|search|tuning|selection)|'
        r'grid search|hyperparameters? (?:search|selection|tuning|are (?:chosen|selected|tuned))|'
        r'(?:performs?|works?) best .{0,85}(?:default|used throughout)|'
        r'(?:choose|select|set|tune|tuned|adopt|determine|selecting) .{0,80}(?:on the validation|on a subset|'
        r'based on|using \d+|as (?:the|our) default|empirically)|empirically (?:set|select|determine|choose)|'
        r'(?:draw|sample|collect) .{0,40}(?:sequences?|examples?|prompts?|samples?)'),
    'direct': (
        r'(?:retraining|tuning|optimization|parameter|finetuning|training|calibration)[ -]free|'
        r'plug.and.play|inference.only|(?:at |during )?inference.time only|'
        r'(?:no|without|neither|avoid\w*|do(?:es)? not (?:require|need|involve|perform)) '
        r'(?:(?:any|extra|additional|further|model|offline|parameter|weight|re|task.specific|new|gradient) ){0,4}'
        r'(?:training|tuning|fine.?tuning|re.?training|updat\w*|optimi[sz]ation|trainable parameters|'
        r'modifying (?:the )?weights|learned parameters)|'
        r'(?:weights|parameters) (?:remain|are kept|stay) (?:fixed|unchanged|frozen)|'
        r'(?:off.the.shelf|closed.source) (?:quantizers?|models?|apis?)|'
        r'(?:using|via|with) (?:the )?bitsandbytes|'
        r'(?:reuses?|retains?|retrieves?) .{0,110}(?:between retrievals|every .{1,15} steps?|intervening steps)'),
}
_PATTERNS = {key: reader._rx(r'\b(?:'+_CUES[key]+r')\b|'+base.pattern) for key,base in reader._PREP}
_ORIGINAL = dict(reader._PREP)
_REFERENCE_ONLY = reader._rx(r'^(?:prior work|previous (?:work|studies)|existing methods) '
                             r'(?:includes?|select|use|adopt|cover|rely|require)\b')
_THEORY = reader._rx(r'^(?:its|the|this function.s) gradient (?:is|equals) .*(?:hessian|∇)')
_EVAL_ONLY = reader._rx(r'^(?:we (?:evaluate|report|measure)|results are presented|shaded bands|'
                        r'.{0,30}end.to.end cost we measure)\b')
_FIT = reader._rx(r'\b(?:main.text experiments? use|(?:all|our) students? (?:are|is) adapted|'
                  r'we (?:train|fine.tune) (?:our|each|the) (?:student|auxiliary|estimator))\b')
_PREPARATION = reader._rx(r'\b(?:we (?:use|calibrate|select|set)|calibration statistics require|'
                           r'pass a calibration|fixed passage|calibration dataset)\b')
_RECIPE = reader._rx(r'\b(?:we (?:introduce|present|propose|instantiate)|our (?:method|approach)|'
                      r'needs no training|without any fine.tuning)\b')
_CONTROL = reader._rx(r'\b(?:baseline|ablat\w*|optional|variant|for comparison|prior work|previous|'
                      r'other methods|competing|instead of|does not require|do not require)\b')
_AUX = reader._rx(r'\b(?:auxiliary|estimator|router|selector|classifier|adapter|gates?|predictor|'
                  r'learning rate|adamw?|epochs?|trainable|rounding offsets?|gradient descent)\b')
_NEGATION = reader._rx(r'\b(?:without|never|no|not|neither|avoid(?:s|ing)?) '
                       r'(?:(?:any|new|extra|additional|expensive|offline|requiring|require|need|using) ){0,3}$')
_CLAIM = {
    'trained': 'requires learning or optimizing parameters, including auxiliary modules, quantizer scales '
               'or rounding offsets. Exclude closed-form statistics, discrete search and gradient scoring alone',
    'gradient': 'uses backward gradients for scoring or selection only, without fitting parameters',
    'calibration': 'requires offline samples, statistics, profiling or empirical tuning of a setting, without '
                   'backpropagation. Exclude evaluation alone and online statistics on the current request',
    'direct': 'can run directly without training or fitted components. Require explicit evidence of '
              'training-free operation or an entirely inference-only procedure. Frozen weights alone do not suffice',
}


def _safe(text):
    return not any(p.search(text) for p in (reader._BLOCK,reader._CMD,reader._INJECT))


def _short(text,n):
    return text.encode()[:n].decode('utf8','ignore')


def _positive_cost(pattern,text):
    # "without updating model weights" cannot be evidence of an update.
    # Check every hit: a later clause may explicitly train an auxiliary.
    return any(not _NEGATION.search(text[:m.start()]) and
               not re.match(r'[ -]free\b',text[m.end():],re.I) for m in pattern.finditer(text))


def _ranked(lines,record):
    """Deduplicate candidates and surface evidence beyond the original page."""
    pools=defaultdict(list)
    seen=set()
    for page,line in lines:
        if line in seen:
            continue
        seen.add(line)
        # Match split PDF words without changing the original model input.
        clean=re.sub(r'(?<=[a-z])-\s+(?=[a-z])','',line.lower())
        if _REFERENCE_ONLY.search(clean) and not reader._AUTHOR.search(clean):
            continue
        for key,pattern in _PATTERNS.items():
            forms=(line,clean) if clean!=line.lower() else (line,)
            if not any(pattern.search(s) if key=='direct' else _positive_cost(pattern,s) for s in forms):
                continue
            # A derivative in a proof is not a backward scoring pass. Likewise
            # a parameter-free subexpression says nothing about model training.
            if key=='gradient' and _THEORY.search(clean) and not reader._AUTHOR.search(clean):
                continue
            if key=='direct' and not pattern.search(re.sub(
                    r'parameter.free (?:proxy|bound|term|expression)\b','',clean)):
                continue
            evaluation=key=='calibration' and _EVAL_ONLY.search(clean) and not _PREPARATION.search(clean)
            if evaluation and 'calibrat' not in clean and not re.search(
                    r'\b(?:choos|select|fit|tune|search|pick|set to|determined|adopt)\w*',clean):
                continue
            score=(5 * (key==record['prep'] and page==record.get('prep_page'))
                   + 3 * bool(reader._AUTHOR.search(line))
                   + 3 * (key=='trained' and bool(_AUX.search(line)))
                   + 6 * (key=='trained' and bool(_FIT.search(clean)))
                   + 5 * (key=='calibration' and bool(_PREPARATION.search(clean)))
                   + 4 * (key=='direct' and bool(_RECIPE.search(clean)))
                   - 6 * bool(evaluation)
                   - 2 * bool(_CONTROL.search(line)) - (len(line)>600))
            pools[key].append((score,page,line))
    for key,rows in pools.items():
        rows.sort(key=lambda t:-t[0])
        pages=set()
        fresh,rest=[],[]
        for _,page,line in rows:
            (rest if page in pages else fresh).append((page,line))
            pages.add(page)
        pools[key]=fresh+rest
    return pools


def _select(infer,context,key,candidates,by_page,retry):
    """A positive selection needs a separate same-page attribution check.

    Review competing costs first. The model must explicitly dismiss them as
    irrelevant before the less expensive path can be considered.
    """
    claim=_CLAIM[key]
    pos=0
    unresolved=''
    while pos<len(candidates):
        choices={}
        size=0
        while pos<len(candidates) and len(choices)<(2 if retry else 5):
            page,line=candidates[pos]
            if choices and size+len(line.encode())>1950:
                break
            choices[chr(65+len(choices))]=(page,line)
            size+=len(line.encode())
            pos+=1
        question=('Choose one sentence that explicitly shows the authors’ evaluated method '+claim+
                  '. N=all candidates are negated, other methods, optional ablations, or irrelevant. '
                  'U=ambiguous dependency. Distinguish the paper’s named method from other named '
                  'systems. Check the no-fine-tuning evaluation separately from later recovery training.')
        options='\n'.join(f'{letter}. p{page} {line}' for letter,(page,line) in choices.items())
        if retry:
            question+=' Check the target passage itself. Neighbours may only clarify who used the procedure.'
            options='\n'.join(f'{letter}. p{page} {line}'+
                              reader._surrounding((0,page,line,'','',''),by_page)
                              for letter,(page,line) in choices.items())
        answer=reader._ask(infer,question,context+'\n'+options,''.join(choices)+'NU')
        if answer=='N':
            continue
        if answer=='U':
            # Narrow a disputed group to the strongest untested candidates.
            if len(choices)>1 and not retry:
                candidates=candidates+list(choices.values())
                retry=True
            unresolved=unresolved or 'prep_unconfirmed'
            continue
        page,line=choices[answer]
        near=reader._surrounding((0,page,line,'','',''),by_page)
        material=context+'\nPassage: '+line+near
        decision=reader._ask(infer,'Independently verify that the Passage itself demonstrates the main '
                             'method '+claim+'. Use nearby text only to distinguish comparator, optional '
                             'variant and negation. Y=confirmed. N=uncertain or not attributable.',
                             material,'YN')
        if decision=='Y':
            return (page,line),''
        if len(choices)>1:
            candidates=candidates+[v for k,v in choices.items() if k!=answer]
            retry=True
        unresolved='prep_conflict'
    # Never use an unresolved higher cost to justify a cheaper category.
    return None,unresolved


def _resolve(infer,context,disputes,line,alternate):
    """Only independent, explicit dismissal can clear a more expensive dependency."""
    for key,passages in disputes:
        # All conflicting passages must be resolved. Keep each sentence intact.
        groups=[]
        for _,s in passages:
            if not groups or len((groups[-1]+'\n'+s).encode())>1450:
                groups.append(s)
            else:
                groups[-1]+='\n'+s
        for group in groups:
            answer=reader._ask(infer,
                'Resolve costs for the exact proposed configuration in Recipe. The disputed claim is that '
                'this configuration '+_CLAIM[key]+'. U=uncertain or mixed. R=required for this recipe, '
                'including any separately fitted component. X=ALL disputed passages clearly refer to '
                'different methods, proof or evaluation only, or an optional recovery experiment not used '
                'by the explicitly evaluated recipe. A frozen backbone alone cannot justify X.',
                context+'\nRecipe: '+line+'\nOther evidence: '+alternate+'\nDisputed: '+group,'URX')
            if answer!='X':
                return False
    return True


def _scope(record,lines,context,infer):
    if record.get('modality') in ('text','vision'):
        return record['modality']
    # Recover an unclassified language model only on positive body evidence.
    refs=[s for _,s in lines if (reader._LLM.search(s) or reader._MULTIMODAL_MODEL.search(s))
          and (reader._TARGET.search(s) or reader._AUTHOR.search(s))]
    if not refs:
        return None
    refs.sort(key=lambda s:(bool(reader._AUTHOR.search(s)),bool(reader._TARGET.search(s))),reverse=True)
    evidence=_short(' '.join(refs[:4]),1500)
    scope=reader._ask(infer,'Classify the authors’ actual inference workload based on the body. '
                      'V=multimodal or vision language inference, T=text language model inference, '
                      'O=other, training only or uncertain.',context+'\nBody: '+evidence,'VTO')
    if scope=='V' and reader._VISION.search(evidence):
        return 'vision'
    if scope=='T' and reader._LLM.search(evidence):
        return 'text'
    return None


def _audit(row,doc,record,infer):
    pages=doc['pages']
    if (record.get('protocol')!='pdf-v2' or record.get('status')!='complete'
            or not re.fullmatch(r'v[1-9]\d*',doc['version']) or doc['version']!=record['version']
            or (row.get('version') and row['version']!=doc['version'])
            or not re.fullmatch('[0-9a-f]{64}',doc['sha256']) or doc['sha256']!=record['sha256']
            or not pages or len(pages)!=record['pages'] or not all(p.strip() for p in pages)):
        return None,'source_mismatch'
    blocks=list(reader._parts(pages))
    if not blocks or len(blocks)!=record['chunks'] or record['chunks']!=record['checked_chunks']:
        return None,'incomplete_body'
    ocr=set(record.get('ocr_pages',())) | set(doc.get('ocr_pages',()))
    by_page=defaultdict(list)
    lines=[]
    uncertain_cost=False
    for page,section,sentences in blocks:
        if section!='body':
            continue
        for sentence in sentences:
            line=reader._MARK.sub('',sentence,count=1).strip()
            by_page[page].append(line)
            if line and page not in ocr and _safe(line):
                lines.append((page,line))
            elif _AUX.search(line) and _positive_cost(_PATTERNS['trained'],line):
                # Never drop a possible fitted component just because its
                # passage may not enter the model or came from a scanned page.
                uncertain_cost=True
    quotes={e['kind']:e for e in record['evidence']}
    if set(quotes)!={'method','experiment','limit'} or len(record['evidence'])!=3:
        return None,'evidence_mismatch'
    for quote in quotes.values():
        if not any(p==quote['page'] and quote['text'] in s for p,s in lines):
            return None,'evidence_mismatch'
    title=reader._clean(row['title'])
    context=('Title: '+(_short(title,190) if _safe(title) else '[omitted]')+
             '\nMethod: '+quotes['method']['text']+'\nExperiment: '+quotes['experiment']['text'])
    modality=_scope(record,lines,context,infer)
    if not modality:
        return None,'scope_uncertain'
    pools=_ranked(lines,record)
    joined={n:' '.join(parts) for n,parts in by_page.items()}
    retry=record.get('assessment',{}).get('reason') in ('prep_unconfirmed','prep_conflict')
    disputes=[]
    failure='prep_unconfirmed'
    for key in _PRIORITY:
        selected,reason=_select(infer,context,key,pools[key],joined,retry)
        if reason:
            disputes.append((key,pools[key]))
            if reason=='prep_conflict':
                failure=reason
            continue
        if not selected:
            continue
        page,line=selected
        old=record['prep']
        if key!='trained' and uncertain_cost:
            return None,'prep_conflict'
        if key=='trained' and (old in ('direct','calibration','gradient') or pools['direct']
                               or _CONTROL.search(line)):
            # A terminal exclusion needs an explicit verdict on the competing path.
            alternate=next((s for _,s in pools['direct'] if s!=line),None)
            if not alternate and old in _ORIGINAL:
                alternate=next((s for p,s in lines if p==record.get('prep_page') and s!=line
                                and _ORIGINAL[old].search(s)),None)
            verdict=reader._ask(infer,
                'Do the authors require the stated training for their main result even after checking the '
                'other passage? Y=required, including training a separate auxiliary or quantizer with a frozen '
                'backbone. N=unresolved, optional training, a comparator, or a separately evaluated '
                'training-free variant.',context+'\nTraining: '+line+
                '\nOther passage: '+(alternate or '[same passage or no separate cue]'),'YN')
            if verdict!='Y':
                disputes.append((key,pools[key]))
                failure='prep_conflict'
                continue
        if disputes:
            related=next((s for _,s in pools['direct'] if s!=line and _RECIPE.search(s)
                          and len(s.encode())<=220),'')
            if not _resolve(infer,context,disputes,line,related):
                return None,'prep_conflict'
        if old in _PRIORITY and _PRIORITY.index(old)<_PRIORITY.index(key):
            # A previous higher-cost decision may have come from a baseline.
            # Require page-specific counterevidence before overruling it.
            old_lines=[s for p,s in lines if p==record.get('prep_page') and _ORIGINAL[old].search(s)]
            if not old_lines:
                return None,'prep_conflict'
            for prior in old_lines:
                answer=reader._ask(infer,'Can the prior cost evidence be dismissed for this exact recipe? '
                                   'Y=prior text clearly concerns another setting, an optional comparator, '
                                   'negation, or a different operation. N=required cost or unresolved conflict.',
                                   context+'\nPrior: '+prior+'\nCurrent: '+line,'YN')
                if answer!='Y':
                    return None,'prep_conflict'
        return dict(prep=key,prep_page=page,modality=modality),(
            'training_required' if key=='trained' else 'eligible')
    return None,failure


def audit(row,doc,record,infer):
    """Return a version-bound overlay or a retry reason. Never consume a worker deadline."""
    try:
        return _audit(row,doc,record,infer)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return None,'focus_unavailable'
