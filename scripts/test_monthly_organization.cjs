// Regress publication-vs-review date confusion and multi-topic duplication.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),base=path.join(root,'original-reader/site/business_insight/cloud_core');
const text=fs.readFileSync(path.join(base,'current-synthesis.js'),'utf8');
class Node{constructor(tag='',text=''){this.tagName=tag;this.textContent=text;this.children=[];this.dataset={};this.style={};this.classList={add:()=>{}};}append(...n){this.children.push(...n);}replaceChildren(...n){this.children=n;}}
const elements=new Map(['current-industry-cards','monthly-release-metric','current-industry-count'].map(id=>[id,new Node()]));
const updates=[['new','2026-10-03','2026-09-30'],['old','2026-09-24','2026-10-09'],['unknown','','2026-10-09'],['unreviewed','2026-10-04','2026-10-09']].map(([id,release,checked])=>({update_id:id,family_id:'f',source_id:'source',release_date:release,checked_at:checked,version_label:id,title_zh:id,summary_zh:'summary',scope_zh:'hardware',dependencies_zh:'dependencies',boundary_zh:'boundary'}));
const links=[['new','a'],['new','b'],['old','a'],['unknown','a'],['unreviewed','a']].map(([u,t],i)=>({link_id:'l'+i,update_id:u,compression_topic_id:t,change_id:'c'+u}));
const snapshot={updates,links,assessments:links.filter(l=>l.update_id!=='unreviewed').map(l=>({link_id:l.link_id,review_status:'verified'})),changes:updates.map(u=>({update_id:u.update_id,change_id:'c'+u.update_id,source_id:'source',title_zh:'change',fact_zh:'fact',position:0})),sources:[{source_id:'source',canonical_url:'https://example.test'}]};
const sandbox={current:{period:'2026-10',locale:'zh',topicId:''},document:{getElementById:id=>elements.get(id)},el:(tag,t)=>new Node(tag,t),pick:(r,k)=>r[k+'_zh']||'',field(){},primary(){},topics(){},check:assert,ui:k=>k,notify(){}};
vm.createContext(sandbox);vm.runInContext(text.slice(text.indexOf('function renderIndustry(reader){'),text.indexOf('function notify()')),sandbox);
const render=()=>sandbox.renderIndustry({snapshot,directory:{source_families:[{family_id:'f',title_zh:'project'}]}});
const flatten=n=>[n,...n.children.flatMap(flatten)];
render();let cards=flatten(elements.get('current-industry-cards')).filter(n=>n.dataset.industryKey);
assert.equal(cards.length,1,'Only verified publications from this calendar month render; multiple topic links do not duplicate one event');
assert.equal(cards.find(n=>n.dataset.industryKey==='new').dataset.releaseBucket,'published','Publication date, not review date, selects the new-release bucket');
for(const id of ['old','unknown'])assert(!cards.some(n=>n.dataset.industryKey===id),'Older or undated material belongs to source records, not this month’s updates');
assert.equal(elements.get('monthly-release-metric').textContent,'1');
sandbox.current.topicId='b';render();cards=flatten(elements.get('current-industry-cards')).filter(n=>n.dataset.industryKey);assert.deepEqual(cards.map(n=>n.dataset.industryKey),['new']);
sandbox.current.topicId='missing';render();assert.equal(elements.get('monthly-release-metric').textContent,'0','Filtering must reset summary counts');
snapshot.updates.push({...updates[0],update_id:'reviewed-pool',review_status:'primary_text_checked'});
snapshot.changes.push({...snapshot.changes[0],update_id:'reviewed-pool',change_id:'c-reviewed-pool'});
sandbox.current.topicId='';render();cards=flatten(elements.get('current-industry-cards')).filter(n=>n.dataset.industryKey);
assert(cards.some(n=>n.dataset.industryKey==='reviewed-pool'),'A reviewed deployment-adjacent event remains in the global stream without a forced GQA/MQA assignment');
assert(!cards.some(n=>n.dataset.industryKey==='unreviewed'),'Removing a forced topic must not weaken source-review gating');
sandbox.current.topicId='b';render();cards=flatten(elements.get('current-industry-cards')).filter(n=>n.dataset.industryKey);
assert.deepEqual(cards.map(n=>n.dataset.industryKey),['new'],'An unmapped event does not enter an unrelated topic-filtered stream');
snapshot.updates.push(
 {...updates[2],update_id:'verified-documentation',review_status:'primary_text_checked',release_kind:'version_documentation',checked_at:'2026-10-08'},
 {...updates[2],update_id:'documentation-after-cutoff',review_status:'primary_text_checked',release_kind:'version_documentation',checked_at:'2026-10-20'});
