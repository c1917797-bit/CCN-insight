"""Read a complete, version-verified arXiv PDF into page-indexed text.

Cache PDFs only in the caller's private working directory, never in the published
dataset. A page requiring OCR or manual verification fails the entire read.
"""
from __future__ import annotations

import hashlib
from http.client import HTTPException
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request

MAX_BYTES = 72 * 1024 * 1024
MAX_TEXT = 20 * 1024 * 1024
MAX_PAGES = 400
GAP = 3.2
_READY = 0.0
_LOCK = threading.Lock()
_STAMP = re.compile(r'\barxiv:\s*([0-9]{4}\.[0-9]{4,5})(v[1-9][0-9]{0,4})\b', re.I)


class SourceError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _identity(row):
    key, version = row.get('id'), row.get('version', '')
    if (row.get('kind', 'paper') != 'paper' or not isinstance(key, str)
            or not re.fullmatch(r'[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}', key)
            or not isinstance(version, str) or not re.fullmatch(r'(?:v[1-9][0-9]{0,4})?', version)):
        raise SourceError('bad_id')
    canonical = 'https://arxiv.org/abs/' + key + version
    if row.get('url', canonical) != canonical:
        raise SourceError('bad_url')
    return key, version


def slot_delay(now, lane, width):
    """Space PDF starts across CI workers, including retries, on an absolute UTC grid."""
    if not 0 <= lane < width <= 8:
        raise ValueError('Invalid reader slot')
    return (5 * lane - now) % (5 * width)


def _request(url):
    global _READY
    with _LOCK:
        delay = _READY - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        if os.getenv('CCN_READERS'):
            time.sleep(slot_delay(time.time(), int(os.environ['CCN_LANE']), int(os.environ['CCN_READERS'])))
        started = time.monotonic()
        _READY = started + GAP
        req = Request(url, headers={'User-Agent': 'CCN-Insight/1.0 (+https://github.com/c1917797-bit/CCN-insight)',
                                    'Accept': 'application/pdf'})
        try:
            with build_opener(_NoRedirect()).open(req, timeout=22) as response:
                if response.geturl() != url or response.status != 200:
                    raise SourceError('unexpected_response')
                size = response.headers.get('Content-Length')
                if size and (not size.isdigit() or int(size) > MAX_BYTES):
                    raise SourceError('too_large')
                data = bytearray()
                while True:
                    part = response.read(128 * 1024)
                    if time.monotonic() - started > 65:
                        raise SourceError('timeout')
                    if not part:
                        break
                    data.extend(part)
                    if len(data) > MAX_BYTES:
                        raise SourceError('too_large')
                if size and int(size) != len(data):
                    raise SourceError('truncated')
                return bytes(data)
        except HTTPError as exc:
            if exc.fp is not None:
                exc.close()
            if exc.code in (429, 503):
                retry = (exc.headers or {}).get('Retry-After', '')
                delay = max(30, int(retry)) if retry.isdigit() else 60
                _READY = time.monotonic() + min(delay, 600)
                raise SourceError('rate_limited') from None
            if 300 <= exc.code < 400:
                raise SourceError('redirect') from None
            raise SourceError('http_' + str(exc.code)) from None
        except (OSError, HTTPException):
            raise SourceError('network') from None


def _tool(args, data):
    # Parse from stdin; no filename or network text is interpolated into an option.
    if os.name == 'posix' and shutil.which('prlimit'):
        args = ['prlimit', '--as=1610612736', '--cpu=35', '--fsize='+str(MAX_TEXT+1), '--'] + args
    env = {k: os.environ[k] for k in ('PATH','SystemRoot','TEMP','TMP') if k in os.environ}
    env['LC_ALL'] = 'C'
    with tempfile.TemporaryFile() as output:
        try:
            proc = subprocess.run(args, input=data, stdout=output, stderr=subprocess.DEVNULL,
                                  timeout=40, env=env, check=False)
        except subprocess.TimeoutExpired:
            raise SourceError('parse_timeout') from None
        except FileNotFoundError:
            raise SourceError('missing_poppler') from None
        if proc.returncode:
            raise SourceError('parse_failed')
        output.seek(0)
        raw = output.read(MAX_TEXT + 1)
    if len(raw) > MAX_TEXT:
        raise SourceError('too_much_text')
    return raw.decode('utf-8', 'replace')


