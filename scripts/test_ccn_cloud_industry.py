"""Offline contract checks for month-bound release and RSS discovery."""
import json
import os
import unittest
from unittest.mock import patch, MagicMock
from urllib.parse import urlsplit

if __package__:
    from . import ccn_cloud_industry as ci
else:
    import ccn_cloud_industry as ci


WINDOW = ('2026-12-01', '2026-12-31')
REPO = 'vllm-project/vllm'
FEED = ci.FEEDS['vLLM Blog']


def release(tag, published='2026-12-02T10:00:00Z', **kwargs):
    return {'tag_name': tag, 'published_at': published,
            'html_url': 'https://github.com/' + REPO + '/releases/tag/' + tag,
            'body': '<b>FP8</b><script>do not include</script>', **kwargs}


class IndustrySources(unittest.TestCase):
    def test_registered_agent_and_compression_feeds(self):
        names = ci._projects()
        self.assertIn('vllm-project/vllm-ascend', names)
        self.assertIn('langchain-ai/langgraph', names)
        self.assertIn('NVIDIA/TensorRT-LLM', names)
        self.assertEqual(len(names), len(set(n.lower() for n in names)))
        self.assertFalse(any('trending/' in n for n in names))

    @patch.object(ci.time, 'sleep')
    @patch.object(ci, 'PAGE_SIZE', 3)
    @patch.object(ci, '_get')
    def test_release_status_date_boundary_pagination_and_duplicate(self, get, sleep):
        rc = release('v1rc1', '2027-01-01T04:30:00+05:00', prerelease=True)
        other = release('v2')
        other['html_url'] = 'https://github.com/fake/repo/releases/tag/v2'
        get.side_effect = [json.dumps([rc, release('draft', draft=True), other]),
                           json.dumps([rc, release('v1'), release('old', '2026-11-30T23:59:59Z')]),
                           '[]']
        (rows, check), limited = ci._releases(REPO, *WINDOW, False)
        self.assertFalse(limited)
        self.assertEqual(get.call_count, 3)
        self.assertEqual(check['count'], 2)
        self.assertEqual(check['status'], 'partial')
        self.assertEqual(len(rows), 2)
        item = rows[rc['html_url']]
        self.assertEqual(item['date'], '2026-12-31')
        self.assertIn('预发布', item['title'])
        self.assertEqual(item['abstract'], 'FP8')
        self.assertTrue(all(x['event'] == 'release' for x in rows.values()))

    @patch.object(ci.time, 'sleep')
    @patch.object(ci, 'PAGE_SIZE', 1)
    @patch.object(ci, '_get')
    def test_partial_run_keeps_valid_rows_and_stops_at_rate_limit(self, get, sleep):
        get.side_effect = [json.dumps([release('v2')]), ci._RateLimit()]
        (rows, check), limited = ci._releases(REPO, *WINDOW, False)
        self.assertTrue(limited)
        self.assertEqual(check['status'], 'partial')
        self.assertEqual(len(rows), 1)
        (_, later), _ = ci._releases(REPO, *WINDOW, limited)
        self.assertEqual(later['status'], 'failed')
        self.assertEqual(get.call_count, 2)

    @patch.object(ci, '_get')
    def test_feed_publication_only_same_domain_and_partial_coverage(self, get):
        get.return_value = b"""<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>KV</title><link rel="alternate" href="/blog/post?utm_source=x"/>
            <published>2026-12-12T00:00:00Z</published></entry>
          <entry><title>KV</title><link href="/blog/post#discussion"/>
            <published>2026-12-12T00:00:00Z</published></entry>
          <entry><title>Old</title><link href="/blog/old"/><updated>2026-12-13T00:00:00Z</updated></entry>
          <entry><title>Other</title><link href="https://vllm.ai@attacker.example/post"/>
            <published>2026-12-14T00:00:00Z</published></entry></feed>"""
        rows, check = ci._blog('vLLM Blog', FEED, *WINDOW)
        self.assertEqual(list(rows), ['https://vllm.ai/blog/post'])
        self.assertEqual(check['status'], 'partial')
        self.assertEqual(len(rows), 1)
        self.assertEqual(next(iter(rows.values()))['kind'], 'news')

    @patch.object(ci, '_get')
    def test_rss_dates_and_malformed_feed(self, get):
        get.return_value = b"""<rss><channel><item><title>A</title><link>https://vllm.ai/blog/a</link>
          <pubDate>Mon, 30 Nov 2026 21:00:00 -0700</pubDate></item></channel></rss>"""
        rows, check = ci._blog('vLLM Blog', FEED, *WINDOW)
        self.assertEqual(next(iter(rows.values()))['date'], '2026-12-01')
        self.assertEqual(check['status'], 'ok')
        for payload in [b'<bad', b'<!DOCTYPE rss><rss/>', b'<rss/>']:
            get.return_value = payload
            rows, check = ci._blog('vLLM Blog', FEED, *WINDOW)
            self.assertEqual(rows, {})
            self.assertEqual(check['status'], 'failed')

    @patch.dict(os.environ, {'GITHUB_TOKEN': 'not-a-real-credential'})
    @patch.object(ci.urllib.request, 'build_opener')
    def test_auth_is_not_sent_to_feeds_or_redirects(self, build):
        opener = MagicMock()
        build.return_value = opener
        opener.open.return_value.__enter__.return_value.read.return_value = b'[]'
        ci._get('https://api.github.com/repos/vllm-project/vllm/releases')
        ci._get(FEED)
        first, second = [call.args[0] for call in opener.open.call_args_list]
        self.assertEqual(urlsplit(first.full_url).hostname, 'api.github.com')
        self.assertTrue(first.has_header('Authorization'))
        self.assertFalse(second.has_header('Authorization'))
        self.assertIsNone(build.call_args.args[0].redirect_request())
        with self.assertRaises(ValueError):
            ci._get('https://api.github.com.example/releases')
        with self.assertRaises(ValueError):
            ci._get('http://api.github.com/releases')


if __name__ == '__main__':
    unittest.main()
