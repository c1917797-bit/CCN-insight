"""Inventory all enabled AI source channels and acquire public indexes for review.

An index or a first releases page is only discovery, not a complete scan or
verification of its underlying papers. Raw responses stay in the requested
local directory. Credentials and non-public addresses are never requested.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from collections import Counter
import argparse
import datetime as dt
import hashlib
import json
import urllib.parse
import urllib.request

from refresh_registered_sources import ROOT, Redirect, Text, public, rows


def registry_all():
    sources = {r['source_id']: r for r in rows('cloud_core_sources')}
    families = {r['family_id']: r for r in rows('ic_source_families')}
    channels = {r['channel_id']: r for r in rows('ic_channels') if r.get('enabled')}
    entries = {}
    for member in rows('ic_channel_families'):
        channel = channels.get(member['channel_id'])
        if not channel:
            continue
        source = sources[channel['source_id']]
        family = families[member['family_id']]
        url = source['canonical_url']
        if urllib.parse.urlsplit(url).scheme != 'https':
            continue
        entry = entries.setdefault(url, {'registered_url': url, 'channels': []})
        entry['channels'].append({'channel_id':channel['channel_id'], 'source_id':source['source_id'],
                                  'family_id':family['family_id'], 'name':family['title_zh'],
                                  'priority':channel.get('priority'), 'group':family.get('ui_group')})
    return list(entries.values())


def acquire(entry, out):
    url = entry['registered_url']
    result = {**entry, 'fetched_at': dt.datetime.now(dt.timezone.utc).isoformat(),
              'status':'failed', 'model_read':False, 'publication_window_complete':False,
              'kind':'registered_source_index'}
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    try:
        public(url)
        parts = urllib.parse.urlsplit(url)
        request_url = urllib.parse.urlunsplit((parts.scheme, parts.netloc,
                    urllib.parse.quote(parts.path, safe='/%:@'),
                    urllib.parse.quote(parts.query, safe='=&%/:@+'), ''))
        request = urllib.request.Request(request_url, headers={'User-Agent':'CCN-Insight-Research/1.0',
                                                       'Accept':'application/json,text/html,application/atom+xml;q=0.9,*/*;q=0.5'})
        with urllib.request.build_opener(Redirect()).open(request, timeout=18) as response:
            blob = response.read(1024*1024+1)
            result.update(http_status=response.status, final_url=response.url,
                          content_type=response.headers.get('Content-Type',''))
        result['response_truncated'] = len(blob) > 1024*1024
        blob = blob[:1024*1024]
        (out/(key+'.response')).write_bytes(blob)
        result.update(artifact=key+'.response', response_sha256=hashlib.sha256(blob).hexdigest(),
                      bytes=len(blob), status='fetched')
        if any(t in result['content_type'].lower() for t in ('html','xml','text','json')):
            content = blob.decode('utf-8', errors='replace')
            parser = Text(); parser.feed(content)
            (out/(key+'.text.txt')).write_text('\n'.join(parser.parts), encoding='utf-8')
            result['extracted_artifact'] = key+'.text.txt'
    except Exception as exc:
        result['error'] = str(exc)[:250]
        result['status'] = 'partial_unparsed' if result.get('artifact') else 'failed'
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--retry-failed', action='store_true', help='Retry failed entries once while retaining the first result')
    args=parser.parse_args()
    out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
    entries=registry_all();records=[]
    previous={}
    if args.retry_failed:
        original=json.loads((out/'coverage.json').read_text(encoding='utf-8'))['records']
        previous={r['registered_url']:r for r in original if r['status'] != 'fetched'}
        records=[r for r in original if r['status'] == 'fetched']
        entries=[e for e in entries if e['registered_url'] in previous]
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures=[pool.submit(acquire, entry, out) for entry in entries]
        processed = 0
        for f in as_completed(futures):
            record=f.result()
            if previous:
                old=previous[record['registered_url']]
                record['previous_attempt']={k:old.get(k) for k in ('status','error','fetched_at')}
            records.append(record)
            processed += 1
            if processed%25==0:
                print('acquired',processed,'of',len(entries),flush=True)
    records.sort(key=lambda r:r['registered_url'])
    counts=Counter(x['status'] for x in records)
    receipt={'schema':'ccn.ai-infra-source-index-audit.v1',
             'started_from':'all enabled registered AI source channels',
             'registered_channel_count':sum(len(r['channels']) for r in records),
             'unique_public_https_entrypoints':len(records), 'counts':dict(counts),
             'scope':'Only each registered index or landing page. Not full pagination, paper reading, or a complete field census.',
             'records':records}
    (out/'coverage.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k!='records'},ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
