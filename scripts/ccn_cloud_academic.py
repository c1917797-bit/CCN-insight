"""Public academic metadata discovery. Abstracts are for local matching only.

No credentials or third-party packages are needed. Neither a search hit nor
inclusion in Daily Papers is evidence of training-free operation or speedup.
"""
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


_CATEGORIES = 'CL CV AI LG DC AR SD MM OS PF MA'.split()
_TERMS = (
    'token tokens decoding prefill inference low-bit quantized quantization '
    'compression pruning training-free sparsity sparse cache attention throughput '
    'serving agents agent agentic distillation low-rank kernel scheduling GPU '
    'speculative quantisation quantization-free KV offloading multimodal MoE'
).split() + ['"state space"', '"vision language"', '"language model systems"', '"model parallelism"']
_QUERY = ('(' + ' OR '.join('cat:cs.' + c for c in _CATEGORIES) + ') AND ('
          + ' OR '.join('ti:' + t for t in _TERMS) + ')')
_PAPER = re.compile(r'([0-9]{4}\.[0-9]{4,5})(v[1-9][0-9]*)?')
_SIZE = 1000
_DAY = timedelta(days=1)
_UA = 'CCN-Insight/1.0 (+https://github.com/c1917797-bit/CCN-insight)'
_MAX_RESPONSE = 16 * 1024 * 1024


class _Fetch:
    """Sequential requests, including retries. No private sources or tokens."""

    def __init__(self):
        self.ready = {}

    def __call__(self, url, deadline):
        arxiv = url.startswith('https://export.arxiv.org/')
        for attempt in range(2):
            wait = self.ready.get(arxiv, 0) - time.monotonic()
            if time.monotonic() + max(0, wait) >= deadline:
                raise TimeoutError
            if wait > 0:
                time.sleep(wait)
            self.ready[arxiv] = time.monotonic() + (3.2 if arxiv else 0.4)
            try:
                request = Request(url, headers={'User-Agent': _UA})
                with urlopen(request, timeout=22 if arxiv else 9) as res:
                    data = res.read(_MAX_RESPONSE + 1)
                if len(data) > _MAX_RESPONSE:
                    raise ValueError('oversized response')
                return data
            except (OSError, HTTPException) as exc:
                if isinstance(exc, HTTPError):
                    if exc.code not in (408, 429, 500, 502, 503, 504):
                        raise
                    pause = exc.headers.get('Retry-After', '')
                    if pause:
                        # If the server requests a longer pause, leave it for a later run.
                        self.ready[arxiv] = max(self.ready[arxiv], time.monotonic() +
                                                (int(pause) if pause.isdecimal() else 300))
                if attempt:
                    raise
                self.ready[arxiv] = max(self.ready[arxiv], time.monotonic() + 4)


def _day(stamp):
    """Metadata can be midnight UTC or an actual timestamp with a UTC offset."""
    if not isinstance(stamp, str):
        raise ValueError('missing timestamp')
    if len(stamp) == 10:
        return date.fromisoformat(stamp)
    when = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    if when.tzinfo is None:
        raise ValueError('timestamp without timezone')
    return when.astimezone(timezone.utc).date()


def _row(identifier, title, abstract, when, source, event):
    match = _PAPER.fullmatch(identifier or '')
    if not match or not title or not title.strip() or not abstract or not abstract.strip():
        raise ValueError('incomplete paper')
    key, version = match.groups()
    return dict(id=key, title=' '.join(title.split()), abstract=' '.join(abstract.split()),
                url='https://arxiv.org/abs/' + identifier, date=when.isoformat(),
                source=source, kind='paper', event=event, version=version or '')


def _check(source, url, rows, reached, issue, note):
    return dict(source=source, url=url, count=len(rows),
                status=('partial' if reached else 'failed') if issue else 'ok',
                note=note + (('。' + issue) if issue else ''))


def _error(exc):
    if isinstance(exc, HTTPError):
        return f'HTTP {exc.code}'
    if isinstance(exc, TimeoutError):
        return '超时'
    return '请求失败或索引格式异常'


