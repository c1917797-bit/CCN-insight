"""Recheck registered public endpoints and capture dated leads for editorial review."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import threading
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, build_opener
from urllib.error import HTTPError

from refresh_registered_sources import Redirect, ROOT, Text, public, rows

MONTH = '2026-11'
LEAD = re.compile(r'2026[-_/]11[-_/](?:0[1-9]|[12]\d|30)(?!\d)|\b(?:Nov(?:ember)?\.?\s+(?:0?[1-9]|[12]\d|30),?\s+2026|(?:0?[1-9]|[12]\d|30)\s+Nov(?:ember)?\.?\s+2026)\b', re.I)
SENSITIVE = re.compile(r'(?:^|[?&])(?:token|secret|api_?key|signature|password|credential|auth|access_token|x-amz-signature)=', re.I)
HOST_LIMIT = {}
LIMIT_LOCK = threading.Lock()


def inventory():
    result = {}

    def add(url, label, group, scope, priority, entry_id):
        parsed = urlsplit(url)
        canonical = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, parsed.query, ''))
        if not canonical or parsed.username or parsed.password or SENSITIVE.search(url):
            return
        entry = result.setdefault(canonical, dict(url=canonical, registrations=[]))
        entry['registrations'].append(dict(name=label, group=group, scope=scope, priority=priority, id=entry_id))

    sources = {r['source_id']: r for r in rows('cloud_core_sources')}
    for channel in rows('ic_channels'):
        source = sources[channel['source_id']]
        add(source['canonical_url'], channel['title_zh'], channel['ui_group'], 'infra_directory',
            channel['priority'], channel['channel_id'])
    seen = set()
    for ref in rows('ic_compression_topic_card_refs'):
        key = (ref['source_id'], ref['compression_topic_id'])
        if key in seen:
            continue
        seen.add(key)
        source = sources[ref['source_id']]
        add(source['canonical_url'], source['title'], 'standing_evidence', 'compression_reference',
            '', '|'.join(key))
    with (ROOT / 'research/agent-scheduling/source-endpoints.csv').open(encoding='utf-8-sig', newline='') as src:
        for row in csv.DictReader(src):
            add(row['url'], row['label'], 'agent', 'agent_endpoint', '', row['channel_id'])
    return list(result.values())


def open_url(url):
    public(url)
    req = Request(url, headers={'User-Agent':'CCN-Insight-Source-Review/1.1', 'Accept':'text/html,application/atom+xml,application/json,*/*;q=0.5'})
    with build_opener(Redirect()).open(req, timeout=9) as response:
        return response.status, response.url, response.headers.get('Content-Type',''), response.read(1500001)


def scan(entry):
    url = entry['url']
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    record = dict(url=url, fetched_at=stamp, status='failed', candidates=[], dated_mentions=[], truncated=False)
    host = urlsplit(url).hostname
    with LIMIT_LOCK:
        limit = HOST_LIMIT.setdefault(host, threading.BoundedSemaphore(4))
    with limit:
        try:
            status, final, content_type, blob = open_url(url)
            record.update(http_status=status, final_url=final, content_type=content_type,
                          sha256=hashlib.sha256(blob[:1500000]).hexdigest(), bytes=min(len(blob),1500000),
                          truncated=len(blob)>1500000, status='fetched')
            if not any(t in content_type.lower() for t in ('text','xml','json')):
                record['body_kind']='document_or_binary'
                return record
            text = blob[:1500000].decode('utf-8',errors='replace')
            page = Text()
            page.feed(text)
            record['body_kind']='index_or_document_text'
            record['dated_mentions'] = sorted(set(LEAD.findall(' '.join(page.parts))))[:24]
            candidates = []
            for href in page.links:
                target = urljoin(final,href)
                parsed = urlsplit(target)
                if parsed.scheme=='https' and not parsed.username and not parsed.password and not SENSITIVE.search(target) and LEAD.search(parsed.path):
                    candidates.append(urlunsplit((parsed.scheme,parsed.netloc,parsed.path,parsed.query,'')))
            record['candidates']=list(dict.fromkeys(candidates))[:40]
        except HTTPError as exc:
            record.update(http_status=exc.code, error=f'HTTP {exc.code}')
        except (OSError,ValueError) as exc:
            record['error']=str(exc)[:150]
    return record


def main(output, retry=False):
    inventory_rows=inventory()
    records=[]
    if retry:
        previous=json.loads(output.read_text(encoding='utf-8'))['records']
        records=[row for row in previous if row['status']=='fetched']
        inventory_rows=[{'url':row['url'],'registrations':row['registrations']}
                        for row in previous if row['status']=='failed']
    with ThreadPoolExecutor(max_workers=8 if retry else 28) as pool:
        jobs = {pool.submit(scan, entry):entry for entry in inventory_rows}
        for task in as_completed(jobs):
            records.append({**jobs[task], **task.result()})
            if len(records)%50==0:
                print(f'{len(records)} endpoints recorded',flush=True)
    bundle=dict(schema='ccn.november-endpoint-recheck.v1',window_start=MONTH+'-01',window_end=MONTH+'-30',
                finished_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                records=sorted(records,key=lambda r:r['url']))
    output.write_text(json.dumps(bundle,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(dict(Counter(row['status'] for row in records)),flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]), retry='--retry' in sys.argv[2:])
