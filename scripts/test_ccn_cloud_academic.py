"""Network-free regressions for monthly academic discovery."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

if __package__:
    from . import ccn_cloud_academic as academic
else:
    import ccn_cloud_academic as academic


def feed(*entries, total=None, offset=0):
    papers = ''.join(
        f'<entry><id>http://arxiv.org/abs/{identifier}</id><title>Efficient   Attention</title>'
        f'<published>{first}T00:00:00Z</published><updated>{last}T02:00:00Z</updated>'
        '<summary>Test summary.</summary></entry>' for identifier, first, last in entries)
    n = len(entries) if total is None else total
    return (f'<feed xmlns="http://www.w3.org/2005/Atom"><totalResults>{n}</totalResults>'
            f'<startIndex>{offset}</startIndex>{papers}</feed>').encode()


def daily(*entries):
    return json.dumps([dict(paper=dict(id=key, title='Example', summary='Summary',
                                       publishedAt=stamp, submittedOnDailyAt='2026-12-29'))
                       for key, stamp in entries]).encode()


class AcademicDiscovery(unittest.TestCase):
    def collect(self, *pages, start='2026-12-28', end='2026-12-29'):
        with patch.object(academic._Fetch, '__call__', side_effect=pages) as fetch:
            data = academic.collect('2026-12', start, end)
            self.urls = [call.args[0] for call in fetch.call_args_list]
        return data

    def test_calendar_filter_paging_revisions_and_duplicates(self):
        data = self.collect(
            feed(('2612.00101v2', '2026-12-28', '2026-12-29'), total=2),
            feed(('2612.00102v1', '2026-12-28', '2026-12-28'), total=2, offset=1),
            feed(('2611.00202v3', '2026-11-11', '2026-12-29'),
                 ('2611.00303v2', '2026-11-12', '2026-12-27'), total=25000),
            daily(('2612.00101', '2026-12-28'), ('2612.00001', '2026-12-17')),
            daily(('2612.00106', '2026-12-29T00:45:00+02:00')))
        query = [parse_qs(urlsplit(url).query) for url in self.urls]
        self.assertIn('submittedDate:[202612280000 TO 202612292359]', query[0]['search_query'][0])
        self.assertEqual(query[1]['start'], ['1'])
        self.assertEqual(query[2]['sortBy'], ['lastUpdatedDate'])
        self.assertEqual(query[3]['date'], ['2026-12-29'])
        self.assertEqual(len(query), 5)
        rows = {r['id']: r for r in data['rows']}
        self.assertEqual(set(rows), {'2612.00101', '2612.00102', '2611.00202', '2612.00106'})
        self.assertEqual(rows['2612.00101']['url'], 'https://arxiv.org/abs/2612.00101v2')
        self.assertEqual(rows['2612.00101']['event'], 'first')
        self.assertEqual(rows['2611.00202']['event'], 'revision')
        self.assertEqual(rows['2612.00106']['date'], '2026-12-28')
        self.assertEqual([x['status'] for x in data['checks']], ['ok', 'ok', 'ok'])

    def test_partial_coverage_and_external_degradation(self):
        data = self.collect(
            feed(('2612.00101v1', '2026-12-29', '2026-12-29'), total=4), feed(total=4, offset=1),
            b'not atom', OSError('internal details'), daily(('2612.00400', '2026-12-28')))
        self.assertEqual([x['status'] for x in data['checks']], ['partial', 'failed', 'partial'])
        self.assertEqual(len(data['rows']), 2)
        self.assertNotIn('internal details', str(data))

    def test_do_not_relabel_future_revisions_or_untrusted_urls(self):
        data = self.collect(
            feed(('2612.00101v3', '2026-12-29', '2027-01-03')), feed(),
            daily(('2612.01011?target=bad', '2026-12-29')), daily())
        self.assertEqual(data['rows'], [])
        self.assertEqual([x['status'] for x in data['checks']], ['partial', 'ok', 'partial'])

    def test_invalid_window_no_network(self):
        with patch.object(academic, 'urlopen') as remote:
            for start, end in [('2026-11-29', '2026-12-15'), ('2026-12-09', '2026-12-08')]:
                with self.assertRaises(ValueError):
                    academic.collect('2026-12', start, end)
            remote.assert_not_called()

    def test_retry_respects_server_pause(self):
        error = HTTPError('', 429, 'rate limited', {'Retry-After': '12'}, None)
        with patch.object(academic, 'urlopen', side_effect=[error, TimeoutError()]) as call, \
                patch.object(academic.time, 'monotonic', return_value=2), \
                patch.object(academic.time, 'sleep') as sleep:
            with self.assertRaises(TimeoutError):
                academic._Fetch()('https://export.arxiv.org/api/query', 100)
            self.assertEqual(call.call_count, 2)
            sleep.assert_called_once_with(12)


if __name__ == '__main__':
    unittest.main()
