/* Regression checks for the reader, without a network or an extra DOM dependency. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'original-reader/site/business_insight/cloud_core/compression.js'), 'utf8');
const read = table => fs.readFileSync(path.join(root, 'data/compression/tables', table, 'rows.jsonl'), 'utf8')
 .trim().split(/\r?\n/).map(JSON.parse).filter(r => !r.deleted).map(r => r.row);
const digest = JSON.parse(read('ic_monthly_scopes').find(r => r.scope_id === 'ic-2026-12-reviewed-20261227-v2').digest_json);
const prior = digest.candidate_audit.previous_scope;
const cases = digest.recheck.cases;
const events = new Map(read('ic_evidence_items').map(e => [e.evidence_id, e]));
const old = read('ic_monthly_route_evidence').filter(r => r.scope_id === prior);
const base = 'local-content/monthly-digests/' + digest.scope_id;
function element(tag, textContent = '', className = '') {
 return {
  tag, textContent, className, children: [], events: {}, attrs: {}, dataset: {}, isConnected: true,
  append(...nodes) { this.children.push(...nodes); },
  setAttribute(k,v) { this.attrs[k] = v; },
  addEventListener(k,v) { this.events[k] = v; },
  closest() { return null; },
  scrollIntoView() { this.scrolled = true; }
 };
}
const all = node => [node,...node.children.flatMap(all)];
const links = node => all(node).filter(x => x.tag === 'a');
const casesIn = node => all(node).filter(x => x.dataset.caseKey);
const context = {
 CCNReaderRelease:{assetQuery:'?rev=fresh'},
 state: {revision:'test',locale:'zh'}, location:{search:''}, URLSearchParams, element,
 document: {createTextNode: text => element('text', text)}, requestAnimationFrame: fn => fn(),
 mapText: (zh,en) => context.state.locale === 'zh' ? zh : en,
 readTopicMonth: async (id,revision,period,scope) => ({
  edition:{period_id:period,scope_id:scope},
  papers:old.filter(r => r.compression_topic_id === id).map(r => ({event:events.get(r.evidence_id)}))
 })
};
vm.runInNewContext(source.slice(source.indexOf('async function linkEarlierEvidence('), source.indexOf('function candidateAuditIndex(')),context);
function render(query='',topic='',d=digest) {
 context.location.search=query;
 const host=element('main');
 context.reviewSupplement(host,d,topic,base);
 return host;
}
async function check(){
 const host=render();
 const filters=all(host).filter(node => node.tag==='button');
 assert.deepEqual(filters.map(b=>b.textContent),['修正 3','收窄 3','补充 3']);
 const rows=casesIn(host);
 assert.equal(rows.length,9);
 for(const b of filters){
  b.events.click();
  assert.equal(filters.filter(x=>x.attrs['aria-pressed']==='true').length,1);
  assert.deepEqual(rows.filter(x=>!x.hidden).map(x=>x.dataset.caseKey),cases.filter(c=>b.textContent.startsWith(c.status)).map(c=>c.key));
 }
 let found=0;
 for(const c of cases){
  const query=new URLSearchParams({month:digest.period_id,scope:digest.scope_id,caseKey:c.key});
  const cards=casesIn(render('?'+query));
  const selected=cards.filter(x=>x.open);
  assert.equal(selected.length,1);
  const [active]=selected;
  assert.equal(active.dataset.caseKey,c.key);
  assert(active.scrolled&&!active.hidden);
  const [graph,topic,pdf,history,share]=links(active);
  assert.equal(graph.href,base+'-report.html?rev=fresh#'+c.key);
  assert.equal(pdf.href,'https://arxiv.org/pdf/'+c.source+c.version+'#page='+c.page);
  assert.equal(share.href,'index.html?'+query+'#view-home');
  const current=new URL(topic.href,'https://example.test');
  assert.equal(current.searchParams.get('paper'),c.source);
  assert.equal(current.searchParams.get('topic'),c.topic);
  assert.equal(current.searchParams.get('scope'),digest.scope_id);
  assert.equal(current.hash,'#topic-monthly-review');
  for(const key of ['before','setting','verdict','challenge'])assert(all(active).some(n=>n.textContent===c[key]));
  await context.linkEarlierEvidence(history,digest,c);
  assert(history.href.includes('scope='+prior));
  if(history.href.startsWith('topic.html')){
   assert(history.href.includes('paper='+c.source+'#'));
   found++;
  }else assert.equal(history.textContent,'旧版月报');
  const sibling=cards.find(x=>x!==active&&!x.hidden);
  sibling.open=true;sibling.events.toggle();
  assert.equal(active.open,false);
 }
 assert.equal(found,5,'Only five of these papers had same-version entries in the first edition');
 const fallback=element('a','旧版月报');
 await context.linkEarlierEvidence(fallback,digest,{...cases[0],version:'v987'});
 assert.equal(fallback.textContent,'旧版月报');
 for(const bad of ['?caseKey=unknown','?caseKey=rank&month=2026-11','?caseKey=rank&scope='+prior]){
  const rows=casesIn(render(bad));
  assert.equal(rows.filter(x=>!x.hidden).length,3);assert(!rows.some(x=>x.open||x.scrolled));
 }
 assert.equal(render('','',{}).children.length,0);
 const a={topic:'test-topic',name:'Test method',title:'精读测试',id:'topic slug'};
 const issue={...digest,public_issue:{articles:[a,{...a,topic:'elsewhere',id:'other'}]}};
 const feature=links(render('',a.topic,issue));
 assert.equal(feature.length,1);
 assert.equal(feature[0].href,base+'-issue.html?rev=fresh#topic%20slug');
 assert.equal(feature[0].textContent,'月刊精读 · '+a.title);
 assert.equal(render('',a.topic,{}).children.length,0);
 context.state.locale='en';
 assert.equal(links(render('',a.topic,issue))[0].textContent,'Monthly feature (Chinese) · '+a.name);
 assert.equal(all(render()).filter(n=>n.tag==='button')[1].textContent,'Narrowed 3');
 console.log('Revision reader passed: 9 cases, 3 filters, 5 prior matches, fallback links, topic issue links and both locales.');
}
check().catch(error=>{console.error(error);process.exitCode=1;});
