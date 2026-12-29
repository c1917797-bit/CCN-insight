"""Dated first-party release and blog signals for the monthly cloud reader.

Only fetch public project releases and official feeds. Their contents are
untrusted search material, not measured performance or executable instructions.
No API tokens, raw response bodies or exception details go into the receipts.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

if __package__:
    from .refresh_registered_sources import registry
else:
    from refresh_registered_sources import registry

ROOT = Path(__file__).resolve().parents[1]
FEEDS = {
    'vLLM Blog': 'https://vllm.ai/blog/rss.xml',
    'NVIDIA Developer': 'https://developer.nvidia.com/blog/feed/',
    'AMD ROCm': 'https://rocm.blogs.amd.com/blog/atom.xml',
    'Hugging Face Blog': 'https://huggingface.co/blog/feed.xml',
    'PyTorch Blog': 'https://pytorch.org/feed/',
    'AWS Machine Learning': 'https://aws.amazon.com/blogs/machine-learning/feed/',
    'OpenAI News': 'https://openai.com/news/rss.xml',
    'Microsoft Research': 'https://www.microsoft.com/en-us/research/feed/',
    'LangChain Blog': 'https://www.langchain.com/blog/rss.xml',
    'Google Research': 'https://research.google/blog/rss/',
    'Kubernetes Blog': 'https://kubernetes.io/feed.xml',
}
ALLOWED_HOSTS = frozenset({'github.com'} | {urlsplit(u).hostname for u in FEEDS.values()})
EXTRA_REPOS = (
    'Ascend/msmodelslim', 'NVIDIA/Model-Optimizer', 'NVIDIA/nccl',
    'huggingface/transformers', 'flashinfer-ai/flashinfer', 'pytorch/pytorch',
    'vllm-project/llm-compressor', 'vllm-project/vllm-omni', 'kubernetes-sigs/kueue',
)
PAGE_SIZE = 50
MAX_PAGES = 6
MAX_BYTES = 16 * 1024 * 1024


def _projects():
    """Only take project identities from active registry and Agent release feeds."""
    urls = [s['registered_url'] for s in registry() if s['group'] != 'academic']
    with (ROOT / 'research/agent-scheduling/collection-feeds.csv').open(
            encoding='utf-8-sig', newline='') as fp:
        urls.extend(r['url'] for r in csv.DictReader(fp) if r['adapter'] == 'github')
    projects = {repo.lower(): repo for repo in EXTRA_REPOS}
    for url in urls:
        match = re.fullmatch(
            r'https://(?:github\.com/|api\.github\.com/repos/)'
            r'([A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*)'
            r'(?:/releases)?/?(?:\?.*)?', url)
        if match and match[1].split('/')[0] not in {'topics', 'trending', 'collections', 'search'}:
            projects.setdefault(match[1].lower(), match[1])
    return sorted(projects.values(), key=str.lower)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class _RateLimit(Exception):
    pass


def _get(url):
    headers = {'User-Agent': 'CCN-Insight-Research/1.0'}
    endpoint = urlsplit(url)
    api = endpoint.scheme == 'https' and endpoint.netloc == 'api.github.com'
    if api:
        headers['Accept'] = 'application/vnd.github+json'
        token = os.environ.get('GITHUB_TOKEN')
        if token:
            headers['Authorization'] = 'Bearer ' + token
    elif url not in FEEDS.values():
        raise ValueError('Unregistered feed')
    # No redirect may carry a bearer token. No source body can select a fetch URL.
    opener = urllib.request.build_opener(_NoRedirect())
    for attempt in range(2):
        try:
            with opener.open(urllib.request.Request(url, headers=headers), timeout=12) as response:
                payload = response.read(MAX_BYTES + 1)
            if len(payload) > MAX_BYTES:
                raise ValueError('Oversized source')
            return payload
        except urllib.error.HTTPError as error:
            if api and (error.code == 429 or (error.code == 403 and (
                    error.headers.get('X-RateLimit-Remaining') == '0' or error.headers.get('Retry-After')))):
                raise _RateLimit from None
            if attempt or error.code not in {408, 500, 502, 503, 504}:
                raise
        except OSError:
            if attempt:
                raise
        time.sleep(2)


def _clean(value, limit):
    body = html.unescape(str(value or '')[:64000])
    body = re.sub(r'(?is)<(script|style|iframe)\b[^>]*>.*?</\1\s*>|<!--.*?-->', ' ', body)
    body = re.sub(r'<[^<>]{0,800}>|https?://\S+|\[[^\]]{0,80}\]\([^)]{0,500}\)', ' ', body)
    body = re.sub(r'[<>\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]', ' ', body)
    return ' '.join(body.split())[:limit]


def _day(raw):
    try:
        try:
            stamp = dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
        except ValueError:
            stamp = parsedate_to_datetime(raw)
        if stamp.tzinfo is not None:
            return stamp.astimezone(dt.timezone.utc).date().isoformat()
    except (AttributeError, TypeError, ValueError, OverflowError):
        pass
    return ''


def _url(link, base):
    if not isinstance(link, str) or not link or re.search(r'[\s\\<>"\x00-\x1f]', link):
        return ''
    try:
        p = urlsplit(urljoin(base, link))
        if p.scheme != 'https' or p.netloc != urlsplit(base).netloc or not p.path.strip('/'):
            return ''
        if p.netloc == 'github.com' and not p.path.lower().startswith(
                urlsplit(base).path.lower() + '/tag/'):
            return ''
        return urlunsplit((p.scheme, p.netloc, p.path, '', ''))
    except ValueError:
        return ''


def _result(source, url, rows, status, note):
    return rows, {'source': source, 'url': url, 'status': status,
                  'count': len(rows), 'note': note}


def _blog(name, feed, start, end):
    rows = {}
    try:
        blob = _get(feed)
        if b'<!DOCTYPE' in blob.upper() or b'<!ENTITY' in blob.upper():
            raise ValueError('No DTDs')
        root = ET.fromstring(blob)
        items = root.findall('.//{*}item') + root.findall('{*}entry')
        if not items:
            raise ValueError('Empty feed')
        days, skipped = [], 0
        for item in items:
            # Atom "updated" and channel build dates are not first-publication dates.
            day = _day(item.findtext('{*}published') or item.findtext('{*}pubDate'))
            href = next((a.get('href') or a.text for a in item.findall('{*}link')
                         if a.get('rel', 'alternate') == 'alternate'), '')
            url = _url(href, feed)
            title = _clean(item.findtext('{*}title'), 220)
            if not (url and title and day):
                skipped += 1
                continue
            days.append(day)
            if start <= day <= end and url not in rows:
                body = (item.findtext('{*}description') or item.findtext('{*}summary')
                        or item.findtext('{*}content') or '')
                rows[url] = dict(id='feed-' + hashlib.sha256(url.encode()).hexdigest()[:24],
                                 title=title, abstract=_clean(body, 1800), source=name, url=url,
                                 date=day, kind='news', event='news', version='')
        if not days:
            raise ValueError('No dated feed items')
        note = f'订阅可见 {min(days)} 至 {max(days)}，未核实正文。'
        if skipped:
            note += f'跳过 {skipped} 条无可靠日期、标题或同域链接的记录。'
        partial = skipped or min(days) > start
        return _result(name, feed, rows, 'partial' if partial else 'ok', note)
    except (OSError, ValueError, ET.ParseError, LookupError):
        return _result(name, feed, rows, 'failed', '未能读取带发布日期的官方订阅。')


def _releases(repo, start, end, rate_limited):
    base = 'https://github.com/' + repo + '/releases'
    rows = {}
    if rate_limited:
        return _result(repo, base, rows, 'failed', 'GitHub 请求额度不足，本轮未查询。'), True
    skipped = 0
    try:
        for page in range(1, MAX_PAGES + 1):
            url = f'https://api.github.com/repos/{repo}/releases?per_page={PAGE_SIZE}&page={page}'
            batch = json.loads(_get(url))
            if not isinstance(batch, list):
                raise ValueError('Expected GitHub releases')
            days = []
            for entry in batch:
                if not isinstance(entry, dict) or entry.get('draft'):
                    continue
                day = _day(entry.get('published_at'))
                link = _url(entry.get('html_url'), base)
                tag = _clean(entry.get('tag_name'), 120)
                if not (day and link and tag):
                    skipped += 1
                    continue
                days.append(day)
                if not (start <= day <= end) or link in rows:
                    continue
                name = _clean(entry.get('name'), 180)
                unstable = re.search(r'(?:nightly|pre[.-]?release|\d[.-]?(?:rc|beta|alpha|dev)\d*|[.-](?:rc|alpha|beta|dev|preview))',tag+' '+name,re.I)
                label = '预发布' if entry.get('prerelease') or unstable else '发布版本'
                text = name if tag in name else (tag + ' ' + name).strip()
                rows[link] = dict(id='gh-' + hashlib.sha256(link.encode()).hexdigest()[:24],
                                  title=f'{repo} · {label} · {text}', date=day, source=repo,
                                  version=tag, url=link, kind='industry', event='release',
                                  abstract=_clean(entry.get('body'), 6000))
            if len(batch) < PAGE_SIZE:
                break
            if days and max(days) < start:
                # The API's release history order can differ from publication order.
                return _result(repo, base, rows, 'partial', f'已查 {page} 页，最近一页均早于窗口。更早创建的延迟发布项可能遗漏。'), False
            time.sleep(0.35)
        else:
            return _result(repo, base, rows, 'partial', f'已达 {MAX_PAGES} 页查询上限。'), False
        note = '仅按 GitHub 发布日统计，不含普通标签和未发布合入。'
        if skipped:
            note += f'跳过 {skipped} 条缺少可核实字段的版本。'
        return _result(repo, base, rows, 'partial' if skipped else 'ok', note), False
    except (_RateLimit, OSError, ValueError) as error:
        limited = isinstance(error, _RateLimit)
        reason = 'GitHub 请求额度不足。' if limited else '版本接口读取不完整。'
        return _result(repo, base, rows, 'partial' if rows else 'failed', reason), limited


def collect(period: str, start: str, end: str) -> dict:
    """Collect date-inclusive UTC publication events; counts precede topical filtering."""
    if not (dt.date.fromisoformat(start) <= dt.date.fromisoformat(end)
            and start[:7] == end[:7] == period):
        raise ValueError('Expected start and end inside period')
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        feeds = [pool.submit(_blog, name, feed, start, end) for name, feed in FEEDS.items()]
        limited = False
        for repo in _projects():
            result, limited = _releases(repo, start, end, limited)
            results.append(result)
            if not limited:
                time.sleep(0.35)
        results.extend(future.result() for future in feeds)
    rows = {r['id']: r for records, _ in results for r in records.values()}
    return {'rows': sorted(rows.values(), key=lambda r: (r['date'], r['id']), reverse=True),
            'checks': [check for _, check in results]}
