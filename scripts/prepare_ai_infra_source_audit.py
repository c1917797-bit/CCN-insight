"""Summarize local public-index acquisition without publishing raw pages."""
from pathlib import Path
from collections import Counter
import json

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'.tmp/ai-infra-all-sources-20261124'
coverage=json.loads((folder/'indexes/coverage.json').read_text(encoding='utf-8'))
discovery=json.loads((folder/'hf-retro-candidates.json').read_text(encoding='utf-8'))
entries=[]
for row in coverage['records']:
    entries.append({'url':row['registered_url'], 'status':row['status'],
                    'name':' / '.join(dict.fromkeys(c['name'] for c in row['channels'])),
                    'priority':' / '.join(sorted(set(c['priority'] for c in row['channels']))),
                    'group':' / '.join(sorted(set(c['group'] for c in row['channels']))),
                    'channel_count':len(row['channels']), 'http_status':row.get('http_status'),
                    'truncated':bool(row.get('response_truncated')),
                    'fetched_at':row.get('fetched_at',''), 'error':row.get('error',''),
                    'sha256':row.get('response_sha256','')})
candidates=[{k:r[k] for k in ('paper_id','title','canonical_url','community_dates','matched_topics','review_status')}
            for r in discovery['candidates']]
counts=Counter(x['status'] for x in entries)
result={'schema':'ccn.ai-infra-source-audit.v1','cutoff':'2026-11-24',
        'channel_count':coverage['registered_channel_count'], 'unique_entrypoints':len(entries),
        'response_count':counts['fetched'], 'failed_count':counts['failed'],
        'truncated_count':sum(x['truncated'] for x in entries),
        'scope':'逐一尝试登记的公开入口，仅取得入口响应，不代表全文、历史分页或完整期内内容已读。失败及截断保留；不以无关键词命中推断没有成果。',
        'discovery_scope':'历史 11 月 HF 推荐池 649 条，经根技术词表重筛为 62 个唯一候选；推荐日期可能不同于首投日期，候选并非均已人工核读，也不是全领域总量。',
        'historical_pool_count':discovery['source_pool_count'],
        'candidate_count':discovery['unique_candidates'],
        'topic_candidate_counts':discovery['topic_candidate_counts'],
        'entries':entries,'candidates':candidates}
assert result['channel_count']==332 and result['unique_entrypoints']==330
assert result['response_count']+result['failed_count']==len(entries)
out=ROOT/'research/ai-infra/source-audit-20261124.json'
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Prepared source audit:',result['response_count'],'responses,',result['failed_count'],'failed;',len(candidates),'candidate papers')
