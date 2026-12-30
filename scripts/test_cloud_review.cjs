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
    this.style = {};
    this.classList = {
      contains: key => this.className.split(/\s+/).includes(key),
      add: key => { this.className += ' ' + key; }
    };
  }
  get isConnected() { return this.tagName === 'BODY' || !!this.parentNode?.isConnected; }
  get textContent() { return this.text + this.children.map(n => n.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this.text = String(value); }
  setAttribute(key, value) { this[key === 'class' ? 'className' : key] = String(value); }
  addEventListener(event,fn) { this['on'+event] = fn; }
  dispatch(event) { return this['on'+event](); }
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

function reader({delayDecember, mismatch = false, projection, ledger, search=''} = {}) {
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
      if (file === 'fulltext-'+dec+'.json' && ledger) return Response.json(ledger);
      if (file === 'ai-review-' + dec + '.json' && delayDecember) await delayDecember;
      if (!['ai-review-' + jan + '.json','ai-review-' + dec + '.json'].includes(file))
        return new Response(null, {status:404});
      const period = mismatch || file.includes(jan) ? jan : dec;
      if(period===dec&&projection)return Response.json({period,checked:period+'-28',cutoff:period+'-27',...projection});
      return Response.json({period, checked:period + '-28', cutoff:period + '-27',
        items:period === jan ? [newer] : [primary,adjacent]});
    }
  };
  ctx.window = ctx;
  ctx.location.search=search;
  script.runInNewContext(ctx);
  return {
    calls,parent,
    async show(month = '', topic = '', view = topic ? 'topic' : 'updates', locale = 'zh') {
      await ctx.CCNCloudReview.show(parent, {month,topic,view,locale});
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

  const file='fulltext-'+dec+'.json';
  const full=(n,prep='direct',modality='text')=>({
    ...paper('2611.'+(10000+n),dec,kv,'全文判断'+n),level:'fulltext',event:'discovery',prep,modality,pages:18,
    evidence:[{page:4,kind:'method',text:'Proof on page four.'},{page:7,kind:'experiment',text:'Experiment.'},
      {page:11,kind:'limit',text:'Limitations.'},{page:19,kind:'limit',text:'Invalid page.'}]
  });
  const vision=full(2,'direct','vision'),trained=full(1,'trained','text'),pendingItem={...full(99),status:'pending'};
  const stats={total:1000,complete:9,pending:1,unavailable:2,queued:987,excluded:1};
  const deep={...stats,by_topic:{[kv]:stats},ledger:file};
  const projection={deep,items:[primary,adjacent,trained,pendingItem,...Array.from({length:7},(_,i)=>full(i+3)),vision]};
  const ledger={period:dec,rows:[{...adjacent,status:'complete'},...Array.from({length:1000},(_,i)=>({
    ...paper('2612.'+(50000+i),dec,kv,''),priority:i?'text':'vision',status:i?'queued':'unavailable',reason:'处理原因'+i
  }))]};
  const research=reader({projection,ledger});
  await research.show(dec,kv);
  research.expect(vision,pendingItem,adjacent,trained);
  const panel=research.parent.querySelector('.ccn-ai-review');
  assert.equal(panel.querySelector('progress').value,9);
  assert.equal(panel.querySelector('progress').max,1000);
  assert.ok(panel.textContent.includes('未开始 987'));
  assert.ok(!research.calls.includes(file),'No eager full ledger request');
  assert.ok(!panel.textContent.includes('Invalid page.'));
  assert.ok(panel.textContent.includes('2026-12-12 发现'));
  assert.ok(panel.querySelectorAll('a').some(a=>a.href==='https://arxiv.org/pdf/2611.10002v1#page=7'));
  const list=panel.querySelector('.ccn-ai-list');
  assert.equal(list.children.length,6);
  assert.equal(list.children[0].dataset.reviewPaper,vision.id);
  assert.equal(list.children[0].open,true);
  const brief={paper:vision.id+'v1',label:'视觉证据',claim:'同模型两组指标',setup:'实验环境',name:'Vision',
    base:'baseline',variant:'trial',question:'测量变化',test:'改判条件',exception:'适用边界',
    pairs:[['预填充','ms',120,90,'down',3],['准确率','%',89.4,87.6,'up',4]]};
  const experimental=reader({projection:{...projection,decisions:[brief,{...brief,paper:trained.id+'v1',claim:'第二组实验'}]}});
  await experimental.show(dec);
  const scene=experimental.parent.querySelector('.ccn-decision');
  assert.ok(scene.textContent.includes('−25%')&&scene.textContent.includes('−1.8 个百分点'));
  assert.equal(scene.querySelectorAll('.ccn-pair-line').length,4);
  assert.ok(scene.textContent.includes('编辑精选实验'));
  scene.querySelectorAll('button')[1].dispatch('click');
  assert.ok(scene.textContent.includes('第二组实验'));
  assert.ok(!scene.textContent.includes('同模型两组指标'));
  const next=reader({projection:{...projection,items:[{...vision,observed:'经核对的新增实验'}],decisions:[{...brief,paper:vision.id+'v2'}]}});
  await next.show(dec);
  assert.equal(next.parent.querySelector('.ccn-decision'),null);
  assert.ok(next.parent.querySelector('.ccn-review-picks').textContent.includes('经核对的新增实验'));
  const buttons=panel.querySelector('.ccn-ai-pager').querySelectorAll('button');
  buttons[1].dispatch('click');
  assert.equal(list.children.length,3);
  assert.ok(list.textContent.includes(trained.judgment));
  const [domain,prep]=panel.querySelectorAll('select');
  prep.value='free';prep.dispatch('change');
  assert.ok(!list.textContent.includes(trained.judgment)&&list.textContent.includes(vision.judgment));
  prep.value='trained';prep.dispatch('change');
  assert.equal(list.children.length,1);
  domain.value='vision';domain.dispatch('change');
  assert.equal(list.children.length,0);
  panel.querySelector('.ccn-ai-filter').querySelector('button').dispatch('click');
  const input=panel.querySelector('input');input.value='全文判断1 2611.10001';input.dispatch('input');
  assert.equal(list.children.length,1);
  const queue=panel.querySelector('.ccn-ai-queue');queue.open=true;await queue.dispatch('toggle');
  assert.equal(research.calls.filter(x=>x===file).length,1);
  assert.equal(queue.querySelectorAll('.ccn-ai-record').length,12);
  assert.ok(!queue.textContent.includes(adjacent.title));
  assert.ok(queue.querySelector('a').download===file);
  const state=queue.querySelector('select');state.value='unavailable';state.dispatch('change');
  assert.equal(queue.querySelectorAll('.ccn-ai-record').length,1);
  assert.ok(queue.textContent.includes('处理原因0'));
  const focus=reader({projection,search:'?reviewMonth='+dec+'&reviewPaper='+trained.id});
  await focus.show(dec);
  assert.equal(focus.parent.querySelector('.ccn-ai-item').dataset.reviewPaper,trained.id);

  // The latest review date is scoped to the current issue and topic, not the paper's first submission.
  const recent={...full(23),protocol:'pdf-v2',checked:jan+'-02',date:dec+'-01'};
  const sameDay={...full(24,'direct','vision'),protocol:'page-review-v1',checked:recent.checked};
  const older={...full(25,'trained'),protocol:'pdf-v1',checked:dec+'-29'};
  const otherTopic={...full(26),topics:adjacent.topics,checked:jan+'-03',engine:'Qwen · PDF 全文分块研读'};
  const many=Array.from({length:2052},(_,i)=>full(i+110,'direct','vision'));
  const archive={deep:{...deep,total:2056,complete:2056,by_topic:{[kv]:{total:2055,complete:2055}}},
    items:[...many,sameDay,recent,older,otherTopic,{...pendingItem,checked:jan+'-04'},{...primary,checked:jan+'-04'}]};
  const live=reader({projection:archive,search:'?reviewMonth='+dec+'&reviewPaper='+older.id});
  await live.show(dec);
  const scope=()=>live.parent.querySelector('.ccn-review-scope').querySelectorAll('button');
  const results=()=>live.parent.querySelector('.ccn-ai-list').children;
  assert.equal(results()[0].dataset.reviewPaper,older.id,'Deep links outrank automatic ordering');
  assert.equal(results().length,6);
  assert.deepEqual(scope().map(b=>b.textContent),['全部已通过 · 2056','云端自动研读 · 3','最近核对 2027-01-03 · 1']);
  scope()[2].dispatch('click');
  assert.equal(results().length,1);
  assert.equal(results()[0].dataset.reviewPaper,otherTopic.id);
  await live.show(dec,kv);
  const [all,automatic,latest]=scope();
  assert.equal(latest.textContent,'最近核对 2027-01-02 · 2');
  latest.dispatch('click');
  assert.equal(latest['aria-pressed'],'true');
  assert.deepEqual(results().map(r=>r.dataset.reviewPaper),[recent.id,sameDay.id]);
  assert.ok(results()[0].querySelector('.ccn-ai-origin'));
  assert.equal(results()[1].querySelector('.ccn-ai-origin'),null);
  assert.equal(results()[0].querySelector('.ccn-ai-metric'),null,'Do not invent a metric');
  const training=live.parent.querySelectorAll('select')[1];
  training.value='trained';training.dispatch('change');
  assert.equal(results().length,0);
  automatic.dispatch('click');
  assert.equal(results().length,1);
  assert.equal(results()[0].dataset.reviewPaper,older.id);
  training.value='';training.dispatch('change');
  assert.deepEqual(results().map(r=>r.dataset.reviewPaper),[recent.id,older.id]);
  live.parent.querySelector('.ccn-ai-filter').querySelector('button').dispatch('click');
  assert.equal(all['aria-pressed'],'true');
  assert.equal(results()[0].dataset.reviewPaper,older.id);
  await live.show(jan,kv);
  assert.equal(live.parent.querySelector('.ccn-review-scope'),null);
  // Distinguish reading every text block, passing all checks and verifying a specific result.
  const detail={method_page:4,prep_page:2,experiment_page:8,limit_page:11,axis:'speed',
    setup:'同一模型和资源预算',finding:'对照实验的结论',boundary:'只限文中负载',
    algorithm:{principle:'按分数分配名额',basis:'derived',formula:'I = TopK(s, k)',symbols:'s 是逐位置得分',
     pseudocode:['输入分数','取前 k 项','返回位置'],complexity:'堆排序 O(n log k)',idea:'固定名额后复测定位',
     locator:'算法 1',pages:[4,5]}};
  const one={...vision,protocol:'page-review-v1',name:'Vision',focus:detail,limit:detail.boundary,
    observed:detail.finding,metric:detail.finding,setup:detail.setup};
  const two={...recent,focus:{...detail,experiment_page:7},topics:adjacent.topics};
  const claim={topic:kv,question:'什么情况下适用？',kind:'curated',judgment:'先验证倍率',
    condition:'模型规模不同',test:'同一模型配对',revise:'延迟无变化则改判',
    sources:[{paper:one.id+'v1',page:8,note:'第一篇的对照'},{paper:two.id+'v1',page:7,note:'另一专题的反例'}]};
  const second={...claim,question:'另一个研究问题',kind:'automatic',topic:adjacent.topics[0]};
  const openCase={...trained,study_status:{state:'retry',detail:'校准数据尚需补证',next:'2026-12-31'}};
  const issue={items:[one,two,openCase],decisions:[brief],
    deep:{...deep,total:38,complete:3,scanned:9,focused:2,queued:27,pending:4,references:0,awaiting_focus:1,
      by_topic:{[kv]:{total:13,complete:2,focused:1,scanned:7,pending:5,queued:6}}},
    synthesis:[claim,second,
      {...claim,sources:[claim.sources[0],{...claim.sources[1],page:99}]},
      {...claim,sources:[claim.sources[0],{...claim.sources[1],paper:two.id+'v2'}]},
      {...claim,sources:[claim.sources[0],{...claim.sources[1],paper:trained.id+'v1'}]},
      {...claim,sources:[claim.sources[0],claim.sources[0]]}]};
  const layered=reader({projection:issue});
  await layered.show(dec);
  const view=layered.parent;
  assert.equal(view.querySelectorAll('.ccn-judgment').length,2,'Only matched papers, versions and valid pages support a claim');
  const methods=view.querySelectorAll('.ccn-pair-algorithm');
  assert.ok(methods.length>=2&&methods[0].textContent.includes('核心算法原理'));
  assert.ok(methods[0].querySelector('a').href.endsWith(one.id+'v1#page=4'));
  assert.equal(view.querySelector('progress').value,9);
  assert.ok(view.textContent.includes('通过核对 3 篇')&&view.textContent.includes('其中重点精读 2 篇'));
  assert.ok(view.textContent.includes('自动归纳')&&view.textContent.includes('本站未独立复现'));
  assert.ok(view.querySelector('.ccn-decision'),'Curated pairs remain available below the synthesis');
  const firstClaim=view.querySelector('.ccn-judgment');
  assert.equal(firstClaim.open,true);
  assert.ok(firstClaim.textContent.includes(claim.test)&&firstClaim.textContent.includes(claim.revise));
  assert.equal(firstClaim.querySelectorAll('.ccn-judgment-links').length,2);
  assert.ok(firstClaim.querySelectorAll('a').some(a=>a.href==='https://arxiv.org/pdf/'+one.id+'v1#page=8'));
  const focusedButtons=view.querySelector('.ccn-review-scope').querySelectorAll('button');
  assert.ok(view.textContent.includes('1 篇待复核或补证'));
  focusedButtons.find(b=>b.textContent==='待复核与补证 · 1').dispatch('click');
  assert.equal(view.querySelector('.ccn-ai-list').children.length,1);
  assert.ok(view.querySelector('.ccn-ai-list').textContent.includes('校准数据尚需补证 2026-12-31'));
  assert.equal(view.querySelector('.ccn-ai-list').querySelector('.ccn-algorithm'),null);
  assert.equal(focusedButtons[1].textContent,'重点精读 · 2');
  focusedButtons[1].dispatch('click');
  assert.equal(view.querySelector('.ccn-ai-list').children.length,2);
  const firstCard=view.querySelector('.ccn-ai-item');
  const alg=firstCard.querySelector('.ccn-algorithm');
  assert.equal(alg.querySelectorAll('.ccn-algo-part').length,5);
  assert.equal(alg.querySelector('.ccn-algo-math').textContent,detail.algorithm.formula);
  assert.deepEqual(alg.querySelectorAll('code').map(c=>c.textContent),detail.algorithm.pseudocode);
  assert.equal(firstCard.querySelector('.ccn-focus-pages').querySelectorAll('a').length,4);
  for(const field of ['setup','finding','boundary'])assert.equal(firstCard.textContent.split(detail[field]).length,2);
  await layered.show(dec,kv);
  assert.equal(view.querySelectorAll('.ccn-judgment').length,1);
  assert.ok(!view.textContent.includes(second.question));
  assert.equal(view.querySelector('progress').value,7);
  assert.equal(view.querySelector('progress').max,13);
  const paths=view.querySelectorAll('.ccn-judgment-links').map(n=>n.querySelector('a').href);
  assert.equal(paths[0],'topic.html?reviewMonth='+dec+'&reviewPaper='+one.id+'&topic='+kv+'#topic-monthly-review');
  assert.equal(paths[1],'index.html?reviewMonth='+dec+'&reviewPaper='+two.id+'#view-updates');
  await layered.show(dec,kv,'topic','en');
  assert.ok(view.textContent.includes('Core principle')&&view.textContent.includes('Complexity')&&view.textContent.includes('Pseudocode'));
  assert.ok(view.textContent.includes('Cross-paper findings')&&view.textContent.includes('Replication plan'));
  assert.ok(view.textContent.includes('Full-text screening')&&view.textContent.includes('Detailed reviews'));
  await layered.show(jan);
  assert.equal(view.querySelector('.ccn-judgment'),null);
  const waiting=reader({projection:{deep:{...deep,complete:0,by_topic:{[kv]:{total:1,complete:0,pending:1}}},items:[pendingItem]},
    ledger:{...ledger,period:jan}});
  await waiting.show(dec,kv);
  assert.equal(waiting.parent.querySelector('progress').value,0);
  assert.equal(waiting.parent.querySelector('.ccn-ai-item'),null);
  const broken=waiting.parent.querySelector('.ccn-ai-queue');broken.open=true;await broken.dispatch('toggle');
  assert.equal(broken.querySelector('.ccn-ai-record'),null);
  assert.ok(broken.textContent.includes('重试'));
  await waiting.show(dec,'parameters-precision');
  waiting.expect(null);
  console.log('PASS: monthly and topic routing, screening and detailed reviews, versioned synthesis, bilingual labels, 2,056 reviews and 1,000-row lazy ledger');
})().catch(err => { console.error(err); process.exitCode = 1; }).finally(() => clearTimeout(watchdog));
