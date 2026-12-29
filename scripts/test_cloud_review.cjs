// Run the actual reader module against two monthly releases, with no network or DOM package.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const filename = path.resolve(__dirname, '../original-reader/site/business_insight/cloud_core/cloud-review.js');
const script = new vm.Script(fs.readFileSync(filename, 'utf8'), {filename});
const tick = () => new Promise(resolve => setImmediate(resolve));
const routeCode=fs.readFileSync(path.join(path.dirname(filename),'compression.js'),'utf8');
const routing={URL,location:new URL('https://reader.test/topic.html?topic=kv_cache-precision&reviewMonth=2026-12&reviewPaper=2612.11111'),state:{period:'2026-11',scope:'earlier'}};
vm.runInNewContext(routeCode.slice(routeCode.indexOf('function mainReaderHref('),routeCode.indexOf('const requestedTopic='))+
 routeCode.slice(routeCode.indexOf('function readingQuery('),routeCode.indexOf('function selectScientificFocus(')),routing);
assert.match(routing.mainReaderHref('updates'),/index.html\?reviewMonth=2026-12#view-updates$/);
assert.equal(routing.readingQuery('activations-selection'),'?topic=activations-selection&reviewMonth=2026-12');
routing.location.search='';
assert.equal(routing.readingQuery('activations-selection'),'?topic=activations-selection');
routing.state.editionChoice='month';
assert.equal(routing.readingQuery('activations-selection'),'?topic=activations-selection&month=2026-11');

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.className = this.text = '';
    this.children = [];
    this.dataset = {};
    this.classList = {
      contains: key => this.className.split(/\s+/).includes(key),
      add: key => { this.className += ' ' + key; }
    };
  }
  get isConnected() { return this.tagName === 'BODY' || !!this.parentNode?.isConnected; }
  get textContent() { return this.text + this.children.map(n => n.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this.text = String(value); }
  setAttribute(key, value) { this[key === 'class' ? 'className' : key] = String(value); }
  addEventListener() {}
  append(...nodes) {
    for (const n of nodes) {
      const node = typeof n === 'string' ? textNode(n) : n;
      node.remove();
      node.parentNode = this;
      this.children.push(node);
    }
  }
  remove() {
    if (this.parentNode) this.parentNode.children.splice(this.parentNode.children.indexOf(this), 1);
    this.parentNode = null;
  }
  replaceChildren(...nodes) {
    for (const child of this.children) child.parentNode = null;
    this.children = [];
    this.text = '';
    this.append(...nodes);
  }
  querySelectorAll(selector) {
    const key = selector.replace(/^:scope\s*>\s*/, '');
    const matches = n => key.startsWith('.') ? n.classList.contains(key.slice(1)) :
      key.startsWith('#') ? n.id === key.slice(1) : n.tagName === key.toUpperCase();
    return this.children.flatMap(n => [...(matches(n) ? [n] : []), ...n.querySelectorAll(key)]);
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}
function textNode(text) { const n = new Element('#text'); n.textContent = text; return n; }

function paper(id, month, topic, judgment) {
  return {id, version:'v1', title:'Study ' + id, date:month + '-12',
    url:'https://arxiv.org/abs/' + id + 'v1', topics:[topic], level:'abstract',
    excerpt:'An excerpt describing the proposed method.', method:'中文机制', limit:'证据边界',
    judgment, test:'验证建议', checked:month + '-28'};
}
const dec = '2026-12', jan = '2027-01', kv = 'kv_cache-precision';
const primary = paper('2612.11111', dec, kv, '十二月缓存量化判断');
const adjacent = paper('2612.22222', dec, 'kv_cache-selection', '十二月缓存检索判断');
const newer = paper('2701.33333', jan, kv, '一月缓存量化判断');

function reader({delayDecember, mismatch = false} = {}) {
  const parent = new Element('body');
  const calls = [];
  const ctx = {
    document: {createElement: tag => new Element(tag), createTextNode:textNode, dispatchEvent() {}},
    location:new URL('https://reader.example.test/business_insight/cloud_core/index.html#view-updates'),
    CCNReaderRelease:{assetQuery:'?rev=fixture'}, URL, URLSearchParams, Event,
    requestAnimationFrame: setImmediate, setTimeout, clearTimeout, console,
    async fetch(input) {
      const url = new URL(input.url || input, ctx.location);
      const file = url.pathname.split('/').pop();
      calls.push(file);
      if (file === 'cloud-index.json') return Response.json({months:[jan,dec], review_months:[jan,dec]});
      if (file === 'ai-review-' + dec + '.json' && delayDecember) await delayDecember;
      if (!['ai-review-' + jan + '.json','ai-review-' + dec + '.json'].includes(file))
        return new Response(null, {status:404});
      const period = mismatch || file.includes(jan) ? jan : dec;
      return Response.json({period, checked:period + '-28', cutoff:period + '-27',
        items:period === jan ? [newer] : [primary,adjacent]});
    }
  };
  ctx.window = ctx;
  script.runInNewContext(ctx);
  return {
    calls,
    async show(month = '', topic = '', view = topic ? 'topic' : 'updates') {
      await ctx.CCNCloudReview.show(parent, {month,topic,view,locale:'zh'});
      await tick();
      await tick();
    },
    expect(item, ...excluded) {
      const panels = parent.querySelectorAll('.ccn-ai-review').filter(n => !n.hidden);
      assert.equal(panels.length, item ? 1 : 0, 'Exactly one visible review for a matched period and topic');
      if (!item) return;
      const panel = panels[0];
      assert.ok(panel.textContent.includes(item.judgment), 'Missing judgment for ' + item.id);
      assert.ok(panel.querySelectorAll('a').some(a => a.href === item.url), 'Missing versioned primary link');
      for (const other of excluded) assert.ok(!panel.textContent.includes(other.judgment), 'Stale or unrelated ' + other.id);
    }
  };
}

// An unresolved Promise alone would otherwise let Node exit successfully.
const watchdog = setTimeout(() => { throw new Error('Review render stalled'); }, 5000);
(async () => {
  const main = reader();
  await main.show();
  main.expect(newer, primary, adjacent);
  await main.show(dec);
  main.expect(primary, newer);
  await main.show(dec);
  main.expect(primary, newer);
  await main.show('2026-11');
  main.expect(null);

  const topic = reader();
  await topic.show(dec, kv);
  topic.expect(primary, adjacent, newer);
  await topic.show(dec, 'kv_cache-selection');
  topic.expect(adjacent, primary, newer);
  await topic.show(dec, 'parameters-precision');
  topic.expect(null);

  const wrong = reader({mismatch:true});
  await wrong.show(dec);
  wrong.expect(null);

  let release;
  const slow = reader({delayDecember:new Promise(resolve => { release = resolve; })});
  const pending = slow.show(dec);
  await tick();
  assert.ok(slow.calls.includes('ai-review-2026-12.json'), 'December request must already be in flight');
  await slow.show(jan);
  slow.expect(newer, primary, adjacent);
  release();
  await pending;
  slow.expect(newer, primary, adjacent);
  console.log('PASS: cloud review month, versioned reference, exact topic, repeated renders and delayed replies');
})().catch(err => { console.error(err); process.exitCode = 1; }).finally(() => clearTimeout(watchdog));
