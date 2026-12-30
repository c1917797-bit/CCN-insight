"""Verify the report itself and both activation receipts after workflow_dispatch."""
import json
import os
from pathlib import Path
import sys
import time
from html import unescape
from urllib.request import urlopen
from ccn_cloud_render import BASE, review_data, reviewed_index, review_topic

def verify_review(expected, index, report, read):
    month=expected['period']
    if not expected['items'] and not expected.get('deep'):
        if month in index.get('review_months',[]):
            raise ValueError('Unexpected review month')
        return
    available=index.get('review_months',[])
    if (month not in available or available!=sorted(set(available),reverse=True)
            or not set(available)<=set(index['months'])):
        raise ValueError('Invalid review index')
    data=json.loads(read('local-content/monthly-digests/ai-review-'+month+'.json'))
    if data!=expected:
        raise ValueError('Monthly and topic projections disagree with the source')
    detailed={}
    if 'deep' in data:
        from ccn_fulltext import stats
        ledger=json.loads(read('local-content/monthly-digests/fulltext-'+month+'.json'))
        if ledger.get('period')!=month or any(data['deep'].get(k)!=n for k,n in stats(ledger['rows']).items()):
            raise ValueError('Online full-text queue differs from monthly totals')
        done={(e['id'],e['version']) for e in ledger['rows'] if e['status']=='complete'}
        if done!={(e['id'],e['version']) for e in data['items'] if e['level']=='fulltext'}:
            raise ValueError('Missing full review')
        detailed={e['paper']:e for e in data['items'] if e.get('focus')}
        if set(detailed)!={e['id']+e['version'] for e in ledger['rows'] if e.get('focused')}:
            raise ValueError('Detailed review not aligned with the published PDF version')
        if len(done)!=len(detailed)+data['deep']['references']+data['deep']['awaiting_focus']:
            raise ValueError('Verified paper missing from detailed, reference or awaiting review')
        checkpoints={e['id']+e['version']:e for e in ledger['rows'] if e['status']=='complete'}
        for item in data['items']:
            if item.get('level')!='fulltext':continue
            status=item['study_status']
            if (any(checkpoints[item['paper']].get(field)!=item.get(field) for field in ('study_status','prep','topics'))
                    or (status['state']=='detailed')!=bool(item.get('focus'))):
                raise ValueError('Review status mismatch')
            if status.get('detail') and not item.get('recheck'):
                entry=unescape(report).partition('data-study-status="'+item['paper']+'"')[2].partition('</article>')[0]
                if status['detail'] not in entry or status.get('next','') not in entry:
                    raise ValueError('Review reason not found in monthly report')
        for topic,counts in data['deep'].get('by_topic',{}).items():
            if counts!=stats([e for e in ledger['rows'] if topic in e['topics']]):
                raise ValueError('Topic progress differs from the ledger')
    links=unescape(report)
    rechecks={e['paper']:e for e in data['items'] if e.get('recheck')}
    if links.count('data-recheck="')!=len(rechecks):
        raise ValueError('Recheck count differs from the public review log')
    if rechecks:
        rows={r['id']+r['version']:r for r in ledger['rows']}
        for key,row in rechecks.items():
            entry=links.partition('data-recheck="'+key+'"')[2].partition('</article>')[0]
            if (any(rows[key].get(k)!=row.get(k) for k in ('topics','recheck','prep','reason','checked'))
                    or row['judgment'] not in entry
                    or any('https://arxiv.org/pdf/'+key+'#page='+str(p) not in entry
                           for p in row['recheck']['pages'])):
                raise ValueError('Recheck reason or evidence mismatch for '+key)
    if detailed:
        import ccn_algorithm
        if links.count('data-algorithm="')!=len(detailed) or 'ccn-algo-steps' not in read('cloud-review.js'):
            raise ValueError('Missing monthly or interactive algorithm reader')
        for key,row in detailed.items():
            note=row['focus'].get('algorithm')
            ccn_algorithm.validate(note,row)
            article=links.partition('data-algorithm="'+key+'"')[2].partition('</details>')[0]
            fields=[note[k] for k in ('principle','formula','symbols','complexity','idea','locator')]
            fields.extend(row['focus'][k] for k in ('setup','finding','boundary'))
            fields.extend(note['pseudocode'])
            fields.extend('https://arxiv.org/pdf/'+key+'#page='+str(p) for p in note['pages'])
            fields.extend(review_topic(month,row,t).replace('#topic-monthly-review','&algorithm=1#topic-monthly-review')
                          for t in row['topics'])
            if not all(value in article for value in fields):
                raise ValueError('Algorithm data differs from live report for '+key)
    for case in data.get('synthesis',[]):
        if case['question'] not in links or case['revise'] not in links:
            raise ValueError('Missing judgment or revision condition')
        for ref in case['sources']:
            pdf='https://arxiv.org/pdf/'+ref['paper']+'#page='+str(ref['page'])
            if (pdf not in links or review_topic(month,detailed[ref['paper']],case['topic']) not in links):
                raise ValueError('Missing paper or topic reference')
    if BASE+'index.html?reviewMonth='+month+'#view-updates' not in links:
        raise ValueError('Monthly review link missing')
    for item in data['items']:
        if (item['paper']!=item['id']+item['version'] or not item['topics']
                or not all(data['topic_names'].get(t) for t in item['topics'])
                or not all(item[k].strip() for k in ('limit','judgment','method'))
                or not (item.get('evidence') if item['level']=='fulltext' else item.get('excerpt'))
                or review_topic(month,item,item['topics'][0]) not in links):
            raise ValueError('Incomplete monthly review or topic link')
    for script in ('reader-entry.js','topic-entry.js'):
        if 'CCNCloudReview' not in read(script):
            raise ValueError('Review not wired into '+script)

