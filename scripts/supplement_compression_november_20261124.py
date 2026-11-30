"""Build a separate, dated supplemental review scope; do not rewrite published v1.

Original v1 counts remain frozen. Source notes are bound to arXiv v1 and refer
to selected sections, not independent experiments. Run locally before publishing.
"""
import json
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.prepare_monthly_review import Changes, BASE, cell_for
from scripts.monthly_digest import validate_digest

OLD = 'ic-2026-11-reviewed-20261124-v1'
NEW = 'ic-2026-11-reviewed-20261124-v2'
RUN = 'collection-20261124-monthly-core-v1'
DATE = '2026-11-24'
PERIOD = '2026-11'

PAPERS = [
 dict(id='2611.21974', date='2026-11-16', title='Beyond Bitwidth: Deployment-Constrained Mixed-Precision Quantization for Multilingual LLM Inference on NVIDIA Blackwell', title_zh='Beyond Bitwidth：面向部署约束的权重与激活混合精度', topics=['parameters-precision','activations-precision'],
 question='低比特模型实际运行后，质量、加载显存与首字延迟能否同时满足约束？', question_en='Can quality, loading memory and serving latency meet the same deployment contract?',
 mechanism='以实际执行核、权重加载量、多语种及推理质量和TPOT联合筛选混合精度配置；候选含98个NVFP4权重模块、46个INT8模块、16位激活与INT8输出头。', mechanism_en='Screen mixed precision with actual kernels, loaded weight memory, multilingual quality and TPOT; the selected configuration uses 98 NVFP4 weight modules, 46 INT8 modules, 16-bit activations and an INT8 output head.',
 result='Qwen3-8B、B200、vLLM，batch 1、32条短提示和256个输出token：相对BF16，权重加载内存15.27→5.917 GiB，TTFT p50 15.3→15.4 ms，TPOT 3.915→3.676 ms；FINAL-81总体准确率下降0.31个百分点。', result_en='Qwen3-8B on B200/vLLM, batch 1 and 256 output tokens: BF16 to mixed configuration, weight-loading memory 15.27 to 5.917 GiB, p50 TTFT 15.3 to 15.4 ms, TPOT 3.915 to 3.676 ms; FINAL-81 overall accuracy decreases 0.31 percentage points.',
 insight='量化格式需要与运行核、语言和任务门槛一起选；W4A4输出速度较快不代表首字延迟或质量更好。', insight_en='Select formats with their actual kernels, language-specific quality gates and separate TTFT/TPOT measurements.',
 boundary='加载权重不是总峰值显存；W4A4与混合配置同时改变激活精度和权重保护，不能把差异归因于某一个组件。作者未保留最终检查点；不是昇腾实测。', boundary_en='Weight-loading memory is not peak memory. The W4A4 comparison changes activation precision and weight protection together; final checkpoints were not retained and no Ascend result is reported.', locator='§4、§5.6–5.9；Tables 6、7、9'),
 dict(id='2611.25433', date='2026-11-19', title='RoCoKV: Accelerating LLM Inference Serving through Uncertainty and Redundancy Aware KV Cache Compression', title_zh='RoCoKV：按推理不确定性和冗余选择KV', topics=['kv_cache-selection'],
 question='长推理链中如何在有限KV预算下减少冗余，又避免在不确定步骤丢失关键上下文？', question_en='How can a fixed KV budget preserve useful context through uncertain reasoning steps?',
 mechanism='依据不确定性和冗余逐步选择参与注意力计算的分页 KV，原缓存保持驻留。', mechanism_en='Adapt the active attention pages to uncertainty and redundancy while retaining the resident paged KV cache.',
 result='论文Table 1：DeepSeek-R1-Distill-Llama-8B、A40、vLLM、AIME25、batch 16、KV预算512时，相对Full-KV总时延196.2→154.5秒，吞吐247.3→341.3 token/秒。', result_en='Table 1: DeepSeek-R1-Distill-Llama-8B, A40, vLLM, AIME25, batch 16 and KV budget 512: versus Full-KV, total latency 196.2 to 154.5 seconds and throughput 247.3 to 341.3 tokens/s.',
 insight='先测不确定阶段的质量损失，再把筛选和稀疏注意力的开销放回完整服务对照。', insight_en='Measure quality under uncertainty and include selection plus sparse-attention overhead in serving comparisons.',
 boundary='512 是参与注意力的读取预算，缓存仍驻留。论文报告的是总时延，A40 CUDA 结果需要在其他设备上重新测量。', boundary_en='The 512 budget limits active attention reads while the cache remains resident. The latency is total runtime measured on A40 CUDA.', locator='§2.2–2.4；§3.2–3.3，Table 1'),
 dict(id='2611.08082', date='2026-11-05', title='DictLLM: Post-training Compression of Large Language Model with Dictionary Kernels', title_zh='DictLLM：跨层共享低秩字典并稀疏化系数', topics=['parameters-factorization','parameters-selection','parameters-precision'],
 question='能否复用跨层权重结构，降低传统逐层低秩分解的存储成本？', question_en='Can cross-layer weight sharing improve the storage-quality trade-off beyond independent low-rank factors?',
 mechanism='对分组层权重做激活感知SVD得到共享字典，再以Hessian引导逐层系数剪枝、重拟合字典并量化两个因子。', mechanism_en='Factor grouped weights into an activation-aware shared dictionary, prune layer-specific coefficients with a Hessian criterion, refit the dictionary and quantize both factors.',
 result='作者在原版LLaMA-7B上报告5.1倍模型压缩时WikiText-2困惑度增加2.9个绝对点；另一配置报告2倍压缩、七项零样本平均准确率0.43。', result_en='On original LLaMA-7B, the authors report 5.1× model compression with WikiText-2 perplexity increasing by 2.9 absolute points; another 2× configuration averages 0.43 over seven zero-shot tasks.',
 insight='共享字典、稀疏和量化需共同计入格式开销；部署前比较两个因子的执行、访存及中间结果开销。', insight_en='Account jointly for shared dictionaries, sparsity metadata and quantization; test both factor operations and intermediate traffic.',
 boundary='困惑度增加2.9点不是准确率损失2.9%；压缩比不证明端到端加速。适用层组、恢复精度、稀疏索引与目标设备内核均需另证。', boundary_en='A 2.9-point perplexity increase is not a 2.9% accuracy loss. Compression does not establish latency gains or Ascend kernel support.', locator='§3.1–3.4；§4.2、Table 1及Figure 4'),
]


