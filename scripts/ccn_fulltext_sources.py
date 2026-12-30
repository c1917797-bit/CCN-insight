"""Read a complete, version-verified arXiv PDF into page-indexed text.

Cache PDFs only in the caller's private working directory, never in the published
dataset. Only high-confidence OCR can fill a damaged page. Its provenance must
remain visible to downstream evidence checks.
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
MAX_OCR_PAGES = 3
MAX_OCR_DIMENSION = 2200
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
    if not 0 <= lane < width <= 16:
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


def _tool(args, data, *, binary=False, limit=MAX_TEXT, timeout=40):
    # Parse from stdin; no filename or network text is interpolated into an option.
    if os.name == 'posix' and shutil.which('prlimit'):
        args = ['prlimit', '--as=1610612736', '--cpu='+str(min(timeout,35)), '--fsize='+str(limit+1), '--'] + args
    env = {k: os.environ[k] for k in ('PATH','SystemRoot','TEMP','TMP') if k in os.environ}
    env['LC_ALL'] = 'C'
    env['OMP_THREAD_LIMIT'] = '1'
    with tempfile.TemporaryFile() as output:
        try:
            proc = subprocess.run(args, input=data, stdout=output, stderr=subprocess.DEVNULL,
                                  timeout=timeout, env=env, check=False)
        except subprocess.TimeoutExpired:
            raise SourceError('parse_timeout') from None
        except FileNotFoundError:
            raise SourceError('missing_poppler') from None
        if proc.returncode:
            raise SourceError('parse_failed')
        output.seek(0)
        raw = output.read(limit + 1)
    if len(raw) > limit:
        raise SourceError('too_much_text')
    return raw if binary else raw.decode('utf-8', 'replace')


def _damaged(page):
    return (sum(ch.isalpha() for ch in page) < 20 or page.count('\ufffd') > len(page) * 0.02
            or page.count('(cid:') > 12)


def _ocr_text(tsv):
    """Keep reading order and reject a weak page as a whole; never cherry-pick words."""
    lines, scores = {}, []
    for raw in tsv.splitlines():
        if not raw.startswith('5\t'):  # Tesseract level 5 is a word, not a layout region.
            continue
        fields = raw.split('\t', 11)
        if len(fields) != 12 or fields[1] != '1' or not fields[11].strip():
            raise SourceError('needs_ocr')
        try:
            confidence = float(fields[10])
        except ValueError:
            raise SourceError('needs_ocr') from None
        if not 0 <= confidence <= 100:
            raise SourceError('needs_ocr')
        scores.append(confidence)
        lines.setdefault(tuple(fields[2:5]), []).append(fields[11].strip())
    if (len(scores) < 12 or sum(scores) < 86 * len(scores) or
            sum(s >= 75 for s in scores) < 0.85 * len(scores)):
        raise SourceError('needs_ocr')
    text = '\n'.join(' '.join(words) for words in lines.values())
    if sum(c.isalpha() for c in text) < 60 or '\ufffd' in text or _damaged(text):
        raise SourceError('needs_ocr')
    return text


def _repair(data, pages, n, key, version, failure):
    """Only invoked after native extraction. Never use OCR to establish PDF identity."""
    if (os.getenv('CCN_OCR') != '1' or failure.code not in ('missing_pages', 'needs_ocr')
            or len(pages) != n or not 1 <= n <= MAX_PAGES):
        raise failure
    missing = [i for i, text in enumerate(pages, 1) if _damaged(text)]
    if not missing or 1 in missing or len(missing) > MAX_OCR_PAGES:
        raise SourceError('needs_ocr')
    # A physical page must exist. Render only that page, never the entire PDF.
    # No image or OCR text is written to the source cache.
    restored = list(pages)
    for i in missing:
        try:
            image = _tool(['pdftoppm', '-f', str(i), '-l', str(i), '-singlefile',
                           '-scale-to', str(MAX_OCR_DIMENSION), '-gray', '-'],
                          data, binary=True, limit=MAX_OCR_DIMENSION ** 2 + 256, timeout=8)
            if not image.startswith(b'P5\n'):
                raise SourceError('needs_ocr')
            words = _tool(['tesseract', 'stdin', 'stdout', '-l', 'eng', '--psm', '3', 'tsv'],
                          image, limit=1024 * 1024, timeout=12)
        except (OSError, SourceError):
            raise SourceError('needs_ocr') from None
        restored[i-1] = _ocr_text(words)
    return _validate(restored, n, key, version), restored, missing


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
        if _damaged(page):
            raise SourceError('needs_ocr')
    if sum(len(page.split()) for page in pages) < 100:
        raise SourceError('needs_ocr')
    return actual


def _parse(data, key, version):
    if len(data) > MAX_BYTES:
        raise SourceError('too_large')
    if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:]:
        raise SourceError('truncated')
    ocr_pages = []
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
        try:
            actual = _validate(pages, n, key, version)
        except SourceError as exc:
            actual, pages, ocr_pages = _repair(data, pages, n, key, version, exc)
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
                if exc.code == 'version_mismatch':
                    raise
                if options:
                    actual, pages, ocr_pages = _repair(data, pages, n, key, version, exc)
    return {'version': actual, 'pages': pages, 'sha256': hashlib.sha256(data).hexdigest(),
            'ocr_pages': ocr_pages}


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
            if (os.getenv('CCN_READERS') or os.getenv('CCN_OCR') == '1') and exc.code in (
                    'rate_limited', 'missing_pages', 'needs_ocr', 'parse_failed', 'unverified_version'):
                # The cloud queue owns backoff. A repeat fetch cannot fix the same PDF's text.
                raise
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
