"""Version static CCN pages and their assets. The five data readers have their own protocol."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
CORE = DIST / 'business_insight/cloud_core'
AGENT = CORE / 'agent_orchestration'
ISSUES = CORE / 'local-content/monthly-digests'
RUNTIME = 'ccn-page.js'
MANIFEST = 'ccn-versions.json'
JS = (ROOT / 'content' / RUNTIME).read_text(encoding='utf-8')
TAG = re.compile(r'<script data-ccn-page="([^"]+)" data-ccn-version="([0-9a-f]{20})"[^>]*>.*?</script>', re.S)
ASSET = re.compile(r'''(<(?:link|script|a)\b[^<>]*?\s(?:href|src)=["'])([^"'<>]+\.(?:css|js|csv|json))(?:\?v=[a-f0-9]+)?(?=["'])''', re.I)
MODULE = re.compile(r'''((?:import\s+(?:\{[^}]*\}\s+from\s+)?|fetch\()["'])(\./[\w.-]+\.js|compression-lessons\.json)(?:\?v=[\w-]+)?(?=["'])''')


def key(data):
    return hashlib.sha256(data).hexdigest()[:20]


def stamp(name, text, inline=False):
    """Include the checker in standalone articles so file:// copies remain self-contained."""
    if not re.fullmatch(r'[\w.-]+\.html', name):
        raise ValueError(f'Invalid page name {name}')
    text = TAG.sub('', text)
    if '</title>' not in text:
        raise ValueError(f'Page needs a title: {name}')
    rev = key(JS.encode() + b'\0' + text.replace('\r\n', '\n').encode())
    tag = f'<script data-ccn-page="{name}" data-ccn-version="{rev}"'
    tag += f'>{JS}</script>' if inline else f' defer src="{RUNTIME}?v={key(JS.encode())}"></script>'
    return text.replace('</title>', '</title>' + tag, 1)


def manifest(pages):
    versions = {}
    for name, text in pages.items():
        match = TAG.search(text)
        if not match or match[1] != name or len(TAG.findall(text)) != 1:
            raise ValueError(f'Expected one update check in {name}')
        versions[name] = match[2]
    return json.dumps({'schema':'ccn.pages.v1', 'pages':versions}, sort_keys=True, indent=2) + '\n'


def versioned(match, base):
    raw = match[2]
    parsed = urlsplit(raw)
    if parsed.scheme or parsed.netloc:
        return match[0]
    path = unquote(parsed.path)
    asset = ((DIST / path[1:]) if path.startswith('/') else (base / path)).resolve()
    if not asset.is_relative_to(DIST) or not asset.is_file():
        raise ValueError(f'Missing local asset {asset}')
    return match[1] + raw + '?v=' + key(asset.read_bytes().replace(b'\r\n', b'\n'))[:12]


def write(path, content, verify):
    expected = content.encode()
    if path.exists() and path.read_bytes() == expected:
        return
    if verify:
        raise ValueError(f'Stale page or manifest: {path.relative_to(DIST)}')
    path.write_bytes(expected)


def finish(verify=False):
    # Work from leaves up so a change in a lesson or an imported module
    # invalidates its parent script and finally the referencing HTML.
    infra = DIST / 'ai-infra'
    for name in ('lri-motion-scene.js', 'foundation-player.js', 'compression-lessons.js'):
        path = infra / name
        text = path.read_bytes().decode()
        write(path, MODULE.sub(lambda m: versioned(m, infra), text), verify)

    groups = {}
    readers = 0
    for path in sorted(DIST.rglob('*.html')):
        folder = path.parent
        text = path.read_bytes().decode()
        if folder == CORE and '<script src="local-content-adapter.js?' in text:
            if TAG.search(text):
                raise ValueError(f'Duplicate check on {path}')
            readers += 1
            continue
        # The Agent preview is allowlisted byte for byte, and both monthly
        # exports must match their independent renderers and reader fingerprint.
        owned = folder in (AGENT, ISSUES)
        if not owned:
            text = ASSET.sub(lambda m: versioned(m, folder), TAG.sub('', text))
        text = stamp(path.name, text, inline=folder == ISSUES)
        write(path, text, verify or owned)
        groups.setdefault(folder, {})[path.name] = text
    for folder, pages in groups.items():
        if folder != ISSUES:
            write(folder / RUNTIME, JS, verify or folder == AGENT)
        write(folder / MANIFEST, manifest(pages), verify or folder in (AGENT, ISSUES))
    if readers != 5:
        raise ValueError(f'Expected 5 original readers, found {readers}')
    print(f'Freshness: {sum(map(len,groups.values()))} static pages in {len(groups)} directories + {readers} data readers')


if __name__ == '__main__':
    finish(verify=True)