sandbox.current.topicId='';sandbox.current.windowStart='2026-10-01';sandbox.current.windowEnd='2026-10-10';render();
cards=flatten(elements.get('current-industry-cards')).filter(n=>n.dataset.industryKey);
assert.deepEqual(cards.filter(n=>n.dataset.releaseBucket==='reviewed-existing').map(n=>n.dataset.industryKey),['verified-documentation'],'Show explicitly reviewed documentation through the edition cutoff');
assert.equal(elements.get('monthly-release-metric').textContent,'2','Checking existing documentation must not inflate new publication counts');
const html=fs.readFileSync(path.join(base,'index.html'),'utf8');
const order=['id="current-streams"','id="monthly-route-report"','id="current-industry"','id="current-hotspots"','id="monthly-appendix"'].map(id=>html.indexOf('<section '+(id==='id="current-streams"'?'class="section current-month-overview" ':'')+id));
assert(order.every(n=>n>=0)&&order.every((n,i)=>!i||n>order[i-1]),'Keep one stable reading path');
console.log('PASS: release/review dates, verified scope, multi-topic deduplication, filter reset and monthly reading order');

// Selecting a monthly topic must never navigate through the technology-map reader.
const reader=fs.readFileSync(path.join(base,'compression.js'),'utf8'),calls=[];
const selection={state:{revision:'r',focusTarget:'',focusMechanism:''},selectScientificFocus(target,mechanism){this.state.focusTarget=target;this.state.focusMechanism=mechanism;return [{cell_id:'c',object_id:'o',method_id:'m'}];},must:assert,persistTopicScope(){calls.push('persist');}};
// Use closures rather than `this`: the production selector is an ordinary function.
selection.selectScientificFocus=(target,mechanism)=>{selection.state.focusTarget=target;selection.state.focusMechanism=mechanism;return [{cell_id:'c',object_id:'o',method_id:'m'}];};
for(const name of ['resetDetails','resetEvidence','renderSelectors','renderSelection','controls','renderEvidence','loadEvidence'])selection[name]=()=>{};
selection.showView=view=>calls.push(view);vm.createContext(selection);vm.runInContext(reader.slice(reader.indexOf('function selectMonthlyFocus('),reader.indexOf('function renderMonthlyDirections()')),selection);
selection.selectMonthlyFocus('parameters','distillation');assert.equal(selection.state.focusTarget,'parameters');assert.equal(selection.state.directionMode,false);assert.deepEqual(calls,['persist','updates']);
selection.selectMonthlyFocus();assert.equal(selection.state.focusTarget,'');assert.equal(selection.state.all,true);assert.deepEqual(calls,['persist','updates','persist','updates']);
console.log('PASS: monthly filter preserves the selected topic without entering the map reader; reset clears it');

