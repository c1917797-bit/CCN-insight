/* Run the actual portal update script without a browser or external network. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const filename = path.join(__dirname, '..', 'content', 'ccn-page.js');
const source = fs.readFileSync(filename, 'utf8');
const base = 'https://ccn.example.test/';
const page = base + 'ai-infra/?month=2026-11&scope=reviewed&lang=en#methods';
const old = 'a'.repeat(20), next = 'b'.repeat(20);
const manifest = (version, file = 'index.html') => ({schema:'ccn.pages.v1', pages:{[file]:version}});
const settle = () => new Promise(resolve => setImmediate(resolve));

function events() {
 const listeners = new Map();
 return {
  addEventListener(type, fn) {
   if (!listeners.has(type)) listeners.set(type, new Set());
   listeners.get(type).add(fn);
  },
  fire(type, detail = {}) {
   for (const fn of listeners.get(type) || []) fn.call(this, {type, ...detail});
  }
 };
}

async function open(result, href = page, version = old, file = 'index.html') {
 let now = Date.UTC(2026, 11, 29);
 class Clock extends Date {
  static now() { return now; }
 }
 const calls = [], navigations = [];
 const location = new URL(href);
 location.replace = url => navigations.push(new URL(url, location));
 const history = {
  state:{section:'keep'},
  replaceState(state, title, url) {
   this.state = state;
   location.href = new URL(url, location).href;
  }
 };
 const document = {
  ...events(), location, baseURI:location.href, visibilityState:'visible',
  get hidden() { return this.visibilityState !== 'visible'; },
  currentScript:{dataset:{ccnPage:file, ccnVersion:version}}
 };
 const context = {
  ...events(), document, location, history, navigator:{onLine:true},
  URL, URLSearchParams, Date:Clock, Response, AbortController, AbortSignal, setTimeout, clearTimeout,
  async fetch(input, options = {}) {
   calls.push({url:new URL(input.url || input, location), cache:options.cache, redirect:options.redirect});
   return typeof result === 'function' ? result() : Response.json(result);
  }
 };
 context.window = context;
 vm.runInNewContext(source, context, {filename});
 document.currentScript = null;
 await settle();
 return {
  calls, navigations, location, history,
  advance(value) { result = value; now += 60000; },
  async fire(type, detail) {
   if (type === 'visibilitychange') {
    document.visibilityState = detail;
    document.fire(type);
   } else context.fire(type, detail);
   await settle();
  }
 };
}

function assertProbe(tab) {
 assert.ok(tab.calls.length > 0, 'expected a release check');
 for (const {url, cache, redirect} of tab.calls) {
  assert.equal(url.origin + url.pathname, new URL('ccn-versions.json', tab.location).href);
  assert.ok(url.searchParams.get('_check'), 'bypass cached version metadata');
  assert.equal(cache, 'no-store');
  assert.equal(redirect, 'error');
 }
}

function assertRefresh(tab) {
 assertProbe(tab);
 assert.equal(tab.navigations.length, 1, 'a page must only update once');
 const expected = new URL(tab.location);
 expected.searchParams.set('_ccn_release', next);
 assert.equal(tab.navigations[0].href, expected.href, 'preserve origin, path, query and current anchor');
}

async function check() {
 const current = await open({...manifest(old), pages:{'index.html':old, 'hardware.html':next}});
 assertProbe(current);
 assert.equal(current.navigations.length, 0, 'an unrelated page changed');
 await current.fire('hashchange');
 assert.equal(current.calls.length, 1, 'throttle repeated checks during internal navigation');
 assert.equal((await open(manifest(next), 'file:///offline/index.html')).calls.length, 0);

 let complete;
 const pending = await open(() => new Promise(resolve => { complete = resolve; }));
 pending.location.hash = '#changed-while-checking';
 pending.location.searchParams.set('lang', 'zh');
 await pending.fire('online');
 assert.equal(pending.calls.length, 1, 'coalesce concurrent checks');
 complete(Response.json(manifest(next)));
 await settle();
 assertRefresh(pending);

 for (const [href, file] of [
  [base, 'index.html'],
  [page, 'index.html'],
  [base + 'business_insight/cloud_core/agent_orchestration/intake#resources', 'intake.html'],
  [base + 'ai-infra/operators-2.html?view=detail#route', 'operators-2.html']
 ]) {
  const release = manifest(next, file);
  const stale = await open(release, href, old, file);
  assertRefresh(stale);
  const target = stale.navigations[0].href;
  const lagging = await open(release, target, old, file);
  assert.equal(lagging.navigations.length, 0, 'stop a reload loop if the host still serves old HTML');
  lagging.advance(release);
  await lagging.fire('online');
  assertRefresh(lagging);
  const fresh = await open(release, target, next, file);
  assert.equal(fresh.navigations.length, 0);
  assert.equal(fresh.location.href, href, 'clear only the temporary release parameter');
  assert.deepEqual(fresh.history.state, {section:'keep'});
 }

 for (const [event, detail] of [['pageshow',{persisted:true}], ['online'], ['visibilitychange','visible'], ['hashchange']]) {
  const tab = await open(manifest(old));
  tab.advance(manifest(next));
  if (event === 'visibilitychange') {
   await tab.fire(event, 'hidden');
   assert.equal(tab.calls.length, 1, 'wait for visibility before checking again');
  }
  if (event === 'hashchange') tab.location.hash = '#changed';
  await tab.fire(event, detail);
  assertRefresh(tab);
  await tab.fire('online');
  assert.equal(tab.navigations.length, 1, 'ignore events while navigating');
 }

 for (const bad of [
  () => { throw Error('offline'); }, () => new Response('<html>maintenance</html>'),
  () => Response.json(manifest(next), {status:503}), null, {},
  {...manifest(next), schema:'unknown'}, manifest(next, 'other.html'), manifest('x'.repeat(20)),
  manifest('a'.repeat(19)), manifest('https://elsewhere.test/')
 ]) {
  const tab = await open(bad);
  assertProbe(tab);
  assert.equal(tab.navigations.length, 0, 'keep reading if the release check fails');
  tab.advance(manifest(next));
  await tab.fire('online');
  assertRefresh(tab);
 }
 console.log('Page freshness passed: per-page releases, deep links, offline use, restore, retry and loop prevention.');
}
check().catch(error => { console.error(error); process.exitCode = 1; });