def _arxiv(fetch, start, end, revisions):
    # The API supports *sorting* by lastUpdatedDate, not filtering on it.
    # Limit the revision pass to papers submitted before the first pass.
    source = 'arXiv 修订' if revisions else 'arXiv 首投'
    lower, upper = (date(1991, 1, 1), start - _DAY) if revisions else (start, end)
    query = _QUERY + f' AND submittedDate:[{lower:%Y%m%d}0000 TO {upper:%Y%m%d}2359]'
    field = 'lastUpdatedDate' if revisions else 'submittedDate'
    found, issue, offset, skipped = {}, '', 0, 0
    deadline = time.monotonic() + 110
    previous = date.max
    try:
        # Keep a bounded runtime on shared CI runners. Report every truncation.
        while offset < 12000:
            url = 'https://export.arxiv.org/api/query?' + urlencode(dict(
                search_query=query, start=offset, max_results=_SIZE, sortBy=field,
                sortOrder='descending'))
            feed = ET.fromstring(fetch(url, deadline))
            total = int(feed.findtext('{*}totalResults', '-1'))
            entries = feed.findall('{*}entry')
            if (total < 0 or int(feed.findtext('{*}startIndex', str(offset))) != offset
                    or (not entries and offset < total)):
                raise ValueError('invalid pagination')
            for entry in entries:
                try:
                    first = _day(entry.findtext('{*}published'))
                    updated = _day(entry.findtext('{*}updated'))
                    day = updated if revisions else first
                    if day > previous:
                        issue = '来源排序有变化，结果可能不完整'
                    previous = day
                    if not (lower <= first <= upper and start <= day <= end):
                        continue
                    if updated > end:
                        # Do not backfill a past month with a later revision's findings.
                        skipped += 1
                        continue
                    identifier = entry.findtext('{*}id', '').rsplit('/', 1)[-1]
                    row = _row(identifier, entry.findtext('{*}title'), entry.findtext('{*}summary'),
                               day, source, 'revision' if revisions else 'first')
                    if revisions and row['version'] in ('', 'v1'):
                        raise ValueError('unconfirmed revision')
                    found[row['id']] = row
                except (AttributeError, ValueError, TypeError):
                    skipped += 1
            offset += len(entries)
            if offset >= total or (revisions and previous < start):
                break
        else:
            issue = '达到分页上限，结果不完整'
    except (OSError, HTTPException, ET.ParseError, ValueError) as exc:
        issue = _error(exc)
    if skipped:
        issue = (issue + ' ' if issue else '') + f'另有 {skipped} 条字段或版本时间不符，未采用'
    detail = '往期首投按最新修订时间筛选，可能漏掉中间版本' if revisions else '按首投日归月，同月多版合为一条'
    check = _check(source, 'https://arxiv.org/search/cs', found, offset, issue,
                   f'{len(_CATEGORIES)} 个学科按标题检索，{detail}。仅为候选')
    return found, check


def _daily(fetch, start, end):
    source = 'Hugging Face Daily Papers'
    found, issue, skipped, ok, failures = {}, '', 0, 0, 0
    days = (end - start).days + 1
    deadline = time.monotonic() + 90
    for i in range(days):
        url = 'https://huggingface.co/api/daily_papers?date=' + (end - i * _DAY).isoformat()
        try:
            records = json.loads(fetch(url, deadline))
            if not isinstance(records, list):
                raise ValueError('unexpected daily response')
            ok += 1
            failures = 0
        except (HTTPException, OSError, ValueError) as exc:
            issue = _error(exc)
            failures += 1
            if failures >= 3 or time.monotonic() >= deadline:
                break
            continue
        for record in records:
            try:
                paper = record['paper']
                day = _day(paper.get('publishedAt'))
                if start <= day <= end:
                    row = _row(paper.get('id'), paper.get('title'), paper.get('summary'),
                               day, source, 'first')
                    found[row['id']] = row
            except (AttributeError, KeyError, TypeError, ValueError):
                skipped += 1
    if skipped:
        issue += f' {skipped} 条元数据缺失，未采用'
    check = _check(source, 'https://huggingface.co/papers', found, ok, issue,
                   f'读取 {ok}/{days} 日推荐。按论文发布日期筛选，推荐日不作发表日。仅补充线索，与 arXiv 有重合')
    return found, check


def collect(period, start, end):
    """Collect metadata for an inclusive UTC date window within one calendar month."""
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if not first <= last or first.strftime('%Y-%m') != period or last.strftime('%Y-%m') != period:
        raise ValueError('Expected inclusive dates within the specified period')
    fetch = _Fetch()
    papers, checks = {}, []
    for fn, args in ((_arxiv, (False,)), (_arxiv, (True,)), (_daily, ())):
        rows, check = fn(fetch, first, last, *args)
        checks.append(check)
        for key, row in rows.items():
            papers.setdefault(key, row)
    return dict(rows=sorted(papers.values(), key=lambda r: (r['date'], r['id']), reverse=True),
                checks=checks)