def clone_scope(c, source_scope=OLD, target_scope=NEW):
    names = ['ic_compression_topic_events','ic_monthly_cell_reviews','ic_monthly_evidence_cells',
             'ic_monthly_materials','ic_monthly_route_evidence','ic_monthly_route_insights']
    for name in names:
        for row in list(c.values()[name]):
            if row.get('scope_id') != source_scope:
                continue
            row = deepcopy(row)
            for key, value in list(row.items()):
                if isinstance(value, str):
                    row[key] = value.replace(source_scope, target_scope)
            c.put(name, row)


def add_paper(c, p, position, *, scope_id=NEW, checked_at=DATE, run_id=RUN,
              decision_prefix='11月24日原文定向补查；'):
    pid = p['id']; url = 'https://arxiv.org/abs/' + pid
    sid = c.source(url, p['title'], 'paper', checked_at, run_id)
    summary = sid+'__v1'; ev = 'evidence-'+PERIOD+'-'+pid+'-v1'; story = scope_id+'__'+pid.replace('.','-')
    evidence_url = p.get('evidence_url', 'https://arxiv.org/html/'+pid+'v1')
    c.put('ic_paper_summaries', {**BASE,'summary_id':summary,'source_id':sid,'observed_version':'v1',
          'background_zh':p['question'],'background_en':p['question_en'],'innovation_zh':p['mechanism'],
          'innovation_en':p['mechanism_en'],'one_sentence_zh':p['title_zh'],'one_sentence_en':p['title'],
          'results_zh':p['result'],'results_en':p['result_en'],'review_status':'method_results_checked',
          'reviewed_at':checked_at,'evidence_locator':p['locator'],'evidence_url':evidence_url,'keyword_count':len(p['topics'])})
    c.put('ic_evidence_items', {**BASE,'evidence_id':ev,'source_id':sid,'observed_version':'v1','date_kind':'first_submission',
          'date_precision':'day','publication_date':p['date'],'event_date':p['date'],'verified_at':checked_at,
          'provenance_kind':'original_arxiv_page_and_recorded_review','source_revision':pid+'v1','status':'primary_methods_and_results_checked'})
    c.put('ic_paper_summary_events', {**BASE,'evidence_id':ev,'source_id':sid,'summary_id':summary,'observed_version':'v1','period_id':PERIOD})
    labels={r['compression_topic_id']:r for r in c.values()['ic_compression_topics']}
    for i,topic in enumerate(p['topics']):
        c.put('ic_paper_summary_keywords', {**BASE,'keyword_id':summary+'__'+str(i),'summary_id':summary,'position':i,
              'keyword_zh':labels[topic]['title_zh'],'keyword_en':labels[topic]['title_en']})
    r={**BASE,'story_id':story,'scope_id':scope_id,'period_id':PERIOD,'position':position,
       'claim_status':'analyst_synthesis','checked_at':checked_at,'selection_tier':p.get('tier', 'technical_watch')}
    for key,zh,en in [('title',p['title_zh'],p['title']),('question',p['question'],p['question_en']),
                      ('context',p['question'],p['question_en']),('synthesis',p['mechanism'],p['mechanism_en']),
                      ('viewpoint',p['insight'],p['insight_en']),('implication',p['insight'],p['insight_en']),
                      ('boundary',p['boundary'],p['boundary_en']),('selection_reason',p['insight'],p['insight_en'])]:
        r[key+'_zh']=zh;r[key+'_en']=en
    c.put('ic_monthly_route_insights',r)
    for topic in p['topics']:
        c.put('ic_compression_topic_events',{**BASE,'link_id':scope_id+'__'+topic+'__'+ev,'scope_id':scope_id,
              'period_id':PERIOD,'compression_topic_id':topic,'scope_topic_key':scope_id+'__'+topic,'evidence_id':ev,
              'source_id':sid,'position':position,'review_status':'primary_review','reviewed_at':checked_at,
              'association_note':p['mechanism']+' '+p['boundary'],'classification_basis':evidence_url+' — '+p['locator']})
        c.put('ic_monthly_route_evidence',{**BASE,'ref_id':story+'__'+topic,'story_id':story,'scope_id':scope_id,
              'period_id':PERIOD,'source_id':sid,'summary_id':summary,'observed_version':'v1',
              'compression_topic_id':topic,'evidence_id':ev,'position':position})
    for cell in {cell_for(t) for t in p['topics']}:
        c.put('ic_monthly_evidence_cells',{**BASE,'link_id':scope_id+'__'+ev+'__'+cell,'scope_id':scope_id,'period_id':PERIOD,
              'evidence_id':ev,'cell_id':cell,'scope_cell_key':scope_id+'__'+cell,'position':position,
              'role':'direct_mechanism','stage':'inference_research_candidate','status':'primary_methods_and_results_checked',
              'mechanism_summary':p['mechanism'],'limitation':p['boundary'],'validation_question':p['insight']})
    c.put('ic_monthly_materials',{**BASE,'material_id':scope_id+'__'+pid,'scope_id':scope_id,'run_id':run_id,'period_id':PERIOD,
          'paper_id':pid,'title':p['title'],'discovery_dates_json':json.dumps([checked_at]),'discovery_url':url,
          'canonical_url':url,'mirror_first_published':'','verified_first_published':p['date'],'source_id':sid,
          'observed_version':'v1','keyword_candidate':False,'review_status':'method_results_checked',
          'selection_status':p.get('tier', 'technical_watch'),'decision_zh':decision_prefix+p['insight'],'review_locator':p['locator']})
    return sid


