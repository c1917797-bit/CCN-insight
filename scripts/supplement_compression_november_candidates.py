"""Keep two additional targeted leads in v2 without promoting them to reviews."""
import json
import sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.prepare_monthly_review import Changes, BASE
from scripts.monthly_digest import validate_digest

SCOPE='ic-2026-11-reviewed-20261124-v2'
RUN='collection-20261124-monthly-core-v1'
ITEMS=[('2611.21216','MiSTiQ: MicroScaling Trellis Quantization for Extreme KV Cache Compression'),
       ('2611.18113','Folding Language Models into Themselves')]

c=Changes()
scope=deepcopy(next(r for r in c.values()['ic_monthly_scopes'] if r['scope_id']==SCOPE))
if any(r['scope_id']==SCOPE and r['paper_id'] in {x[0] for x in ITEMS} for r in c.values()['ic_monthly_materials']):
    raise ValueError('Candidate already exists')
for pid,title in ITEMS:
    url='https://arxiv.org/abs/'+pid
    c.put('ic_monthly_materials',{**BASE,'material_id':SCOPE+'__'+pid,'scope_id':SCOPE,'run_id':RUN,
      'period_id':'2026-11','paper_id':pid,'title':title,'discovery_dates_json':'["2026-11-24"]',
      'discovery_url':url,'canonical_url':url,'mirror_first_published':'','verified_first_published':'',
      'source_id':'','observed_version':'','keyword_candidate':False,'review_status':'discovery_only',
      'selection_status':'candidate_pending_primary_review','decision_zh':'11月24日定向发现；待按完整数据契约进一步整理与审核，尚未纳入本期研读。','review_locator':''})
d=json.loads(scope['digest_json'])
d['coverage_zh']=d['coverage_zh'].replace('另于11月24日定向补查3篇原文；这3篇不属于原649篇HF推荐池。','另于11月24日定向发现5篇，其中3篇核查指定章节、2篇保留候选；这5篇均不属于原649篇HF推荐池。')
d['coverage_en']=d['coverage_en'].replace('Three primary papers were additionally located and reviewed on November 24; they are outside the original 649-item HF recommendation pool.','Five papers were additionally located on November 24; three received selected-section review and two remain candidates. All five are outside the original 649-item HF recommendation pool.')
for metric in d['metrics']:
    if metric['key']=='discovered':metric['count']+=len(ITEMS)
scope['coverage_note']=d['coverage_zh'];scope['source_pool']='registered_core_sources_and_hf_daily_discovery_plus_targeted_supplement'
scope['digest_json']=json.dumps(d,ensure_ascii=False,separators=(',',':'));c.put('ic_monthly_scopes',scope)
out=validate_digest(scope,c.values())
if '--apply' in sys.argv:c.write()
print(json.dumps({'applied':'--apply' in sys.argv,**out},ensure_ascii=False))
