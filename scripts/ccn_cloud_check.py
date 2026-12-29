"""Verify the report itself and both activation receipts after workflow_dispatch."""
import json
import os
from pathlib import Path
import sys
import time
from urllib.request import urlopen

def check(month, sha):
    base = 'https://ccn-insight-four.sunshinepmy.chatgpt.site'
    agent = 'https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site'
    report = base+'/monthly/'+month+'.html'
    row = json.loads((Path('data/compression/cloud-monthly')/(month+'.json')).read_text('utf8'))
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
                    print('Verified',sha,report)
                    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as fp:
                        fp.write(f'已验证 [{month} 月度追踪]({report}) · {len(row["rows"])} 条 · 两站已上线 {sha[:8]}\n')
                    return
        except (OSError,ValueError):
            pass
        time.sleep(20)
    raise RuntimeError('Monthly publication not confirmed. Inspect build.yml and the active revision.')

if __name__=='__main__':
    check(sys.argv[1],sys.argv[2])
