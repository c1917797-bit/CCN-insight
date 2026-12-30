// Exercise the report and topic readers offline, including the fast topic
// reader's deferred calendar lookup. Card targeting is in test_cloud_review.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,
  '../original-reader/site/business_insight/cloud_core/compression.js'), 'utf8');
function extract(from, to) {
  const start = source.indexOf(from), end = source.indexOf(to, start + 1);
  assert(start >= 0 && end > start, from);
  return source.slice(start, end);
}
const program = new vm.Script([
  extract('function selectedReviewMonth(', 'function refreshSynthesis('),
  extract('function preferredMonthlyScopes(', 'function monthlyEditionJump('),
  extract('async function startCurrentReader(', 'function readerMatchesView('),
  extract('function renderTopicMonth(', 'function renderWeightQuantizationTopic('),
].join('\n'));
const periods = ['2026-10', '2026-12', '2026-11', '2027-01', '2027-02'].map(period_id =>
  ({period_id, month: period_id, source_status: ({
    '2027-01': 'template', '2027-02': 'uncollected',
  })[period_id] || 'collected'}));
function element(tag, textContent) {
  return {tag, textContent, dataset: {}, children: [], append(...nodes) { this.children.push(...nodes); }};
}
async function check(query, review, report) {
  const location = new URL('https://reader.test/index.html?' + query + '#view-updates');
  const state = {epoch: 1, revision: 'r', view: 'updates', locale: 'zh'};
  const host = {isConnected: true, querySelector: () => ({dataset: {period: review}})};
  const date = {}, calls = [];
  const context = {
    URL, URLSearchParams, location, state, element, mapText: zh => zh, must: assert.ok,
    topicPage: () => location.pathname.endsWith('topic.html'),
    compressionTopicId: () => 'parameters-precision',
    $: id => ({monthly: {}, 'ccn-review-updates': host, 'period-navigation-date': date})[id],
    CCNCloudReview: {async show(_, options) { calls.push(options.month); }},
    LRICloudSemanticRead: async () => ({groups: {
      trend_periods: periods, objects: Array(7), methods: Array(6), cells: Array(42),
      profiles: [{payload_zh: {title: '测试'}, payload_en: {title: 'test'}}],
    }}),
    assertBusiness() {}, validateEvidenceRevision() {}, validateScientificTaxonomy() {},
    validateCompressionTopics() {}, render() {}, renderDirectionDetail() {},
    performance: {mark() {}}, emptyReaderData: () => ({}),
    loadPeriod: async month => assert.equal(month, report),
    small: async name => { assert.equal(name, 'trend_periods'); return periods; },
    scopeRows: async month => [{period_id: month, scope_id: 'ic-' + month + '-reviewed'}],
    page: async () => ({revision: 'r', records: [], page: {truncated: false}}),
  };
  program.runInNewContext(context);
  await context.startCurrentReader(1, {revision: 'r'});
  assert.equal(state.period, report, query);
  context.mountMonthlyReview();
  await Promise.resolve();
  assert.equal(date.textContent, review === report ? report : '云端研读 ' + review + ' · 月报 ' + report);

  location.pathname = '/topic.html';
  location.hash = 'topic-monthly-review';
  state.period = context.explicitReportMonth(location.searchParams);
  state.scope = location.searchParams.get('scope') || '';
  await context.loadTopicMonth(1, 'r', 'parameters-precision');
  assert.equal(state.topicMonth.edition.period_id, report);
  const parent = element('main');
  context.renderTopicMonth(parent);
  const children = parent.children[0].children;
  assert.equal(children.find(n => n.tag === 'h3').textContent, report + ' · 专题研读');
  const link = children.find(n => n.tag === 'a');
  assert(link.textContent.includes(report));
  assert.equal(new URL(link.href, location).searchParams.get('month'), report);
  assert.deepEqual(calls, [review, review]);
}
(async () => {
  for (const month of ['2026-10', '2026-11', '2026-12'])
    await check('reviewPaper=2610.12345&reviewMonth=' + month, month, month);
  await check('month=2026-10&reviewMonth=2026-11', '2026-10', '2026-10');
  await check('scope=ic-2026-11-reviewed&reviewMonth=2026-12', '2026-11', '2026-11');
  for (const month of ['2027-01', '2027-02', '2027-03'])
    await check('reviewMonth=' + month, month, '2026-12');
  console.log('PASS: archived reviews, explicit report selection and cloud-only months');
})().catch(error => { console.error(error); process.exitCode = 1; });