def check(month, sha):
    base = 'https://ccn-insight-four.sunshinepmy.chatgpt.site'
    agent = 'https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site'
    report = base+'/monthly/'+month+'.html'
    row = json.loads((Path('data/compression/cloud-monthly')/(month+'.json')).read_text('utf8'))
    root=Path(__file__).resolve().parents[1]
    expected=review_data(root,row,reviewed_index(root))
    def read(url, verify=False):
        with urlopen(url+'?release='+str(time.time_ns()),timeout=15) as result:
            if verify and result.headers.get('X-CCN-Revision') != sha:
                raise ValueError('Previous edition still active')
            return result.read().decode('utf8')
    stop=time.monotonic()+800
    while time.monotonic()<stop:
        try:
            if all(json.loads(read(site+'/__ccn/status')).get('sha')==sha for site in [base,agent]):
                html=read(report,True)
                index=json.loads(read(base+'/business_insight/cloud_core/local-content/monthly-digests/cloud-index.json',True))
                if (month in index['months'] and row['cutoff'] in html and
                        html.count('<li data-areas=')==len(row['rows'])):
                    verify_review(expected,index,html,lambda path:read(base+BASE+path,True))
                    print('Verified',sha,report)
                    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as fp:
                        fp.write(f'已验证 [{month} 月度追踪]({report}) · {len(row["rows"])} 条 · {len(expected["items"])} 篇复核 · 两站已上线 {sha[:8]}\n')
                    return
        except (OSError,ValueError,KeyError) as error:
            print('Waiting for live monthly data:',type(error).__name__,flush=True)
        time.sleep(20)
    raise RuntimeError('Monthly publication not confirmed. Inspect build.yml and the active revision.')

def check_local(target=None):
    """Run the same evidence and deep-link checks before any deployment."""
    root=Path(__file__).resolve().parents[1]
    output=root/'dist'
    base=output/BASE.strip('/')
    def read(path):
        return (base/path).read_text('utf8')
    index=json.loads(read('local-content/monthly-digests/cloud-index.json'))
    catalog=reviewed_index(root)
    if target and target not in index['months']:
        raise ValueError('Missing issue in monthly index')
    for path in sorted((root/'data/compression/cloud-monthly').glob('????-??.json')):
        if target and path.stem!=target:
            continue
        view=review_data(root,json.loads(path.read_text('utf8')),catalog)
        report=(output/'monthly'/(path.stem+'.html')).read_text('utf8')
        verify_review(view,index,report,read)
        print('Checked monthly and topic studies',path.stem,view.get('deep',{}).get('focused',0))


if __name__=='__main__':
    if sys.argv[1:2]==['--local']:
        check_local(sys.argv[2] if len(sys.argv)>2 else None)
    else:
        check(sys.argv[1],sys.argv[2])