def main():
    c=Changes()
    if any(r['scope_id']==NEW for r in c.values()['ic_monthly_scopes']):
        raise ValueError('Supplemental scope exists; do not overwrite')
    clone_scope(c)
    old=next(r for r in c.values()['ic_monthly_scopes'] if r['scope_id']==OLD)
    scope=deepcopy(old);scope['scope_id']=NEW;scope['position']=1
    scope['title_zh']='2026-11 定向补查版（截至2026-11-24）';scope['title_en']='November 2026 targeted supplement (through November 24)'
    scope['source_revision']='version_bound_monthly_review_2026-11-24_supplement_v2'
    ids=[add_paper(c,p,16+i) for i,p in enumerate(PAPERS)]
    digest=json.loads(scope['digest_json']);digest['scope_id']=NEW
    digest['coverage_zh']+=' 另于11月24日定向补查3篇原文；这3篇不属于原649篇HF推荐池。'
    digest['coverage_en']+=' Three primary papers were additionally located and reviewed on November 24; they are outside the original 649-item HF recommendation pool.'
    scope['coverage_note']=digest['coverage_zh']
    for metric in digest['metrics']:
        if metric['key']=='discovered':
            metric['count']+=len(PAPERS);metric['label_zh']='原推荐池加定向补查';metric['label_en']='Original recommendations plus targeted additions'
        if metric['key']=='primary_checked':metric['count']+=len(PAPERS)
    for sid,p in zip(ids,PAPERS):
        digest['source_ids'].append(sid)
        digest['citations'].append({'source_id':sid,'observed_version':'v1','evidence_url':'https://arxiv.org/html/'+p['id']+'v1',
                                    'locator':p['locator'],'publication_date':p['date'],'reviewed_at':DATE})
    factor=next(t for t in digest['themes'] if t['id']=='factorization')
    factor.update(status='reviewed_evidence',title_zh='低秩分解：权重共享字典与 KV 低秩各有进展',
       title_en='Low-rank factorization: shared weight dictionaries and KV methods',
       change_zh='本次补查发现DictLLM利用跨层共享字典、稀疏系数与量化，拓展权重低秩路线。',
       change_en='DictLLM adds cross-layer shared dictionaries, sparse coefficients and quantization to weight factorization.',
       judgment_zh='共享因子需连同稀疏索引和两次矩阵计算成本评估；压缩不等于加速。',
       judgment_en='Account for sparse metadata, two factor operations and intermediate traffic; compression is not a speedup.',
       boundary_zh=PAPERS[2]['boundary'],boundary_en=PAPERS[2]['boundary_en'],
       next_check_zh='在目标模型比较独立低秩、共享字典及直接低比特核的质量和端到端时延。',
       next_check_en='Compare independent low-rank, shared dictionaries and direct low-bit kernels on the target model.')
    factor['source_ids'].append(ids[2])
    digest['follow_up'][1]['text_zh']='继续比较权重共享字典与其他低秩方案，并补查147条原关键词线索中尚未原文核查的材料；未核查不等于排除。'
    digest['follow_up'][1]['text_en']='Compare shared weight dictionaries with other low-rank approaches and review outstanding leads in the original 147 keyword candidates; unreviewed does not mean excluded.'
    scope['digest_json']=json.dumps(digest,ensure_ascii=False,separators=(',',':'));c.put('ic_monthly_scopes',scope)
    placements=[r for r in c.values()['ic_monthly_evidence_cells'] if r['scope_id']==NEW]
    for review in [r for r in c.values()['ic_monthly_cell_reviews'] if r['scope_id']==NEW]:
        related=[p for p in placements if p['cell_id']==review['cell_id']]
        review=deepcopy(review);review['sample_count']=len({p['evidence_id'] for p in related})
        if related:
            review['status']='reviewed_sample';review['change_kind']='new_evidence'
            review['highlight']='；'.join(r['mechanism_summary'] for r in sorted(related,key=lambda x:x['position'])[:2])
        c.put('ic_monthly_cell_reviews',review)
    result=validate_digest(scope,c.values())
    if '--apply' in sys.argv:c.write()
    print(json.dumps({'applied':'--apply' in sys.argv,'tables':sorted(c.changed),**result},ensure_ascii=False))


if __name__=='__main__':main()
