"""Exercise consequential date, evidence, count and review-depth boundaries."""
import copy
import json
import unittest
from monthly_digest import canonical_tables, validate_digest, csv_text


class MonthlyDigestContracts(unittest.TestCase):
    def test_training_free_guide(self):
        from monthly_digest import validate_training_free
        scope = next(r for r in self.tables['ic_monthly_scopes'] if r['scope_id'] == 'ic-2026-12-reviewed-20261227-v2')
        data = json.loads(scope['digest_json'])
        pool = [r for r in self.tables['ic_monthly_materials'] if r['scope_id'] == scope['scope_id']]
        topics = {r['compression_topic_id'] for r in self.tables['ic_compression_topics']}
        validate_training_free(data, pool, topics)
        for key, value in [('track','control'), ('prep','fit'), ('topics',['no-topic']), ('url','http://example.org')]:
            invalid = copy.deepcopy(data)
            invalid['training_free']['entries'][0][key] = value
            with self.assertRaises(ValueError):
                validate_training_free(invalid,pool,topics)
        invalid = copy.deepcopy(data)
        guide = invalid['training_free']
        guide['watch'][0][1] = next(e['paper'] for e in guide['entries'] if e.get('paper'))
        with self.assertRaises(ValueError):
            validate_training_free(invalid, pool, topics)

    @classmethod
    def setUpClass(cls):
        cls.tables = canonical_tables()
        cls.scope = next(r for r in cls.tables['ic_monthly_scopes'] if r.get('digest_json'))

    def check_mutation(self, mutate):
        scope, tables = copy.deepcopy(self.scope), copy.deepcopy(self.tables)
        digest = json.loads(scope['digest_json'])
        mutate(digest, tables)
        scope['digest_json'] = json.dumps(digest)
        with self.assertRaises((ValueError, KeyError)):
            validate_digest(scope, tables)

    def test_real_november_reconciliation(self):
        actual = validate_digest(self.scope, self.tables)
        self.assertEqual((actual['discovered'], actual['keyword_candidates'], actual['primary_checked']), (649, 147, 21))
        self.assertEqual((actual['section_checked'], actual['curated_papers'], actual['industry_events']), (12, 16, 15))
        # The old month is an independently preserved snapshot, not rewritten.
        old = [r for r in self.tables['ic_monthly_route_insights'] if r['scope_id'] == 'ic-2026-10-model-reviewed-20261029-v1']
        self.assertEqual(len(old), 16)

    def test_observations_do_not_become_additional_releases(self):
        self.check_mutation(lambda d, t: d['metrics'][-1].update(count=18))

    def test_cutoff_cannot_silently_become_month_end(self):
        self.check_mutation(lambda d, t: d.update(cutoff='2026-11-30'))

    def test_first_publication_cannot_use_a_discovery_date(self):
        def mutate(d, tables):
            row = next(r for r in tables['ic_monthly_materials'] if r['selection_status'] == 'key_progress')
            row['verified_first_published'] = '2026-10-31'
        self.check_mutation(mutate)

    def test_unreviewed_recommendation_cannot_be_promoted(self):
        def mutate(d, tables):
            row = next(r for r in tables['ic_monthly_materials'] if r['review_status'] == 'discovery_only')
            row['selection_status'] = 'key_progress'
        self.check_mutation(mutate)

    def test_versioned_citation_cannot_point_at_latest(self):
        def mutate(d, tables):
            citation = next(r for r in d['citations'] if 'arxiv.org' in r['evidence_url'])
            citation['evidence_url'] = 'https://arxiv.org/abs/2611.23388'
        self.check_mutation(mutate)

    def test_equal_counts_cannot_hide_a_wrong_topic_placement(self):
        def mutate(d, tables):
            ref = next(r for r in tables['ic_monthly_route_evidence'] if r['scope_id'] == d['scope_id'])
            ref['compression_topic_id'] = 'kv_cache-kv_eviction'
        self.check_mutation(mutate)

    def test_scoped_paper_must_have_a_primary_version_binding(self):
        def mutate(d, tables):
            ref = next(r for r in tables['ic_monthly_route_evidence'] if r['scope_id'] == d['scope_id'])
            binding = next(r for r in tables['ic_paper_summary_events'] if r['evidence_id'] == ref['evidence_id'])
            binding['observed_version'] = 'v9'
        self.check_mutation(mutate)

    def test_digest_citation_cannot_be_newer_than_its_cutoff(self):
        self.check_mutation(lambda d, _: d['citations'][0].update(publication_date='2026-11-25'))

    def test_december_editorial_review_keeps_the_november_cutoff(self):
        editions = {r['scope_id']: r for r in self.tables['ic_monthly_scopes'] if r.get('digest_json')}
        older = editions['ic-2026-11-reviewed-20261130-v3']
        corrected = editions['ic-2026-11-reviewed-20261201-v4']
        self.assertEqual(corrected['window_end'], older['window_end'])
        self.assertEqual(validate_digest(older, self.tables)['curated_papers'], 23)
        self.assertEqual(validate_digest(corrected, self.tables)['curated_papers'], 22)
        record = json.loads(corrected['digest_json'])
        self.assertIn('证据截止 11 月 30 日', record['limits_zh'])
        self.assertNotIn('月底补采', record['follow_up'][0]['text_zh'])
        routes = [r for r in self.tables['ic_monthly_route_evidence'] if r['scope_id'] == corrected['scope_id']]
        topics = {r['compression_topic_id'] for r in routes}
        self.assertEqual(len(topics), 10)
        self.assertNotIn('kv_cache-selection', topics)
        self.assertEqual({r['compression_topic_id'] for r in routes if '2611.37419' in r['evidence_id']}, {'kv_cache-kv_eviction'})
        self.assertEqual({r['compression_topic_id'] for r in routes if '2611.27973' in r['evidence_id']}, {'kv_cache-compact_architecture'})
        self.assertFalse(any('2611.25433' in r['evidence_id'] for r in routes))
        ledger = next(r for r in self.tables['ic_monthly_materials'] if r['scope_id'] == corrected['scope_id'] and r['paper_id'] == '2611.25433')
        self.assertEqual(ledger['selection_status'], 'adjacent_reviewed')

    def test_missing_weight_factorization_is_an_explicit_gap(self):
        d = json.loads(self.scope['digest_json'])
        lowrank = next(r for r in d['themes'] if r['id'] == 'factorization')
        self.assertEqual(lowrank['status'], 'coverage_gap')
        self.assertIn('权重', lowrank['title_zh'])

    def test_december_discovery_keeps_november_publication_window(self):
        merged = next(r for r in self.tables['ic_monthly_scopes'] if r['scope_id'] == 'ic-2026-11-reviewed-20261201-v5')
        counts = validate_digest(merged, self.tables)
        self.assertEqual((counts['discovered'], counts['primary_checked'], counts['section_checked'], counts['curated_papers']),
                         (838, 39, 30, 32))
        tables = copy.deepcopy(self.tables)
        llift = next(r for r in tables['ic_monthly_materials'] if r['scope_id'] == merged['scope_id'] and r['paper_id'] == '2611.34667')
        self.assertEqual((json.loads(llift['discovery_dates_json']), llift['verified_first_published']),
                         (['2026-12-01'], '2026-11-25'))
        llift['discovery_dates_json'] = '["2026-12-02"]'
        with self.assertRaisesRegex(ValueError, 'outside the recorded collection dates'):
            validate_digest(merged, tables)

    def test_public_csv_keeps_external_titles_literal(self):
        self.assertIn("'=external()", csv_text([['=external()', 'ordinary title']]))

    def test_source_recheck_adds_verified_work_without_extending_the_evidence_window(self):
        reviewed = next(r for r in self.tables['ic_monthly_scopes'] if r['scope_id'] == 'ic-2026-11-reviewed-20261202-v6')
        counts = validate_digest(reviewed, self.tables)
        self.assertEqual((counts['discovered'], counts['primary_checked'], counts['section_checked'], counts['curated_papers']),
                         (979, 42, 33, 35))
        self.assertEqual(reviewed['window_end'], '2026-11-30')
        digest = json.loads(reviewed['digest_json'])
        self.assertEqual(digest['source_review_url'], '/ai-infra/source-review-november.html')
        refs = [r for r in self.tables['ic_monthly_route_evidence'] if r['scope_id'] == reviewed['scope_id']]
        self.assertEqual(len({r['compression_topic_id'] for r in refs}), 11)
        for paper_id, topic in [('2611.27064', 'activations-selection'), ('2611.29327', 'activations-selection'),
                                ('2611.02230', 'kv_cache-kv_eviction')]:
            self.assertTrue(any(paper_id in r['evidence_id'] and r['compression_topic_id'] == topic for r in refs))


if __name__ == '__main__':
    unittest.main()