// Overview must preserve technical notation and distinguish selection from coverage.
const monthly=fs.readFileSync(path.join(base,'monthly-routes.js'),'utf8');
const overviewNodes=new Map(['monthly-academic-metric','monthly-review-cutoff','monthly-selection-summary','monthly-object-coverage','monthly-key-changes'].map(id=>[id,new Node()]));
const overview={document:{getElementById:id=>overviewNodes.get(id)},detail:false,asOf:'2026-10-29',
 current:{locale:'zh'},priorCollection:true,unique:new Map([['p1',{}],['p2',{}]]),
 model:{reviewMap:new Map([['p1',{review_status:'method_results_checked'}],['p2',{review_status:'primary_abstract_checked'}]])},
 refs:[{summary_id:'p1',compression_topic_id:'parameters-precision'},{summary_id:'p1',compression_topic_id:'parameters-selection'},{summary_id:'p2',compression_topic_id:'kv_cache-precision'}],
 relevant:[{story_id:'s1',title_zh:'2:4与量化如何取舍：先算索引',question_zh:'question'},{story_id:'s2',title_zh:'ReCal：恢复质量',question_zh:'question'}],
 t:zh=>zh,pick:(r,k)=>r[k+'_zh'],node:(tag,text,cls)=>{const n=new Node(tag,text);n.className=cls;return n;}};
vm.createContext(overview);
vm.runInContext(monthly.slice(monthly.indexOf('    if(!detail){\n      const metric'),monthly.indexOf('    const topicPaperIds=')),overview);
assert.equal(overviewNodes.get('monthly-academic-metric').textContent,'2');
assert.match(overviewNodes.get('monthly-review-cutoff').textContent,/1 篇核对关键章节，1 篇仅摘要研读/);
assert.match(overviewNodes.get('monthly-object-coverage').textContent,/权重 1 · 激活 0 · KV Cache 1/,'Coverage deduplicates multiple methods on one object');
assert.equal(overviewNodes.get('monthly-key-changes').children[0].children[0].textContent,'2:4与量化如何取舍：先算索引');
assert.equal(overviewNodes.get('monthly-key-changes').children[1].children[0].textContent,'ReCal：恢复质量');
assert.equal((html.match(/id="scope-disclosure"/g)||[]).length,1);
assert(html.indexOf('id="scope-disclosure"')<html.indexOf('id="monthly-key-changes"'),'Selection boundary is accessible before the selected stories');
console.log('PASS: 2:4 notation, meaningful full titles, review-depth counts and visible selection explanation');

overview.relevant[0].selection_tier='key_progress';overview.relevant[0].selection_reason_zh='相同成本下比较稀疏与位宽';
overview.relevant[1].selection_tier='technical_watch';
overview.relevant.push({story_id:'s3',title_zh:'可重建但不可用',question_zh:'边界案例',selection_tier:'boundary_case'});
const overviewCode=monthly.slice(monthly.indexOf('    if(!detail){\n      const metric'),monthly.indexOf('    const topicPaperIds='));
vm.runInContext(overviewCode,overview);
assert.equal(overviewNodes.get('monthly-key-changes').children.length,1,'Watch and boundary items remain outside the headline selection');
assert.match(overviewNodes.get('monthly-selection-summary').textContent,/1 项重点进展 · 1 项技术观察 · 1 项边界案例/);
assert.equal(overviewNodes.get('monthly-key-changes').children[0].children[1].textContent,'相同成本下比较稀疏与位宽');
overview.relevant=overview.relevant.filter(s=>s.selection_tier==='technical_watch');
vm.runInContext(overviewCode,overview);
assert.equal(overviewNodes.get('monthly-key-changes').children.length,0,'A watch-only filter must not retain stale highlights');
assert.match(overviewNodes.get('monthly-selection-summary').textContent,/0 项重点进展 · 1 项技术观察 · 0 项边界案例/);
console.log('PASS: editorial tiers, selection rationale and filtered highlights remain consistent');

