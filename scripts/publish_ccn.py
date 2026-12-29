"""Ship checked static artifacts to CCN and Agent. Run only in the main release job."""
import argparse
import gzip
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

REPO = 'c1917797-bit/CCN-insight'
ORIGINS = {'ccn': 'https://ccn-insight-four.sunshinepmy.chatgpt.site',
           'agent': 'https://cloud-core-agent-scheduling-preview.sunshinepmy.chatgpt.site'}
AGENT = 'business_insight/cloud_core/agent_orchestration/'
TEXT = {'.css', '.js', '.json', '.csv', '.md', '.html', '.txt', '.svg'}
STATIC = TEXT | {'.jpg', '.jpeg', '.png', '.pdf', '.pptx', '.webp'}
TARGET, LIMIT = 7 * 1024**2, 20 * 1024**2


class ReleaseError(Exception):
    pass


def encode(value):
    return json.dumps(value, separators=(',', ':'), sort_keys=True).encode()


def pack(root, site, sha, run, attempt):
    """Separate mutable pages/data from media; identical downloads share a byte range."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ReleaseError('Expected an artifact directory')
    groups = {}
    for path in sorted(root.rglob('*')):
        name = path.relative_to(root).as_posix()
        if path.is_symlink() or not re.fullmatch(r'[\w-][\w.-]*(/[\w-][\w.-]*)*', name, re.ASCII):
            raise ReleaseError(f'Unsupported artifact path: {name!r}')
        if path.is_dir():
            continue
        if not path.is_file() or path.suffix not in STATIC or not path.stat().st_size:
            raise ReleaseError(f'Unsupported static file: {name!r}')
        # A lesson edit should not cause the PDFs or the JSON corpus to be re-uploaded.
        group = path.suffix
        if group == '.json' and '/shards/' in name:
            group += '/shards'
        groups.setdefault(group, []).append((name, path))

    files, chunks = {}, {}

    def flush(blob, ranges):
        if not ranges:
            return
        key = hashlib.sha256(blob).hexdigest()
        chunks[key] = bytes(blob)
        for name, entry in ranges.items():
            files[name] = [key, *entry]

    for items in groups.values():
        blob, ranges, known = bytearray(), {}, {}
        for name, path in items:
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest in known:
                original = known[digest]
                if original in ranges:
                    ranges[name] = ranges[original]
                else:
                    files[name] = files[original]
                continue
            known[digest] = name
            kind = 'raw'
            if path.suffix in TEXT:
                data = gzip.compress(data, compresslevel=6, mtime=0)
                kind = 'gzip'
            if len(data) > LIMIT:
                raise ReleaseError(f'File exceeds the upload limit: {name}')
            if len(blob) + len(data) > TARGET:
                flush(blob, ranges)
                blob, ranges = bytearray(), {}
            ranges[name] = [len(blob), len(data), kind, digest]
            blob.extend(data)
        flush(blob, ranges)

    prefix = AGENT if site == 'agent' else ''
    required = {'index.html', prefix + 'index.html', prefix + 'ccn-versions.json', prefix + 'ccn-page.js'}
    if not required.issubset(files) or not 1 <= len(chunks) <= 120:
        raise ReleaseError(f'{site}: incomplete entry files or invalid pack count')
    manifest = dict(schema=1, site=site, sha=sha, run=run, attempt=attempt, files=files,
                    packs={key: len(raw) for key, raw in chunks.items()})
    return manifest, chunks


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


HTTP = build_opener(NoRedirect())


def request(url, headers=None, body=None, *, decode=True, revision=None):
    """Never include response text, credentials, or signed URLs in logs."""
    req = Request(url, data=body, headers={'User-Agent': 'CCN-release/1', **(headers or {})})
    for retry in range(5):
        try:
            with HTTP.open(req, timeout=90) as response:
                if revision and response.headers.get('X-CCN-Revision') != revision:
                    raise ValueError('Stale publication')
                raw = response.read()
                if response.headers.get('Content-Encoding', '').lower() == 'gzip':
                    raw = gzip.decompress(raw)
                return json.loads(raw) if decode else raw
        except HTTPError as exc:
            code = exc.code
            exc.close()
            if code not in (408, 425, 429) and code < 500:
                break
        except (URLError, OSError, http.client.HTTPException, ValueError):
            code = 'unavailable or invalid response'
        if retry < 4:
            time.sleep(2**retry)
    parsed = urlsplit(url)
    step = parsed.path.split('/')[2] if parsed.path.startswith('/__ccn/') else ''
    raise ReleaseError(f'{req.get_method()} {parsed.hostname} {step}: {code}')


def latest(sha):
    headers = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json'}
    current = request(f'https://api.github.com/repos/{REPO}/git/ref/heads/main', headers)
    tip = current['object']['sha']
    if not re.fullmatch('[a-f0-9]{40}', tip):
        raise ReleaseError('Invalid main revision')
    if tip != sha:
        print(f'Superseded by main {tip}, skipping publication.')
        return False
    return True


class Publisher:
    def __init__(self, manifest, chunks):
        self.manifest, self.chunks = manifest, chunks
        self.site = manifest['site']
        self.origin = ORIGINS[self.site]
        self.token = None
        self.expires = 0

    def identity(self):
        if not self.token or time.monotonic() >= self.expires:
            base = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']
            issuer = urlsplit(base)
            if issuer.scheme != 'https' or not (issuer.hostname or '').endswith('.actions.githubusercontent.com'):
                raise ReleaseError('Invalid GitHub Actions identity service')
            url = base + ('&' if issuer.query else '?') + urlencode({'audience': self.origin})
            headers = {'Authorization': 'Bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']}
            self.token = request(url, headers)['value']
            self.expires = time.monotonic() + 180
        return self.token

    def post(self, operation, value):
        binary = isinstance(value, bytes)
        headers = {'x-ccn-identity': self.identity(),
                   'Content-Type': 'application/octet-stream' if binary else 'application/json'}
        result = request(self.origin + '/__ccn/' + operation, headers, value if binary else encode(value))
        if operation != 'plan' and result.get('ok') is not True:
            raise ReleaseError(f'{self.site}: {operation} failed')
        return result

    def prepare(self):
        missing = self.post('plan', {'packs': self.manifest['packs']})['missing']
        if not isinstance(missing, list) or not set(missing).issubset(self.chunks):
            raise ReleaseError('Invalid upload plan')
        print(f'{self.site}: {len(self.manifest["files"])} files, uploading {len(missing)}/{len(self.chunks)} packs', flush=True)
        for key in dict.fromkeys(missing):
            self.post('pack/' + key, self.chunks[key])
        self.post('prepare', self.manifest)

    def verify(self):
        prefix = AGENT if self.site == 'agent' else ''
        for trial in range(5):
            query = '?check=' + str(time.time_ns())
            state = request(self.origin + '/__ccn/status' + query)
            if state.get('ready') is True and all(state.get(k) == self.manifest[k] for k in ('site','sha','run','attempt')):
                base = self.origin + '/' + prefix
                # The edge can append a script to HTML. Check the exact release bytes of
                # the JSON manifest, then match the page's release header and version.
                version_file = 'ccn-versions.json'
                raw = request(base + version_file + query, decode=False, revision=self.manifest['sha'])
                versions = json.loads(raw)
                page = request(base + query, decode=False, revision=self.manifest['sha'])
                marker = versions['pages']['index.html']
                if (versions.get('schema') == 'ccn.pages.v1'
                        and f'data-ccn-version="{marker}"'.encode() in page
                        and hashlib.sha256(raw).hexdigest() == self.manifest['files'][prefix+version_file][-1]):
                    print(f'{self.site}: live {self.manifest["sha"]} at {self.origin}')
                    return
            if trial < 4:
                time.sleep(2**trial)
        raise ReleaseError(f'{self.site}: live status or page verification failed')


def publish(sites, sha):
    for site in sites:
        site.prepare()
    if not latest(sha):
        return False
    for site in sites:
        site.post('activate', site.manifest)
    for site in sites:
        site.verify()
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ccn', type=Path)
    parser.add_argument('agent', type=Path)
    args = parser.parse_args()
    env = os.environ
    if (env['GITHUB_REPOSITORY'] != REPO or env['GITHUB_REF'] != 'refs/heads/main'
            or env['GITHUB_EVENT_NAME'] not in ('push', 'workflow_dispatch')):
        raise ReleaseError('Only releases from the project main branch are allowed')
    sha = env['GITHUB_SHA']
    if not re.fullmatch('[a-f0-9]{40}', sha):
        raise ReleaseError('Invalid workflow SHA')
    if latest(sha):
        sites = [Publisher(*pack(getattr(args, site), site, sha, int(env['GITHUB_RUN_ID']),
                                 int(env['GITHUB_RUN_ATTEMPT']))) for site in ORIGINS]
        if publish(sites, sha) and env.get('GITHUB_OUTPUT'):
            with open(env['GITHUB_OUTPUT'], 'a', encoding='utf8') as output:
                output.write('live=true\n')


if __name__ == '__main__':
    try:
        main()
    except (ReleaseError, KeyError, TypeError, ValueError, OSError) as exc:
        print('::error::' + (str(exc) if isinstance(exc, ReleaseError) else 'Invalid release inputs or service response'))
        sys.exit(1)
