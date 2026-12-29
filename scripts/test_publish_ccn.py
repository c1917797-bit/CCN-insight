"""Local-only release tests. Never call GitHub or production from this file."""
from pathlib import Path
import gzip
import hashlib
import io
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

if __package__:
    from . import publish_ccn as pub
else:
    import publish_ccn as pub


SHA = 'a' * 40


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ('index.html', 'ccn-page.js', 'ccn-versions.json', 'a.pdf', 'b.pdf'):
            (self.root / name).write_bytes(b'example' if name.endswith('.pdf') else name.encode())

    def test_roundtrip_and_reuse(self):
        first, packs = pub.pack(self.root, 'ccn', SHA, 42, 1)
        self.assertEqual(first['files']['a.pdf'], first['files']['b.pdf'])
        for name, (digest, offset, length, kind, expected) in first['files'].items():
            self.assertEqual(hashlib.sha256(packs[digest]).hexdigest(), digest)
            raw = packs[digest][offset:offset+length]
            data = gzip.decompress(raw) if kind == 'gzip' else raw
            self.assertEqual(data, (self.root / name).read_bytes())
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected)
        (self.root / 'index.html').write_bytes(b'new')
        second, _ = pub.pack(self.root, 'ccn', SHA, 42, 2)
        self.assertEqual(len(set(first['packs']) - set(second['packs'])), 1)

    def test_artifact_limits(self):
        for name in ('.env.js', 'script.py', 'unsafe config.html'):
            path = self.root / name
            path.write_bytes(b'bad')
            with self.assertRaises(pub.ReleaseError):
                pub.pack(self.root, 'ccn', SHA, 42, 1)
            path.unlink()
        with patch.object(pub, 'LIMIT', 2), self.assertRaises(pub.ReleaseError):
            pub.pack(self.root, 'ccn', SHA, 42, 1)

    def test_reject_links(self):
        with patch.object(Path, 'is_symlink', lambda p: p.name == 'ccn-page.js'):
            with self.assertRaises(pub.ReleaseError):
                pub.pack(self.root, 'ccn', SHA, 42, 1)

    @patch.object(pub, 'latest', return_value=False)
    def test_no_activation_for_old_or_unprepared_releases(self, latest):
        a, b = Mock(), Mock()
        self.assertFalse(pub.publish([a,b], SHA))
        latest.assert_called_once_with(SHA)
        for site in [a,b]:
            site.prepare.assert_called_once()
            site.post.assert_not_called()
        latest.return_value = True
        b.prepare.side_effect = pub.ReleaseError('upload failed')
        with self.assertRaises(pub.ReleaseError):
            pub.publish([a,b], SHA)
        a.post.assert_not_called()
        b.prepare.side_effect = None
        self.assertTrue(pub.publish([a,b], SHA))
        for site in (a, b):
            site.post.assert_called_once_with('activate', site.manifest)
            site.verify.assert_called_once()

    @patch.object(pub, 'request')
    @patch.object(pub.time, 'sleep')
    def test_verify_served_page_and_exact_manifest(self, sleep, request):
        state = dict(sha=SHA, site='ccn', run=42, attempt=1, ready=True)
        raw = pub.encode(dict(schema='ccn.pages.v1', pages={'index.html': 'v2'}))
        page = b'<script data-ccn-version="v2"></script><script>edge()</script>'
        files = {'ccn-versions.json': [hashlib.sha256(raw).hexdigest()]}
        server = pub.Publisher(dict(state, files=files), {})
        request.side_effect = [state, raw, page]
        server.verify()
        self.assertEqual(request.call_args.kwargs['revision'], SHA)
        for bad in ([state, raw, b'old'], [state, raw + b' ', page], [dict(state, run=41)]):
            request.side_effect = bad * 5
            with self.assertRaises(pub.ReleaseError):
                server.verify()

    @patch.object(pub, 'request')
    def test_token_scoping_and_rotation(self, request):
        server = pub.Publisher({'site': 'agent'}, {})
        env = {'ACTIONS_ID_TOKEN_REQUEST_URL': 'https://pipelines.actions.githubusercontent.com/token?job=123',
               'ACTIONS_ID_TOKEN_REQUEST_TOKEN': 'runner-only'}
        request.side_effect = [{'value':'token1'}, {'ok':True}, {'ok':True}, {'value':'token2'}, {'ok':True}]
        with patch.dict(os.environ, env, clear=True), patch.object(pub.time,'monotonic') as clock:
            clock.return_value = 10
            server.post('prepare', {})
            server.post('prepare', {})
            clock.return_value = 191
            server.post('prepare', {})
        calls = request.call_args_list
        self.assertIn('audience=https%3A%2F%2Fcloud-core-agent', calls[0].args[0])
        for i in [1,2,4]:
            self.assertEqual(calls[i].args[0], pub.ORIGINS['agent'] + '/__ccn/prepare')
            self.assertNotIn('Authorization', calls[i].args[1])
            self.assertEqual(calls[i].args[1]['x-ccn-identity'], 'token2' if i == 4 else 'token1')

    def test_never_echo_error_or_follow_redirect(self):
        url = 'https://example.invalid/?sensitive'
        error = HTTPError(url, 302, 'sensitive', {}, io.BytesIO(b'sensitive'))
        with patch.object(pub.HTTP,'open',side_effect=error) as call:
            with self.assertRaises(pub.ReleaseError) as result:
                pub.request(url, {'x-ccn-identity':'sensitive'})
            self.assertNotIn('sensitive', str(result.exception))
            call.assert_called_once()
        self.assertIsNone(pub.NoRedirect().redirect_request())


if __name__ == '__main__':
    unittest.main()