// Earlier editorial choices must not be presented as the result of full-corpus ranking.
assert.match(overviewNodes.get('monthly-selection-summary').textContent,/前期研读集合/);
assert.match(overviewNodes.get('monthly-selection-summary').textContent,/尚未完成与新增月度论文库的全面比较/);
const collectionRoot=new Node(),collection={...overview,root:collectionRoot,unique:new Map([['p1',{evidence_id:'e1'}],['p2',{evidence_id:'e2'}]]),
 model:{eventMap:new Map([['e1',{date_kind:'first_submission'}],['e2',{date_kind:'revision'}]])},
 node:(tag,text,cls)=>{const n=new Node(tag,text);n.className=cls;n.setAttribute=(key,value)=>{n[key]=value;};return n;}};
vm.createContext(collection);
const collectionCode=monthly.slice(monthly.indexOf('    if(priorCollection&&!detail){'),monthly.indexOf('    if(current.topicId&&contextPaperCount)'));
vm.runInContext(collectionCode,collection);
const words=n=>n.textContent+' '+n.children.map(words).join(' '),notice=collectionRoot.children[0];
assert.equal(notice.dataset.collectionOrigin,'prior-editorial');
assert.match(words(notice),/1 篇本月首发、1 篇旧文修订/);
assert.match(words(notice),/修订论文不计入本月首发矩阵/);
assert.match(words(notice),/相关性归类也不代表已优先阅读、核实入选或吸收到专题/);
assert.equal(flatten(notice).filter(n=>n.tagName==='li').length,4);
assert.match(words(notice),/每篇“入选理由”是编辑判断/);
assert.match(words(notice),/“阅读深度”来自该版本的原文核对记录/);
collection.priorCollection=false;collectionRoot.replaceChildren();vm.runInContext(collectionCode,collection);assert.equal(collectionRoot.children.length,0,'Do not mislabel other scopes as the prior collection');
console.log('PASS: prior editorial collection, independent curation stages and revision/first-submission boundary');

const scopeSorting={URL};vm.createContext(scopeSorting);
vm.runInContext(reader.slice(reader.indexOf('function preferredMonthlyScopes('),reader.indexOf('async function reviewRows(')),scopeSorting);
const batch=(scope_id,window_end,position,digest_json,status='reviewed_sample')=>({scope_id,window_end,collected_at:window_end,position,digest_json,status});
const first=batch('original','2026-11-24',0,'{}'),followup=batch('follow-up','2026-11-24',1,'{}');
const latest=batch('late-month','2026-11-30',2,'{}'),candidate=batch('metadata','2026-11-30',3,'','public_metadata_catalog');
const scopes=[first,followup,candidate,latest];
assert.equal(scopeSorting.preferredMonthlyScopes(scopes)[0].scope_id,'late-month');
assert.equal(scopeSorting.preferredMonthlyScopes(scopes.slice(0,3))[0].scope_id,'follow-up');
assert.equal(scopeSorting.preferredMonthlyScopes([candidate])[0].scope_id,'metadata');
assert.equal(scopes[0],first,'Choosing the default must not mutate the loaded scope list');
console.log('PASS: Prefer the latest reviewed digest and preserve legacy scopes');
const readerUrl='https://ccn.example/business_insight/cloud_core/?month=2026-11&scope=original&topic=kv_cache-precision#monthly-route-report';
assert.equal(scopeSorting.monthlyEditionJump(scopes,'original','2026-11','updates',readerUrl).href,
 '/business_insight/cloud_core/?month=2026-11&scope=late-month&topic=kv_cache-precision#view-updates');
assert.equal(scopeSorting.monthlyEditionJump(scopes,'original','2026-11','home',readerUrl).href.split('#')[1],'view-home');
assert.equal(scopeSorting.monthlyEditionJump(scopes,'late-month','2026-11','updates',readerUrl),null);
assert.equal(scopeSorting.monthlyEditionJump(scopes,'original','2026-11','sources',readerUrl),null);
assert.equal(scopeSorting.monthlyEditionJump([{...candidate,digest_json:'{}'}, {...first,status:'draft'}],'original','2026-11','updates',readerUrl),null);
console.log('PASS: an older edition links directly to the latest reviewed edition in the same view and topic');

