"""Validate honest source-acquisition totals and the browsable local ledger."""
from pathlib import Path
from html.parser import HTMLParser
import json

ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'research/ai-infra/source-audit-20261124.json').read_text(encoding='utf-8'))
assert data['channel_count']==sum(row['channel_count'] for row in data['entries'])==332
assert data['unique_entrypoints']==len(data['entries'])==330
assert data['response_count']==sum(row['status']=='fetched' for row in data['entries'])
assert data['failed_count']==sum(row['status']=='failed' for row in data['entries'])
assert data['truncated_count']==sum(row['truncated'] for row in data['entries'])
assert data['response_count']+data['failed_count']==data['unique_entrypoints']
assert len(data['candidates'])==data['candidate_count']==len({x['paper_id'] for x in data['candidates']})
assert all(x['review_status']=='keyword_discovery_only' for x in data['candidates'])
assert '不代表全文' in data['scope'] and '不是全领域总量' in data['discovery_scope']

class Page(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.links=[];self.rows=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='a':self.links.append(a.get('href'))
        if tag=='tr':self.rows+=1
page=Page();page.feed((ROOT/'dist/ai-infra/source-audit-20261124.html').read_text(encoding='utf-8'))
assert len(page.ids)==len(set(page.ids))
assert page.rows==data['unique_entrypoints']+data['candidate_count']+2
assert all(row['url'] in page.links for row in data['entries'])
assert 'source-search' in page.ids and 'source-status' in page.ids
print('PASS: all registered channels audited, failures/truncations explicit, discovery pool separate from reviewed evidence')
