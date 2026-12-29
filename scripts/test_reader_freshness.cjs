/* Run the shipped content adapter with a simulated tab, clock and release endpoint. */
'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const filename = path.join(__dirname, '..', 'content', 'original-content-adapter.js');
const source = fs.readFileSync(filename, 'utf8');
const root = 'https://reader.example.test/business_insight/cloud_core/';
const page = root + 'topic.html?topic=parameters-precision&month=2026-12&scope=reviewed-v2&caseKey=fmt&lang=en#topic-monthly-review';
function release(content, ui) {
 const content_version = 'compression-' + content.repeat(20);
 const reader_revision = createHash('sha256').update(content_version).digest('hex').slice(0,40);
 return {schema:'ccn.compression-release.v1', content_version, reader_revision, ui_revision:ui.repeat(20)};
}
const installed = release('a','1');
const nextData = release('b','1');
const nextUI = release('a','2');
const version = r => r.reader_revision + '.' + r.ui_revision;
const settle = () => new Promise(resolve => setImmediate(resolve));

function events() {
 const handlers = new Map();
 return {
  addEventListener(type, fn) {
   if (!handlers.has(type)) handlers.set(type, new Set());
   handlers.get(type).add(fn);
  },
  fire(type, data={}) {
   for (const fn of handlers.get(type) || []) fn.call(this, {type, ...data});
  }
 };
}
async function tab(result, href=page, running=installed, sessionStorage) {
 let now = Date.UTC(2026,11,28);
 class Clock extends Date {
  constructor(...args) { super(...(args.length ? args : [now])); }
  static now() { return now; }
 }
 const calls = [], navigations = [];
 const location = new URL(href);
 location.replace = target => navigations.push(new URL(target, location.href));
 const history = {
  state: {reader:true},
  replaceState(state, title, url) {
   this.state = state;
   if (url != null) location.href = new URL(url, location.href).href;
  }
 };
 const script = new URL('local-content-adapter.js', root);
 script.search = new URLSearchParams({v:running.reader_revision,script:'c'.repeat(16),ui:running.ui_revision});
 const document = {
  ...events(), location, currentScript:{src:script.href}, documentElement:{dataset:{}},
  visibilityState:'visible', get hidden() { return this.visibilityState !== 'visible'; }
 };
 const context = {
  ...events(), document, location, history, URL, URLSearchParams, Date:Clock, sessionStorage,
  Response, TextEncoder, AbortController, setTimeout, clearTimeout,
  async fetch(input, options={}) {
   calls.push({url:new URL(input.url || input,location.href), cache:options.cache});
   if (typeof result === 'function') return result();
   return Response.json(result);
  }
 };
 context.window = context;
 vm.runInNewContext(source, context, {filename});
 document.currentScript = null;
 await settle();
 return {
  calls, navigations, location, history,
  advance(next) { now += 3600000; result = next; },
  async restore() { context.fire('pageshow',{persisted:true}); await settle(); },
  async visibility(state) {
   document.visibilityState = state;
   document.fire('visibilitychange');
   await settle();
  }
 };
}
function assertProbe(t) {
 assert.ok(t.calls.length, 'expected a release check');
 for (const {url, cache} of t.calls) {
  assert.equal(url.origin + url.pathname, root + 'compression-release.json');
  assert.ok(url.search.length > 1, 'release probe needs a cache-busting query');
  assert.equal(cache, 'no-store');
 }
}
function assertRefresh(t, expected) {
 assertProbe(t);
 assert.equal(t.navigations.length, 1, 'a version change must navigate exactly once');
 const target = new URL(page);
 target.searchParams.set('_ccn_release', version(expected));
 assert.equal(t.navigations[0].href, target.href, 'preserve topic, month, edition, case, language and anchor');
}
async function check() {
 const current = await tab(installed);
 assertProbe(current);
 assert.equal(current.navigations.length, 0);
 const values=new Map([['ccn.expert.saved.v1','keep']]);
 const storage={getItem:k=>values.get(k),setItem:(k,v)=>values.set(k,v),removeItem:k=>values.delete(k)};
 const old=await tab(nextUI,page,installed,storage);
 assertRefresh(old,nextUI);
 assert.equal((await tab(nextUI,page,installed,storage)).navigations.length,0,'guard a host stripping the query on redirect');
 await tab(nextUI,old.navigations[0].href,nextUI,storage);
 const second=await tab(nextUI,page,installed,storage);
 assertRefresh(second,nextUI);
 assert.equal(values.get('ccn.expert.saved.v1'),'keep');
 for (const next of [nextData, nextUI, release('b','2')]) {
  const stale = await tab(next);
  assertRefresh(stale, next);
  // An edge may still return the old HTML even on the first versioned request.
  const retried = await tab(next, stale.navigations[0].href);
  assert.equal(retried.navigations.length, 0, 'do not loop on a stale HTML response');
  retried.advance(next);
  await retried.restore();
  assertRefresh(retried,next);
  const updated = await tab(next, stale.navigations[0].href, next);
  assertProbe(updated);
  assert.equal(updated.navigations.length, 0, 'the new page should not reload itself');
  assert.equal(updated.location.href, page, 'remove only the matching release marker');
  assert.deepEqual(updated.history.state, {reader:true}, 'retain the original history entry state');
 }
 const restored = await tab(installed);
 restored.advance(nextData);
 await restored.restore();
 assertRefresh(restored, nextData);
 const visible = await tab(installed);
 visible.advance(nextUI);
 await visible.visibility('hidden');
 assert.equal(visible.navigations.length, 0, 'do not replace a hidden tab');
 await visible.visibility('visible');
 assertRefresh(visible, nextUI);

 for (const bad of [
  () => { throw Error('offline'); },
  () => Response.json(nextData, {status:503}),
  () => new Response('<html>maintenance</html>'),
  null, {}, {...nextData, schema:'other'},
  {...nextData, content_version:'invalid'},
  {...nextData, reader_revision:'f'.repeat(39)},
  {...nextData, ui_revision:'!'.repeat(20)}
 ]) {
  const failed = await tab(bad);
  assertProbe(failed);
  assert.equal(failed.navigations.length, 0, 'ignore failed or malformed release checks');
 }
 console.log('Reader freshness passed: startup, data/UI changes, deep links, retry guard, restored tabs and invalid releases.');
}
check().catch(error => { console.error(error); process.exitCode = 1; });