// An earlier collection's ongoing flag must not mislabel a finished calendar month.
const periodEntries = ['2026-10', '2026-11', '2026-12'].map((month, i) => ({
  month, period_id: month, source_status: i ? 'ongoing' : 'archived'
}));
const periodNodes = new Map(['period-filter', 'scope-filter', 'object-filter', 'report-list'].map(id => [id, new Node()]));
for (const node of periodNodes.values()) Object.defineProperty(node, 'options', {get: () => node.children});
const periodLabels = {
  $: id => periodNodes.get(id), element: (tag, text) => new Node(tag, text),
  state: {data: {trend_periods: periodEntries, objects: []}, period: '2026-11', scopes: [], scope: ''},
  label: key => ({ongoing: '未结束', all_objects: '全部对象'})[key] || key,
  enumLabel: (prefix, value) => ({ongoing: '月份未结束', archived: '已归档'})[value],
  Date: class extends Date { constructor() {super('2026-12-08T06:57:36Z');} },
  preferredMonthlyScopes: rows => rows, ordered: rows => rows, refreshSynthesis() {},
  mapText: zh => zh, URL, URLSearchParams, location: {href:'https://example.test/business_insight/cloud_core/index.html?month=2026-11#view-reports',search:'?month=2026-11'}, button: text => new Node('button', text)
};
vm.createContext(periodLabels);
vm.runInContext(reader.slice(reader.indexOf('function isOngoingCalendarMonth('), reader.indexOf('function renderChannelEntry(')), periodLabels);
vm.runInContext(reader.slice(reader.indexOf('function renderSelectors('), reader.indexOf('function renderScope(')), periodLabels);
periodLabels.renderSelectors();
periodLabels.renderReports();
assert.deepEqual(periodNodes.get('period-filter').children.map(node => node.textContent), ['2026-12 · 未结束', '2026-11', '2026-10']);
assert.equal(periodNodes.get('period-filter').value, '2026-11', 'A month label change must preserve the month selection');
const archiveCards = periodNodes.get('report-list').children[2].children;
assert.deepEqual(archiveCards.map(card => card.dataset.archiveMonth), ['2026-12','2026-11','2026-10']);
assert.match(archiveCards[1].children[2].textContent, /11 月 1—30 日/);
assert.match(archiveCards[2].children[2].textContent, /10 月 15 日/);
assert.match(archiveCards[2].children[3].children[0].href, /month=2026-10&archiveMonth=2026-10#view-reports$/);
assert.match(archiveCards[1].children[3].children[0].href, /month=2026-11#view-home$/);
assert.equal(archiveCards[2].dataset.sectionLabel, '2026 年 10 月洞察');
assert.match(archiveCards[2].dataset.sectionHref, /month=2026-10&archiveMonth=2026-10#view-reports$/);
periodLabels.state.period='2026-10';periodLabels.location.href='https://example.test/business_insight/cloud_core/index.html?month=2026-10&archiveMonth=2026-10#view-reports';periodLabels.location.search='?month=2026-10&archiveMonth=2026-10';periodLabels.renderReports();
assert.equal(periodNodes.get('report-list').dataset.archiveDetail,'2026-10','Selecting October enters its month-specific archive view');
assert.equal(periodNodes.get('report-list').children[2].children[1].style.display,'none','October detail must hide the November card');
assert.match(periodNodes.get('report-list').children[1].href,/month=2026-10#view-reports$/,'Month detail has a way back to all months');
assert.match(fs.readFileSync(path.join(base,'../../assets/lri-shell.js'),'utf8'),/item\.href \|\| '#'/,'Left rail follows a month-specific link');
assert.equal(periodEntries[1].source_status, 'ongoing', 'The display must preserve source provenance');
console.log('PASS: archive lists months, links October report and November insight, and preserves period provenance');
