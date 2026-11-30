"""Validate maintained research records and their existing-topic projection."""
from html.parser import HTMLParser
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from systematic_infra import EXPECTED, render_topic


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.details = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if tag == 'a':
            self.links.append(attrs.get('href', ''))
        if tag in ('details', 'summary'):
            self.details += 1


sources = [ROOT/'research/ai-infra/systematic/evaluation-hardware.json',
           ROOT/'research/ai-infra/systematic/iteration-scheduling.json']
topics = [row for path in sources for row in json.loads(path.read_text(encoding='utf-8'))['topics']]
ids = [row['id'] for row in topics]
assert len(ids) == len(set(ids)) and set(ids) == EXPECTED
for topic in topics:
    assert len(topic['routes']) >= 3 and len(topic['evidence']) >= 3 and len(topic['validation']) >= 2
    assert topic.get('monthly_url', '').startswith('november-2026.html#topic-')
    assert sum(e['url'].startswith('https://') for e in topic['evidence']) >= 2
    assert all(e['url'].startswith(('https://','november-2026.html#topic-')) for e in topic['evidence'])
    render_topic(topic)
    page = Page()
    page.feed((ROOT/'dist/ai-infra'/f"{topic['id']}.html").read_text(encoding='utf-8'))
    assert len(page.ids) == len(set(page.ids)), topic['id']
    assert page.details == 0, topic['id']
    assert all(section in page.ids for section in ('context','routes','industry','action','references')), topic['id']
    assert topic['monthly_url'] in page.links, topic['id']
    assert all(e['url'] in page.links for e in topic['evidence']), topic['id']
print('PASS: ten existing research topics, original sections, routes, primary links, monthly links and expanded content')
