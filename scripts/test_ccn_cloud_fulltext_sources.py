"""Network-free tests for the arXiv transport, page boundaries and revision checks."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

if __package__:
    from . import ccn_fulltext_sources as fs
else:
    import ccn_fulltext_sources as fs


ROW = {'id': '2612.11111', 'kind': 'paper', 'version': 'v2'}
PDF = b'%PDF-1.6\nplaceholder\n%%EOF\n'
INFO = 'Pages:          2\nEncrypted:     no\n'
TEXT = 'arXiv:2612.11111v2 [cs.CL] 15 Dec 2026\n' + 'Long text here. ' * 60 + '\f' + 'The appendix. ' * 50 + '\f'
URL = 'https://arxiv.org/pdf/2612.11111v2'


class Sources(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        for obj, key, value in [(fs.shutil, 'which', MagicMock(return_value='/bin/pdftotext')),
                                (fs.time, 'sleep', MagicMock()), (fs, '_READY', 0.0),
                                (fs, 'build_opener', MagicMock())]:
            context = patch.object(obj, key, value)
            context.start()
            self.addCleanup(context.stop)
        self.opener = fs.build_opener.return_value
        self.response = self.opener.open.return_value.__enter__.return_value
        self.response.geturl.return_value = URL
        self.response.status = 200
        self.response.headers = {}
        self.response.read.side_effect = [PDF, b'']

    def fails(self, code, fn, *args):
        with self.assertRaises(fs.SourceError) as raised:
            fn(*args)
        self.assertEqual(raised.exception.code, code)

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT, INFO, TEXT])
    def test_exact_cache_and_order(self, tool):
        result = fs.fetch(ROW, self.root)
        self.assertEqual(tool.call_args.args[0], ['pdftotext','-enc','UTF-8','-eol','unix','-','-'])
        self.assertEqual(result['version'], 'v2')
        self.assertEqual(result['pages'], TEXT.split('\f')[:-1])
        self.assertEqual(result['sha256'], hashlib.sha256(PDF).hexdigest())
        self.assertEqual(result, fs.fetch(ROW, self.root))
        self.opener.open.assert_called_once()
        self.assertEqual(self.opener.open.call_args.args[0].full_url, URL)
        self.assertEqual((self.root / '2612.11111v2.pdf').read_bytes(), PDF)

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT])
    def test_resolve_bare_id_from_pdf(self, tool):
        self.response.geturl.return_value = URL[:-2]
        row = dict(ROW, version='', url='https://arxiv.org/abs/2612.11111')
        self.assertEqual(fs.fetch(row, self.root)['version'], 'v2')
        self.assertFalse((self.root/'2612.11111.pdf').exists())

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT.replace('v2', 'v3')])
    def test_no_latest_substitution(self, tool):
        self.fails('version_mismatch', fs.fetch, ROW, self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        self.opener.open.assert_called_once()

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT.split('\f')[0], TEXT])
    def test_retry_extraction_before_accepting_incomplete_text(self, tool):
        self.assertEqual(len(fs.fetch(ROW, self.root)['pages']), 2)
        self.assertEqual(tool.call_args.args[0][1], '-raw')

    def test_unreadable_or_wrong_version(self):
        first, second, _ = TEXT.split('\f')
        for pages, why in [([first], 'missing_pages'), ([first, ''], 'missing_pages'),
                           ([first, '2'], 'needs_ocr'), ([first, '\ufffd'*90], 'needs_ocr'),
                           ([second, first], 'unverified_version'),
                           ([first.replace('11111', '22222'), second], 'version_mismatch')]:
            self.fails(why, fs._validate, pages, 2, ROW['id'], 'v2')

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT.replace('The appendix.', ' '),
                                          TEXT.replace('The appendix.', ' ')] * 2)
    def test_missing_page_retried_but_never_cached(self, tool):
        self.response.read.side_effect = [PDF, b'', PDF, b'']
        self.fails('missing_pages', fs.fetch, ROW, self.root)
        self.assertEqual(self.opener.open.call_count, 2)
        self.assertFalse(list(self.root.iterdir()))

    def test_only_canonical_requests(self):
        for row in [dict(ROW, kind='news'), dict(ROW, id='../2612.11111'),
                    dict(ROW, version='v2 --help'), dict(ROW, version='v0')]:
            self.fails('bad_id', fs.fetch, row, self.root)
        self.fails('bad_url', fs.fetch, dict(ROW, url='https://attacker.example/file'), self.root)
        self.opener.open.assert_not_called()
        self.assertIsNone(fs._NoRedirect().redirect_request())
        self.response.geturl.return_value = URL.replace('arxiv.org', 'arxiv.org.example')
        self.fails('unexpected_response', fs.fetch, ROW, self.root)

    def test_reject_oversized_and_truncated_files(self):
        self.response.headers = {'Content-Length': str(fs.MAX_BYTES + 1)}
        self.fails('too_large', fs.fetch, ROW, self.root)
        self.response.read.assert_not_called()
        self.fails('truncated', fs._parse, PDF[:-7], ROW['id'], 'v2')
        with patch.object(fs, '_tool', return_value='Pages: 401\n'):
            self.fails('invalid_pdf', fs._parse, PDF, ROW['id'], 'v2')

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT])
    def test_quota_backoff(self, tool):
        self.opener.open.side_effect = [HTTPError(URL, 429, 'quota', {'Retry-After':'45'}, None),
                                        self.opener.open.return_value]
        self.assertEqual(fs.fetch(ROW, self.root)['version'], 'v2')
        self.assertGreater(fs.time.sleep.call_args.args[0], 44)

    @patch.object(fs.time, 'monotonic', new=lambda: 10.0)
    @patch.object(fs, '_tool', side_effect=[INFO, TEXT])
    def test_quiet_interval_and_transient_error(self, tool):
        self.opener.open.side_effect = [HTTPError(URL, 503, 'busy', {}, None),
                                        self.opener.open.return_value]
        fs.fetch(ROW, self.root)
        self.assertGreater(fs.time.sleep.call_args.args[0], 59)
        self.assertAlmostEqual(fs._READY - fs.time.monotonic(), 3.2)

    @patch.object(fs, '_tool', side_effect=[INFO, TEXT, INFO, TEXT.replace('v2', 'v3')])
    def test_mismatched_legacy_cache_forces_fresh_pinned_download(self, tool):
        (self.root / (ROW['id']+'.pdf')).write_bytes(PDF)
        self.response.geturl.return_value = URL[:-2] + 'v3'
        self.assertEqual(fs.fetch(dict(ROW, version='v3'), self.root)['version'], 'v3')
        self.assertEqual(self.opener.open.call_args.args[0].full_url, URL[:-2]+'v3')

    def test_unexpected_error_is_sanitized(self):
        self.opener.open.side_effect = RuntimeError('private exception details')
        self.fails('source_error', fs.fetch, ROW, self.root)


if __name__ == '__main__':
    unittest.main()