def _validate(pages, n, key, version):
    if not 1 <= n <= MAX_PAGES or len(pages) != n:
        raise SourceError('missing_pages')
    stamps = {(k, v.lower()) for k, v in _STAMP.findall(pages[0])}
    if not stamps:
        raise SourceError('unverified_version')
    if len(stamps) > 1:
        # Citations may include arXiv identifiers. Prefer the actual first-page stamp.
        stamped = {m.groups() for m in _STAMP.finditer(pages[0])
                   if re.match(r'\s*\[[A-Za-z0-9.-]+\]\s*\d{1,2}\s+[A-Za-z]{3}\s+\d{4}', pages[0][m.end():])}
        if len(stamped) != 1:
            raise SourceError('ambiguous_version')
        stamps = stamped
    found, actual = next(iter(stamps))
    if found != key or (version and actual != version):
        raise SourceError('version_mismatch')
    if sum(len(page) for page in pages) > MAX_TEXT:
        raise SourceError('too_much_text')
    for page in pages:
        if not page.strip():
            raise SourceError('missing_pages')
        if (sum(ch.isalpha() for ch in page) < 20 or page.count('\ufffd') > len(page) * 0.02
                or page.count('(cid:') > 12):
            raise SourceError('needs_ocr')
    if sum(len(page.split()) for page in pages) < 100:
        raise SourceError('needs_ocr')
    return actual


def _parse(data, key, version):
    if len(data) > MAX_BYTES:
        raise SourceError('too_large')
    if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:]:
        raise SourceError('truncated')
    if os.name == 'nt' and not shutil.which('pdftotext'):
        # The original Windows archive used PyMuPDF. CI always uses Poppler.
        try:
            import pymupdf
        except ImportError:
            raise SourceError('missing_poppler') from None
        with pymupdf.open(stream=data, filetype='pdf') as doc:
            n = len(doc)
            if not 1 <= n <= MAX_PAGES or doc.needs_pass or doc.is_repaired:
                raise SourceError('invalid_pdf')
            pages = [page.get_text('text') for page in doc]
        actual = _validate(pages, n, key, version)
    else:
        info = _tool(['pdfinfo', '-'], data)
        match = re.search(r'^Pages:\s*([0-9]+)\s*$', info, re.M)
        if not match or not 1 <= int(match[1]) <= MAX_PAGES or re.search('^Encrypted: +yes', info, re.M):
            raise SourceError('invalid_pdf')
        n = int(match[1])
        # Default reading order keeps columns of academic papers separate.
        # A physical layout pass would interleave the two columns line-by-line.
        for options in ([], ['-raw']):
            text = _tool(['pdftotext', *options, '-enc', 'UTF-8', '-eol', 'unix', '-', '-'], data)
            pages = text.split('\f')
            if pages[-1] == '':
                pages.pop()
            try:
                actual = _validate(pages, n, key, version)
                break
            except SourceError as exc:
                if options or exc.code == 'version_mismatch':
                    raise
    return {'version': actual, 'pages': pages, 'sha256': hashlib.sha256(data).hexdigest()}


def _fetch(row, directory):
    key, version = _identity(row)
    cache = Path(directory).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    # Bare HF identifiers must be resolved afresh; never infer v1 or relabel a cached version.
    if version:
        for stem in (key + version, key):
            path = cache / (stem + '.pdf')
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
                continue
            try:
                return _parse(path.read_bytes(), key, version)
            except SourceError as exc:
                if exc.code == 'missing_poppler':
                    raise
    host = 'export.arxiv.org' if os.getenv('CCN_READERS') else 'arxiv.org'
    url = 'https://' + host + '/pdf/' + key + version
    for attempt in range(2):
        try:
            data = _request(url)
            result = _parse(data, key, version)
            break
        except SourceError as exc:
            # The export archive sometimes redirects a version to its canonical PDF.
            # The destination is derived locally, never from a Location header.
            if not attempt and host == 'export.arxiv.org' and exc.code in ('redirect','http_404','http_502','http_504','network','timeout'):
                url = 'https://arxiv.org/pdf/' + key + version
                continue
            if attempt or exc.code not in ('network', 'timeout', 'rate_limited', 'truncated',
                                            'http_500', 'http_502', 'http_504', 'missing_pages',
                                            'needs_ocr', 'parse_failed', 'unverified_version'):
                raise
    path = cache / (key + result['version'] + '.pdf')
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        staged = Path(tmp) / 'source.pdf'
        staged.write_bytes(data)
        os.replace(staged, path)
    return result


def fetch(row, directory):
    """Return original version, all physical pages, and the PDF's SHA-256 digest."""
    try:
        return _fetch(row, directory)
    except SourceError:
        raise
    except Exception:
        raise SourceError('source_error') from None
