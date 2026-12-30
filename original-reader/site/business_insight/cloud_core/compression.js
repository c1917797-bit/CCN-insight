const $ = id => document.getElementById(id);
const state = {
  industrySnapshot:null,industryRevision:'',industryEpoch:-1,industryBusy:false,industryError:'',
  mapTargetFilter:'',focusTarget:"",focusMechanism:"",focusCells:[],directionMode:false, locale:'zh', revision:'', profile:null, data:{}, directoryReady:false, directoryPartial:false, directoryDeferred:false, directoryData:null, directoryRevision:'', packs:{}, object:'', method:'', cell:'', all:true, view:'sources', domain:'academic', channelQuery:'', channelImportant:true, channelOffset:0, channelTotal:0, channelCategory:'', industryOffsets:{ascend:0,general:0},
  period:'', scope:'', scopes:[], reviews:[], scopeReady:false, scopeBusy:false, scopeError:false, topicMonth:null,
  evidence:[], evidencePage:null, evidenceOffset:0, evidenceBusy:false, evidenceError:false, evidenceProgress:null, relatedCache:null, paperIndexCache:null, paperSummaryError:'',
  legacy:[], legacyPeriod:'', legacyBusy:false, document:null, documentListKey:'', documentPending:null, disclosureOpen:new Map(),
  referencePending:false,referenceError:'', readerMode:'', sourceGroups:new Map(), sourcePending:new Map(), sourceStatusPending:null, sourceScansPending:null, sourceStatusReady:false, sourceStatusError:'', epoch:0, periodEpoch:0, scopeEpoch:0, evidenceEpoch:0, legacyEpoch:0, listEpoch:0, detailEpoch:0,
  collectionEpoch:0,collectionCache:new Map(),collectionPending:new Map(),collectionOffsets:new Map(),collectionStates:new Map()
};
try { state.locale = localStorage.getItem('lri_locale') === 'en' ? 'en' : 'zh'; } catch (_) {}
const label = key => state.packs[state.locale]?.strings[key] || state.packs.zh?.strings[key] || (key==='loading'?(state.locale==='en'?'Loading research materials…':'正在读取研究资料…'):key);
const enumLabel = (prefix,value) => state.packs[state.locale]?.strings[prefix+value] || state.packs.zh?.strings[prefix+value] || value || label('pending');
const title = row => row && ((state.locale === 'en' ? (row.name_en||row.title_en) : (row.name_zh||row.title_zh)) || row.name_zh || row.title_zh || row.name || row.title || row.task_id || row.note_id) || '';
const textOf = (row,key) => row?.[key+'_'+state.locale] || row?.[key+'_zh'] || '';
const ordered = rows => [...rows].sort((a,b)=>(a.position||0)-(b.position||0));
const topicPage=()=>document.body.dataset.compressionTopic==='true';
function mainReaderHref(view='topics'){
 const target=new URL('index.html',location.href),current=new URL(location.href);
 for(const key of ['month','scope','reviewMonth'])if(current.searchParams.has(key))target.searchParams.set(key,current.searchParams.get(key));
 target.hash='view-'+view;return target.pathname+target.search+target.hash;
}
const requestedTopic=()=>new URLSearchParams(location.search).get('topic')||'';
function restoreTopicNodes(){$('reading-controls').hidden=topicPage();}
const collectionNames=['objects','methods','cells','techniques','placements','trend_periods','tasks','review_notes','evaluation_dimensions','source_refs','flywheel_stages','lineages','lineage_nodes','lineage_relations','lineage_cells','source_scans','source_screenings','channels','source_categories','channel_categories','channel_provenance','channel_checks','findings','finding_evidence','finding_cells','finding_techniques','finding_keywords','finding_scopes','map_facets','map_terms','map_assignments','compression_topics','compression_topic_sections','compression_topic_concepts'];
const directoryNames=['channels','source_categories','channel_categories','channel_provenance','channel_checks','source_families','channel_families','industry_source_scopes'];
async function boundedRead(names,read,concurrency=4) {
  const result=new Array(names.length);let next=0;
  await Promise.all(Array.from({length:Math.min(concurrency,names.length)},async()=>{for(;;){const index=next++;if(index>=names.length)return;result[index]=await read(names[index]);}}));return result;
}
function showLoadError(error,partial=false) {
  const message=String(error.message||error).replace(/https?:\/\/\S+/g,'[URL]').slice(0,500);
  $('runtime-status').textContent=label(partial?'directory_partial':'failed')+' · '+message;
  $('runtime-status').setAttribute('role','alert');
}
const element = (tag, text='', cls='') => { const el=document.createElement(tag); el.textContent=String(text); if(cls)el.className=cls; return el; };
const viewIds={library:['topic-catalog','expert-library','representative-routes','knowledge','map-references'],sources:['judgment-basis','channels-panel'],updates:['monthly'],topics:['map'],home:['insight-overview','ascend'],reports:['reports','evidence','source-panel','document-detail','validation','appendix','legacy','governance']};
function viewForTarget(id) {
  if(!id)return 'sources';
  if(['monthly-reading','monthly-fulltexts'].includes(id))return 'updates';
  if(['report-reading','report-fulltexts'].includes(id))return 'home';
  if(['expert-library','representative-routes','knowledge','map-references'].includes(id))return 'library';
  if(/^direction-[A-Z]_[A-Z]$/.test(id)||/^focus-[a-z_]+-[a-z_]+$/.test(id)||/^route-(precision|selection|distillation|factorization)$/.test(id))return 'topics';
  if(/^view-(home|updates|topics|library|sources|reports)$/.test(id))return id.slice(5);
  const panel=$(id)?.closest('[data-view-panel]');
  if(panel&&Object.hasOwn(viewIds,panel.dataset.viewPanel))return panel.dataset.viewPanel;
  return Object.keys(viewIds).find(key=>viewIds[key].includes(id))||state.view||'sources';
}
function viewFromHash() {
  if(!location.hash&&new URLSearchParams(location.search).get('caseKey'))return 'home';
  return viewForTarget(location.hash.slice(1))||'sources';
}
function openResearchTarget(target){
 if(typeof target?.openPaperExperiment==='function')target.openPaperExperiment();
 let active=null;for(let node=target;node;node=node.parentElement)if(node.classList?.contains('quant-case-disclosure')){active=node;break;}
 if(active)for(const sibling of active.parentElement?.children||[])if(sibling!==active&&sibling.classList?.contains('quant-case-disclosure'))sibling.open=false;
 for(let node=target;node;node=node.parentElement)if(node.tagName==='DETAILS')node.open=true;
}
function revealHashTarget(id=location.hash.slice(1)) {
  if(/^source-(review|paper-entries)-source-family-[a-z0-9_-]+$/.test(id)){location.replace(sourceRecordHref(id));return;}
  if((id==='direction-paper-effects'||id.startsWith('research-card-experiment-'))&&topicPage()&&state.revision&&(!['overview','comparison'].includes(researchView())||new URLSearchParams(location.search).has('route'))){const url=new URL(researchHref('comparison'),location.href);url.hash=id;history.replaceState(null,'',url.pathname+url.search+url.hash);renderDirectionDetail();return;}
  if(/^route-(precision|selection|distillation|factorization)$/.test(id)&&state.mapTargetFilter){state.mapTargetFilter='';renderScientificMap();}
  const focusMatch=/^focus-([a-z_]+)-([a-z_]+)$/.exec(id);if(focusMatch){if(state.revision)openScientificFocus(focusMatch[1],focusMatch[2],false);return;}
  if(/^direction-[A-Z]_[A-Z]$/.test(id)){if(state.revision)openDirection(id.slice(10),false);return;}
  if((['view-topics','map'].includes(id)||/^route-(precision|selection|distillation|factorization)$/.test(id))&&state.directionMode){state.directionMode=false;state.focusTarget='';state.focusMechanism='';state.focusCells=[];state.object='';state.cell='';state.method='';state.all=true;renderSelectors();renderMap();renderSelection();}
  const target=$(id);if(!target)return;
  showView(viewForTarget(id));
  openResearchTarget(target);
  ensureOpenedDisclosuresLoaded();
  if((topicPage()&&(/^(research-overview-|research-card-|weight-route-|research-cite-|direction-)/.test(id)))||['expert-library','topic-catalog','monthly-paper-matrix'].includes(id)||/^route-(precision|selection|distillation|factorization)$/.test(id))requestAnimationFrame(()=>$(id)?.scrollIntoView({block:'start'}));
}
function disclosure(key,summary) {
  const node=element('details');node.dataset.disclosureKey=key;
  node.open=state.disclosureOpen.get(key)===true;node.append(element('summary',summary));return node;
}
function scrollViewStart(view) {
  // A main-column change starts at its beginning; evidence deep links keep their own target.
  const hash='#view-'+view;
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(topicPage()||state.view!==view||location.hash!==hash)return;
    const target=$('view-'+view);if(!target||target.hidden)return;
    window.scrollTo({top:0,behavior:'auto'});
  }));
}
function primaryView(view=state.view){return topicPage()?'library':['updates','home'].includes(view)?'updates':view;}
function showView(view,updateHash=false) {
  state.view=topicPage()?'topics':document.body.dataset.compressionMonthly==='true'?'updates':Object.hasOwn(viewIds,view)?view:'sources';
  document.documentElement.dataset.cloudInitialView=state.view;
  $('reading-controls').hidden=topicPage()||['topics','library','sources'].includes(state.view);$('reading-context').hidden=topicPage()||['topics','library','sources'].includes(state.view);
  $('judgment-basis').hidden=!['updates','topics','library','sources'].includes(state.view);
  $('judgment-basis').dataset.sectionOutline=['updates','topics'].includes(state.view)?'false':'true';
  document.querySelectorAll('[data-view-panel]').forEach(panel=>{panel.hidden=panel.dataset.viewPanel!==state.view;});
  document.querySelectorAll('[data-view]').forEach(link=>{if(link.dataset.view===(link.hasAttribute('data-primary-view')?primaryView():state.view))link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
  if(!topicPage()){if(state.view==='home'&&document.querySelector('.analysis-reading-navigation')){document.body.dataset.lriReaderNavigation='.analysis-reading-navigation';document.body.dataset.lriReaderNavigationLabel=mapText('洞察报告 · 阅读目录','Insight report · Reading contents');}else if(state.view==='updates'&&document.querySelector('.current-updates-navigation')){document.body.dataset.lriReaderNavigation='.current-updates-navigation';document.body.dataset.lriReaderNavigationLabel=mapText('本期动态 · 三类进展','Current updates · Three streams');}else{delete document.body.dataset.lriReaderNavigation;delete document.body.dataset.lriReaderNavigationLabel;}}
  const periodNav=$('period-navigation');if(periodNav){periodNav.hidden=topicPage()||!['updates','home'].includes(state.view);const date=$('period-navigation-date');if(date)date.textContent=state.period||new URLSearchParams(location.search).get('month')||'';}
  renderMonthlyEditionJump();
  if(state.view==='library')renderTopicCatalog();
  document.body.dataset.compressionView=state.view;
  document.body.dataset.lriContextItem='cloud-core-'+state.view;refreshSynthesis();refreshImportedPapers();
  document.dispatchEvent(new Event('lri:sections-changed'));
  renderViewPurpose();
  if(updateHash&&location.hash!=='#view-'+state.view)history.pushState(null,'','#view-'+state.view);
  if(updateHash)scrollViewStart(state.view);
  if(!topicPage()&&state.readerMode==='sources'&&state.view!=='sources'){start(state.view);return;}
  if(!topicPage()&&state.readerMode==='current'&&!['updates','home'].includes(state.view)){start(state.view);return;}
  if(!topicPage()&&state.readerMode==='map'&&!['topics','library'].includes(state.view)){start(state.view);return;}
  if(state.view==='sources'&&state.directoryDeferred&&state.profile){state.directoryDeferred=false;start('sources');return;}
  if(state.view==='topics'&&!topicPage()&&!state.directionMode&&!state.focusTarget&&state.data.map_facets?.length&&!$('scientific-map')?.querySelector('.compression-map-heading'))renderScientificMap();
  if((!topicPage()&&['updates','home'].includes(state.view))&&state.profile&&state.scopeReady&&!state.evidencePage&&!state.evidenceBusy)loadEvidence(0);
  if(updateHash&&location.hash!=='#view-'+state.view)history.pushState(null,'','#view-'+state.view);
}
function renderReadingGuide(){
 const root=$('reading-guide');if(!root)return;
 root.hidden=topicPage()||document.body.dataset.compressionMonthly==='true'||state.view!=='sources';if(root.hidden)return;
 if(root.dataset.locale===state.locale&&root.children.length)return;
 root.replaceChildren();root.dataset.locale=state.locale;root.className='';
 root.append(element('h3',mapText('如何使用这份洞察','Reading guide')));
 const rows=[
 ['信息来源：查找原始资料与跟踪入口。','Sources: source coverage and selection criteria.'],
 ['技术地图：查看四类根技术与权重、激活、KV Cache的对应关系。','Technology map: four root techniques and their relationships to weights, activations and KV cache.'],
 ['本期洞察：先看本月进展，再读综合判断及其原文依据。','Current insights: this month’s progress, followed by research assessments and their evidence.'],
 ['技术专题：按对象、路线或问题检索16个专题，深入理解原理、方法与结果。','Research topics: find the 16 dossiers by object, method or problem, then examine mechanisms, approaches and results.'],
 ['洞察归档：回看各期判断及其变化。','Archive: previous reports and changes in assessment.']
 ];
 const list=element('ul');for(const row of rows)list.append(element('li',mapText(...row)));root.append(list);
}
function renderViewPurpose(){renderReadingGuide();const parent=$('view-purpose');if(parent){parent.replaceChildren();parent.hidden=true;}}

function integrity(message) { const error=new Error(message); error.code='data_integrity'; return error; }
function must(condition,message) { if(!condition)throw integrity(message); }
function fatal(error) { return error.code==='revision_mismatch'||error.code==='data_integrity'||/revision mismatch|invalid Hosted Table|duplicate Hosted Table/i.test(error.message); }
function field(parent,key,value) { const p=element('p'); p.append(element('strong',label(key)+': '),document.createTextNode(value==null||value===''?label('pending'):String(value))); parent.append(p); return p; }
function button(text,handler,scopeDependent=false) { const el=element('button',text,'btn'); el.type='button'; el.dataset.dependent=''; if(scopeDependent)el.dataset.scopeDependent=''; el.disabled=!state.revision||(scopeDependent&&!state.scopeReady); el.addEventListener('click',handler); return el; }
function safeUrl(value) {
  let url; try { url=new URL(value); } catch (_) { throw integrity('Invalid public source URL'); }
  const host=url.hostname.toLowerCase();
  must(['http:','https:'].includes(url.protocol)&&!url.username&&!url.password&&host&&!['localhost','127.0.0.1','[::1]'].includes(host)&&!host.endsWith('.localhost'),'Unsafe source URL');
  for(const params of [url.searchParams,new URLSearchParams(url.hash.slice(1))])for(const key of params.keys()) {
    const normalized=key.toLowerCase().replace(/[^a-z0-9]/g,'');
    must(!['token','secret','password','credential','apikey','signature','bearer'].some(term=>normalized.includes(term))&&(!normalized.startsWith('auth')||normalized.startsWith('author')),'Authentication parameter in source URL');
  }
  return url.href;
}
function external(parent,url,text) { if(!url)return; const link=element('a',text,'btn'); link.href=safeUrl(url); link.target='_blank'; link.rel='noopener noreferrer'; parent.append(link); }
function controls(enabled) {
  document.querySelectorAll('[data-dependent]').forEach(el=>{
    el.disabled=!enabled || (el.hasAttribute('data-scope-dependent')&&!state.scopeReady) ||
      (el.dataset.pagination==='prev'&&(state.evidenceBusy||!state.evidencePage||state.evidenceOffset===0)) ||
      (el.dataset.pagination==='next'&&(state.evidenceBusy||!state.evidencePage?.truncated)) ||
      (el.id==='channel-prev'&&state.channelOffset===0) || (el.id==='channel-next'&&state.channelOffset+20>=state.channelTotal);
  });
  $('scope-filter').disabled=!enabled||state.scopeBusy||!state.scopes.length;
}
function assertBusiness(records) { for(const row of records)must(row.business_id==='cloud-core'&&row.topic_id==='cloud_core','Cross-business row'); return records; }
async function page(name,filterField,filterValue,revision,options={}) {
  const result=await LRITableGit.loadTablePage('ic_'+name,{filterField,filterValue,limit:100,expectedRevision:revision,...options});
  assertBusiness(result.records); return result;
}
async function small(name,revision) {
  const records=[]; let offset=0; let total=null;
  for(;;) {
    const result=await page(name,'topic_id','cloud_core',revision,{offset,limit:100});
    const meta=result.page;
    must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&Array.isArray(result.records),'Invalid compression collection page');
    if(total===null) total=meta.total; else must(total===meta.total,'Compression collection total changed');
    records.push(...result.records);
    if(!meta.truncated) { must(records.length===total,'Incomplete compression collection'); break; }
    must(result.records.length>0&&Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===offset+result.records.length,'Invalid compression collection cursor');
    offset=meta.nextOffset;
  }
  return ordered(records);
}
async function loadCatalog(name,revision) {
  const keys={channels:'channel_id',source_categories:'category_id',channel_categories:'membership_id',channel_provenance:'provenance_id',channel_checks:'check_id',source_families:'family_id',channel_families:'membership_id',industry_source_scopes:'family_id'},key=keys[name];
  must(Boolean(key),'Unknown source catalog');
  const request=state.epoch,records=[],seen=new Set(); let offset=0,total=null;
  for(;;) {
    const result=await page(name,'topic_id','cloud_core',revision,{offset,limit:100});
    if(request!==state.epoch)return []; validateEvidenceRevision(result,revision);
    const meta=result.page;
    must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&typeof meta.truncated==='boolean'&&Array.isArray(result.records)&&result.records.length<=100,'Invalid source catalog page');
    must(meta.total<=2000,'Catalog record limit exceeded (2000)');
    if(total===null)total=meta.total; else must(total===meta.total,'Source catalog total changed');
    if(meta.offset!==undefined)must(meta.offset===offset,'Source catalog offset drift');
    for(const row of result.records) { must(typeof row[key]==='string'&&row[key]&&!seen.has(row[key]),'Repeated or missing source catalog identity'); seen.add(row[key]); records.push(row); }
    must(records.length<=total&&(result.records.length>0||total===0),'Source catalog pagination made no progress');
    must(meta.truncated===(records.length<total),'Incomplete source catalog pagination');
    if(!meta.truncated) { must(records.length===total,'Incomplete source catalog total'); break; }
    must(Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===offset+result.records.length&&meta.nextOffset>offset&&meta.nextOffset<total,'Invalid source catalog pagination cursor');
    offset=meta.nextOffset;
  }
  return ordered(records);
}
function resetDetails() { state.documentListKey=''; state.listEpoch++; state.detailEpoch++; state.document=null; $('document-list').replaceChildren(); $('document-detail').replaceChildren(); $('document-detail').hidden=true; $('document-status').textContent=''; }
function resetCollection() {
  state.collectionEpoch++;state.collectionCache.clear();state.collectionPending.clear();state.collectionOffsets.clear();state.collectionStates.clear();
  $('collection-summary')?.replaceChildren();
}
async function loadCollectionRows(name,filterField,filterValue,revision,request=state.epoch) {
  const keyField={collection_runs:'run_id',channel_retrievals:'retrieval_id'}[name];must(Boolean(keyField),'Unknown discovery metadata collection');
  const cacheKey=[revision,name,filterField,filterValue].join('|'),pendingKey=request+'|'+cacheKey;
  if(state.collectionCache.has(cacheKey))return state.collectionCache.get(cacheKey);
  if(state.collectionPending.has(pendingKey))return state.collectionPending.get(pendingKey);
  const promise=(async()=>{
    const records=[],seen=new Set();let offset=0,total=null;
    for(;;) {
      const result=await page(name,filterField,filterValue,revision,{offset,limit:100});
      if(request!==state.epoch)return [];validateEvidenceRevision(result,revision);
      const meta=result.page;must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&meta.total<=2000&&typeof meta.truncated==='boolean'&&Array.isArray(result.records)&&result.records.length<=100,'Invalid bounded discovery metadata page');
      if(total===null)total=meta.total;else must(total===meta.total,'Discovery metadata total changed');
      if(meta.offset!==undefined)must(meta.offset===offset,'Discovery metadata offset drift');
      for(const row of result.records){must(typeof row[keyField]==='string'&&row[keyField]&&!seen.has(row[keyField]),'Repeated discovery metadata identity');seen.add(row[keyField]);records.push(row);}
      must(records.length<=total&&(result.records.length>0||total===0)&&meta.truncated===(records.length<total),'Incomplete discovery metadata page');
      if(!meta.truncated)break;
      must(Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===offset+result.records.length&&meta.nextOffset>offset&&meta.nextOffset<total,'Invalid discovery metadata cursor');offset=meta.nextOffset;
    }
    if(request!==state.epoch)return [];
    const rows=ordered(records);state.collectionCache.set(cacheKey,rows);return rows;
  })();
  state.collectionPending.set(pendingKey,promise);
  try{return await promise;}finally{if(state.collectionPending.get(pendingKey)===promise)state.collectionPending.delete(pendingKey);}
}
function currentCollectionRun() { return (state.data.collection_runs||[]).find(row=>row.run_id===state.data.collection_run_id); }
function currentCollectionRetrieval(channelId) { return (state.data.collection_retrievals||[]).find(row=>row.channel_id===channelId&&row.run_id===state.data.collection_run_id); }
function collectionDate(value) { const parsed=new Date(value+'T00:00:00Z');return /^\d{4}-\d{2}-\d{2}$/.test(value)&&!Number.isNaN(parsed.getTime())&&parsed.toISOString().slice(0,10)===value; }
function validateCollectionSnapshot(data) {
  const run=(data.collection_runs||[]).find(row=>row.run_id===data.collection_run_id),rows=data.collection_retrievals||[];
  if(!run){must(!rows.length,'Retrievals have no discovery run');return;}
  must(['running','completed','partial','failed'].includes(run.status),'Unknown discovery run status');
  const counts=['requested_channels','attempted_channels','successful_channels','failed_channels','dated_entries','undated_entries','candidate_entries'];
  for(const key of counts)must(Number.isSafeInteger(run[key])&&run[key]>=0,'Invalid discovery run count');
  must(run.requested_channels<=(data.channels||[]).length&&rows.length===run.requested_channels&&new Set(rows.map(row=>row.channel_id)).size===rows.length,'Discovery run channel counts disagree');
  for(const row of rows){const channel=(data.channels||[]).find(item=>item.channel_id===row.channel_id);must(channel&&row.source_id===channel.source_id&&row.run_id===run.run_id,'Discovery retrieval ownership drift');
    must(['success','failed','not_attempted','skipped'].includes(row.status),'Unknown retrieval status');
    for(const key of ['received_count','dated_count','undated_count','candidate_count'])must(Number.isSafeInteger(row[key])&&row[key]>=0,'Invalid retrieval count');
    must(row.received_count<=2000&&row.received_count===row.dated_count+row.undated_count&&row.candidate_count<=row.received_count,'Discovery retrieval counts disagree');
    must((row.status==='failed'?Boolean(row.failure_code):!row.failure_code)&&(row.status==='success'||row.received_count===0),'Discovery failure boundary missing');
  }
  const sum=key=>rows.reduce((total,row)=>total+row[key],0),attempted=rows.filter(row=>['success','failed'].includes(row.status));
  must(run.attempted_channels===attempted.length&&run.successful_channels===rows.filter(row=>row.status==='success').length&&run.failed_channels===rows.filter(row=>row.status==='failed').length&&run.dated_entries===sum('dated_count')&&run.undated_entries===sum('undated_count')&&run.candidate_entries===sum('candidate_count'),'Discovery run totals disagree');
}
function renderCollectionRun() {
  const parent=$('collection-summary');if(!parent)return;parent.replaceChildren();const run=currentCollectionRun();
  if(state.readerMode==='sources'&&!state.sourceStatusReady){parent.append(element('p',state.sourceStatusError||mapText('展开后读取采集状态；信源入口可直接访问。','Expand to read collection status; source links are available.')));return;}
  if(!run){parent.append(element('p',label('collection_run_none')));return;}
  parent.append(element('h3',label('collection_run')+' · '+enumLabel('collection_run_',run.status)),element('p',label('collection_run_cutoff')+': '+run.cutoff_date+' · '+label('collected_at')+': '+run.completed_at));
  field(parent,'collection_scope',textOf(run,'scope_note'));
  parent.append(element('p',label('collection_attempted')+': '+run.attempted_channels+' / '+run.requested_channels+' · '+label('collection_successful')+': '+run.successful_channels+' · '+label('collection_failed')+': '+run.failed_channels));
  if(state.data.collection_retrievals?.some(r=>r.method==='registered_source_index')){parent.append(element('p',mapText('此处统计入口访问。论文发现与筛选记录见本期洞察的下载清单。','These counts track link access. For paper selection see the monthly downloads.')));return;}
  parent.append(element('p',label('collection_dated')+': '+run.dated_entries+' · '+label('collection_undated')+': '+run.undated_entries+' · '+label('collection_candidates')+': '+run.candidate_entries));
}
function renderCollectionEntries(retrieval,parent) {
  parent.replaceChildren();const offset=state.collectionOffsets.get(retrieval.retrieval_id)||0,cacheKey=[state.revision,retrieval.retrieval_id,offset].join('|'),cached=state.collectionCache.get(cacheKey),status=state.collectionStates.get(cacheKey);
  parent.append(element('h4',label('collection_entries')),element('p',label('collection_entries_help'),'meta'));
  if(status==='failed'){parent.append(element('p',label('collection_entries_failed')),button(label('retry'),()=>loadCollectionEntries(retrieval.retrieval_id,offset,true)));return;}
  if(!cached){parent.append(element('p',label('collection_entries_loading')));return;}
  parent.append(element('p',label('collection_entries_range')+': '+(cached.rows.length?offset+1:0)+'–'+(offset+cached.rows.length)+' / '+cached.total,'meta'));
  if(!cached.rows.length)parent.append(element('p',label('collection_entries_empty')));
  const list=element('ol');
  for(const row of cached.rows){const source=cached.sources.find(item=>item.source_id===row.source_id),item=element('li');item.append(element('h4',source.title));
    field(item,'collection_page_date',(row.date_value||label('collection_date_unverified'))+' · '+enumLabel('collection_date_',row.date_kind));
    field(item,'collection_selection',enumLabel('collection_selection_',row.selection_status));item.append(element('p',enumLabel('collection_review_',row.review_status),'wb-evidence-note'));field(item,'collection_locator',row.locator);external(item,source.canonical_url,label('original_source'));list.append(item);}
  parent.append(list);const actions=element('div','','actions');
  if(offset>0)actions.append(button(label('previous'),()=>loadCollectionEntries(retrieval.retrieval_id,Math.max(0,offset-20))));
  if(cached.truncated)actions.append(button(label('next'),()=>loadCollectionEntries(retrieval.retrieval_id,cached.nextOffset)));parent.append(actions);
}
function refreshCollectionDetails(retrievalId) {
  const retrieval=(state.data.collection_retrievals||[]).find(row=>row.retrieval_id===retrievalId);if(!retrieval)return;
  document.querySelectorAll('[data-collection-retrieval]').forEach(node=>{if(node.open&&node.dataset.collectionRetrieval===retrievalId&&node.collectionContainer)renderCollectionEntries(retrieval,node.collectionContainer);});
}
async function loadCollectionEntries(retrievalId,offset=state.collectionOffsets.get(retrievalId)||0,force=false) {
  if(!state.revision)return;const retrieval=(state.data.collection_retrievals||[]).find(row=>row.retrieval_id===retrievalId&&row.run_id===state.data.collection_run_id);if(!retrieval)return;
  must(Number.isSafeInteger(offset)&&offset>=0,'Invalid discovery entry offset');state.collectionOffsets.set(retrievalId,offset);
  const revision=state.revision,request=state.epoch,collectionEpoch=state.collectionEpoch,cacheKey=[revision,retrievalId,offset].join('|'),pendingKey=[request,collectionEpoch,cacheKey].join('|');
  const active=()=>request===state.epoch&&collectionEpoch===state.collectionEpoch&&revision===state.revision&&retrieval.run_id===state.data.collection_run_id;
  if(!force&&state.collectionCache.has(cacheKey)){refreshCollectionDetails(retrievalId);return state.collectionCache.get(cacheKey);}
  if(state.collectionPending.has(pendingKey))return state.collectionPending.get(pendingKey);
  state.collectionStates.set(cacheKey,'loading');refreshCollectionDetails(retrievalId);
  const promise=(async()=>{
    try{
      const result=await page('collection_entries','retrieval_id',retrievalId,revision,{offset,limit:20});if(!active())return;validateEvidenceRevision(result,revision);
      const meta=result.page;must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&meta.total<=2000&&meta.total===retrieval.received_count&&typeof meta.truncated==='boolean'&&Array.isArray(result.records)&&result.records.length<=20,'Invalid discovery entry page');
      must(meta.offset===undefined||meta.offset===offset,'Discovery entry offset drift');must(offset+result.records.length<=meta.total&&meta.truncated===(offset+result.records.length<meta.total)&&(result.records.length>0||meta.total===0),'Incomplete discovery entry page');
      if(meta.truncated)must(Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===offset+result.records.length&&meta.nextOffset>offset,'Invalid discovery entry cursor');
      must(new Set(result.records.map(row=>row.entry_id)).size===result.records.length,'Duplicate discovery entry');
      const run=currentCollectionRun();for(const row of result.records){must(row.entry_id&&row.retrieval_id===retrievalId&&row.run_id===retrieval.run_id&&row.channel_id===retrieval.channel_id&&typeof row.source_id==='string'&&row.source_id,'Discovery entry ownership drift');
        must(row.review_status==='listing_metadata_not_primary_review'&&['title_match_pending_review','unmatched_title','reference'].includes(row.selection_status),'Discovery metadata promoted to reviewed fact');
        must(['published','updated','source_claimed_date','unverified'].includes(row.date_kind)&&typeof row.date_value==='string'&&(row.date_kind==='unverified'?row.date_value==='':collectionDate(row.date_value)&&row.date_value<=run.cutoff_date),'Unverified discovery date');
      }
      const ids=[...new Set(result.records.map(row=>row.source_id))],sources=ids.length?await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','title','canonical_url']):{records:[],revision};
      if(!active())return;validateEvidenceRevision(sources,revision);must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>ids.includes(row.source_id)&&row.business_id==='cloud-core'&&typeof row.title==='string'&&row.title),'Missing exact discovery canonical source');for(const source of sources.records)safeUrl(source.canonical_url);
      const value={rows:ordered(result.records),sources:sources.records,total:meta.total,truncated:meta.truncated,nextOffset:meta.nextOffset};state.collectionCache.set(cacheKey,value);state.collectionStates.set(cacheKey,'ready');if((state.collectionOffsets.get(retrievalId)||0)===offset)refreshCollectionDetails(retrievalId);return value;
    }catch(error){if(active()){if(fatal(error))fail(error);else{state.collectionStates.set(cacheKey,'failed');if((state.collectionOffsets.get(retrievalId)||0)===offset)refreshCollectionDetails(retrievalId);}}}
    finally{if(state.collectionPending.get(pendingKey)===promise)state.collectionPending.delete(pendingKey);}
  })();state.collectionPending.set(pendingKey,promise);return promise;
}
function resetEvidence() {
  globalThis.LRICompressionMonthly?.reset();
  state.evidenceEpoch++; state.paperSummaryError=''; state.evidence=[]; state.evidencePage=null; state.evidenceOffset=0; state.evidenceBusy=false; state.evidenceError=false; state.evidenceProgress=null;
  $('evidence-cards').replaceChildren(); $('evidence-status').textContent=''; $('paper-summary-status').textContent=''; $('evidence-retry').hidden=true;
}
function clear() {
  globalThis.LRIImportedPaperReview?.reset();
  state.relatedCache=null; state.paperIndexCache=null;
  resetCollection();
  for(const id of ['topic-title','topic-summary','reading-context','home-period','home-judgement','finding-cards','update-finding-cards','report-list','channel-status','insight-observation','insight-boundary','insight-freshness','channel-cards','ascend-cards','lineage-cards','source-scan-cards','direction-detail','monthly-directions','selection-title','selection-status','cell-review','scope-detail','monthly-status','monthly-rows','legacy-status','technique-cards','task-cards','benchmark-contract','measurement-status','review-notes','flywheel-path','flywheel-rules'])$(id).replaceChildren();
  $('direction-detail').hidden=true;
  $('cell-review').hidden=true; resetDetails(); resetEvidence();
}
function fail(error) {
  globalThis.LRICloudFirstRetire?.();
  const directory=state.directoryReady?state.directoryData:null,revision=state.directoryRevision;
  state.epoch++; state.periodEpoch++; state.scopeEpoch++; state.legacyEpoch++; state.revision=''; state.profile=null; state.data={}; state.scopeReady=false; state.scopes=[]; state.reviews=[];
  for(const key of state.disclosureOpen.keys())if(key.startsWith('channel:'))state.disclosureOpen.set(key,false);
  clear();controls(false);$('scope-retry').hidden=true;
  if(directory){state.data=directory;state.revision=revision;$('topic-title').textContent=label('eyebrow');renderChannels();showLoadError(error,true);}else{state.directoryReady=false;showLoadError(error);}
  console.error('Compression snapshot unavailable',error);
}
function currentScope() { return state.scopes.find(row=>row.scope_id===state.scope); }
function currentCell() { return state.data.cells?.find(row=>row.cell_id===state.cell); }
function cellTitle(cell) { return title(cell)||[title(state.data.objects.find(row=>row.object_id===cell?.object_id)),title(state.data.methods.find(row=>row.method_id===cell?.method_id))].join(' × '); }
function currentReview(cellId) { return state.reviews.find(row=>row.cell_id===cellId); }
function renderOverview() {
  const observation=$('insight-observation'),boundary=$('insight-boundary'),freshness=$('insight-freshness');
  observation.replaceChildren(); boundary.replaceChildren(); freshness.replaceChildren();
  const judgement=$('home-judgement'),context=[state.revision,state.scope,state.period,state.locale].join('|');
  if(judgement.dataset.synthesisContext!==context||!judgement.textContent.trim()){
    judgement.textContent=state.profile?label('conclusion_from_checked_facts'):'';
    delete judgement.dataset.synthesisContext;
  }
  if(!state.profile)return;
  const scope=currentScope();
  const period=state.data.trend_periods.find(row=>row.period_id===state.period);
  $('home-period').textContent=label('view_home')+(period?' · '+period.month:'')+' · '+label('latest_check_record')+': '+state.profile.last_verified;
  if(state.scopeError)observation.append(element('p',label('scope_read_failed')));
  else if(state.scopeBusy)observation.append(element('p',label('loading')));
  else if(!scope||!state.scopeReady)observation.append(element('p',label('no_scope')));
  else {
    observation.append(element('p',scope.coverage_note||label('sample_boundary')),element('p',label('curation_scope_boundary'),'meta'));
    boundary.append(element('p',enumLabel('status_',scope.status)+' · '+label('validation_per_item')));
    boundary.append(element('p',label('source_collection_boundary'),'meta'));
  }
  if(scope)freshness.append(element('p',label('scope_window')+': '+scope.window_start+' — '+scope.window_end+' · '+label('collected_at')+': '+scope.collected_at));
  freshness.append(element('p',label('last_verified')+': '+state.profile.last_verified+' · '+label('snapshot_revision')+': '+state.revision.slice(0,12)));
  renderFindings();
}
function visibleFindings(currentOnly=false) {
  const period=state.data.trend_periods?.find(row=>row.period_id===state.period),scope=currentScope();
  const selectedCells=new Set(state.focusCells.length?state.focusCells:state.cell?[state.cell]:state.data.cells.filter(cell=>!state.object||cell.object_id===state.object).map(cell=>cell.cell_id));
  const relatedIds=new Set((state.data.finding_cells||[]).filter(link=>selectedCells.has(link.cell_id)).map(row=>row.finding_id));
  return ordered(state.data.findings||[]).filter(row=>{
    if((state.cell||state.object)&&!relatedIds.has(row.finding_id))return false;
    const event=row.kind==='current_event'&&row.recent_event_eligible===true;
    if(currentOnly&&!event)return false;
    if(event) {
      if(!state.scopeReady||!period||!scope||!row.change_date||!state.data.finding_scopes.some(link=>link.finding_id===row.finding_id&&link.scope_id===state.scope))return false;
      if(!row.change_date.startsWith(period.month)||row.change_date<scope.window_start||row.change_date>scope.window_end)return false;
    }
    return true;
  });
}
function findingCard(row,layer='conclusion') {
  const card=element('article','','card'); card.dataset.finding=row.finding_id;
  const links=state.data.finding_evidence.filter(item=>item.finding_id===row.finding_id);
  const sources=[...new Map(links.map(link=>[link.source_id,sourceById(link.source_id)])).values()];
  const facts=element('div');facts.dataset.readingLayer='facts';
  facts.append(element('p',enumLabel('finding_kind_',row.kind)+(row.change_date?' · '+row.change_date:''),'meta'),element('h3',title(row)||sources.map(source=>source.title).join(' / ')));
  facts.append(element('p',sources.map(source=>source.title).join(' / '),'meta'));
  field(facts,'source_facts',textOf(row,'change'));
  if(textOf(row,'mechanism')&&textOf(row,'mechanism')!==textOf(row,'change'))field(facts,'reported_mechanism',textOf(row,'mechanism'));
  const keywords=element('div','','wb-keywords');
  for(const word of ordered(state.data.finding_keywords.filter(item=>item.finding_id===row.finding_id)))keywords.append(element('span',textOf(word,'keyword'),'wb-keyword'));
  if(keywords.children.length){keywords.setAttribute('aria-label',label('keywords'));facts.append(keywords);}
  const findingCells=new Set(state.data.finding_cells.filter(link=>link.finding_id===row.finding_id).map(link=>link.cell_id));
  field(facts,'related_directions',ordered(state.data.cells).filter(cell=>findingCells.has(cell.cell_id)).map(cellTitle).join(' · '));
  if(row.publication_date)field(facts,'publication_date',row.publication_date);
  else facts.append(element('p',label('no_verified_publication_date'),'meta'));
  field(facts,'date_kind',enumLabel('date_',row.date_kind));field(facts,'checked_at',row.checked_at);
  const depths=[...new Set(links.map(link=>enumLabel('depth_',link.checked_scope)))];
  facts.append(element('p',label('review_depth')+': '+depths.join(' / ')+' · '+label(links.some(link=>link.local_measurement)?'measurement_recorded':'no_local_validation'),'wb-evidence-note'));
  const originals=element('div','','actions');
  for(const source of sources)external(originals,source.canonical_url,label('original_source')+' · '+(source.external_id||source.title));facts.append(originals);card.append(facts);
  const more=disclosure('finding:'+layer+':'+row.finding_id+':analysis',label('read_in_detail'));more.dataset.readingLayer='analysis';
  field(more,'background',textOf(row,'background'));field(more,'innovation',textOf(row,'innovation'));field(more,'results',textOf(row,'results'));
  field(more,'boundary',textOf(row,'ascend_boundary'));
  for(const link of links) {
    const source=sourceById(link.source_id),evidence=element('div','','wb-finding-source');
    evidence.append(element('h4',source.title));field(evidence,'supported_claim',textOf(link,'supported_claim'));
    field(evidence,'review_depth',enumLabel('depth_',link.checked_scope));field(evidence,'evidence_locator',link.evidence_locator);
    field(evidence,'observed_version',link.observed_version);field(evidence,'checked_at',link.checked_at);
    more.append(evidence);
  }
  card.append(more);
  if(layer==='conclusion') {
    const conclusion=element('div','','wb-finding-conclusion');conclusion.dataset.readingLayer='conclusion';
    conclusion.append(element('h4',label('analyst_conclusion')),element('p',label('analyst_implication'),'meta'));
    field(conclusion,'one_sentence',textOf(row,'summary'));field(conclusion,'research_relevance',textOf(row,'relevance'));if(textOf(row,'implication')!==textOf(row,'relevance'))field(conclusion,'business_implication',textOf(row,'implication'));
    const advice=disclosure('finding:'+layer+':'+row.finding_id+':advice',label('next_action'));advice.append(element('p',textOf(row,'next_suggestion')));conclusion.append(advice);card.append(conclusion);
  }
  return card;
}
function renderFindings() {
  const archive=$('finding-cards'),updates=$('update-finding-cards');archive.replaceChildren();updates.replaceChildren();
  const current=visibleFindings(true),background=visibleFindings().filter(row=>row.kind!=='current_event');
  $('current-source-readings').hidden=current.length===0;
  if(background.length){archive.append(element('p',label('background_not_new'),'meta'));for(const row of background)archive.append(findingCard(row));}
  else archive.append(element('p',label(state.scopeBusy?'loading':'no_current_findings')));
  if(!current.length)updates.append(element('p',label(state.scopeBusy?'loading':'no_current_findings')));
  for(const row of current)updates.append(findingCard(row,'facts'));
}
function isOngoingCalendarMonth(period, now=new Date()) {
  return period.source_status==='ongoing'&&period.month===now.toISOString().slice(0,7);
}
function renderReports() {
  refreshSynthesis();
  const parent=$('report-list');parent.replaceChildren();
  const months=state.data.trend_periods.filter(row=>row.month>='2026-10').sort((a,b)=>b.month.localeCompare(a.month));
  const requestedMonth=new URLSearchParams(location.search).get('archiveMonth');
  const detailMonth=months.some(row=>row.period_id===requestedMonth)?requestedMonth:'';
  parent.dataset.archiveDetail=detailMonth;
  globalThis.CCNTrainingFree?.cloud?.(parent,state.locale,detailMonth||'archive');
  parent.append(element('h3',detailMonth?mapText(detailMonth.replace('-', ' 年 ')+' 月洞察',detailMonth+' insight'):mapText('按月份查看洞察','Browse insights by month')));
  if(detailMonth){const back=new URL('index.html',location.href);back.searchParams.set('month',detailMonth);back.searchParams.delete('scope');back.searchParams.delete('archiveMonth');back.hash='view-reports';const link=element('a',mapText('返回全部月份','Back to all months'));link.href=back.pathname+back.search+back.hash;parent.append(link);}
  else parent.append(element('p',mapText('选择一个月份，阅读该月的洞察与报告。','Choose a month to read its insight and report.'),'reader-note'));
  const grid=element('div','','wb-archive-months');parent.append(grid);
  for(const row of months) {
    const card=element('section','','wb-archive-month');
    card.id='archive-month-'+row.period_id;card.dataset.archiveMonth=row.period_id;card.dataset.periodId=row.period_id;card.dataset.sectionLabel=row.month.replace('-', ' 年 ')+' 月洞察';card.dataset.sectionLabelEn=row.month+' insight';card.dataset.sectionLevel='3';card.dataset.sectionNumber=row.month.slice(-2);const monthUrl=new URL('index.html',location.href);monthUrl.searchParams.set('month',row.period_id);monthUrl.searchParams.set('archiveMonth',row.period_id);monthUrl.searchParams.delete('scope');monthUrl.hash='view-reports';card.dataset.sectionHref=monthUrl.pathname+monthUrl.search+monthUrl.hash;
    if(row.period_id===(detailMonth||state.period))card.classList.add('is-selected');
    if(detailMonth&&row.period_id!==detailMonth){card.hidden=true;card.style.display='none';}
    card.append(element('h4',mapText(row.month.replace('-', ' 年 ')+' 月',row.month)));
    const reportMonth=row.month==='2026-10';
    const monthlyScope=(state.scopes||[]).find(scope=>scope.period_id===row.month&&scope.digest_json);
    const summary=monthlyScope?JSON.parse(monthlyScope.digest_json):null;
    const title=reportMonth?mapText('推理压缩洞察：技术取舍与业务验证','Inference compression: technical choices and business validation'):mapText('推理压缩月度洞察','Monthly inference compression insight');
    card.append(element('p',title,'wb-archive-month-title'));
    card.append(element('p',summary?mapText(summary.thesis_zh,summary.thesis_en):row.month==='2026-12'?mapText('12 月 1—27 日。比较打包权重执行、不同并发下的 KV 缓存和线性注意力的免训练状态压缩。','December 1–27. Packed execution, KV under load and training-free recurrent state compression.'):reportMonth?mapText('10 月报告主张先验证可执行的压缩，不以最低位宽决定优先级。重点比较块对齐混合精度、量化误差补偿和低秩 KV 缓存，分别对应解码效率、质量恢复与长上下文容量。材料覆盖至 10 月 9 日，机制与指标复核至 10 月 15 日；尚无本地昇腾实测。','The October report prioritizes deployable compression over the lowest bit width. It compares block-aligned mixed precision, error compensation and low-rank KV cache for decoding efficiency, quality recovery and long-context capacity. Sources cover October 9; mechanism and metric checks run through October 15. No local Ascend measurement was available.'):(row.month==='2026-11'?mapText('覆盖 11 月 1—30 日。围绕量化的格式与执行、同一预算下的稀疏和蒸馏、长上下文的容量与质量，汇总本月证据和研究判断。','Covers November 1–30: quantization formats and execution, sparsity and distillation under equal budgets, and long-context capacity and quality.'):mapText('查看该月已登记的洞察和动态；资料状态以该月页面为准。','Read the recorded insight and updates for this month; check its page for the evidence status.')),'wb-archive-month-description'));
    const actions=element('div','','wb-archive-actions');
    const archiveLink=(view,text)=>{const target=new URL('index.html',location.href);target.searchParams.set('month',row.period_id);target.searchParams.delete('scope');if(view==='reports')target.searchParams.set('archiveMonth',row.period_id);else target.searchParams.delete('archiveMonth');target.hash='view-'+view;const link=element('a',text);link.href=target.pathname+target.search+target.hash;return link;};
    actions.append(archiveLink(reportMonth?'reports':'home',reportMonth?mapText('查看 10 月整体报告','Read October report'):mapText('查看该月洞察','Read monthly insight')));
    actions.append(archiveLink('updates',mapText('查看当月动态','See monthly updates')));
    if(reportMonth){const pdf=element('a',mapText('打开 10 月报告 PDF','Open October PDF'));pdf.href='/business_insight/cloud_core/reports/ascend-2026-10-20261015-v6-r4/ascend-compression-reading-8b8e0225b0bb.pdf';pdf.target='_blank';pdf.rel='noopener noreferrer';actions.append(pdf);}
    card.append(actions);grid.append(card);
  }
  if(state.view==='reports')document.dispatchEvent(new Event('lri:sections-changed'));
}
function renderChannelEntry(row) {
    const card=element('article','','card');card.append(element('h6',title(row)),element('p',textOf(row,'focus'),'reader-note'));
    card.dataset.channelId=row.channel_id;
    const memberships=state.data.channel_categories.filter(link=>link.channel_id===row.channel_id);
    const paths=memberships.map(link=>categoryPath(link.category_id)),technical=paths.filter(path=>path[0]?.family_id==='technical'),other=paths.filter(path=>path[0]?.family_id!=='technical');
    if(other.length)card.append(element('p',label('original_category')+': '+other.map(path=>path.map(title).join(' / ')).join(' · '),'meta'));
    card.append(element('p',label('reference_types')+': '+(row.channel_role?enumLabel('channel_role_',row.channel_role):label('unknown')),'meta'));
    const checks=state.data.channel_checks.filter(check=>check.channel_id===row.channel_id).sort((a,b)=>b.checked_at.localeCompare(a.checked_at)),latest=checks[0];
    card.append(element('p',label('entrypoint_check')+': '+(latest?enumLabel('entrycheck_',latest.result)+(latest.checked_at?' · '+latest.checked_at:''):label('unknown')),'wb-evidence-note'));
    card.append(element('p',label('actual_collection')+': '+enumLabel('collection_',row.scan_status),'wb-evidence-note'));
    const retrieval=currentCollectionRetrieval(row.channel_id);
    if(retrieval){card.append(element('p',label('collection_current')+': '+enumLabel('collection_result_',retrieval.status)+' · '+label('collection_received')+': '+retrieval.received_count,'reader-note'));
      card.append(element('p',textOf(retrieval,'boundary'),'meta'));if(retrieval.failure_code)field(card,'collection_failed',retrieval.failure_code);
    }else card.append(element('p',label('collection_source_not_attempted'),'meta'));
    const actions=element('div','','actions');external(actions,sourceById(row.source_id).canonical_url,label('visit_channel'));card.append(actions);
    const details=disclosure('channel:'+row.channel_id,label('channel_details'));details.append(element('p',textOf(row,'focus')));
    if(technical.length)field(details,'original_technical_category',technical.map(path=>path.map(title).join(' / ')).join(' · '));
    field(details,'source_type',enumLabel('authority_',row.source_authority));field(details,'channel_review',textOf(row,'discovery_rule'));
    field(details,'review_depth',enumLabel('channeldepth_',row.verification_scope));details.append(element('p',label('entrypoint_not_research'),'meta'));
    for(const check of checks){field(details,'entrypoint_check',enumLabel('entrycheck_',check.result)+' · '+check.checked_at);field(details,'check_scope',enumLabel('checkscope_',check.verification_scope));if(textOf(check,'reason'))field(details,'check_reason',textOf(check,'reason'));}
    const provenance=state.data.channel_provenance.filter(item=>item.channel_id===row.channel_id);
    for(const proof of provenance)if(proof.origin_note)field(details,'original_note',proof.origin_note+(proof.origin_line?' · '+proof.origin_line:''));
    if(retrieval){details.dataset.collectionRetrieval=retrieval.retrieval_id;const container=element('div');details.collectionContainer=container;renderCollectionEntries(retrieval,container);details.append(container);}
    card.append(details);
    if(details.open&&retrieval)loadCollectionEntries(retrieval.retrieval_id);
    return card;
}

function sourceEntryList(entries,parent) {
  for(const entry of entries){
    const row=entry.channel,line=element('div','','reader-note');line.dataset.sourceEntry=row.channel_id;
    const actions=element('div','','actions');external(actions,sourceById(row.source_id).canonical_url,title(row));line.append(actions);
    const details=disclosure('source-entry:'+row.channel_id,label('source_entry_details'));
    const build=()=>{if(!details.entryBuilt){details.append(renderChannelEntry(row));details.entryBuilt=true;}};
    details.addEventListener('toggle',()=>{if(details.open)build();});if(details.open)build();line.append(details);parent.append(line);
  }
}
function ensureIndustryUpdates() {
  if(state.domain!=='industry'||!state.revision||!globalThis.LRIIndustryUpdates)return;
  const revision=state.revision,epoch=state.epoch;
  if(state.industryRevision===revision&&state.industryEpoch===epoch)return;
  state.industryRevision=revision;state.industryEpoch=epoch;state.industrySnapshot=null;state.industryError='';state.industryBusy=true;
  LRIIndustryUpdates.load(revision,state.directoryData||state.data).then(snapshot=>{
    if(state.epoch!==epoch||state.revision!==revision)return;
    state.industrySnapshot=snapshot;state.industryBusy=false;if(state.domain==='industry')renderChannels();
  }).catch(error=>{
    if(state.epoch!==epoch||state.revision!==revision)return;
    state.industryError=error.message;state.industryBusy=false;if(state.domain==='industry')renderChannels();
  });
}
function renderIndustryUpdates(card,familyId) {
  const snapshot=state.industrySnapshot;
  if(!snapshot||snapshot.revision!==state.revision)return;
  const updates=LRIIndustryUpdates.forFamily(snapshot,familyId);if(!updates.length)return;
  const area=element('section','','industry-updates');
  area.append(element('h6',mapText('近期版本与能力变化','Recent releases and capability changes')));
  const sourceLink=(parent,id)=>{
    const source=snapshot.sources.find(row=>row.source_id===id);external(parent,source.canonical_url,mapText('官方原文','Official source'));
  };
  const kindText={stable:['正式版','Stable release'],candidate:['候选版','Release candidate'],project_progress:['项目进展','Project progress'],main_change:['主干变更','Main-branch change'],version_documentation:['版本配套说明','Version compatibility notes']};
  for(const update of updates){
    const block=element('article','','industry-update');block.dataset.industryUpdate=update.update_id;
    const kind=kindText[update.release_kind];
    block.append(element('p',mapText(...kind)+' · '+update.version_label,'industry-update-kind'),element('h6',title(update)),element('p',textOf(update,'summary')));
    const date=update.release_date_kind==='unknown'?mapText('发布日期未确认','Publication date unconfirmed'):mapText(update.release_date_kind==='official_publication'?'官方文章日期：':update.release_date_kind==='month_only'?'项目记录月份：':'版本说明日期：',update.release_date_kind==='official_publication'?'Official article date: ':update.release_date_kind==='month_only'?'Project log month: ':'Release-note date: ')+update.release_date;
    const meta=element('p',date+(update.platform_published_date?' · '+mapText('平台发布日期：','Platform publication: ')+update.platform_published_date:'')+' · '+mapText('核对：','Reviewed: ')+update.checked_at,'meta');
    sourceLink(meta,update.source_id);block.append(meta);
    const changes=ordered(snapshot.changes.filter(row=>row.update_id===update.update_id));
    const detail=element('div','','industry-update-content');
    for(const change of changes){
      const item=element('section','','industry-change');item.dataset.industryChange=change.change_id;
      item.append(element('h6',title(change)),element('p',textOf(change,'fact')),element('p',mapText('适用条件：','Conditions: ')+textOf(change,'conditions'),'reader-note'));
      const refs=element('p','','industry-change-links');sourceLink(refs,change.source_id);
      for(const link of LRIIndustryUpdates.reviewedLinks(snapshot).filter(row=>row.change_id===change.change_id)){
        const topic=snapshot.topics.find(row=>row.compression_topic_id===link.compression_topic_id),a=element('a',title(topic)+' · '+mapText(link.relation_kind==='compression_direct'?'压缩相关':'部署配套',link.relation_kind==='compression_direct'?'Compression':'Deployment'));
        a.href='topic.html?topic='+encodeURIComponent(topic.compression_topic_id);refs.append(a);
      }
      item.append(refs);detail.append(item);
    }
    for(const [key,zh,en] of [['scope','硬件与模型','Hardware and models'],['dependencies','版本依赖','Version dependencies'],['boundary','证据边界','Evidence boundary']]){
      const p=element('p');p.append(element('strong',mapText(zh,en)+'：'),document.createTextNode(textOf(update,key)));detail.append(p);
    }
    detail.append(element('p',update.date_locator,'meta'));block.append(detail);area.append(block);
  }
  area.classList.add('source-release-list');card.append(area);
}

const inventoryAuditCache=new Map();
function renderInventoryAudit(parent){
 const root=element('section','','source-inventory-audit');root.id='source-inventory-audit';root.dataset.sectionLabel=mapText('论文收录与阅读进度','Paper inventory and reading progress');root.append(element('h3',mapText('这些论文，读到哪一步了','How far have these papers been reviewed?')),element('p',mapText('论文收进库，不等于已经读过。这里分别列出收了多少、筛了多少、读了多少，以及用了多少。','A paper in the library is not necessarily reviewed. Collection, screening, review and topic use are tracked separately.')));parent.append(root);
 const revision=state.revision,status=element('p',mapText('正在核对当前版本的库存…','Checking inventory for the current revision…'),'meta');root.append(status);
 const load=()=>{if(!inventoryAuditCache.has(revision)){const task=fetch(new URL('local-content/inventory-audit.json?revision='+encodeURIComponent(revision),location.href)).then(r=>{if(!r.ok)throw Error('Inventory unavailable');return r.json();}).then(v=>{must(v.schema_version===1&&v.revision===revision&&v.funnel?.length===4&&v.counts,'Inventory version mismatch');return v;}).catch(e=>{inventoryAuditCache.delete(revision);throw e;});inventoryAuditCache.set(revision,task);}
 inventoryAuditCache.get(revision).then(v=>{if(!root.isConnected||state.revision!==revision)return;status.textContent=mapText('维护源盘点日期：','Maintained-source audit: ')+v.audit_date+mapText('；不是全网最新覆盖声明。','; not a claim of complete current web coverage.');const stages=element('div','','source-inventory-stages');for(const stage of v.funnel){const item=element('article');item.dataset.inventoryStage=stage.id;item.append(element('span',textOf(stage,'label')),element('strong',Number(stage.count).toLocaleString(state.locale==='en'?'en-US':'zh-CN')),element('p',textOf(stage,'note')));stages.append(item);}root.append(stages);
 const c=v.counts,g=v.gaps,scope=element('p',mapText('专题引用的论文里，','Topic citations include ')+c.topic_section_checked_papers+mapText(' 篇核对过指定章节，',' with selected-section checks, ')+c.topic_abstract_only_papers+mapText(' 篇目前只读过摘要。明确记录为全文审阅的有 ',' with abstract checks only, and ')+c.full_paper_review_refs+mapText(' 篇。上面几类来自不同记录，不能相减或直接算成“读完了百分之几”。',' explicit full-paper reviews. Stages use different records and cannot be turned into a review-completion percentage.'),'source-inventory-scope');root.append(scope);
 const gaps=element('div','','source-inventory-gaps');gaps.append(element('h4',mapText('下一步先补哪些内容','What should be reviewed next?')));for(const [n,zh,en]of [[g.summary_papers_not_yet_cited,'篇已有阅读摘要，还没用进长期专题；它们可能已在本期动态或报告里。','reviewed-summary papers are not yet cited by long-term topics; they may already appear in updates or reports.'],[g.machine_candidate_papers_not_yet_cited,'个候选还没用进专题，需要继续读原文，判断是否相关、是否带来了有价值的新方法。','machine-candidate identifiers need review of relevance and contribution before topic use.'],[g.cited_papers_missing_from_old_discovery_pipeline,'篇已被专题引用，却没同步到旧筛选表，所以不能用旧表判断现在读了多少。','topic-cited identifiers are absent from the old screening table, which does not reflect current review progress.']]){const p=element('p');p.append(element('strong',String(n)+' '),document.createTextNode(mapText(zh,en)));gaps.append(p);}root.append(gaps);
 const limits=element('p',(state.locale==='en'?v.limits_en:v.limits_zh).slice(2,3).join(' '),'source-inventory-limits');root.append(limits);document.dispatchEvent(new Event('lri:sections-changed'));
 }).catch(()=>{if(!root.isConnected)return;status.textContent=mapText('库存盘点暂不可用；下方三个信源目录仍可阅读。','Inventory audit unavailable; the three source registers remain accessible.');status.append(button(mapText('重试','Retry'),load));});};load();
}
function sourceRecordHref(id){const query=new URLSearchParams(location.search);query.set('lang',state.locale);return 'source-records.html?'+query.toString()+'#'+encodeURIComponent(id);}
function renderSourceEntryLinks(entries,sources,parent){
 const seen=new Set(),links=[];
 for(const entry of entries){const source=sources.get(entry.channel.source_id);if(!source?.canonical_url||seen.has(source.canonical_url))continue;seen.add(source.canonical_url);links.push({entry,url:safeUrl(source.canonical_url)});}
 const anchor=(item,compact=false)=>{const {entry,url}=item;let name=enumLabel('source_entry_kind_',entry.entry_kind);if(compact){const subject=new URL(url).pathname.match(/\/(?:list|rss)\/([^/]+)/);name=subject?decodeURIComponent(subject[1]):title(entry.channel);}
  const link=element('a',name+(compact?'':' ↗'));link.href=url;link.title=url;link.target='_blank';link.rel='noopener noreferrer';link.setAttribute('aria-label',title(entry.channel)+' · '+url);return link;};
 const standard=(item,target)=>{const box=element('div','','source-register-entry'),address=element('small',item.url.replace(/^https?:\/\/(?:www\.)?/,''),'source-table-url');address.title=item.url;box.append(anchor(item),address);target.append(box);};
 const subjects=links.filter(item=>item.entry.entry_kind==='subject_list'),feeds=links.filter(item=>item.entry.entry_kind==='rss'),other=links.filter(item=>!['subject_list','rss'].includes(item.entry.entry_kind));
 const chips=(items,target,labelText)=>{const group=element('div','','source-link-group');if(labelText)group.append(element('span',labelText,'source-link-group-label'));const list=element('div','','source-link-chips');for(const item of items)list.append(anchor(item,true));group.append(list);target.append(group);};
 for(const item of other.slice(0,2))standard(item,parent);
 if(subjects.length)chips(subjects,parent,mapText('学科','Subjects'));
 if(other.length>2){const more=element('details','','source-links-more');more.append(element('summary',mapText('更多入口','More links')+' · '+(other.length-2)));const content=element('div','','source-links-expanded');for(const item of other.slice(2))standard(item,content);more.append(content);parent.append(more);}
 if(feeds.length){if(other.length||subjects.length){const more=element('details','','source-links-more source-feed-links');more.append(element('summary',mapText('RSS 订阅','RSS feeds')+' · '+feeds.length));chips(feeds,more);parent.append(more);}else chips(feeds,parent,mapText('RSS 订阅','RSS feeds'));}
}
function renderChannels(){
 if(!state.directoryReady||!Array.isArray(state.data.source_families))return;
 const parent=$('channel-cards');parent.replaceChildren();parent.removeAttribute('role');parent.removeAttribute('aria-labelledby');
 globalThis.CCNTrainingFree?.entry(parent,state.locale);
 globalThis.CCNTrainingFree?.cloud?.(parent,state.locale);
 const coverageLink=element('a',mapText('查看资料覆盖与阅读状态 →','View collection and review coverage →'),'source-coverage-link');coverageLink.href='#source-inventory-audit';parent.append(coverageLink);
 if(document.querySelector('script[src^="local-content-adapter.js"]')){
  const run=currentCollectionRun(),scope=(state.scopes||[]).find(row=>row.scope_id===state.scope);
  const review=run?.cutoff_date==='2026-12-27'?{period_id:'2026-12',source_review_url:'/ai-infra/source-review-december.html'}:(scope?.digest_json?JSON.parse(scope.digest_json):null);
  if(review?.source_review_url){
    const ym=review.period_id.split('-');
    const reviewLink=element('a',mapText('查看 '+Number(ym[1])+' 月来源核查台账 →','View '+review.period_id+' source review →'),'source-coverage-link');
    reviewLink.href=review.source_review_url;
    if(run?.cutoff_date?.startsWith(review.period_id))reviewLink.textContent+=mapText(' · 登记入口响应 ',' · Registered links reached ')+run.successful_channels+'/'+run.requested_channels;
    parent.append(reviewLink);
  }
 }
 const receiptByChannel=new Map((state.data.collection_retrievals||[]).map(r=>[r.channel_id,r]));
 state.sourceTableFilters=state.sourceTableFilters||{};
 $('channel-prev').parentElement.hidden=true;
 const loaded=['academic','industry','hotspot'].filter(group=>state.data.source_families.some(row=>row.ui_group===group));
 $('channel-status').textContent=mapText('三个独立目录 · 已载入 ','Three separate registers · Loaded ')+loaded.length+'/3';
 $('source-subject-overview').textContent=mapText('按来源主体维护，原始入口、定位、跟踪重点与核对记录分开保存。三个表格独立筛选；产业界通过生态列区分昇腾和跨平台来源。','Maintain source identities, entrypoints, purpose and review records separately. Each register filters independently; industry uses an ecosystem column.');
 const sources=new Map(state.data.primarySources.map(row=>[row.source_id,row]));
 for(const domain of ['academic','industry','hotspot']){
  const section=element('section','','source-domain-register');section.id='source-register-'+domain;section.dataset.sectionLabel=enumLabel('domain_',domain);section.dataset.sectionLabelEn={hotspot:'News and signals',industry:'Industry',academic:'Academic'}[domain];section.dataset.sectionLevel='4';
  const heading=element('div','','source-domain-heading'),headingCopy=element('div');
  headingCopy.append(element('p',mapText({hotspot:'03 / 发现变化',industry:'02 / 跟踪实现',academic:'01 / 深入研究'}[domain],{hotspot:'03 / DISCOVER',industry:'02 / IMPLEMENT',academic:'01 / RESEARCH'}[domain]),'source-domain-kicker'),element('h4',enumLabel('domain_',domain)));
  headingCopy.append(element('p',mapText({hotspot:'从资讯发现线索，再回到原始材料。',industry:'跟踪框架、工具与硬件的实现能力。',academic:'沿论文、会议与研究团队查找方法和证据。'}[domain],{hotspot:'Discover signals, then trace the original material.',industry:'Track implementation in frameworks, tools and hardware.',academic:'Find methods and evidence through papers, venues and research groups.'}[domain]),'source-domain-description'));heading.append(headingCopy);section.append(heading);
  if(!loaded.includes(domain)){const error=state.sourceGroupErrors?.get(domain);section.append(element('p',error?mapText('该目录暂未读入，可重试。','This register is unavailable. Retry to load it.'):mapText('正在载入目录…','Loading register…'),'meta'));if(error)section.append(button(mapText('重试目录','Retry register'),()=>showSourceGroup(domain).catch(()=>{})));parent.append(section);continue;}
  const saved=state.sourceTableFilters[domain]||(state.sourceTableFilters[domain]={query:'',important:true,ecosystem:'',category:''});
  const filters=element('div','','source-table-controls'),input=element('input');input.type='search';input.id='source-search-'+domain;input.value=saved.query;input.placeholder=mapText('搜索名称、链接或跟踪方向','Search name, URL or focus');input.setAttribute('aria-label',enumLabel('domain_',domain)+' · '+mapText('搜索','Search'));
  const range=element('select');range.setAttribute('aria-label',enumLabel('domain_',domain)+' · '+mapText('显示范围','Display range'));for(const [value,name]of [['important',mapText('核心来源','Core sources')],['all',mapText('全部来源（含备用）','All sources, including reserve')]]){const option=element('option',name);option.value=value;range.append(option);}range.value=saved.important?'important':'all';filters.append(input,range);
  const category=element('select');category.setAttribute('aria-label',enumLabel('domain_',domain)+' · '+mapText('来源类型','Source category'));const allCategory=element('option',mapText('全部来源类型','All source categories'));allCategory.value='';category.append(allCategory);for(const key of [...new Set(state.data.source_families.filter(f=>f.ui_group===domain).map(f=>f.category_key))].filter(Boolean).sort()){const option=element('option',enumLabel('source_category_'+domain+'_',key));option.value=key;category.append(option);}category.value=saved.category||'';filters.append(category);
  const ecosystem=element('select');if(domain==='industry'){ecosystem.setAttribute('aria-label',mapText('产业界 · 生态','Industry ecosystem'));for(const [value,name]of [['',mapText('全部生态','All ecosystems')],['ascend',mapText('昇腾生态','Ascend ecosystem')],['general',mapText('跨平台生态','Cross-platform ecosystem')]]){const option=element('option',name);option.value=value;ecosystem.append(option);}ecosystem.value=saved.ecosystem;filters.append(ecosystem);}
  const clear=button(mapText('重置','Reset'),()=>{saved.query='';saved.important=true;saved.category='';saved.ecosystem='';input.value='';range.value='important';category.value='';ecosystem.value='';paint();});clear.className='source-filter-reset';clear.setAttribute('aria-label',enumLabel('domain_',domain)+' · '+mapText('重置筛选','Reset filters'));filters.append(clear);
  section.append(filters);const count=element('p','','source-register-count');count.setAttribute('role','status');count.setAttribute('aria-live','polite');heading.append(count);
  const scroll=element('div','','source-register-scroll'),table=element('table','','source-register-table source-register-three'+(domain==='industry'?' source-register-industry':''));table.dataset.sourceRegister=domain;
  table.setAttribute('aria-label',enumLabel('domain_',domain)+mapText('信息源表格',' source register'));const caption=element('caption',mapText('同一来源保留一行，多种原始入口列在同一单元格。','One row per source; related entrypoints share one cell.'));table.append(caption);
  const columns=domain==='industry'?[mapText('来源与入口','Source and links'),mapText('生态','Ecosystem'),mapText('来源定位','Purpose'),mapText('关注什么','Tracking focus')]:[mapText('来源与入口','Source and links'),mapText('来源定位','Purpose'),mapText('关注什么','Tracking focus')];
  const head=element('thead'),headRow=element('tr');for(const name of columns){const th=element('th',name);th.scope='col';headRow.append(th);}head.append(headRow);table.append(head);const body=element('tbody');table.append(body);scroll.append(table);section.append(scroll);

  const paint=()=>{
   const catalog=LRIGroupedSources.catalog(state.data,{domain,important:saved.important,query:saved.query,searchText:row=>[row.title_zh,row.title_en,row.focus_zh,row.focus_en,sources.get(row.source_id)?.canonical_url].join(' ')});
   const entries=catalog.rows.filter(group=>(!saved.ecosystem||group.ecosystem===saved.ecosystem)&&(!saved.category||group.family.category_key===saved.category));
   if(domain==='academic'){const order={papers:0,reviews:1,venues:2};entries.sort((a,b)=>(order[a.family.category_key]??3)-(order[b.family.category_key]??3));}body.replaceChildren();
   count.textContent=mapText('显示 ','Showing ')+entries.length+' / '+catalog.all.length+mapText(' 个来源 · ',' sources · ')+entries.reduce((n,g)=>n+g.entries.length,0)+mapText(' 个登记入口',' registered links');
   clear.disabled=!saved.query&&saved.important&&!saved.category&&!saved.ecosystem;
   let academicCategory='';
   for(const group of entries){
    if(domain==='academic'&&group.family.category_key!==academicCategory){academicCategory=group.family.category_key;const divider=element('tr','','source-category-row'),cell=element('td'),heading=element('div','','source-category-title');cell.colSpan=columns.length;divider.dataset.sourceCategory=academicCategory;
     const names={papers:['论文入口','Paper discovery'],reviews:['评审与版本','Reviews and versions'],venues:['学术会议','Academic conferences']};heading.append(element('strong',names[academicCategory]?mapText(...names[academicCategory]):enumLabel('source_category_academic_',academicCategory)),element('span',entries.filter(item=>item.family.category_key===academicCategory).length+mapText(' 个来源',' sources'),'source-category-count'));cell.append(heading);divider.append(cell);body.append(divider);}
    const tr=element('tr');tr.dataset.sourceFamily=group.family.family_id;
    const name=element('td','','source-identity-cell'),urls=element('div','','source-entry-list'),purpose=element('td','','source-purpose-cell'),focus=element('td','','source-focus-cell');
    name.append(element('strong',title(group.family),'source-name'));const tags=element('div','','source-identity-tags');tags.append(element('span',mapText(group.rank<=1?'核心':'备用',group.rank<=1?'Core':'Reserve'),'source-tier'),element('span',enumLabel('source_category_'+domain+'_',group.family.category_key),'source-table-category'));name.append(tags);
    const papers=group.entries.filter(e=>e.entry_kind==='paper_reference'),mainEntries=group.entries.filter(e=>e.entry_kind!=='paper_reference'),displayEntries=mainEntries.length?mainEntries:group.entries;
    renderSourceEntryLinks(displayEntries,sources,urls);
    const summary=textOf(group.family,'summary'),leadEnd=state.locale==='en'?summary.indexOf('. '):summary.indexOf('。');
    if(leadEnd>=0){const split=leadEnd+1;purpose.append(element('p',summary.slice(0,split),'source-purpose-lead'));if(summary.slice(split).trim())purpose.append(element('p',summary.slice(split).trim(),'source-purpose-detail'));}else purpose.append(element('p',summary,'source-purpose-lead'));
    const focusLines=[...new Set(displayEntries.flatMap(e=>textOf(e.channel,'focus').split(state.locale==='en'?/(?<=\.)\s+/:/[。；]+/)).map(s=>s.trim()).filter(Boolean))];const focusList=element('ul','','source-focus-list');for(const line of focusLines)focusList.append(element('li',line));if(!focusLines.length)focusList.append(element('li',mapText('具体跟踪方向待补充。','Tracking focus needs refinement.')));focus.append(focusList);
    if(papers.length&&mainEntries.length){const jump=element('a',papers.length+mapText(' 条专题文献入口 →',' topic references →'));jump.href=sourceRecordHref('source-paper-entries-'+group.family.family_id);urls.append(jump);}
    const fetched=group.entries.map(e=>receiptByChannel.get(e.channel.channel_id)).filter(Boolean);
    if(fetched.length){const count=fetched.filter(row=>row.status==='success').length;name.append(element('small',mapText('入口响应 ','Reached ')+count+'/'+fetched.length+' · '+currentCollectionRun().cutoff_date,'source-table-check'));}
    const dates=group.entries.map(e=>e.channel.entrypoint_checked_at).filter(Boolean).sort();if(dates.length){const checked=element('small',mapText('目录核对 ','Directory checked ')+dates.at(-1),'source-table-check');checked.title=mapText('仅指入口核对，不代表效果验证','Entrypoint check, not a performance validation');name.append(checked);}
    if(group.family.reviewed_at&&textOf(group.family,'review_note')){const jump=element('a',mapText('核对记录 →','Review record →'),'source-record-link');jump.href=sourceRecordHref('source-review-'+group.family.family_id);name.append(jump);}
    name.append(urls);const eco=element('td','','source-ecosystem-cell');eco.append(element('span',mapText(group.ecosystem==='ascend'?'昇腾生态':'跨平台生态',group.ecosystem==='ascend'?'Ascend':'Cross-platform'),'source-ecosystem-tag'));
    const cells=[name,...(domain==='industry'?[eco]:[]),purpose,focus];cells.forEach((cell,i)=>{cell.dataset.label=columns[i];tr.append(cell);});body.append(tr);
   }
   if(!entries.length){const tr=element('tr'),td=element('td',mapText('没有匹配的来源，请调整本表筛选条件。','No matching sources. Adjust this register’s filters.'));td.colSpan=columns.length;tr.append(td);body.append(tr);}
  };
  input.addEventListener('input',()=>{saved.query=input.value;paint();});range.addEventListener('change',()=>{saved.important=range.value==='important';paint();});category.addEventListener('change',()=>{saved.category=category.value;paint();});ecosystem.addEventListener('change',()=>{saved.ecosystem=ecosystem.value;paint();});paint();parent.append(section);
 }
 renderInventoryAudit(parent);
 document.dispatchEvent(new Event('lri:sections-changed'));
}

function categoryPath(id) {
  const path=[],seen=new Set();
  while(id){must(!seen.has(id),'Category cycle');seen.add(id);const row=state.data.source_categories.find(item=>item.category_id===id);must(Boolean(row),'Missing original category');path.unshift(row);id=row.parent_category_id;}
  return path;
}
function sourceById(id) { return state.data.primarySources.find(row=>row.source_id===id); }
function visibleLineages() {
  if(!state.cell&&!state.object)return state.data.lineages;
  const cells=new Set(state.data.cells.filter(row=>(!state.cell||row.cell_id===state.cell)&&(!state.object||row.object_id===state.object)).map(row=>row.cell_id));
  const ids=new Set(state.data.lineage_cells.filter(row=>cells.has(row.cell_id)).map(row=>row.lineage_id));
  return state.data.lineages.filter(row=>ids.has(row.lineage_id));
}
function renderLineages() {
  const parent=$('lineage-cards'); parent.replaceChildren();
  const rows=visibleLineages();
  if(!rows.length)parent.append(element('p',label('lineage_gap')));
  for(const row of rows) {
    const card=element('article','','card'); card.append(element('h4',title(row)));
    field(card,'lineage_summary',textOf(row,'summary')); field(card,'boundary',textOf(row,'boundary'));
    card.append(element('p',enumLabel('status_',row.status),'meta'));
    const detail=disclosure('lineage:'+row.lineage_id,label('lineage_details'));
    field(detail,'lineage_question',textOf(row,'question')); field(detail,'ascend',textOf(row,'ascend')); field(detail,'lineage_checked_at',row.checked_at);
    if(state.locale==='en')detail.append(element('p',label('mechanism_source_language'),'reader-note'));
    const nodes=ordered(state.data.lineage_nodes.filter(node=>node.lineage_id===row.lineage_id)),list=element('ol');
    for(const node of nodes) {
      const source=sourceById(node.source_id),technique=state.data.techniques.find(item=>item.technique_id===node.technique_id),li=element('li');
      li.append(element('h4',source.title)); field(li,'source_identifier',source.external_id); field(li,'first_submission_on',node.first_submitted_on);
      field(li,'observed_version',node.observed_version); field(li,'verified_at',node.checked_at);
      if(technique.mechanism.trim()!==textOf(node,'change').trim())field(li,'mechanism',technique.mechanism); field(li,'mechanism_change',textOf(node,'change')); field(li,'boundary',textOf(node,'boundary'));
      const actions=element('div','','actions'); external(actions,source.canonical_url,label('original_source')); li.append(actions); list.append(li);
    }detail.append(list,element('h4',label('lineage_relations')),element('p',label('lineage_relation_boundary'),'meta'));
    const relations=element('ul');
    for(const relation of state.data.lineage_relations.filter(item=>item.lineage_id===row.lineage_id)) {
      const from=state.data.lineage_nodes.find(node=>node.node_id===relation.from_node_id),to=state.data.lineage_nodes.find(node=>node.node_id===relation.to_node_id),li=element('li');
      li.append(element('p',sourceById(from.source_id).title+' → '+sourceById(to.source_id).title));
      field(li,'relation_kind',enumLabel('relation_',relation.relation_kind)); li.append(element('p',textOf(relation,'relation_note')));
      external(li,sourceById(relation.source_id).canonical_url,label('relation_source')); relations.append(li);
    }
    if(!relations.children.length)relations.append(element('li',label('no_lineage_relation')));
    detail.append(relations); card.append(detail); parent.append(card);
  }
}
function renderSourceScans() {
  const parent=$('source-scan-cards'); parent.replaceChildren();
  if(!state.data.source_scans.length)parent.append(element('p',label('source_scan_gap')));
  for(const scan of state.data.source_scans) {
    const card=element('article','','card'); card.append(element('h4',textOf(scan,'label')));
    card.append(element('p',enumLabel('scan_',scan.scan_status),'meta'));
    card.append(element('p',['received_count','title_candidate_count','selected_count','adjacent_count','excluded_count','pending_count','title_not_matched_count'].map(key=>label(key)+': '+scan[key]).join(' · ')));
    card.append(element('p',textOf(scan,'boundary'),'reader-note'));
    const detail=disclosure('scan:'+scan.scan_id,label('source_screening_details'));
    field(detail,'retrieved_at',scan.retrieved_at); field(detail,'listing_date',scan.listing_date); field(detail,'requested_limit',scan.requested_limit);
    field(detail,'scan_origin',enumLabel('origin_',scan.origin_kind)); field(detail,'title_rule',textOf(scan,'title_rule'));
    if(scan.channel_source_id)if(scan.channel_source_id)external(detail,sourceById(scan.channel_source_id).canonical_url,label('original_source'));else detail.append(element('p',mapText('跨来源样本，各条论文的原始链接见下方。','Cross-source sample. Each paper links to its original source below.'),'meta'));else detail.append(element('p',mapText('跨来源样本，各条论文的原始链接见下方。','Cross-source sample. Each paper links to its original source below.'),'meta'));
    const screenings=ordered(state.data.source_screenings.filter(row=>row.scan_id===scan.scan_id)),list=element('ul');
    for(const row of screenings) {
      const source=sourceById(row.source_id),li=element('li'); li.append(element('strong',source.title));
      field(li,'screening_status',enumLabel('screening_',row.screening_status)); li.append(element('p',textOf(row,'reason')));
      field(li,'screened_at',row.checked_at); external(li,source.canonical_url,label('original_source')); list.append(li);
    }
    if(!screenings.length)list.append(element('li',label('no_title_candidates')));
    detail.append(list); card.append(detail); parent.append(card);
  }
}
function validateEnrichment(data) {
  const map=(name,key)=>{ const rows=data[name],ids=new Map(rows.map(row=>[row[key],row])); must(ids.size===rows.length&&rows.every(row=>typeof row[key]==='string'&&row[key]),'Duplicate or missing enrichment identity'); return ids; };
  const lineages=map('lineages','lineage_id'),nodes=map('lineage_nodes','node_id'),relations=map('lineage_relations','relation_id'),links=map('lineage_cells','link_id'),scans=map('source_scans','scan_id'),screenings=map('source_screenings','screening_id');
  const techniques=new Set(data.techniques.map(row=>row.technique_id)),cells=new Set(data.cells.map(row=>row.cell_id));
  for(const node of nodes.values())must(lineages.has(node.lineage_id)&&techniques.has(node.technique_id)&&typeof node.source_id==='string'&&node.source_id,'Invalid lineage node association');
  for(const relation of relations.values())must(lineages.has(relation.lineage_id)&&relation.from_node_id!==relation.to_node_id&&nodes.get(relation.from_node_id)?.lineage_id===relation.lineage_id&&nodes.get(relation.to_node_id)?.lineage_id===relation.lineage_id&&['extends','generalizes','addresses_limitation','parallel','analyst_comparison'].includes(relation.relation_kind)&&typeof relation.source_id==='string'&&relation.source_id,'Invalid lineage relation');
  for(const link of links.values())must(lineages.has(link.lineage_id)&&cells.has(link.cell_id),'Invalid lineage cell association');
  must(new Set(data.lineage_cells.map(row=>row.lineage_id+'__'+row.cell_id)).size===data.lineage_cells.length,'Duplicate lineage cell placement');
  for(const lineage of lineages.values())must(data.lineage_nodes.some(row=>row.lineage_id===lineage.lineage_id)&&data.lineage_cells.some(row=>row.lineage_id===lineage.lineage_id),'Lineage missing nodes or canonical placement');
  for(const row of screenings.values())must(scans.has(row.scan_id)&&typeof row.source_id==='string'&&row.source_id&&['in_scope','adjacent','excluded','pending'].includes(row.screening_status),'Invalid source screening association');
  for(const scan of scans.values()) {
    const countKeys=['requested_limit','received_count','title_candidate_count','selected_count','adjacent_count','excluded_count','pending_count','title_not_matched_count'];
    must(typeof scan.channel_source_id==='string'&&(scan.channel_source_id||scan.origin_kind==='imported_corpus_regression_sample')&&countKeys.every(key=>Number.isSafeInteger(scan[key])&&scan[key]>=0),'Invalid source scan counts');
    must(scan.received_count<=scan.requested_limit&&scan.title_candidate_count+scan.title_not_matched_count===scan.received_count&&scan.selected_count+scan.adjacent_count+scan.excluded_count+scan.pending_count===scan.title_candidate_count,'Inconsistent source scan scope');
    const rows=data.source_screenings.filter(row=>row.scan_id===scan.scan_id);
    must(rows.length===scan.title_candidate_count&&new Set(rows.map(row=>row.source_id)).size===rows.length,'Incomplete or duplicate screened candidates');
    for(const [status,key] of [['in_scope','selected_count'],['adjacent','adjacent_count'],['excluded','excluded_count'],['pending','pending_count']])must(rows.filter(row=>row.screening_status===status).length===scan[key],'Source screening count mismatch');
  }
}
function validateResearch(data) {
  const index=(name,key)=>{const rows=data[name],map=new Map(rows.map(row=>[row[key],row]));must(map.size===rows.length&&rows.every(row=>typeof row[key]==='string'&&row[key]),'Invalid research identity');return map;};
  const findings=index('findings','finding_id'),channels=index('channels','channel_id'),categories=index('source_categories','category_id'),proofs=index('channel_provenance','provenance_id');
  for(const [name,key] of [['finding_evidence','evidence_link_id'],['finding_cells','link_id'],['finding_techniques','link_id'],['finding_keywords','keyword_id'],['finding_scopes','link_id'],['channel_categories','membership_id'],['channel_checks','check_id']])index(name,key);
  const cells=new Set(data.cells.map(row=>row.cell_id)),techniques=new Set(data.techniques.map(row=>row.technique_id));
  for(const row of findings.values()){
    must(['current_event','foundational_review','implementation_reference'].includes(row.kind)&&typeof row.recent_event_eligible==='boolean','Invalid finding kind');
    must(['summary','implication','background','innovation','results'].every(key=>['zh','en'].every(locale=>typeof row[key+'_'+locale]==='string'&&row[key+'_'+locale])),'Missing finding reading fields');
    must(row.kind==='current_event'?row.recent_event_eligible&&/^\d{4}-\d{2}-\d{2}$/.test(row.change_date):!row.recent_event_eligible,'Historical knowledge cannot become a new event');
    must(data.finding_evidence.some(link=>link.finding_id===row.finding_id)&&data.finding_cells.some(link=>link.finding_id===row.finding_id),'Finding missing evidence or canonical placement');
    if(row.kind==='current_event')must(data.finding_scopes.some(link=>link.finding_id===row.finding_id),'Current event missing explicit evidence scope');
  }
  for(const row of data.finding_evidence)must(findings.has(row.finding_id)&&typeof row.source_id==='string'&&row.source_id&&typeof row.local_measurement==='boolean','Invalid finding evidence');
  for(const row of data.finding_cells)must(findings.has(row.finding_id)&&cells.has(row.cell_id),'Invalid finding cell');
  for(const row of data.finding_techniques)must(findings.has(row.finding_id)&&techniques.has(row.technique_id),'Invalid finding technique');
  for(const row of data.finding_keywords)must(findings.has(row.finding_id)&&row.keyword_zh&&row.keyword_en,'Invalid finding keyword');
  for(const row of data.finding_scopes)must(findings.get(row.finding_id)?.kind==='current_event'&&typeof row.scope_id==='string'&&row.scope_id&&typeof row.evidence_id==='string'&&row.evidence_id,'Invalid current finding scope');
  for(const row of channels.values())must(['academic','industry','hotspot'].includes(row.ui_group)&&typeof row.source_id==='string'&&row.source_id,'Invalid research channel');
  for(const row of categories.values()){
    const seen=new Set([row.category_id]);let id=row.parent_category_id;
    while(id){must(categories.has(id)&&!seen.has(id),'Invalid original category ancestry');seen.add(id);id=categories.get(id).parent_category_id;}
  }
  for(const row of proofs.values())must(channels.has(row.channel_id),'Unknown channel provenance');
  for(const row of data.channel_categories)must(channels.has(row.channel_id)&&categories.has(row.category_id)&&proofs.get(row.provenance_id)?.channel_id===row.channel_id,'Invalid channel classification provenance');
  for(const row of data.channel_checks){
    must(channels.get(row.channel_id)?.source_id===row.source_id&&typeof row.checked_at==='string'&&['checked','identity_only','pending'].includes(row.result),'Invalid channel entrypoint check');
    if(row.verification_scope==='not_checked')must(row.result==='pending'&&row.retrieval_method==='not_attempted','Unattempted source check cannot imply verification');
    if(row.verification_scope==='retrieval_attempt_failed')must(row.result==='pending'&&row.retrieval_method!=='not_attempted','Failed source check must record an attempted method');
  }
  for(const row of channels.values())must(data.channel_categories.some(link=>link.channel_id===row.channel_id),'Channel missing original classification');
}
function selectedReviewMonth(){
 const params=new URLSearchParams(location.search);
 if(state.editionChoice)return state.period;
 return explicitReportMonth(params)||params.get('reviewMonth')||'';
}
function periodCaption(review,report){
 if(!review||!report||review===report)return review||report||'';
 return mapText('云端研读 '+review+' · 月报 '+report,'Cloud reviews '+review+' · Report '+report);
}
function mountMonthlyReview(){
 if(!globalThis.CCNCloudReview||topicPage()||!['updates','home'].includes(state.view))return;
 const home=state.view==='home',mount=$(home?'insight-overview':'monthly');
 if(!mount)return;
 const id='ccn-review-'+state.view;
 let host=$(id);
 if(!host){
  host=element('div');host.id=id;
  const before=$(home?'monthly-digest-report':'monthly-digest-overview')||$(home?'analysis-summary':'monthly-paper-matrix');
  mount.insertBefore(host,before||null);
 }
 const view=state.view;
 const routes=$('monthly-route-report');
 if(routes){
  routes.dataset.sectionLabel='学术路线进展';
  routes.dataset.sectionLabelEn='Research progress';
 }
 globalThis.CCNCloudReview.show(host,{view,locale:state.locale,month:selectedReviewMonth(),topic:state.focusTarget?compressionTopicId():''}).then(()=>{
  const date=$('period-navigation-date'),month=host.querySelector('.ccn-ai-review:not([hidden])')?.dataset.period;
  if(date&&host.isConnected&&state.view===view)date.textContent=periodCaption(month,state.period);
 });
}
function refreshSynthesis() {
 mountMonthlyReview();
 if(!topicPage()&&state.revision&&state.period&&state.view==='updates')globalThis.LRICompressionMonthlyCorpus?.refresh({revision:state.revision,period:state.period,locale:state.locale,digest:currentScope()?.digest_json||''});
 else globalThis.LRICompressionMonthlyCorpus?.reset();
 if(topicPage()||!state.scopeReady||!state.revision||!['updates','home','reports'].includes(state.view))return;
 const revision=state.revision,epoch=state.epoch;
 globalThis.LRICompressionSynthesis?.refresh({revision,period:state.period,scope:state.scope,windowStart:currentScope()?.window_start||'',windowEnd:currentScope()?.window_end||'',digest:currentScope()?.digest_json||'',locale:state.locale,strings:state.packs[state.locale].strings,topics:state.data.compression_topics,topicId:state.focusTarget?compressionTopicId():'',view:state.view,loadIndustry:async()=>{
 const reader=await LRIIndustryUpdates.loadReader(revision);must(state.revision===revision&&state.epoch===epoch,'Industry context changed');return reader;
 }});
}
function renderAscend() { refreshSynthesis(); }
function visibleTechniques() {
  if(!state.cell&&!state.object&&!state.all)return [];
  const cells=new Set(state.data.cells.filter(row=>(!state.cell||row.cell_id===state.cell)&&(!state.object||row.object_id===state.object)).map(row=>row.cell_id));
  const ids=new Set(state.data.placements.filter(row=>cells.has(row.cell_id)&&row.stage!=='training').map(row=>row.technique_id));
  return state.data.techniques.filter(row=>ids.has(row.technique_id)&&row.inference_scope!=='training_only');
}
function techniquesForCell(cell) {
  if(state.focusTarget&&cell.cell_id===state.cell){const targetIds=scientificTechniqueIds(state.focusTarget),methodIds=scientificTechniqueIds(state.focusMechanism);return ordered(state.data.techniques.filter(row=>targetIds.has(row.technique_id)&&methodIds.has(row.technique_id)&&row.inference_scope!=='training_only'));}
  const ids=new Set(state.data.placements.filter(row=>row.cell_id===cell.cell_id&&row.stage!=='training'&&row.applicability!=='training_only').map(row=>row.technique_id));
  return ordered(state.data.techniques.filter(row=>ids.has(row.technique_id)&&row.inference_scope!=='training_only'));
}
function appendMapReferences(parent,cell) {
  const rows=techniquesForCell(cell);
  if(!rows.length){parent.append(element('p',label('map_reference_gap'),'meta'));return;}
  const list=element('ul');list.className='wb-map-references';
  for(const row of rows.slice(0,3)) {
    const li=element('li');li.dataset.mapTechnique=row.technique_id;
    li.append(element('strong',title(row)),element('p',row.mechanism));
    const refs=state.data.source_refs.filter(ref=>ref.technique_id===row.technique_id);
    for(const ref of refs){const source=sourceById(ref.source_id);if(source)external(li,source.canonical_url,label('original_source'));}
    if(!refs.length)li.append(element('span',label('candidate'),'meta'));
    list.append(li);
  }
  parent.append(list);
  if(rows.length>3)parent.append(element('p',label('map_more_references')+': '+(rows.length-3),'meta'));
}
const mapText=(zh,en)=>state.locale==='en'?en:zh;
function directionLink(cell,text,cls='') {
  const link=element('a',text,cls);link.href='#direction-'+cell.cell_id;link.dataset.directionCell=cell.cell_id;return link;
}
function linkedLineages(cell) {
  if(state.focusTarget){const targetTerms=scientificDescendants(state.focusTarget),targetIds=new Set(state.data.map_assignments.filter(row=>row.subject_kind==='lineage'&&targetTerms.has(row.term_id)).map(row=>row.subject_id)),methodIds=new Set(state.data.map_assignments.filter(row=>row.subject_kind==='lineage'&&row.term_id===state.focusMechanism).map(row=>row.subject_id));return ordered(state.data.lineages.filter(row=>targetIds.has(row.lineage_id)&&methodIds.has(row.lineage_id)));}
  const ids=new Set(state.data.lineage_cells.filter(row=>row.cell_id===cell.cell_id).map(row=>row.lineage_id));
  return ordered(state.data.lineages.filter(row=>ids.has(row.lineage_id))).sort((a,b)=>state.data.lineage_cells.filter(row=>row.lineage_id===a.lineage_id).length-state.data.lineage_cells.filter(row=>row.lineage_id===b.lineage_id).length);
}
function openDirection(id,updateHash=true,preserveFocus=false) {
  if(!preserveFocus){state.focusTarget='';state.focusMechanism='';state.focusCells=[];}
  const cell=state.data.cells.find(row=>row.cell_id===id);
  if(!cell){$('direction-detail').hidden=false;$('direction-detail').replaceChildren(element('p',mapText('未找到这个技术方向，请返回技术地图选择。','Unknown direction. Please select one from the map.')));return;}
  state.directionMode=true;state.cell=id;state.object=cell.object_id;state.method=cell.method_id;state.all=false;
  resetDetails();resetEvidence();renderSelectors();renderMap();renderSelection();controls(true);showView('topics');
  if(updateHash)history.pushState(null,'','#direction-'+id);
  const detail=$('direction-detail');detail.setAttribute('tabindex','-1');detail.focus({preventScroll:true});if(!(topicPage()&&/^(research-overview-|research-card-|direction-)/.test(location.hash.slice(1))))detail.scrollIntoView({block:'start'});renderEvidence();
}
function renderDirectionDetail() {
  topicMechanismDisposer?.();topicMechanismDisposer=null;
  if(topicPage())restoreTopicNodes();
  const parent=$('direction-detail');parent.replaceChildren();parent.hidden=!state.directionMode;
  $('scientific-map').hidden=state.directionMode;
  $('representative-routes').hidden=state.directionMode;
  $('knowledge').hidden=state.directionMode;
  if(!state.directionMode)return;
  const cell=currentCell();if(!cell)return;
  if(state.focusTarget&&state.data.compression_topics?.some(row=>row.compression_topic_id===state.focusTarget+'-'+state.focusMechanism)){renderCompressionTopic(parent,cell);return;}
  const legacyObject=state.data.objects.find(row=>row.object_id===cell.object_id),legacyMethod=state.data.methods.find(row=>row.method_id===cell.method_id),object=state.focusTarget?{...mapTerm(state.focusTarget),description:textOf(mapTerm(state.focusTarget),'description')}:legacyObject,method=state.focusMechanism?{...mapTerm(state.focusMechanism),description:textOf(mapTerm(state.focusMechanism),'description')}:legacyMethod,rows=techniquesForCell(cell),routes=linkedLineages(cell);
  const back=element('a',mapText('← 返回技术地图','← Back to the technology map'),'direction-back');back.href='#view-topics';parent.append(back);
  const hero=element('header','','direction-hero'),badges=element('div','','direction-badges');
  badges.append(element('span',mapText('推理压缩 · 技术专题','Inference compression · Research topic')),element('span',state.focusTarget?mapText('按文献分类组织','Literature-based classification'):cell.cell_id),element('span',rows.length?mapText('已有技术资料','Technical references available'):mapText('研究入口 · 待积累','Research entry · Building evidence')));
  hero.append(badges,element('h2',scientificFocusTitle()||cellTitle(cell)),element('p',routes.length?textOf(routes[0],'question'):mapText('在'+title(object)+'上采用'+title(method)+'，需要减少什么成本，又必须保留什么能力？','What cost can '+title(method)+' reduce in '+title(object)+', and what capability must be retained?'),'direction-lead'));
  const sourceIds=new Set(state.data.source_refs.filter(ref=>rows.some(row=>row.technique_id===ref.technique_id)).map(ref=>ref.source_id));
  const stats=element('div','','direction-stats');
  for(const [value,caption] of [[rows.length,mapText('登记技术','Registered techniques')],[sourceIds.size,mapText('关联原文','Linked sources')],[routes.length,mapText('代表路线','Reviewed routes')]]){const box=element('div');box.append(element('strong',value),element('span',caption));stats.append(box);}hero.append(stats);parent.append(hero);
  parent.append(element('p',mapText("专题持续积累相关研究，不受月份筛选影响。文中区分技术原理、论文报告结果和昇腾实测，以便判断证据的适用范围。","The topic accumulates research independently of the month filter. Principles, author-reported results and Ascend measurements are distinguished so readers can assess applicability."),'direction-note'));
  const nav=element('nav','','direction-nav');nav.setAttribute('aria-label',mapText('专题阅读顺序','Topic reading order'));
  for(const [id,name] of [['scope',mapText('01 研究问题','01 Research question')],['routes',mapText('02 技术路线','02 Technical routes')],['papers',mapText('03 原文证据','03 Primary evidence')],['boundary',mapText('04 适用边界','04 Boundaries')],['implications',mapText('05 昇腾启示','05 Ascend implications')]]){const link=button(name,()=>{const section=$('direction-'+id);section.setAttribute('tabindex','-1');section.focus({preventScroll:true});section.scrollIntoView({block:'start'});});nav.append(link);}parent.append(nav);
  const section=(id,name)=>{const node=element('section','','direction-section');node.id='direction-'+id;node.append(element('h3',name));parent.append(node);return node;};
  const scope=section('scope',mapText('01 · 研究问题与压缩位置','01 · Research question and compression target'));
  const definitions=element('div','','direction-definition-grid');
  for(const [name,description] of [[title(object),object.description],[title(method),method.description]]){const box=element('article');box.append(element('h4',name),element('p',description));definitions.append(box);}scope.append(definitions);
  const flow=element('div','','direction-flow');for(const name of [title(object),title(method),mapText('质量与执行成本一起判断','Assess quality and execution cost together')])flow.append(element('span',name));scope.append(flow);
  const routeSection=section('routes',mapText('02 · 技术路线：如何解决问题','02 · Technical routes: how the problem is addressed'));
  if(!routes.length)routeSection.append(element('p',mapText("该专题的路线对比仍在整理。目前可先阅读压缩对象与方法的定义，具体方案将随原文审阅逐步补充。","A reviewed comparison is still being prepared. Target and method definitions are available; specific approaches will be added as primary sources are reviewed.")));
  for(const route of routes){const article=element('article','','direction-route');article.append(element('h4',title(route)),element('p',textOf(route,'question'),'direction-question'),element('p',textOf(route,'summary')),element('p',mapText('机制核对日期：','Mechanism review: ')+route.checked_at,'meta'));routeSection.append(article);}
  const papers=section('papers',mapText('03 · 代表技术与原文证据','03 · Representative techniques and primary evidence'));
  papers.append(element('p',mapText("以下介绍代表方法及其原始资料。比较效果时需结合模型、精度、硬件、基线与测试条件；最新论文摘要见“本期动态”。","Representative methods and their primary sources follow. Compare results alongside model, precision, hardware, baseline and test conditions; recent paper summaries appear in Current updates."),'meta'));
  if(!rows.length)papers.append(element('div',mapText("该专题暂未收录代表技术，相关候选资料可在“本期动态”中查看。","No representative techniques have been collected for this topic yet. Related candidates are available in Current updates."),'direction-gap'));
  for(const row of rows){const card=element('article','','direction-paper');card.dataset.directionTechnique=row.technique_id;card.append(element('h4',title(row)),element('p',row.mechanism));
    const refRows=state.data.source_refs.filter(ref=>ref.technique_id===row.technique_id),actions=element('div','','actions');
    for(const ref of refRows){const source=sourceById(ref.source_id);if(source){external(actions,source.canonical_url,source.title);card.append(element('p',mapText('核对范围：','Reviewed scope: ')+(ref.checked_scope==='mechanism_only'?mapText('机制原文核对','Primary mechanism review'):enumLabel('depth_',ref.checked_scope))+' · '+ref.checked_at,'meta'));}}
    if(!refRows.length&&row.primary_url)external(actions,row.primary_url,mapText('原始来源 · 待核对','Original source · Pending review'));
    card.append(actions);const more=element('details');more.append(element('summary',mapText('适用条件与限制','Conditions and limitations')),element('p',row.boundary));card.append(more);papers.append(card);}
  const boundary=section('boundary',mapText('04 · 适用边界与证据缺口','04 · Applicability and evidence gaps'));
  if(routes.length)for(const route of routes)boundary.append(element('p',textOf(route,'boundary')));
  else boundary.append(element('p',mapText("对象与方法的交叉组合用于组织研究。具体方案是否成熟，还需结合训练需求、推理实现和任务质量判断。","Target–method combinations organize the research. Maturity depends on training requirements, inference implementation and task quality.")));
  boundary.append(element('p',mapText("资料数量反映本库的收录范围。稀疏、剪枝等标签可能对应同一方案，比较收益时应按实际实现去重。","Counts reflect this library's coverage. Tags such as sparsity and pruning may describe the same approach; avoid counting its gains twice."),'meta'));
  const implications=section('implications',mapText('05 · 昇腾启示与持续关注','05 · Ascend implications and continuing research'));
  if(routes.length)for(const route of routes)implications.append(element('p',textOf(route,'ascend')));
  else implications.append(element('p',mapText("建议从业务瓶颈判断该方案的价值，并核对目标运行栈能否直接使用压缩后的数据。该方案在昇腾上的实际收益仍待验证。","Assess the approach against workload bottlenecks, then check whether the target runtime can use the compressed data directly. Practical Ascend gains remain unverified.")));
  const actions=element('div','','actions');const updates=button(mapText('查看该方向的本期论文与总结 →','Read current papers and summaries →'),()=>{showView('updates',true);loadEvidence(0);$('selection-title').focus({preventScroll:true});},true);updates.dataset.directionUpdates=cell.cell_id;actions.append(updates);implications.append(actions);
  const neighbors=element('details');neighbors.append(element('summary',mapText('继续浏览同一对象的其他方法','Explore other methods for this object')));const links=element('div','','direction-neighbors');if(state.focusTarget){for(const term of ordered(state.data.map_terms.filter(row=>['mechanism','construction'].includes(row.facet_id)&&row.term_id!==state.focusMechanism)))if([...scientificTechniqueIds(state.focusTarget)].some(id=>scientificTechniqueIds(term.term_id).has(id)))links.append(scientificLink(state.focusTarget,term.term_id,title(term)));}else for(const other of state.data.cells.filter(row=>row.object_id===cell.object_id&&row.cell_id!==cell.cell_id))links.append(directionLink(other,cellTitle(other)));neighbors.append(links);parent.append(neighbors);
}

function compressionTopicId(){return state.focusTarget?state.focusTarget+'-'+state.focusMechanism:'';}
function topicSectionRow(kind){return state.data.compression_topic_sections.find(row=>row.compression_topic_id===compressionTopicId()&&row.section_kind===kind);}
function topicEventsFor(id){return (state.topicScopeLinks||[]).filter(row=>row.compression_topic_id===id);}
function validateCompressionTopics(data){
 const terms=new Map(data.map_terms.map(row=>[row.term_id,row])),ids=new Set();
 for(const row of data.compression_topics){must(!ids.has(row.compression_topic_id)&&row.compression_topic_id===row.target_term_id+'-'+row.method_term_id&&terms.get(row.target_term_id)?.facet_id==='target'&&['mechanism','construction'].includes(terms.get(row.method_term_id)?.facet_id)&&row.route==='topic.html?topic='+row.compression_topic_id,'Invalid compression topic');ids.add(row.compression_topic_id);}
 must(data.compression_topics.filter(row=>row.catalog_kind==='matrix').length===12,'Incomplete persistent topic catalog');
 const concepts=new Set();for(const row of data.compression_topic_concepts){must(row.business_id==='cloud-core'&&row.topic_id==='cloud_core'&&row.concept_id===row.compression_topic_id&&ids.has(row.compression_topic_id)&&!concepts.has(row.concept_id)&&row.summary_zh?.trim()&&row.summary_en?.trim()&&row.claim_kind==='editorial_definition','Invalid topic concept');safeUrl(row.source_url);concepts.add(row.concept_id);}
 must(concepts.size===12&&data.compression_topics.filter(row=>row.catalog_kind==='matrix').every(row=>concepts.has(row.compression_topic_id)),'Incomplete topic conceptual definitions');
 const sections=new Set();for(const row of data.compression_topic_sections){must(ids.has(row.compression_topic_id)&&!sections.has(row.section_id)&&row.body_zh&&['problem','mechanism','comparison','boundary','implication','watch'].includes(row.section_kind),'Broken topic section');sections.add(row.section_id);safeUrl(row.evidence_url);}
 for(const id of ids)must(data.compression_topic_sections.filter(row=>row.compression_topic_id===id).length===6,'Incomplete topic content');
}
const dossierRequests=new Map(),dossierErrors=new Map();
function researchDossier(){return LRITopicDossier.get(compressionTopicId(),state.revision);}
function dossierReadApi(groups,id,revision){
 return {
  loadRowsByKeys:(...args)=>LRITableGit.loadRowsByKeys(...args),
  loadTablePage:async(table,options)=>{
   const records=groups[table.replace(/^ic_/,'')];
   must(Array.isArray(records)&&options.filterField==='compression_topic_id'&&options.filterValue===id&&options.expectedRevision===revision,'Invalid dossier batch page');
   const offset=options.offset||0,limit=Math.min(options.limit||100,100),items=records.slice(offset,offset+limit),truncated=offset+items.length<records.length;
   return {revision,records:items,page:{total:records.length,offset,truncated,nextOffset:truncated?offset+items.length:null}};
  }
 };
}
async function loadResearchDossier(id,revision){
 const cached=LRITopicDossier.get(id,revision);if(cached)return cached;
 if(typeof globalThis.LRICloudSemanticRead!=='function')return LRITopicDossier.ensure(id,revision,LRITableGit);
 const batch=await LRICloudSemanticRead('dossier',revision,{topicId:id});validateEvidenceRevision(batch,revision);
 for(const rows of Object.values(batch.groups))assertBusiness(rows);
 return LRITopicDossier.ensure(id,revision,dossierReadApi(batch.groups,id,revision));
}
function ensureResearchDossier(){
 const id=compressionTopicId(),revision=state.revision,epoch=state.epoch,key=revision+'__'+id;
 if(!revision||researchDossier()||dossierRequests.has(key)||dossierErrors.has(key))return;
 const request=loadResearchDossier(id,revision).then(()=>{
  if(state.epoch===epoch&&state.revision===revision&&compressionTopicId()===id&&state.directionMode)renderDirectionDetail();
 }).catch(error=>{dossierErrors.set(key,error.message);if(state.epoch===epoch&&state.revision===revision&&compressionTopicId()===id&&state.directionMode)renderDirectionDetail();}).finally(()=>dossierRequests.delete(key));
 dossierRequests.set(key,request);
}

function renderQuantizationExample(parent,kind){
 const figure=element('figure','','research-mechanism-diagram');figure.dataset.quantizationIllustration=kind;
 const names={rounding:['舍入与裁剪：两个不同的误差来源','Rounding and clipping: distinct error sources'],groups:['量化粒度：哪些权重共享尺度？','Granularity: which weights share a scale?'],output:['权重误差如何被输入放大','How inputs amplify weight error']};
 const label=mapText(...names[kind]);figure.append(element('h4',label));
 if(kind==='rounding'){
  const scene=element('lri-motion-scene');scene.setAttribute('controls','');scene.setAttribute('lang',state.locale);
  scene.setAttribute('aria-label',mapText('量化六步演示：舍入与裁剪','Six-step quantization: rounding and clipping'));
  const base=new URL('assets/quantization-principle.'+(state.locale==='en'?'en':'zh'),location.href);
  scene.setAttribute('src',base.href+'.svg?v=3');
  const fallback=element('img');fallback.src=base.href+'.static.svg?v=3';fallback.alt=scene.getAttribute('aria-label');const picture=element('picture'),mobile=element('source');mobile.media='(max-width:640px)';mobile.srcset=base.href+'.mobile.static.svg?v=3';picture.append(mobile,fallback);scene.append(picture);
  const jump=element('label',mapText('逐步查看：','Step through: ')),select=element('select');select.setAttribute('aria-label',mapText('选择量化步骤','Select a quantization step'));
  const hint=element('option',mapText('选择一步（暂停定位）','Choose a step (pause and seek)'));hint.value='';select.append(hint);
  const steps=[['原始权重','Original weight'],['除以尺度','Divide by scale'],['取最近整数','Round to nearest'],['裁剪并保存整数码','Clip and store the code'],['反量化','Reconstruction'],['误差','Error']];
  steps.forEach(([zh,en],i)=>{const option=element('option',String(i+1)+' · '+mapText(zh,en));option.value=String(i);select.append(option);});
  select.addEventListener('change',()=>{if(select.value==='')return;const seek=()=>scene.seek(Number(select.value)*4000+1000);if(scene.duration)seek();else scene.addEventListener('scene-ready',seek,{once:true});});jump.append(select);
  figure.append(scene,jump,element('figcaption',mapText('数轴随反量化步骤移动：A为局部放大的舍入示例，B为裁剪示例。实线连接原值与还原值，均为教学数值。','The red outline follows six steps while all values remain visible. A illustrates rounding and B clipping. Pause, replay or seek through the timeline.')));
  parent.append(figure);
  import(new URL('../../assets/lri-motion-scene.js?v=weight-class-v6',location.href).href).catch(()=>{scene.replaceWith(picture);});
  return;
 }

 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 440 '+(kind==='groups'?390:290));svg.setAttribute('role','img');svg.setAttribute('aria-label',label);svg.setAttribute('width','100%');
 const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);for(const [k,v]of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;svg.append(n);return n;};
 const txt=(x,y,text,color='#24364b',size=18)=>add('text',{x,y,fill:color,'font-size':size,'font-family':'Arial,sans-serif'},text);
 const rect=(x,y,w,h,fill)=>add('rect',{x,y,width:w,height:h,rx:8,fill,stroke:'#d7e0eb'});
 const line=(x,y,x2,y2,color='#64748b')=>add('line',{x1:x,y1:y,x2,y2,stroke:color,'stroke-width':2});
 if(kind==='rounding'){
  txt(20,25,'s = 0.1 · z = 0 · q ∈ [−8, 7]');
  txt(20,58,mapText('局部放大：只展示非负区间','Zoom: non-negative interval only'), '#64748b',16);
  const xp=v=>30+v*380;
  line(xp(0),115,xp(1),115);
  for(let q=0;q<=7;q++){const x=xp(q*.1);line(x,108,x,122);txt(x-9,146,(q*.1).toFixed(1),'#64748b',16);}
  const original=.26,restored=Math.round(original/.1)*.1;
  line(xp(original),82,xp(original),106,'#b71c1c');
  add('circle',{cx:xp(original),cy:82,r:5,fill:'#b71c1c'});
  add('circle',{cx:xp(restored),cy:115,r:6,fill:'#087e8b'});
  txt(20,182,'0.26 → q = 3 → 0.30 · e = +0.04');
  line(xp(.96),115,xp(.7),115,'#b71c1c');
  add('circle',{cx:xp(.96),cy:115,r:5,fill:'#b71c1c'});
  txt(20,216,'0.96 → q = 7 → 0.70 · e = −0.26');
  txt(20,252,mapText('红：原值 / 裁剪   蓝绿：重建值','Red: original/clipping · Teal: reconstructed'), '#64748b',16);
 }else if(kind==='groups'){
  const colors=['#d6edf0','#e9e0f3','#ffe4d8','#e4edd5','#dbe6fa','#f4dce8','#f3edcc','#dcece8'];
  for(let mode=0;mode<3;mode++){
   const y=20+mode*120;
   txt(20,y+20,['per-tensor','per-channel','per-group'][mode]);
   for(let row=0;row<2;row++)for(let col=0;col<8;col++){
    const color=mode===0?0:mode===1?row:row*4+Math.floor(col/2);
    rect(20+col*49,y+35+row*28,43,23,colors[color]);
   }
   txt(20,y+108,mapText(...[
    ['整张量一套参数','One parameter set for the tensor'],
    ['每个输出通道一套参数','One set per output channel'],
    ['示意：每行连续2个权重一组','Example: blocks of 2 within each row']
   ][mode]),'#64748b',16);
  }
 }else{
  rect(20,20,400,95,'#f3f7fb');
  txt(35,50,mapText('原始计算','Original computation'));
  txt(35,88,'w × x = 0.26 × 10 = 2.6', '#24364b',22);
  rect(20,130,400,95,'#edf7f6');
  txt(35,160,mapText('量化重建后计算','After reconstruction'));
  txt(35,198,'ŵ × x = 0.30 × 10 = 3.0','#087e8b',22);
  txt(20,264,'Δy = e × x = 0.04 × 10 = 0.4');
 }
 figure.append(svg,element('figcaption',mapText('教学示意；由公式计算，不是模型实测。','Illustrative arithmetic, not a model measurement.')));parent.append(figure);
}
function renderQuantizationExplanation(parent,text){
 const parts=text.split(/\n+/).filter(x=>x.trim()),definition=parts.find(x=>/^(核心概念|Core idea)[：:]/.test(x));
 if(definition)parent.append(element('p',definition.replace(/^[^：:]+[：:]\s*/,''),'reader-note'));
 const groups=[];let current=null;
 for(const part of parts){if(/^0\d ·/.test(part)){current={title:part.replace(/^0\d ·\s*/,''),parts:[]};groups.push(current);}else if(current)current.parts.push(part);}
 if(groups.length!==5){renderQuantizationExplanationLegacy(parent,text);return;}
 const names=[['量化入门','Quantization essentials'],['计算公式','Equations'],['误差影响','Output error'],['量化粒度','Granularity'],['执行开销','Execution cost']];
 const chapters=groups.map((g,i)=>({title:mapText(...names[i]),frames:g.parts.filter(p=>!(/^(补充说明|Additional note|量化公式|反量化公式|原始输出|量化输出|输出误差|Quantization formula|Dequantization formula|Quantization|Dequantization|Original output|Quantized output|Output error)[：:]/.test(p))).map(part=>{const n=element('div');appendResearchText(n,part);return n;}),syncScene:true}));

 const dossier=researchDossier(),workedCard=dossier?.cards.find(row=>row.card_id==='parameters-precision__lesson_worked_example');
 const captions=workedCard?textOf(workedCard,'body').split(/\n+/).filter(x=>x.trim()):[];
 if(captions.length!==6){renderQuantizationExplanationLegacy(parent,text);return;}
 const example={title:mapText('整组示例','Group example'),syncScene:true,frames:captions.map(part=>{const n=element('div');appendResearchText(n,part);return n;})};
 chapters.splice(2,0,example);
 const makeVisual=(key,label)=>{
  const host=element('div'),scene=element('lri-motion-scene');scene.setAttribute('lang',state.locale);scene.setAttribute('aria-label',label);
  const stem=new URL('assets/quantization-class-'+key+'.'+(state.locale==='en'?'en':'zh'),location.href).href;
  scene.dataset.lessonDesktopSrc=stem+'.svg?v=17';scene.dataset.lessonMobileSrc=stem+'.mobile.svg?v=17';
  scene.setAttribute('src',matchMedia('(max-width:640px)').matches?scene.dataset.lessonMobileSrc:scene.dataset.lessonDesktopSrc);
  const fallback=element('picture'),source=element('source'),img=element('img');source.media='(max-width:640px)';source.srcset=stem+'.mobile.static.svg?v=17';img.src=stem+'.static.svg?v=17';img.alt=label;fallback.append(source,img);scene.append(fallback);host.append(scene);return host;
 };
 chapters[0].frameVisuals=['purpose','precision','concept','tradeoff'].map((key,i)=>makeVisual(key,chapters[0].frames[i]?.textContent||chapters[0].title));
 const keys=['formula','worked','error','groups','execution'];
 chapters.slice(1).forEach((c,i)=>{c.title=String(i+1)+' · '+c.title;c.visual=makeVisual(keys[i],c.title);const note=dossier?.cards.find(row=>row.card_id==='parameters-precision__lesson_guidance_'+(i+1));if(note)c.takeaway={title:title(note),body:textOf(note,'body')};});
 import(new URL('../../assets/lri-motion-scene.js?v=weight-class-v6',location.href).href);
 const intro=element('lri-quantization-lesson'),advanced=element('lri-quantization-lesson'),introData={chapters:[chapters[0]],lang:state.locale,mode:'intro'},advancedData={chapters:chapters.slice(1),lang:state.locale,mode:'advanced'};
 intro.lesson=introData;parent.append(intro);
 const more=element('section');more.append(element('h4',mapText('进阶计算：公式、误差与执行','Further study: equations, errors and execution')));
 more.append(element('p',mapText("下面通过公式与示例，说明量化编码、误差和执行过程。","The equations and examples below explain quantized encoding, error and execution."),'meta'));
 advanced.lesson=advancedData;more.append(advanced);parent.append(more);
 const notes=groups.flatMap(g=>g.parts.filter(p=>/^(补充说明|Additional note)[：:]/.test(p)));
 if(notes.length){const aside=element('aside','','reader-note');appendResearchText(aside,notes.join('\n'));more.append(aside);}
 import(new URL('../../assets/lri-quantization-lesson.js?v=15',location.href).href).then(()=>{for(const [node,data] of [[intro,introData],[advanced,advancedData]]){delete node.lesson;node.lesson=data;}}).catch(()=>{for(const [node,data] of [[intro,introData],[advanced,advancedData]])node.replaceWith(...data.chapters.flatMap(c=>[element('h4',c.title),...(c.frameVisuals||[c.visual]),...c.frames]));});
}

function renderQuantizationExplanationLegacy(parent,text){
 for(const part of text.split(/\n+/).filter(x=>x.trim())){
  if(/^0\d ·/.test(part)){parent.append(element('h4',part));continue;}
  const m=/^([^：:]{1,42})[：:]\s*(.*)$/.exec(part);
  if(m&&/公式$|^(Quantization|Dequantization|原始输出|量化输出|输出误差|Original output|Quantized output|Output error)$/.test(m[1])){
   parent.append(element('p',m[1],'meta'));
   const box=element('div','','reader-note'),ns='http://www.w3.org/1998/Math/MathML',math=document.createElementNS(ns,'math');math.setAttribute('display','block');math.setAttribute('mathsize','24px');math.setAttribute('aria-label',m[2]);
   const group=document.createElementNS(ns,'mrow');const leaf=(tag,text)=>{const n=document.createElementNS(ns,tag);n.textContent=text;return n;};
   for(const token of m[2].split(/(q_min|q_max|w \/ s)/)){
    if(token==='q_min'||token==='q_max'){const sub=document.createElementNS(ns,'msub');sub.append(leaf('mi','q'),leaf('mtext',token.slice(2)));group.append(sub);}
    else if(token==='w / s'){const frac=document.createElementNS(ns,'mfrac');frac.append(leaf('mi','w'),leaf('mi','s'));group.append(frac);}
    else if(token)group.append(leaf('mtext',token));
   }
   math.append(group);box.append(math);parent.append(box);continue;
  }
  appendResearchText(parent,part);
  if(/^(示例条件|Illustrative conditions)[：:]/.test(part))renderQuantizationExample(parent,'rounding');
  if(/^(量化粒度|Granularity)[：:]/.test(part))renderQuantizationExample(parent,'groups');
  if(/^(解释|Interpretation)[：:]/.test(part))renderQuantizationExample(parent,'output');
 }
}

function reviewedSourceUrl(source,ref){
 const canonical=new URL(safeUrl(source.canonical_url)),version=ref.observed_version||'';
 const paperId=canonical.hostname==='arxiv.org'&&/^\/(?:abs|html|pdf)\/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?\/?$/.exec(canonical.pathname)?.[1];
 if(!paperId)return canonical.href;
 const full=/(\d{4}\.\d{4,5})(v\d+)/i.exec(version);
 if(full&&full[1]!==paperId)return canonical.href;
 const revision=(full?.[2]||version).toLowerCase();
 return /^v[1-9]\d*$/.test(revision)?safeUrl('https://arxiv.org/html/'+paperId+revision):canonical.href;
}
function renderTopicSourceStrip(card,row,dossier){
 if(row.card_kind!=='case')return;
 const refs=dossier.refs.filter(r=>r.card_id===row.card_id),strip=element('div','','topic-source-strip');strip.setAttribute('aria-label',mapText('本案例原文与核对范围','Case sources and review scope'));
 for(const ref of refs){
  const source=dossier.sources.find(s=>s.source_id===ref.source_id);if(!source)continue;
  const line=element('div','','topic-source-line'),link=element('a',source.title);
  link.href=reviewedSourceUrl(source,ref);link.target='_blank';link.rel='noopener noreferrer';line.dataset.sourceId=source.source_id;
  const depth=ref.review_depth==='section_review'?mapText('指定章节核对','Selected sections checked'):mapText('摘要级记录','Abstract-level record');
  const version=ref.observed_version==='current_abstract'?'':ref.observed_version;
  line.append(link,element('span',[version,depth,ref.checked_at].filter(Boolean).join(' · ')));
  const locator=element('span','','topic-source-locator');
  locator.append(element('strong',mapText('原文定位','Where to look')),document.createTextNode(' '+textOf(ref,'locator')));
  line.append(locator);strip.append(line);
 }
 if(strip.childElementCount)card.append(strip);
}
function renderDossierCards(parent,kind,onlyIds=null){
 const dossier=researchDossier();if(!dossier)return;
 const rows=dossier.cards.filter(row=>row.section_kind===kind&&!row.card_id.endsWith('__expert_brief')&&(!onlyIds||onlyIds.includes(row.card_id))),grid=element('div','',compressionTopicId()==='parameters-precision'?'wb-reading-list':'topic-dossier-grid'+(kind==='mechanism'?' topic-mechanism-flow':''));
 for(const row of rows){
  const card=element('article','','topic-dossier-card');card.id='research-card-'+row.card_id;card.dataset.researchCard=row.card_id;card.dataset.claimKind=row.claim_kind;
  card.append(element('p',row.claim_kind==='author_result'?mapText("原文报告结果","Source-reported results"):row.claim_kind==='research_analysis'?mapText("编辑分析","Editorial analysis"):mapText("技术原理","Technical principles · Primary sources"),'topic-dossier-type'));
  if(row.card_kind==='case')expertCardTools(card,row,dossier);
  card.append(element('h4',title(row)));if(row.card_id==='parameters-precision__dossier_1'){card.id='direction-quantization-principles';renderQuantizationExplanation(card,textOf(row,'body'));}else if(row.section_kind==='watch'&&row.claim_kind==='research_analysis')renderValidationPlan(card,textOf(row,'body'));else appendWeightStructuredText(card,textOf(row,'body'));
  const references=dossier.refs.filter(ref=>ref.card_id===row.card_id),links=element('div','','topic-dossier-citations');
  for(const ref of references){const source=dossier.sources.find(item=>item.source_id===ref.source_id),referenceNumber=dossier.sources.findIndex(item=>item.source_id===ref.source_id)+1,link=element('a','['+referenceNumber+']');link.setAttribute('aria-label',source.title);link.href=reviewedSourceUrl(source,ref);link.target='_blank';link.rel='noopener noreferrer';link.title=source.title+' · '+textOf(ref,'locator')+' · '+(ref.observed_version==='current_abstract'?mapText('摘要记录','Abstract record'):ref.observed_version)+' · '+ref.checked_at;links.append(link);}
  card.append(links);renderTopicSourceStrip(card,row,dossier);
  const proof=researchBlock('dossier-'+row.card_id,mapText("参考位置","Referenced sections and figures"));
  const seenProof=new Set();for(const ref of references){const text=(ref.review_depth==='section_review'?mapText('指定章节核对','Selected-section review'):mapText('摘要审阅','Abstract review'))+' · '+textOf(ref,'locator')+' · '+(ref.observed_version==='current_abstract'?mapText('摘要记录','Abstract record'):ref.observed_version)+' · '+ref.checked_at;if(!seenProof.has(text)){seenProof.add(text);proof.append(element('p',text,'meta'));}}
  card.append(proof);grid.append(card);
 }if(rows.length)parent.append(grid);
}

function researchBlock(key,label,cls=''){
 const node=element('section','',cls||'research-route-block');node.dataset.researchBlock=key;
 node.append(element('h4',label));return node;
}
function renderValidationPlan(parent,text){
 if(/^技术对照1[：:]/.test(text)){renderGroupedKnowledge(parent,text,'comparison');return;}
 const lines=text.split(/\n+/).filter(Boolean),pairs=lines.map(line=>/^([^：:]{1,24})[：:]\s*(.+)$/.exec(line));
 if(pairs.some(pair=>!pair)||pairs.length<3){appendResearchText(parent,text);return;}
 const plan=element('dl','','validation-plan');
 for(const pair of pairs){const row=element('div','','validation-plan-row');row.dataset.validationRole=pair[1]==='继续条件'?'continue':pair[1]==='停止条件'?'stop':'content';row.append(element('dt',pair[1]),element('dd',pair[2]));plan.append(row);}
 parent.append(plan);
}
function appendResearchText(parent,text,cls='topic-dossier-body'){
 if(text.startsWith('验证对象：')&&text.includes('\n停止条件：')){renderValidationPlan(parent,text);return;}
 for(const part of text.split(/\n+/).filter(x=>x.trim())){
  const p=element('p','',cls),match=/^([^：:。；，;,]{1,42})(?:：(?!\d)|:\s+)\s*(.*)$/.exec(part);
  if(match)p.append(element('strong',match[1]+mapText('：',': ')),document.createTextNode(match[2]));else p.textContent=part;
  parent.append(p);
 }
}
function appendWeightStructuredText(parent,text){
 if(/^挑战1[：:]/.test(text)){renderGroupedKnowledge(parent,text,'challenge');return;}
 if(/^判断1[：:]/.test(text)){renderGroupedKnowledge(parent,text,'judgment');return;}
 if(/^技术对照1[：:]/.test(text)){renderGroupedKnowledge(parent,text,'comparison');return;}
 if(text.startsWith('验证对象：')&&text.includes('\n停止条件：')){renderValidationPlan(parent,text);return;}
 const parts=text.split(/\n+/).map(s=>s.trim()).filter(Boolean),root=element('div','','weight-explanation'),heading=parent.dataset.contentHeading||(parent.matches('.quant-route-result')?'h6':parent.matches('.research-framing')||parent.dataset.researchCard==='parameters-precision__principles_brief'?'h4':'h5');
 for(const [i,part]of parts.entries()){
  const match=/^([^：:。；，;,]{1,42})(?:：(?!\d)|:\s+)\s*(.*)$/.exec(part);
  if(!match){root.append(element('p',part,i===0?'weight-section-lead':'weight-explanation-text'));continue;}
  const block=element('section','','weight-explanation-part');block.dataset.explanationLabel=match[1];
  block.append(element(heading,match[1]));const body=match[2];
  if(/^q = clip/.test(body)){
   const end=body.indexOf('。'),first=end>=0?body.slice(0,end):body;
   const equations=element('div','','weight-equations');for(const equation of first.split('，还原值 '))equations.append(element('p',equation,'weight-equation'));
   block.append(equations);if(end>=0)block.append(element('p',body.slice(end+1),'weight-explanation-text'));
  }else if(body.startsWith('若层输出为Y=WX')){
   const end=body.indexOf('。');const equations=element('div','','weight-equations');
   for(const equation of body.slice(0,end).split('，'))equations.append(element('p',equation,'weight-equation'));
   block.append(equations,element('p',body.slice(end+1),'weight-explanation-text'));
  }else block.append(element('p',body,'weight-explanation-text'));
  root.append(block);
 }parent.append(root);
}
function renderGroupedKnowledge(parent,text,kind){
 const starters={challenge:/^挑战\d+$/,judgment:/^判断\d+$/,comparison:/^技术对照\d+$/},groups=[];
 for(const line of text.split(/\n+/).filter(Boolean)){const m=/^([^：:]{1,30})[：:]\s*(.*)$/.exec(line);if(!m)continue;if(starters[kind].test(m[1]))groups.push({label:m[1],title:m[2],fields:[]});else if(groups.length)groups.at(-1).fields.push([m[1],m[2]]);}
 if(!groups.length){appendResearchText(parent,text);return;}
 if(kind==='challenge'){
  const wrap=element('div','','topic-challenge-matrix table-wrap'),table=element('table'),head=element('thead'),tr=element('tr');for(const label of [mapText('真正的技术难点','Technical challenge'),mapText('已有路线如何应对','How existing methods respond'),mapText('仍未解决什么','Remaining issue')])tr.append(element('th',label));head.append(tr);table.append(head);const body=element('tbody');
  for(const group of groups){const row=element('tr');row.append(element('th',group.title),element('td',group.fields[0]?.[1]||'—'),element('td',group.fields[1]?.[1]||'—'));body.append(row);}table.append(body);wrap.append(table);parent.append(wrap);return;
 }
 const grid=element('div','','topic-reasoning-grid topic-reasoning-'+kind);
 for(const [i,group]of groups.entries()){const block=element('section','','topic-reasoning-item');block.append(element('span',String(i+1).padStart(2,'0'),'topic-reasoning-number'),element('h5',group.title));const fields=element('dl');for(const [label,body]of group.fields){const pair=element('div');pair.append(element('dt',label),element('dd',body));fields.append(pair);}block.append(fields);grid.append(block);}parent.append(grid);
}
const topicExpertQueries=new Map();
function bindResearchJump(link,id){
 link.href='#'+id;link.addEventListener('click',event=>{if(event.ctrlKey||event.metaKey||event.shiftKey||event.button)return;const target=$(id);if(!target)return;event.preventDefault();event.stopPropagation();history.replaceState(null,'',location.pathname+location.search+'#'+id);openResearchTarget(target);target.scrollIntoView({block:'start'});target.tabIndex=-1;target.focus({preventScroll:true});});
}
// Topic facts stay in canonical tables. This layer only organizes existing evidence.
function expertSavedIds(){try{return new Set(JSON.parse(localStorage.getItem('ccn.expert.saved.v1')||'[]'));}catch{return new Set();}}
function expertSaveButton(cardId){
 const control=button('',()=>{const saved=expertSavedIds();if(saved.has(cardId))saved.delete(cardId);else saved.add(cardId);try{localStorage.setItem('ccn.expert.saved.v1',JSON.stringify([...saved]));}catch{control.textContent=mapText('浏览器未允许保存','Browser storage unavailable');return;}document.dispatchEvent(new Event('ccn:reading-list'));});
 control.className='expert-save';control.dataset.saveCard=cardId;
 const paint=()=>{const saved=expertSavedIds().has(cardId);control.setAttribute('aria-pressed',String(saved));control.textContent=saved?mapText('已加入待读','Saved for later'):mapText('加入待读','Read later');};
 paint();return control;
}
document.addEventListener('ccn:reading-list',()=>{const saved=expertSavedIds();for(const b of document.querySelectorAll('[data-save-card]')){const active=saved.has(b.dataset.saveCard);b.setAttribute('aria-pressed',String(active));b.textContent=active?mapText('已加入待读','Saved for later'):mapText('加入待读','Read later');}for(const index of document.querySelectorAll('.expert-evidence-index'))index.dispatchEvent(new Event('ccn:refresh-saved'));});
function expertEvidenceScope(row,dossier){
 const refs=dossier.refs.filter(r=>r.card_id===row.card_id),section=refs.filter(r=>r.review_depth==='section_review').length;
 return {section,refs,label:section?mapText('含章节核对','Selected sections checked'):mapText('摘要级记录','Abstract-level record')};
}
function expertCardTools(card,row,dossier){
 const bar=element('div','','expert-card-tools'),scope=expertEvidenceScope(row,dossier),badge=element('span',scope.label,'expert-proof-badge');badge.dataset.depth=scope.section?'section':'abstract';
 badge.title=mapText('仅表示所引材料的核对范围，不表示全文审阅或独立复现。','Scope of cited material only; not a full-paper review or independent reproduction.');
 bar.append(badge,expertSaveButton(row.card_id));card.append(bar);
}
function expertCaseRows(dossier){
 return dossier.cards.filter(card=>card.card_kind==='case'&&!card.card_id.includes('__industry_'));
}
function topicEvidenceShortcut(dossier){
 if(!dossier||!dossier.cards.some(card=>card.card_id===dossier.topic+'__expert_brief')||!expertCaseRows(dossier).length)return null;
 const link=element('a',mapText('定位原文证据 →','Find source evidence →'),'science-route-link'),target='expert-evidence-index';
 if(researchView()==='overview'&&!new URLSearchParams(location.search).has('route'))bindResearchJump(link,target);
 else link.href=researchHref('overview')+'#'+target;
 return link;
}
function renderExpertTopicEntry(host,topic,dossier){
 if(!dossier)return false;
 const brief=dossier.cards.find(c=>c.card_id===topic.compression_topic_id+'__expert_brief');if(!brief)return false;
 const root=element('section','','expert-topic-entry');root.dataset.expertTopic=topic.compression_topic_id;
 const head=element('header','','expert-entry-head');head.append(element('span',mapText('研究速览','RESEARCH BRIEF'),'expert-kicker'),element('span',mapText('机制 · 对照 · 证据 · 缺口','Mechanism · Comparison · Evidence · Gaps'),'expert-entry-axis'));root.append(head,element('h3',title(brief)));
 const grid=element('div','','expert-brief-grid');
 textOf(brief,'body').split('\n').filter(Boolean).forEach((line,i)=>{const match=/^([^：:]{1,32})[：:]\s*(.*)$/.exec(line),box=element('article');box.append(element('span',String(i+1).padStart(2,'0'),'expert-brief-number'),element('h4',match?({'技术增量':'带来了什么','关键对照':'和什么比','阅读重点':'先看什么','待解问题':'还缺什么'}[match[1]]||match[1]):['Contribution','Comparison','Read first','Open questions'][i]),element('p',match?match[2]:line));grid.append(box);});
 root.append(grid);weightTopicCitations(root,[brief.card_id]);host.append(root);
 const cases=expertCaseRows(dossier);
 if(!cases.length)return true;
 const index=element('section','','expert-evidence-index');index.id='expert-evidence-index';index.append(element('h3',mapText('证据导航','Evidence navigator')));
 const controls=element('div','','expert-evidence-controls'),select=element('select');select.setAttribute('aria-label',mapText('证据导航显示范围','Evidence navigator display'));
 for(const [value,label] of [['all',mapText('全部案例','All cases')],['section',mapText('含章节核对','Selected-section checks')],['saved',mapText('本专题待读','Saved in this topic')]]){const o=element('option',label);o.value=value;select.append(o);}
 const stateKey=topic.compression_topic_id+'__evidence-filter';select.value=topicExpertQueries.get(stateKey)||'all';
 const count=element('span','','meta'),list=element('div','','expert-evidence-links');controls.append(select,count);index.append(controls,list);
 const paint=()=>{list.replaceChildren();const saved=expertSavedIds(),items=cases.filter(c=>select.value==='all'||select.value==='saved'&&saved.has(c.card_id)||select.value==='section'&&expertEvidenceScope(c,dossier).section);count.textContent=items.length+mapText(' 个案例',' cases');
  for(const row of items){const item=element('div','','expert-evidence-row'),link=element('a',title(row));const nodeId='research-card-'+row.card_id;bindResearchJump(link,nodeId);const scope=expertEvidenceScope(row,dossier),note=element('small',scope.label);note.dataset.depth=scope.section?'section':'abstract';item.append(link,note,expertSaveButton(row.card_id));list.append(item);}
  if(!items.length)list.append(element('p',select.value==='saved'?mapText('尚未加入待读。可在案例旁保存，稍后回到这里继续阅读。','No saved cases. Save a case to return to it here.'):mapText('这些案例尚无指定章节核对，当前保留摘要级证据。','These cases currently have abstract-level evidence only.'),'meta'));
 };
 select.addEventListener('change',()=>{topicExpertQueries.set(stateKey,select.value);paint();});index.addEventListener('ccn:refresh-saved',()=>{if(select.value==='saved')paint();});index.addEventListener('click',e=>{if(e.target.closest('[data-save-card]')&&select.value==='saved')requestAnimationFrame(paint);});paint();
 index.append(element('p',mapText('待读仅保存在当前浏览器。章节核对不等于全文审阅；所有结果仍需保留各自模型、负载和基线。','Reading list is stored in this browser only. Selected-section checks are not full-paper reviews. Retain each result’s model, workload and baseline.'),'expert-index-note'));host.append(index);return true;
}

function renderTopicOverview(parent,topic,dossier){
 const root=element('section','','research-overview');root.id='research-overview';root.dataset.sectionLabel=mapText('完整专题洞察','Complete topic insight');
 if(!dossier){root.append(element('p',mapText('正在读取本专题的背景、路线与证据…','Loading the topic background, routes and evidence…'),'meta'));parent.append(root);return;}
 for(const [key,zh,en] of [
  ['brief','速览与证据','Overview and evidence'],['problem','研究背景','Research context'],['basics','基本原理','Basic principles'],['challenges','关键挑战','Key challenges'],['solutions','技术进展','Technical progress'],['comparison','比较判断','Comparative interpretation'],['implications','研究结论','Conclusions']
 ]){
  const node=element('section','','research-overview-section');node.id='research-overview-'+key;node.dataset.sectionLabel=mapText(zh,en);node.dataset.sectionLevel='3';node.dataset.readingLayer=key==='comparison'?'analysis':key==='implications'?'conclusion':'facts';
  const quantLabels={problem:['背景、目标与挑战','Background, goals and challenges'],industry:['产业实现与适配','Industry implementation and adaptation'],mechanism:['量化原理与路线','Quantization principles and routes'],facts:['代表成果与证据','Representative results and evidence'],analysis:['路线比较与边界','Route comparison and boundaries'],implications:['研究判断与行动','Research judgment and actions']};
  const label=topic.compression_topic_id==='parameters-precision'?quantLabels[key]:[zh,en];
  node.append(element('h2',String(root.children.length+1).padStart(2,'0')+' · '+mapText(...label)));root.append(node);
 }
 const brief=root.querySelector('#research-overview-brief');brief.append(paperEffectShortcut());
 const judgment=dossier.cards.find(r=>r.card_id===topic.compression_topic_id+'__dossier_5')||dossier.cards.find(r=>r.section_kind==='implication');
 const hasExpertEntry=renderExpertTopicEntry(brief,topic,dossier);
 if(judgment&&!hasExpertEntry){const box=element('article','','topic-brief-judgment');box.append(element('h3',mapText('核心判断','Core judgment')),element('p',textOf(judgment,'body').split('\n').filter(Boolean)[0].replace(/^[^：:]{1,24}[：:]\s*/,''),'weight-section-lead'));weightTopicCitations(box,[judgment.card_id]);brief.append(box);}
 const checked=dossier.refs.map(r=>r.checked_at).filter(Boolean).sort().at(-1),sectionSources=new Set(dossier.refs.filter(r=>r.review_depth==='section_review').map(r=>r.source_id));
 brief.append(element('p',mapText('证据范围：','Evidence scope: ')+dossier.sources.length+mapText('个关联来源，其中',' linked sources, with ')+sectionSources.size+mapText('个含指定章节核对。最近原文核对日期：',' containing selected-section checks. Latest primary check: ')+(checked||mapText('尚未登记','not recorded'))+mapText('。这里展示代表性知识与证据缺口，不表示最新材料已全部收齐。','. Representative knowledge and gaps; not a complete current census.'),'reader-note'));
 const retrieval=element('section','','expert-retrieval');retrieval.append(element('h3',mapText('按技术或问题直接查找','Find a technique or problem')));
 const label=element('label',mapText('检索本专题已展示的内容','Search displayed topic content'));label.htmlFor='topic-expert-search';const input=element('input');input.id='topic-expert-search';input.type='search';input.value=topicExpertQueries.get(topic.compression_topic_id)||'';input.placeholder=mapText('输入方法、论文或技术问题','Enter a method, paper or technical problem');const results=element('div','','expert-search-results');results.setAttribute('aria-live','polite');
 const search=()=>{topicExpertQueries.set(topic.compression_topic_id,input.value);results.replaceChildren();const q=input.value.trim().toLocaleLowerCase();if(!q)return;const matches=[...parent.querySelectorAll('[data-research-card]')].filter(n=>n.innerText.toLocaleLowerCase().includes(q));results.append(element('p',mapText('匹配已展示内容：','Matching displayed content: ')+matches.length,'meta'));const list=element('ul');for(const n of matches.slice(0,12)){const a=element('a',n.querySelector('h3,h4')?.textContent||n.dataset.researchCard);bindResearchJump(a,n.id);const li=element('li');li.append(a);list.append(li);}results.append(list);};input.addEventListener('input',search);retrieval.append(label,input,results);brief.append(retrieval);requestAnimationFrame(()=>{if(retrieval.isConnected)search();});
 parent.append(root);
}
function composeResearchOverview(parent){
 if(researchView()!=='overview')return;
 const groups={problem:['scope','value'],basics:['mechanism'],challenges:['challenges'],solutions:['industry','routes','papers'],comparison:['comparison','boundary'],implications:['implications','watch','sources']};
 for(const [key,sections] of Object.entries(groups)){
  const host=parent.querySelector('#research-overview-'+key);if(!host)continue;
  for(const name of sections){
   const node=parent.querySelector('#direction-'+name);if(!node)continue;
   const heading=node.querySelector('h2,h3');
   if(heading)heading.replaceWith(element('h3',heading.textContent.replace(/^\d+\s*·\s*/,'')));
   node.dataset.sectionLevel='4';node.hidden=false;host.append(node);
  }
 }
 const aliases={industry:'solutions',mechanism:'basics',facts:'solutions',analysis:'comparison',routes:'solutions'};
 for(const [old,target]of Object.entries(aliases)){const node=element('span');node.id='research-overview-'+old;parent.querySelector('#research-overview-'+target)?.prepend(node);}
 simplifyTopicOutline(parent);
}
function simplifyTopicOutline(parent){
 for(const node of parent.querySelectorAll('section[id]')){
  const chapter=node.classList.contains('research-overview-section')&&node.id.startsWith('research-overview-');
  node.dataset.sectionOutline=String(chapter);
 }
}
function renderTopicReportOutline(parent,sections){
 const nav=element('nav','','topic-report-outline');nav.setAttribute('aria-label',mapText('专题阅读顺序','Topic reading order'));
 const select=keys=>sections.filter(row=>keys.includes(row[0]));
 const groups=[
  [mapText("研究背景、目标与挑战","Background, goals and challenges"),select(['scope','value','challenges'])],
  [mapText("技术原理与研究路线","Principles and research approaches"),select(['mechanism','routes'])],
  [mapText("代表成果与实验依据","Representative results and evidence"),select(['papers','sources'])],
  [mapText("方案比较与研究建议","Comparison and research suggestions"),select(['comparison','boundary','implications','watch'])]
 ];
 groups.forEach(([name,items],index)=>{
  const group=element('div','','topic-report-outline-group');group.append(element('p',String(index+1).padStart(2,'0')+' · '+name));
  for(const [key,zh,en] of items){const link=element('a',mapText(zh,en));link.href='#direction-'+key;group.append(link);}nav.append(group);
 });parent.append(nav);
}
function renderTopicTargetDiagram(parent){
 const figure=element('figure','','topic-target-diagram');figure.setAttribute('aria-label',mapText("研究对象、方法与评估","Research target, method and evaluation"));
 const grid=element('div','','topic-target-grid');
 const distillationMain=compressionTopicId()==='parameters-distillation',target=distillationMain?{name_zh:'紧凑学生模型',name_en:'Compact student model',description_zh:'部署成本由学生的结构、表示和执行方式决定；教师监督帮助学生保留能力。研究覆盖不同监督形式及其与其他压缩路线的组合。',description_en:'Student structure, representation and execution determine deployment cost; teacher supervision helps retain capability. Study supervision types and combinations with other compression routes.',source_url:'https://aclanthology.org/2024.tacl-1.85/'}:mapTerm(state.focusTarget);
 for(const [index,term] of [target,mapTerm(state.focusMechanism)].entries()){
  const node=element('div','','topic-target-node');node.append(element('p',index===0?(distillationMain?mapText('部署什么','What is deployed'):mapText('压缩什么','What is compressed')):mapText('如何压缩','How it is compressed'),'topic-target-label'),element(topicPage()?'h3':'h4',title(term)),element('p',textOf(term,'description')));
  external(node,term.source_url,mapText('分类依据 →','Taxonomy source →'));grid.append(node);
 }
 const assessment=element('div','','topic-target-node topic-target-assessment');assessment.append(element('p',mapText('如何判断收益','How to assess gains'),'topic-target-label'),element(topicPage()?'h3':'h4',mapText('质量 × 实际成本','Quality × Actual cost')),element('p',mapText("评估应同时关注任务质量、数据存储和实际执行成本，不能仅凭位宽、稀疏率或秩判断收益。","Assess task quality, storage and execution cost together; bit width, sparsity or rank alone cannot establish practical gains.")));grid.append(assessment);
 figure.append(grid,element('figcaption',mapText("图中依次列出压缩对象、研究方法和评估要点。","The diagram shows the compression target, approach and evaluation criteria.")));parent.append(figure);
}
function renderTopicCatalogue(parent,currentId){
 const topics=ordered(state.data.compression_topics),current=topics.find(t=>t.compression_topic_id===currentId);if(!current)return;
 const more=researchBlock('topic-report-catalogue',mapText('沿同一问题，继续比较','Continue comparing related approaches'));more.classList.add('topic-report-catalogue');
 for(const [sameMethod,zh,en]of [[true,'相同方法，不同压缩对象','Same method, other targets'],[false,'相同对象，其他机制','Same target, other mechanisms']]){const group=element('div','','topic-catalogue-group');group.append(element('strong',mapText(zh,en)));for(const row of topics.filter(t=>t.compression_topic_id!==currentId&&(sameMethod?t.method_term_id===current.method_term_id:t.target_term_id===current.target_term_id)).slice(0,6))group.append(scientificLink(row.target_term_id,row.method_term_id,mapTopicLabel(row)));more.append(group);}
 const all=element('a',mapText('查看完整技术地图 →','Open the complete technology map →'));all.href='index.html'+readingQuery()+'#view-topics';more.append(all);parent.append(more);
}


function researchView(){
 const value=new URLSearchParams(location.search).get('view')||'overview';
 return ['overview','background','mechanism','industry','literature','comparison','implications'].includes(value)?value:'overview';
}
function researchHref(view,key=''){
 const url=new URL('topic.html'+readingQuery(compressionTopicId()),location.href);
 url.searchParams.set('view',view);url.searchParams.set('v','58');if(key)url.hash='direction-'+key;
 return url.pathname+url.search+url.hash;
}
function researchNav(parent){
 const nav=element('nav','','research-reader-tabs');nav.setAttribute('aria-label',mapText('专题阅读顺序','Topic reading order'));
 const complete=researchView()==='overview';
 const items=complete?[['brief','速览与证据','Overview'],['problem','研究背景','Context'],['basics','基本原理','Principles'],['challenges','关键挑战','Challenges'],['solutions','技术进展','Progress'],['comparison','比较判断','Comparison'],['implications','研究结论','Conclusions']]:[['overview','完整洞察','Complete insight'],['background','背景挑战','Background'],['industry','产业实现','Industry'],['mechanism','学术路线','Academia'],['literature','代表文献','Literature'],['comparison','路线比较','Comparison'],['implications','结论行动','Conclusions/actions']];
 for(const [view,zh,en] of items){
  const a=element('a',mapText(zh,en));a.href=complete?'#research-overview-'+view:researchHref(view);
  if(!complete){a.dataset.compressionResearchView=view;if(view===researchView())a.setAttribute('aria-current','page');}nav.append(a);
 }parent.append(nav);
 document.body.dataset.lriReaderNavigation='.research-reader-tabs';
 document.body.dataset.lriReaderNavigationLabel=mapText('当前专题 · 阅读顺序','Current topic · Reading order');
}
function researchSectionView(key){
 return key==='industry'?'industry':['scope','value','challenges'].includes(key)?'background':['mechanism','routes'].includes(key)?'mechanism':['papers','sources'].includes(key)?'literature':['comparison','boundary'].includes(key)?'comparison':'implications';
}
function applyResearchView(parent){
 const view=researchView();parent.dataset.researchView=view;
 const overview=parent.querySelector(':scope>.research-overview');if(overview)overview.hidden=view!=='overview';
 for(const section of parent.querySelectorAll(':scope>.direction-section')){const key=section.id.replace('direction-','');section.hidden=new URLSearchParams(location.search).has('route')?key!=='routes':view==='overview'||researchSectionView(key)!==view;}
 let order=0;for(const section of parent.querySelectorAll(':scope>.direction-section'))if(!section.hidden){const h=section.querySelector('h2');if(h)h.textContent=String(++order).padStart(2,'0')+' · '+h.textContent.replace(/^\d+\s*·\s*/,'');}
 for(const a of parent.querySelectorAll('.topic-report-outline a,.topic-report-actions a')){
  const key=a.getAttribute('href')?.match(/#direction-([a-z]+)/)?.[1];
  if(key){if(view==='overview'){a.href='#direction-'+key;delete a.dataset.compressionResearchView;}else{const target=researchSectionView(key);a.href=researchHref(target,key);a.dataset.compressionResearchView=target;}}
 }
}
let topicMechanismDisposer=null;
function renderMechanismDiagram(parent,{compact=false}={}){
 topicMechanismDisposer?.();topicMechanismDisposer=null;
 const dossier=researchDossier();if(!dossier?.steps?.length)return;
 const steps=ordered(dossier.steps),gap=steps.some(x=>x.claim_status==='research_question'),method=state.data.compression_topics.find(t=>t.compression_topic_id===compressionTopicId())?.method_term_id,kiviExample=compressionTopicId()==='kv_cache-precision';
 const figure=element('figure','','research-mechanism-diagram topic-mechanism-lab');figure.dataset.mechanismTopic=compressionTopicId();
 const header=element('header','','topic-lab-header');header.append(element('span',mapText('原理分镜','MECHANISM WALKTHROUGH'),'topic-lab-kicker'),element('h3',gap?mapText('待建立证据的研究过程','Research process awaiting evidence'):kiviExample?mapText('以 KIVI 为例：K 与 V，沿不同方向量化','KIVI example: quantize K and V along different axes'):mapText('沿着数据，理解这项技术','Follow the data through the method')));figure.append(header);
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 '+(steps.length*220)+' 150');svg.setAttribute('aria-hidden','true');svg.classList.add('topic-lab-visual');
 const shape=(tag,attrs,host=svg)=>{const n=document.createElementNS(ns,tag);for(const [k,v]of Object.entries(attrs))n.setAttribute(k,String(v));host.append(n);return n;};
 const stations=[];
 if(kiviExample){
  // Schematic for KIVI only. K/QJL/KVQuant are not combined into one implementation.
  // Axes and high-precision residual are qualitative; cell counts imply no bit budget.
  svg.setAttribute('viewBox','0 0 760 380');svg.classList.add('topic-kv-visual');
  const label=(text,x,y,cls='',host=svg)=>{const n=shape('text',{x,y,class:cls},host);n.textContent=text;return n;};
  for(let i=0;i<4;i++)stations.push(shape('g',{class:'kv-active','data-lab-station':i}));
  const input=stations[0];shape('rect',{x:278,y:13,width:204,height:32,rx:6,class:'kv-port'},input);label(mapText('每步新生成的 K / V','New K / V at each step'),296,34,'',input);shape('path',{d:'M320 45 V57 H58 V253 H99 M440 45 V57 H450 V253 H492',class:'kv-flow'},input);shape('path',{d:'M93 249 L99 253 L93 257 M486 249 L492 253 L486 257',class:'kv-flow'},input);shape('circle',{cx:58,cy:208,r:3,class:'kv-flow-pulse'},input);shape('circle',{cx:450,cy:208,r:3,class:'kv-flow-pulse'},input);
  for(const [index,x]of [[0,72],[1,465]]){
   const group=stations[1],isKey=index===0;label(isKey?mapText('Key · 按通道','Key · Per channel'):mapText('Value · 按 token','Value · Per token'),x,100,'kv-label',group);
   const gx=x+29,gy=135,w=27,h=17,dx=31,dy=21;
   label(mapText('通道 →','Channels →'),gx+54,123,'kv-caption',group);const axis=label('token',gx-17,gy+63,'kv-caption',group);axis.setAttribute('transform','rotate(-90 '+(gx-17)+' '+(gy+63)+')');
   for(let r=0;r<5;r++)for(let c=0;c<6;c++)shape('rect',{x:gx+c*dx,y:gy+r*dy,width:w,height:h,rx:2,class:isKey?(c===1||c===4?'kv-key':'kv-grid'):(r===1||r===3?'kv-value':'kv-grid')},group);
   shape('path',{d:isKey?'M'+(gx+dx-3)+' '+(gy-4)+' v-5 h33 v5':'M'+(gx-4)+' '+(gy+dy-2)+' h-6 v21 h6',class:isKey?'kv-bracket':'kv-bracket kv-value-bracket'},group);
   const residual=stations[2];for(let c=0;c<6;c++)shape('rect',{x:gx+c*dx,y:gy+5*dy+5,width:w,height:h,rx:2,class:'kv-residual'},residual);
   label(mapText('历史分组：低比特编码','History groups: low-bit codes'),gx,289,'kv-caption',group);label(mapText('未成组部分：保留高精度','Incomplete group: high precision'),gx,313,'kv-caption',residual);
  }
  const read=stations[3];shape('path',{d:'M307 263 V330 H700 V263 M390 330 V344',class:'kv-flow'},read);label(mapText('缓存读取 → 配合反量化与注意力计算','Cache read → dequantization and attention'),253,367,'',read);shape('circle',{cx:390,cy:330,r:3,class:'kv-flow-pulse'},read);
 }else{
 for(const [i,step]of steps.entries()){
  const g=shape('g',{'data-lab-station':i,transform:'translate('+(i*220+110)+' 70)'});stations.push(g);
  if(i<steps.length-1){shape('path',{d:'M 54 0 H 164',class:'topic-lab-track'},g);shape('circle',{r:3,cx:62,cy:0,class:'topic-lab-pulse'},g);}
  shape('circle',{r:54,class:'topic-lab-ring'},g);shape('circle',{r:47,class:'topic-lab-disc'},g);
  if(method==='distillation'){shape('circle',{cx:-15,cy:-8,r:i<2?17:12,class:'topic-lab-cell'},g);for(let j=0;j<3;j++)shape('circle',{cx:13+j*7,cy:7-j*8,r:5,class:'topic-lab-accent'},g);}
  else if(method==='factorization'){const widths=i===0?[44]:i===1?[15,15]:i===2?[12,24]:[44];widths.forEach((w,j)=>shape('rect',{x:-24+j*27,y:-22,width:w,height:44,rx:3,class:j?'topic-lab-accent':'topic-lab-cell'},g));}
  else for(let r=0;r<3;r++)for(let c=0;c<4;c++){const sparse=method==='selection'&&i>0&&(r+c)%3===0;shape('rect',{x:-28+c*15,y:-22+r*16,width:method==='precision'&&i===2?7:11,height:11,rx:2,class:sparse?'topic-lab-zero':(c+r+i)%4===0?'topic-lab-accent':'topic-lab-cell'},g);}
  const num=shape('text',{x:0,y:75,'text-anchor':'middle',class:'topic-lab-number'},g);num.textContent=String(i+1).padStart(2,'0');
 }
 }
 figure.append(svg);
 const controls=element('div','','topic-lab-controls'),toggle=button(mapText('播放演示','Play walkthrough'),()=>{playing=!playing;userPaused=!playing;paint();schedule();}),progress=element('span','','topic-lab-progress');toggle.className='topic-lab-toggle';controls.append(toggle,progress);figure.append(controls);
 const notes=element('ol','','research-mechanism-notes topic-lab-steps'),buttons=[];
 for(const [i,step]of steps.entries()){
  const li=element('li'),jump=button('',()=>{active=i;playing=false;userPaused=true;paint();schedule();});jump.className='topic-lab-step';jump.append(element('span',String(i+1).padStart(2,'0')),element('strong',textOf(step,'label')));buttons.push(jump);li.append(jump,element('p',textOf(step,'body')));
  const refs=dossier.refs.filter(r=>r.card_id===step.supporting_card_id);li.dataset.claimKind=step.claim_status==='research_question'?'research_analysis':'literature_mechanism';
  const links=element('div','','topic-dossier-citations');for(const ref of refs){const source=dossier.sources.find(s=>s.source_id===ref.source_id);if(source)external(links,source.canonical_url,source.title.split(':')[0]+' ↗');}li.append(links);notes.append(li);
 }figure.append(notes);
 figure.append(element('figcaption',gap?mapText('这是待验证的研究路径。图形不代表已实现的算子、压缩率或性能。','An unverified research path; graphics do not establish implementation or performance.'):kiviExample?mapText('图示为 KIVI 的粒度与高精度 residual，不表示实测压缩比例；未展示分组大小、scale 与 zero-point 开销。下方同时保留其他路线的比较，不能将它们拼成一个实现。','KIVI axes and high-precision residual, not measured compression ratios. Group size, scale and zero-point overhead are not drawn. Other routes below remain separate implementations.'):mapText('图形用于定位处理阶段，文字给出真实机制；不表示实测压缩比例，也不把不同论文拼成同一方案。','Graphics locate processing stages; the text describes mechanisms. No measured compression ratios or combined-paper implementation is implied.')));parent.append(figure);
 let active=0,playing=false,userPaused=false,timer=null;const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)');
 function paint(){stations.forEach((g,i)=>g.classList.toggle('is-active',i===active));buttons.forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===active));b.parentElement.classList.toggle('is-active',i===active);});figure.dataset.playing=String(playing);toggle.textContent=playing?mapText('暂停演示','Pause walkthrough'):mapText('播放演示','Play walkthrough');toggle.setAttribute('aria-pressed',String(playing));progress.textContent=String(active+1).padStart(2,'0')+' / '+String(steps.length).padStart(2,'0')+' · '+textOf(steps[active],'label');}
 function schedule(){clearTimeout(timer);if(!playing||!figure.isConnected||document.hidden)return;timer=setTimeout(()=>{if(!figure.isConnected)return;if(!reduced?.matches)active=(active+1)%steps.length;paint();schedule();},5000);}
 const visibility=()=>{if(document.hidden){playing=false;paint();}schedule();};document.addEventListener('visibilitychange',visibility);
 const observer=typeof IntersectionObserver==='undefined'?null:new IntersectionObserver(entries=>{if(!entries[0]?.isIntersecting){playing=false;}else if(!userPaused&&!reduced?.matches){playing=true;}paint();schedule();},{threshold:.15});observer?.observe(figure);
 topicMechanismDisposer=()=>{clearTimeout(timer);observer?.disconnect();document.removeEventListener('visibilitychange',visibility);};paint();
}


function renderResearchFraming(parent,field){
 const dossier=researchDossier(),frame=dossier?.frames?.[0];if(!frame)return;
 const box=element('article','','research-framing');box.dataset.researchFraming=field;
 appendWeightStructuredText(box,textOf(frame,field));
 const sourceNote=element('p',frame.claim_status==='research_question'?mapText('待建立直接证据的研究问题','Research question requiring direct evidence'):mapText("基于所引文献分析，实际收益取决于具体实现与测试条件。","Analysis based on the cited literature; practical gains depend on implementation and test conditions."),'meta');if(field==='why'&&compressionTopicId()!=='parameters-precision')box.append(sourceNote);
 const links=element('div','','topic-dossier-citations'),frameRefs=dossier.refs.filter(r=>r.card_id===frame.supporting_card_id||(field==='value'&&compressionTopicId()==='parameters-precision'&&r.reference_id==='parameters-precision__hardware_nvidia__a100'));
 for(const ref of frameRefs){const source=dossier.sources.find(s=>s.source_id===ref.source_id);external(links,source.canonical_url,source.title.split(':')[0]+' ↗');}box.append(links);parent.append(box);
}
function renderResearchRoutes(parent){
 const dossier=researchDossier();if(!dossier?.routes?.length)return;
 const selected=new URLSearchParams(location.search).get('route'),routes=dossier.routes.slice().sort((a,b)=>a.position-b.position);
 if(selected&&!routes.some(r=>r.route_id===selected)){parent.append(element('p',mapText('该路线不属于当前专题，请返回路线总览。','This route is outside the current topic; return to the route overview.'),'direction-gap'));return;}
 if(selected){const back=element('a',mapText('← 查看本专题全部技术路线','← All routes in this topic'),'direction-back');back.href=researchHref('mechanism','routes');back.dataset.compressionResearchView='mechanism';parent.append(back);}
 const grid=element('div','',compressionTopicId()==='parameters-precision'?'wb-reading-list':'research-route-grid');
 for(const route of routes.filter(r=>!selected||r.route_id===selected)){
  const card=element('article','','research-route-reader');card.id='topic-route-'+route.route_id;card.dataset.researchRoute=route.route_id;
  const status=element('p',route.claim_status==='research_question'?mapText('研究路径 · 尚缺直接代表作','Research path · Direct evidence missing'):mapText('文献路线 · 原文机制','Literature route · Primary mechanism'),'topic-dossier-type');card.append(status,element('h3',title(route)));
  const block=(zh,en,field)=>{const box=element('div','','research-route-block');box.append(element('h4',mapText(zh,en)),element('p',textOf(route,field)));card.append(box);};
  block('解决什么问题','Problem addressed','problem');block('核心思路','Core principle','principle');
  const how=element('div','','research-route-block');how.append(element('h4',mapText('如何实现','Implementation steps')));const steps=element('ol','','research-route-steps');for(let i=1;i<=3;i++)steps.append(element('li',textOf(route,'step_'+i)));how.append(steps);card.append(how);
  const result=dossier.cards.find(c=>c.card_id===route.supporting_card_id);if(result){const evidence=element('section','','quant-route-result');evidence.dataset.claimKind=result.claim_kind;evidence.append(element('h4',mapText(result.claim_kind==='author_result'?'原文结果与测试条件':'机制依据与证据边界',result.claim_kind==='author_result'?'Reported results and test conditions':'Mechanism evidence and limits')));if(researchView()==='overview'){const jump=element('a',mapText(result.claim_kind==='author_result'?'查看本页原文结果与条件 →':'查看本页机制依据 →',result.claim_kind==='author_result'?'See results and conditions on this page →':'See mechanism evidence on this page →'));bindResearchJump(jump,'research-card-'+result.card_id);evidence.append(jump);}else appendWeightStructuredText(evidence,textOf(result,'body'));card.append(evidence);}
  block('代价与适用条件','Tradeoffs and conditions','tradeoff');
  const source=dossier.sources.find(s=>s.source_id===route.source_id),links=element('div','','topic-dossier-citations');external(links,source.canonical_url,(route.claim_status==='research_question'?mapText('相邻证据：','Adjacent evidence: '):mapText('原文：','Primary source: '))+source.title.split(':')[0]+' ↗');card.append(links);
  const ref=dossier.refs.find(r=>r.card_id===route.supporting_card_id&&r.source_id===route.source_id);const proof=researchBlock('research-route-proof-'+route.route_id,mapText('证据与审阅范围','Evidence and review scope'));proof.append(element('p',textOf(ref,'locator')+' · '+(ref.review_depth==='section_review'?mapText('章节核对','Section review'):mapText('摘要核对','Abstract review'))+' · '+ref.checked_at,'meta'));card.append(proof);
  if(!selected){const url=new URL(researchHref('mechanism','routes'),location.origin);url.searchParams.set('route',route.route_id);const detail=element('a',mapText('单独阅读此路线 →','Read this route →'),'research-route-open');detail.href=url.pathname+url.search+url.hash;detail.dataset.compressionResearchView='mechanism';card.append(detail);}grid.append(card);
 }parent.append(grid);
}

// Experiments are maintained once per paper/configuration, then shared by explicit topic IDs.
const paperEffectReaders=new Map(),paperEffectPending=new Map(),paperEffectErrors=new Map(),paperEffectFilters=new Map();
function paperEffectShortcut(){
 const link=element('a',mapText('实验效果对照 →','Compare experimental results →'),'paper-effect-shortcut');link.href=researchHref('comparison','paper-effects');link.dataset.compressionResearchView='comparison';link.dataset.paperEffectsLink='true';return link;
}
function paperEffectFormatSummary(value){
 const raw=String(value);
 if(/not applicable|不适用/i.test(raw))return mapText('不适用','Not applicable');
 if(/unstructured.*sparsity|非结构化.*稀疏/i.test(raw)){const ratio=raw.match(/\d+(?:\.\d+)?%/)?.[0]||'',dtype=raw.match(/\b(?:INT|BF|FP)\d+\b/i)?.[0],unspecified=/dtype not separately|dtype未单列/i.test(raw);return ratio+mapText(' 非结构化稀疏',' unstructured sparsity')+(unspecified?mapText(' · dtype未单列','; dtype unspecified'):dtype?' · '+dtype:'');}
 if(/nuq4-1%/i.test(raw))return mapText('nuq4-1% · 4位码本＋1%旁路','nuq4-1% · 4-bit codes + 1% outliers');
 const formats=[...new Set(raw.match(/\b(?:(?:NVFP4|MXFP4)(?:\s+E2M1)?|FP8(?:\s+E(?:4M3(?:FN(?:UZ)?)?|5M2(?:FNUZ)?))?|(?:INT|BF|FP)\d+)\b/gi)||[])];let summary=formats[0]||raw.match(/\bA16\b|\b4-bit\b/i)?.[0];
 if(!summary&&/not separately (?:specified|itemized)|未单列/i.test(raw))return /KV only|仅改变KV/i.test(raw)?mapText('未单列 · 仅改变KV','Not specified; KV-only change'):mapText('未单列','Not specified');
 if(!summary){const first=raw.split(/[;；]/)[0];return first.length>52?first.slice(0,52)+'…':first;}
 if(/mixed tiles/i.test(raw))summary=formats.join('/')+mapText(' 混合',' mixed');
 if(/per-channel/i.test(raw))summary+=mapText('/通道','/channel');else if(/per-token/i.test(raw))summary+='/token';
 const group=/group(?:_size)?\s*=\s*(\d+)/i.exec(raw)?.[1],residual=/residual(?:_length)?\s*=\s*(\d+)/i.exec(raw)?.[1];if(group)summary+='/g'+group;if(residual)summary+=mapText(' · 高精度残留',' · high-precision residual ')+residual;
 if(/asymmetric/i.test(raw))summary+=mapText(' · 非对称',' · asymmetric');
 if(/mixed tiles/i.test(raw)){const share=/(\d+(?:\.\d+)?%)\s*INT4/i.exec(raw)?.[1];if(share)summary+=' · '+share+' INT4';}
 else if(formats.length>1)summary+=/accumulation/i.test(raw)?mapText(' · 累加见详情','; accumulation in details'):mapText(' · 例外见详情','; exceptions in details');
 if(summary==='A16')summary+=mapText(' · 编码未单列','; encoding unspecified');
 return summary;
}
function paperEffectCheck(ok,message){if(!ok)throw new Error('Paper experiments: '+message);}
function validatePaperExperiments(rows,dossier){
 const sources=new Map(dossier.sources.map(source=>[source.source_id,source])),seen=new Set();
 const topicIds=new Set(state.data.compression_topics.map(topic=>topic.compression_topic_id));
 return rows.map(row=>{
  paperEffectCheck(row&&row.business_id==='cloud-core'&&row.topic_id==='cloud_core'&&/^[a-zA-Z0-9_.:-]+$/.test(row.experiment_id||'')&&!seen.has(row.experiment_id),'foreign or duplicate experiment');seen.add(row.experiment_id);
  paperEffectCheck(sources.has(row.source_id)&&typeof row.card_id==='string'&&row.card_id&&Number.isInteger(row.year)&&row.year>=1900&&Number.isInteger(row.position),'missing experiment identity');
  let topics;try{topics=JSON.parse(row.topic_ids_json);}catch(_){paperEffectCheck(false,'invalid topic list');}
  paperEffectCheck(Array.isArray(topics)&&topics.length>0&&topics.length<=16&&new Set(topics).size===topics.length&&topics.every(id=>topicIds.has(id)),'invalid topic assignment');
  paperEffectCheck(['PTQ','QAT','pruning','distillation','factorization','other'].includes(row.process_type)&&['quality','system','kernel','memory'].includes(row.experiment_kind)&&row.review_depth==='section_review','invalid experiment or review type');
  for(const key of ['method','model','w_format','a_format','k_format','v_format','observed_version'])paperEffectCheck(typeof row[key]==='string'&&row[key].trim(),'missing '+key);
  for(const key of ['config','baseline','dataset','hardware','runtime','workload','protocol','locator'])for(const lang of ['zh','en'])paperEffectCheck(typeof row[key+'_'+lang]==='string'&&row[key+'_'+lang].trim(),'missing '+key+'_'+lang);
  paperEffectCheck(/^\d{4}-\d{2}-\d{2}$/.test(row.checked_at||'')&&!Number.isNaN(Date.parse(row.checked_at))&&new Date(row.checked_at).toISOString().slice(0,10)===row.checked_at,'missing check date');
  const sourceURL=new URL(row.source_url),canonical=new URL(sources.get(row.source_id).canonical_url);
  paperEffectCheck(sourceURL.protocol==='https:'&&!sourceURL.username&&!sourceURL.password&&!['localhost','127.0.0.1','::1'].includes(sourceURL.hostname),'unsafe source URL');
  for(const key of sourceURL.searchParams.keys())paperEffectCheck(!/token|password|secret|credential|api.?key|signature|bearer/i.test(key),'unsafe source parameter');
  if(canonical.hostname==='arxiv.org'){
   const id=/^\/(?:abs|html|pdf)\/(\d{4}\.\d{4,5})/.exec(canonical.pathname)?.[1],version=/^(?:\d{4}\.\d{4,5})?(v[1-9]\d*)$/.exec(row.observed_version)?.[1];
   paperEffectCheck(id&&version&&sourceURL.hostname==='arxiv.org'&&new RegExp('^/(?:abs|html|pdf)/'+id.replace('.','\\.')+version+'(?:\\.pdf)?/?$').test(sourceURL.pathname),'source identity/version mismatch');
   if(!row.observed_version.startsWith('v'))paperEffectCheck(row.observed_version===id+version,'observed paper identity mismatch');
  }
  const metrics={};
  for(const kind of ['quality','performance','memory']){
   let values;try{values=JSON.parse(row[kind+'_metrics_json']);}catch(_){paperEffectCheck(false,'invalid '+kind+' metrics');}
   const status=row[kind+'_status'];paperEffectCheck(['reported','not_reported','not_checked','not_applicable'].includes(status)&&Array.isArray(values)&&values.length<=30&&(status==='reported'?values.length>0:values.length===0),'metric status mismatch');
   for(const value of values)paperEffectCheck(value&&typeof value.metric==='string'&&value.metric.trim()&&typeof value.baseline==='number'&&Number.isFinite(value.baseline)&&typeof value.result==='number'&&Number.isFinite(value.result)&&typeof value.unit==='string'&&value.unit.trim()&&['lower','higher'].includes(value.better)&&['zh','en'].every(lang=>typeof value['scope_'+lang]==='string'&&value['scope_'+lang].trim()),'invalid '+kind+' measurement');
   metrics[kind]=values;
  }
  return {...row,topics,metrics};
 }).filter(row=>row.topics.includes(dossier.topic)).sort((a,b)=>a.position-b.position||a.experiment_id.localeCompare(b.experiment_id));
}
async function loadPaperExperiments(dossier,api=LRITableGit){
 const ids=[...new Set(dossier.refs.map(ref=>ref.source_id))].sort(),rows=[],seen=new Set();
 for(let start=0;start<ids.length;start+=100){
  const sources=ids.slice(start,start+100);let offset=0,total=null;
  for(;;){
   const result=await api.loadRowsByValuesPage('ic_paper_experiments','source_id',sources,dossier.revision,{offset,limit:100}),page=result.page;
   paperEffectCheck(result.revision===dossier.revision&&Array.isArray(result.records)&&result.records.length<=100,'revision or page mismatch');
   paperEffectCheck(page&&Number.isSafeInteger(page.total)&&page.total>=0&&page.total<=10000&&page.offset===offset&&typeof page.truncated==='boolean','invalid pagination');
   if(total===null)total=page.total;else paperEffectCheck(total===page.total,'page total changed');
   for(const row of result.records){paperEffectCheck(sources.includes(row.source_id)&&!seen.has(row.experiment_id),'foreign or duplicate page row');seen.add(row.experiment_id);rows.push(row);}
   const next=offset+result.records.length;paperEffectCheck(next<=total&&page.truncated===(next<total),'incomplete pagination');
   if(!page.truncated)break;
   paperEffectCheck(result.records.length>0&&page.nextOffset===next,'stalled pagination');offset=next;
  }
 }
 return {revision:dossier.revision,topic:dossier.topic,rows:validatePaperExperiments(rows,dossier)};
}
function ensurePaperEffects(dossier){
 const key=dossier.revision+'__'+dossier.topic;if(paperEffectReaders.has(key)||paperEffectPending.has(key)||paperEffectErrors.has(key))return;
 const pending=loadPaperExperiments(dossier).then(snapshot=>{paperEffectReaders.set(key,snapshot);while(paperEffectReaders.size>20)paperEffectReaders.delete(paperEffectReaders.keys().next().value);}).catch(error=>paperEffectErrors.set(key,error.message)).finally(()=>{
  paperEffectPending.delete(key);if(state.revision===dossier.revision&&compressionTopicId()===dossier.topic&&state.directionMode){renderDirectionDetail();requestAnimationFrame(()=>{if(/^#(?:direction-paper-effects|research-card-experiment-)/.test(location.hash))revealHashTarget();});}
 });paperEffectPending.set(key,pending);
}
function paperEffectNumber(value,delta=false){return delta?Number(value.toPrecision(12)).toString():String(value);}
function paperEffectMetricText(metric,kind='quality'){
 const unit=metric.unit,delta=metric.result-metric.baseline,points=kind==='quality'&&unit==='%';
 const suffix=unit==='%'?'%':' '+unit,changeUnit=points?mapText(' 个百分点',' percentage points'):suffix;
 return metric.metric+' · '+paperEffectNumber(metric.baseline)+suffix+' → '+paperEffectNumber(metric.result)+suffix+' · Δ '+(delta>0?'+':'')+paperEffectNumber(delta,true)+changeUnit;
}
function paperEffectStatus(status){return ({reported:mapText('原文已报告','Reported'),not_reported:mapText('本实验未报告','Not reported for this experiment'),not_checked:mapText('尚未核对','Not checked'),not_applicable:mapText('不适用','Not applicable')})[status];}
function paperEffectCase(row,dossier){
 const visible=card=>!card.card_id.endsWith('__expert_brief')&&(dossier.topic!=='parameters-precision'||card.card_kind==='case'||/__audit_/.test(card.card_id));
 const primary=dossier.cards.find(card=>card.card_id===row.card_id&&visible(card));if(primary)return primary;
 const own=dossier.cards.filter(card=>visible(card)&&dossier.refs.some(ref=>ref.card_id===card.card_id&&ref.source_id===row.source_id));
 return own.find(card=>card.card_kind==='case')||own[0]||null;
}
function paperEffectCaseLink(row,dossier){
 const card=paperEffectCase(row,dossier);
 if(!card){const primaryTopic=/^([a-z_]+-[a-z_]+)__/.exec(row.card_id)?.[1];if(!state.data.compression_topics.some(topic=>topic.compression_topic_id===primaryTopic))return null;const link=element('a',mapText('查看主案例','Read primary case')),url=new URL(researchHref('literature'),location.href);url.searchParams.set('topic',primaryTopic);url.hash='research-card-'+row.card_id;link.href=url.pathname+url.search+url.hash;return link;}
 const link=element('a',card.card_kind==='case'?mapText('查看案例','Read case'):mapText('相关内容','Related content')),id='research-card-'+card.card_id;
 if(researchView()==='overview')bindResearchJump(link,id);else{const view=card.section_kind==='papers'?'literature':researchSectionView(card.section_kind==='implication'?'implications':card.section_kind),url=new URL(researchHref(view),location.href);url.hash=id;link.href=url.pathname+url.search+url.hash;link.dataset.compressionResearchView=view;}
 return link;
}
function renderPaperEffectTable(parent,dossier=researchDossier()){
 if(!dossier)return;
 if(/^#(?:direction-paper-effects|research-card-experiment-)/.test(location.hash)&&(!['overview','comparison'].includes(researchView())||new URLSearchParams(location.search).has('route')))requestAnimationFrame(()=>revealHashTarget());
 const root=element('section','','paper-effect-section');root.id='direction-paper-effects';root.dataset.readingLayer='facts';root.dataset.claimKind='author_result';root.dataset.sectionOutline='false';
 root.append(element('h3',mapText('论文效果对照：模型、配置与实验条件','Paper results: models, configurations and test conditions')),element('p',mapText('一行是一项原文实验；同一论文可有多行。Δ = 结果 − 基线；PPL 越低越好，准确率百分数之差用百分点。各行条件不同，不作跨条件排名。点击方法展开本实验条件。','Each row is one reported experiment; a paper may have several rows. Δ = result − baseline. Lower perplexity is better; changes in percentage accuracy use percentage points. Conditions differ across rows, so this is not a ranking. Select a method to inspect its conditions.'),'paper-effect-note'));parent.append(root);
 const key=dossier.revision+'__'+dossier.topic;if(['overview','comparison'].includes(researchView())&&!new URLSearchParams(location.search).has('route'))ensurePaperEffects(dossier);
 const snapshot=paperEffectReaders.get(key),error=paperEffectErrors.get(key);
 if(!snapshot){const note=element('p',error?mapText('实验对照暂不可用：','Experiment comparison unavailable: ')+error:mapText('正在读取已整理的原文实验…','Loading reviewed paper experiments…'),'paper-effect-status');note.setAttribute('role',error?'alert':'status');root.append(note);if(error)root.append(button(mapText('重试实验对照','Retry experiments'),()=>{paperEffectErrors.delete(key);renderDirectionDetail();}));return;}
 root.dataset.experimentCount=String(snapshot.rows.length);
 if(!snapshot.rows.length){root.append(element('p',mapText('本专题尚未整理规范实验对照；这不表示相关论文没有效果。现有案例与原文仍可阅读。','Structured experiments have not yet been compiled for this topic. This does not mean the papers have no results; existing cases and sources remain available.'),'paper-effect-status'));return;}
 let filters=paperEffectFilters.get(dossier.topic);if(!filters){filters={query:'',model:'',format:'',kind:'',filterPanelOpen:false,open:new Set(),hash:''};paperEffectFilters.set(dossier.topic,filters);}
 const hash=location.hash.slice(1);if(hash.startsWith('research-card-experiment-')&&hash!==filters.hash){filters.query='';filters.model='';filters.format='';filters.kind='';filters.open.add(hash.slice('research-card-experiment-'.length));filters.hash=hash;}
 const controls=element('div','','paper-effect-controls'),query=element('input');query.type='search';query.value=filters.query;query.placeholder=mapText('方法、指标、硬件或测试条件','Method, metric, hardware or test condition');
 const control=(container,text,input)=>{const label=element('label',text);label.append(input);container.append(label);};
 control(controls,mapText('检索实验','Search experiments'),query);
 const filterPanel=element('div','','paper-effect-filter-panel');filterPanel.id='paper-effect-advanced-filters';
 const filterToggle=button('',()=>{filters.filterPanelOpen=!filters.filterPanelOpen;syncFilterToggle();});
 filterToggle.className='paper-effect-filter-toggle';filterToggle.setAttribute('aria-controls',filterPanel.id);
 function syncFilterToggle(){
  const active=[filters.model,filters.format,filters.kind].filter(Boolean).length;
  filterToggle.textContent=mapText('筛选','Filters')+(active?' ('+active+')':'');
  filterToggle.setAttribute('aria-expanded',String(filters.filterPanelOpen));
  controls.dataset.filtersOpen=String(filters.filterPanelOpen);
 }
 controls.append(filterToggle,filterPanel);
 const model=element('select'),format=element('select');
 const option=(select,value,label)=>{const node=element('option',label);node.value=value;select.append(node);};
 option(model,'',mapText('全部模型','All models'));for(const name of [...new Set(snapshot.rows.map(row=>row.model))].sort())option(model,name,name);if(filters.model&&!snapshot.rows.some(row=>row.model===filters.model))filters.model='';model.value=filters.model;
 option(format,'',mapText('全部格式','All formats'));const formats=new Map();for(const row of snapshot.rows)for(const key of ['w_format','a_format','k_format','v_format'])formats.set(JSON.stringify([key,row[key]]),key[0].toUpperCase()+' · '+row[key]);for(const [value,label]of [...formats].sort((a,b)=>a[1].localeCompare(b[1])))option(format,value,label);if(filters.format&&!formats.has(filters.format))filters.format='';format.value=filters.format;
 control(filterPanel,mapText('模型','Model'),model);control(filterPanel,mapText('W / A / K / V 格式','W / A / K / V format'),format);
 const kinds={quality:mapText('质量实验','Quality'),system:mapText('系统实验','System'),kernel:mapText('内核微测','Kernel'),memory:mapText('内存实验','Memory')};
 const kind=element('select'),availableKinds=new Set(snapshot.rows.map(row=>row.experiment_kind));
 option(kind,'',mapText('全部类型','All experiment types'));
 for(const [key,label] of Object.entries(kinds))if(availableKinds.has(key))option(kind,key,label);
 if(!availableKinds.has(filters.kind))filters.kind='';
 kind.value=filters.kind;control(filterPanel,mapText('实验类型','Experiment type'),kind);
 const reset=button(mapText('清除筛选','Clear filters'),()=>{filters.query='';filters.model='';filters.format='';filters.kind='';query.value='';model.value='';format.value='';kind.value='';paint();});filterPanel.append(reset);root.append(controls);
 const count=element('p','','paper-effect-status');count.setAttribute('role','status');count.setAttribute('aria-live','polite');root.append(count);
 const wrap=element('div','','paper-effect-scroll');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label',mapText('论文效果对照表','Paper result comparison'));
 const table=element('table','','paper-effect-table'),head=element('thead'),header=element('tr'),body=element('tbody');
 table.setAttribute('role','table');head.setAttribute('role','rowgroup');body.setAttribute('role','rowgroup');header.setAttribute('role','row');
 table.append(element('caption',mapText('原文实验记录，区分未报告、未核对和不适用','Reported experiments with separate statuses for missing, unchecked and inapplicable metrics')));
 const columns=[mapText('方法','Method'),mapText('模型','Model'),mapText('具体格式','Exact formats'),mapText('质量变化','Quality'),mapText('性能','Performance'),mapText('内存','Memory'),mapText('条件与来源','Conditions and sources')];
 for(const name of columns){const th=element('th',name);th.scope='col';th.setAttribute('role','columnheader');header.append(th);}head.append(header);table.append(head,body);wrap.append(table);root.append(wrap);
 const labelCell=column=>{
  const cell=element('td');cell.setAttribute('role','cell');
  const label=element('span',columns[column],'paper-effect-cell-label');label.setAttribute('aria-hidden','true');
  cell.append(label);return cell;
 };
 const normalizeSearch=text=>text.normalize('NFKC').toLocaleLowerCase();
 const sourceTitles=new Map(dossier.sources.map(source=>[source.source_id,source.title||''])),searchTexts=new Map(snapshot.rows.map(row=>[row.experiment_id,normalizeSearch(JSON.stringify(row)+' '+sourceTitles.get(row.source_id))]));
 const metricColumns=[['quality',3],['performance',4],['memory',5]];
 const metricsCell=(row,kind,column,missing)=>{
  const td=labelCell(column),status=row[kind+'_status'];td.className='paper-effect-metric-cell';td.dataset.metricStatus=status;
  if(status!=='reported'){
   td.append(element('span',paperEffectStatus(status),'paper-effect-missing'));
   if(!missing.has(status))missing.set(status,[]);
   missing.get(status).push(columns[column]);
  }else for(const metric of row.metrics[kind]){
   const item=element('div','','paper-effect-metric');item.append(element('p',paperEffectMetricText(metric,kind)),element('small',textOf(metric,'scope')));td.append(item);
  }
  return td;
 };
 const paint=()=>{
  const tokens=normalizeSearch(filters.query).split(/[\s,、;]+/u).filter(Boolean),selected=filters.format?JSON.parse(filters.format):null;
  const rows=snapshot.rows.filter(row=>(!filters.model||row.model===filters.model)&&(!selected||row[selected[0]]===selected[1])&&(!filters.kind||row.experiment_kind===filters.kind)&&tokens.every(token=>searchTexts.get(row.experiment_id).includes(token)));
  syncFilterToggle();
  count.textContent=rows.length+mapText(' / ',' / ')+snapshot.rows.length+mapText(' 项实验 · ',' experiments · ')+new Set(rows.map(row=>row.source_id)).size+mapText(' 篇论文',' papers');body.replaceChildren();
  for(const row of rows){
   const tr=element('tr');tr.id='research-card-experiment-'+row.experiment_id;tr.dataset.paperExperiment=row.experiment_id;tr.setAttribute('role','row');
   const th=element('th');th.scope='row';th.setAttribute('role','rowheader');
   const toggle=button(row.method,()=>{filters.open.has(row.experiment_id)?filters.open.delete(row.experiment_id):filters.open.add(row.experiment_id);sync();});toggle.className='paper-effect-method';toggle.setAttribute('aria-controls','experiment-conditions-'+row.experiment_id);toggle.setAttribute('aria-label',row.method+' · '+row.model+' · '+mapText('展开或收起实验条件','Show or hide experiment conditions'));th.append(toggle,element('small',row.year+' · '+row.process_type+' · '+kinds[row.experiment_kind],'paper-effect-kind'));
   const modelCell=labelCell(1);modelCell.append(element('span',row.model));
   const representation=labelCell(2),formatList=element('div','','paper-effect-format-list');for(const [name,key]of [['W','w_format'],['A','a_format'],['K','k_format'],['V','v_format']]){const format=element('p',name+' · '+paperEffectFormatSummary(row[key]));format.title=row[key];formatList.append(format);}representation.append(formatList);
   const missing=new Map(),metrics=metricColumns.map(([kind,column])=>metricsCell(row,kind,column,missing));
   const provenance=labelCell(6);provenance.append(element('p',textOf(row,'hardware')),element('p',textOf(row,'locator'),'meta'));
   if(missing.size){
    const summary=[...missing].map(([status,labels])=>labels.join(mapText('、',', '))+' · '+paperEffectStatus(status)).join(mapText('｜',' | '));
    const note=element('p',summary,'paper-effect-mobile-status');note.setAttribute('aria-hidden','true');provenance.append(note);
   }
   const links=element('div','','paper-effect-links'),caseLink=paperEffectCaseLink(row,dossier);if(caseLink)links.append(caseLink);external(links,row.source_url,mapText('原文 ↗','Source ↗'));provenance.append(links);
   tr.append(th,modelCell,representation,...metrics,provenance);
   const detail=element('tr','','paper-effect-detail');detail.id='experiment-conditions-'+row.experiment_id;detail.setAttribute('role','row');const cell=element('td');cell.colSpan=7;cell.setAttribute('role','cell');const facts=element('dl');for(const [name,key]of [['W','w_format'],['A','a_format'],['K','k_format'],['V','v_format']])facts.append(element('dt',name+mapText(' 完整格式',' complete format')),element('dd',row[key]));for(const [key,zh,en]of [['config','具体配置','Configuration'],['baseline','对照基线','Baseline'],['dataset','数据集与任务','Dataset and task'],['hardware','硬件','Hardware'],['runtime','运行栈','Runtime'],['workload','负载','Workload'],['protocol','测量与校准协议','Measurement and calibration protocol']]){facts.append(element('dt',mapText(zh,en)),element('dd',textOf(row,key)));}cell.append(element('p',sourceTitles.get(row.source_id),'paper-effect-source-title'),facts,element('p',mapText('指定章节核对 · ','Selected sections checked · ')+row.observed_version+' · '+row.checked_at+' · '+textOf(row,'locator'),'meta'));detail.append(cell);
   const sync=()=>{const open=filters.open.has(row.experiment_id);detail.hidden=!open;toggle.setAttribute('aria-expanded',String(open));tr.classList.toggle('paper-effect-expanded',open);};tr.openPaperExperiment=()=>{filters.open.add(row.experiment_id);sync();};sync();body.append(tr,detail);
  }
  if(!rows.length){const tr=element('tr','','paper-effect-empty'),td=element('td',mapText('没有符合当前筛选的实验。可清除筛选查看本专题全部记录。','No experiments match these filters. Clear filters to view all records in this topic.'));tr.setAttribute('role','row');td.setAttribute('role','cell');td.colSpan=7;tr.append(td);body.append(tr);}
 };
 query.addEventListener('input',()=>{filters.query=query.value;paint();});model.addEventListener('change',()=>{filters.model=model.value;paint();});format.addEventListener('change',()=>{filters.format=format.value;paint();});kind.addEventListener('change',()=>{filters.kind=kind.value;paint();});paint();
}

const routeEvidenceReaders=new Map(),routeEvidencePending=new Map(),routeEvidenceErrors=new Map();
function routeEvidenceKey(){return state.revision+'__'+compressionTopicId();}
function ensureRouteEvidence(){
 const dossier=researchDossier(),key=routeEvidenceKey(),epoch=state.epoch;
 if(researchView()!=='comparison'||!dossier||routeEvidenceReaders.has(key)||routeEvidencePending.has(key)||routeEvidenceErrors.has(key))return;
 const pending=LRIRouteEvidence.load(dossier,LRITableGit).then(snapshot=>{
  if(epoch!==state.epoch||key!==routeEvidenceKey())return;
  routeEvidenceReaders.set(key,snapshot);while(routeEvidenceReaders.size>12)routeEvidenceReaders.delete(routeEvidenceReaders.keys().next().value);
  if(researchView()==='comparison')renderDirectionDetail();
 }).catch(error=>{if(epoch===state.epoch&&key===routeEvidenceKey()){routeEvidenceErrors.set(key,error.message);if(researchView()==='comparison')renderDirectionDetail();}}).finally(()=>{if(routeEvidencePending.get(key)===pending)routeEvidencePending.delete(key);});
 routeEvidencePending.set(key,pending);
}
function renderRouteEvidence(parent){
 if(researchView()!=='comparison')return;
 ensureRouteEvidence();const key=routeEvidenceKey(),snapshot=routeEvidenceReaders.get(key),error=routeEvidenceErrors.get(key);
 const root=element('section','','research-overview-section');root.id='route-evidence-comparison';root.dataset.sectionLabel=mapText('原文证据与路线取舍','Primary evidence and route decisions');
 if(!snapshot){
  root.append(element('p',error?mapText('原文比较暂不可用：','Primary comparison unavailable: ')+error:mapText('正在读取本专题的原文比较…','Loading this topic’s primary comparison…'),'meta'));
  if(error)root.append(button(mapText('重试原文比较','Retry primary comparison'),()=>{routeEvidenceErrors.delete(key);renderDirectionDetail();}));
  parent.append(root);return;
 }
 if(!snapshot.rows.length)return;
 root.dataset.routeEvidenceCount=String(snapshot.rows.length);root.dataset.readingLayer='facts';
 root.append(element('h3',mapText("01 · 技术路线与方法差异","01 · Approaches and methodological differences")));
 const wrap=element('div','','table-wrap'),table=element('table','','topic-comparison-table'),head=element('thead'),tr=element('tr');
 for(const text of [mapText('论文路线','Paper route'),mapText('权重如何表示','Weight representation'),mapText('离线准备与训练预算','Preparation and training budget'),mapText('运行时付出什么','Runtime cost')]){const th=element('th',text);th.scope='col';tr.append(th);}head.append(tr);table.append(head);
 const body=element('tbody');
 for(const row of snapshot.rows){const tr=element('tr'),th=element('th');th.scope='row';const a=element('a',textOf(row,'label'));a.href='#route-evidence-'+row.assessment_id;th.append(a);tr.append(th);for(const field of ['representation','preparation','runtime'])tr.append(element('td',textOf(row,field)));body.append(tr);}table.append(body);wrap.append(table);root.append(wrap);
 root.append(element('h3',mapText("02 · 实验条件与原文结果","02 · Test conditions and reported results")));
 const dossier=researchDossier();
 for(const row of snapshot.rows){
  const card=element('article','','research-route-reader');card.id='route-evidence-'+row.assessment_id;card.dataset.routeEvidence=row.assessment_id;card.dataset.claimKind='author_result';
  const source=dossier.sources.find(s=>s.source_id===row.source_id);
  card.append(element('h4',textOf(row,'label')),element('p',source.title,'meta'));
  const facts=element('dl','','research-route-brief');for(const [field,zh,en] of [['conditions','实验条件','Conditions'],['result','作者结果','Author result'],['boundary','可比较范围','Comparison boundary']])facts.append(element('dt',mapText(zh,en)),element('dd',textOf(row,field)));card.append(facts);
  const links=element('div','','topic-dossier-citations');external(links,row.paper_url+'#'+row.result_locator,mapText('直达原文结果表 ↗','Original results table ↗'));card.append(links);
  const figureDetail=researchBlock('route-primary-figure-'+row.assessment_id,mapText('查看原论文方法图与图解','Original method figure and explanation'));figureDetail.dataset.primaryFigure=row.route_id;
  const figure=element('figure','','diagram'),img=element('img');img.alt=textOf(row,'figure_caption');img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';
  img.src=row.figure_url; // Browser-native lazy loading; the figure remains directly readable.
  img.addEventListener('error',()=>{img.hidden=true;figure.append(element('p',mapText('原图暂未加载，可用下方链接查看原文。','The figure is unavailable; use the primary-source link below.'),'meta'));},{once:true});
  figure.append(img,element('figcaption',textOf(row,'figure_caption')));figureDetail.append(figure);external(figureDetail,row.paper_url+'#'+row.figure_locator,mapText('直达原论文图 ↗','Original figure in the paper ↗'));card.append(figureDetail,element('p',mapText('正文与图表核对 · ','Sections and figures reviewed · ')+row.observed_version+' · '+row.reviewed_at,'meta'));root.append(card);
 }
 const decisions=element('section','','research-overview-section');decisions.dataset.readingLayer='analysis';decisions.append(element('h3',mapText("03 · 昇腾适配与研究建议","03 · Ascend adaptation and research suggestions")));
 decisions.append(element('p',mapText("以下建议结合目标业务选择可复现的方法。GPU 实验提供参考，昇腾收益需在目标设备上确认。","The suggestions below identify methods to reproduce for the target workload. GPU results provide context; Ascend gains require target-device measurements."),'reader-note'));
 for(const row of snapshot.rows){const card=element('article','','research-overview-card');card.dataset.claimKind='research_analysis';card.append(element('h4',textOf(row,'label')),element('p',textOf(row,'decision')));const probe=researchBlock('route-probe-'+row.assessment_id,mapText("建议验证的技术问题","Technical questions to validate"));probe.append(element('p',textOf(row,'probe')));card.append(probe);decisions.append(card);}const supplement=researchBlock('route-evidence-supplement',mapText("其他路线与比较条件","Other approaches and comparison conditions"));root.append(supplement);parent.append(root);return {supplement,decisions};
}

const topicIndustryReaders=new Map(),topicIndustryPending=new Map(),topicIndustryErrors=new Map();
function ensureTopicIndustryResearch(){
 const revision=state.revision,epoch=state.epoch;
 if(!['industry','overview'].includes(researchView())||!revision||topicIndustryReaders.has(revision)||topicIndustryPending.has(revision)||topicIndustryErrors.has(revision))return;
 const pending=(async()=>{
  const reader=await LRIIndustryUpdates.loadReader(revision);
  if(epoch!==state.epoch||revision!==state.revision)return;
  topicIndustryReaders.set(revision,reader);
  while(topicIndustryReaders.size>2)topicIndustryReaders.delete(topicIndustryReaders.keys().next().value);
  if(['industry','overview'].includes(researchView()))renderDirectionDetail();
 })().catch(error=>{if(epoch===state.epoch&&revision===state.revision){topicIndustryErrors.set(revision,error.message);if(['industry','overview'].includes(researchView()))renderDirectionDetail();}}).finally(()=>{if(topicIndustryPending.get(revision)===pending)topicIndustryPending.delete(revision);});
 topicIndustryPending.set(revision,pending);
}
function renderTopicIndustry(parent){
 const dossier=researchDossier(),frame=dossier?.frames?.[0];
 const premise=element('section','','research-route-block');
 premise.append(element('h3',mapText("01 · 工程问题与实现条件","01 · Engineering problem and implementation conditions")));
 if(frame&&compressionTopicId()!=='parameters-precision')premise.append(element('p',textOf(frame,'challenge')));
 premise.append(element('p',mapText("这里整理与本专题直接相关的工具和算子，以及部署所需的软件配套，并说明它们对技术选型的影响。","This section covers tools and operators directly relevant to the topic, deployment dependencies and their implications for technical choices."),'reader-note'));parent.append(premise);
 ensureTopicIndustryResearch();
 const reader=topicIndustryReaders.get(state.revision),error=topicIndustryErrors.get(state.revision);
 if(!reader){parent.append(element('p',error?mapText('产业资料暂不可用：','Industry references unavailable: ')+error:mapText('正在读取此专题已核查的实现与适用条件…','Loading reviewed implementations and conditions…'),'meta'));if(error)parent.append(button(mapText('重试产业资料','Retry industry references'),()=>{topicIndustryErrors.delete(state.revision);renderDirectionDetail();}));return;}
 const {snapshot,directory}=reader,entries=LRIIndustryUpdates.forTopic(snapshot,compressionTopicId());
 const weightTopic=compressionTopicId()==='parameters-precision';
 const direct=entries.filter(row=>row.link.relation_kind==='compression_direct'&&(!weightTopic||row.source.source_id==='source-msmodelslim-algorithms')),adjacent=weightTopic?[]:entries.filter(row=>row.link.relation_kind==='deployment_adjacent');
 const facts=element('section');facts.append(element('h3',mapText('02 · 直接相关的实现与能力','02 · Directly relevant implementations and capabilities')));
 if(!direct.length)facts.append(element('p',mapText("已审阅资料中尚未找到该路线的直接实现，现阶段仍需补充具体模型与算子支持依据。","Reviewed material has not yet established a direct implementation. Model and operator support still need to be documented."),'direction-gap'));
 const kindText={stable:['正式版','Stable release'],candidate:['候选 / 内测版','Candidate / internal test'],project_progress:['项目记录','Project log'],main_change:['主干变更','Main-branch change'],version_documentation:['官方文档','Official documentation']};
 const renderEntry=(host,entry)=>{
  const {assessment,update,source}=entry,card=element('article','','research-route-reader');card.dataset.industryAssessment=assessment.link_id;card.dataset.industryRelation=assessment.relation_kind;
  const family=directory.source_families.find(row=>row.family_id===update.family_id);
  const meta=element('p',title(family)+' · '+mapText(...kindText[update.release_kind])+' · '+update.version_label,'topic-dossier-type');card.append(meta);
  const heading=element('h4'),a=element('a',title(assessment));a.href=source.canonical_url;a.target='_blank';a.rel='noopener noreferrer';heading.append(a);card.append(heading);
  const brief=element('dl','','research-route-brief');
  for(const [zh,en,field] of [['原文事实','Primary fact','fact_focus'],['与本专题的关系','Relevance to this topic','relevance'],['对昇腾落地的影响（分析）','Ascend deployment impact (analysis)','impact']])brief.append(element('dt',mapText(zh,en)),element('dd',textOf(assessment,field)));
  card.append(brief,element('p',mapText('证据边界：','Evidence boundary: ')+textOf(assessment,'boundary'),'reader-note'));
  const stamp=element('p',mapText('核查：','Reviewed: ')+assessment.reviewed_at,'meta');
  const original=element('a',mapText('官方原文 ↗','Official source ↗'));original.href=source.canonical_url;original.target='_blank';original.rel='noopener noreferrer';stamp.append(document.createTextNode(' · '),original);card.append(stamp);
  const detail=researchBlock('research-industry-review:'+assessment.link_id,mapText('适用条件与原文定位','Conditions and source locator'));
  for(const [zh,en,value] of [['原文位置','Source locator',assessment.source_locator],['适用范围','Applicability',textOf(update,'scope')],['运行依赖','Runtime dependencies',textOf(update,'dependencies')],['针对本条的检查建议','Suggested check',textOf(assessment,'check')]]){const row=element('p');row.append(element('strong',mapText(zh,en)+'：'),document.createTextNode(value));detail.append(row);}card.append(detail);host.append(card);
 };
 direct.forEach(entry=>renderEntry(facts,entry));parent.append(facts);
 if(adjacent.length){
  const supporting=element('section');supporting.append(element('h3',mapText('03 · 部署配套与兼容性','03 · Deployment prerequisites and compatibility')));
  supporting.append(element('p',mapText("版本兼容与接口要求决定方案能否接入运行；模型质量和性能需另行测试。","Version compatibility and interface requirements determine whether integration is possible; model quality and performance require separate testing."),'reader-note'));
  const detail=researchBlock('research-industry-adjacent:'+compressionTopicId(),mapText('查看部署配套','View deployment prerequisites')+' · '+adjacent.length);
  adjacent.forEach(entry=>renderEntry(detail,entry));supporting.append(detail);parent.append(supporting);
 }
 const next=element('section');next.append(element('h3',mapText("04 · 实现条件对选型的影响","04 · How implementation conditions affect selection")));
 next.append(element('p',mapText("选择学术方案时，需要将数据表示与目标平台的模型、算子支持对应起来，并评估质量和执行成本。上述适配建议尚待本地验证。","Match each research approach's representation to model and operator support on the target platform, then assess quality and execution cost. The adaptation suggestions above await local validation."),'reader-note'));
 const link=element('a',mapText('继续：学术路线与原理 →','Continue: academic routes and principles →'),'science-route-link');link.href=researchHref('mechanism');link.dataset.compressionResearchView='mechanism';next.append(link);parent.append(next);
}

function compactResearchCitations(parent){
 const entries=[...parent.querySelectorAll('.topic-report-sources > li')],references=new Map();
 const appearance=new Map();for(const a of parent.querySelectorAll('.topic-dossier-citations a[href]')){const key=new URL(a.href,location.href).href;if(!appearance.has(key))appearance.set(key,appearance.size);}
 entries.sort((a,b)=>(appearance.get(new URL(a.querySelector('a').href,location.href).href)??9999)-(appearance.get(new URL(b.querySelector('a').href,location.href).href)??9999));
 for(const entry of entries)entry.parentElement.append(entry);
 entries.forEach((li,i)=>{const a=li.querySelector('a[href]');if(!a)return;const key=new URL(a.href,location.href).href;li.id='research-reference-'+(i+1);li.tabIndex=-1;references.set(key,{number:i+1,id:li.id,title:a.textContent,entry:li});});
 let count=0;
 for(const group of parent.querySelectorAll('.topic-dossier-citations')){
  const sup=element('sup','','research-citation');sup.setAttribute('aria-label',mapText('参考文献','References'));
  for(const old of group.querySelectorAll('a[href]')){
   const ref=references.get(new URL(old.href,location.href).href);if(!ref)continue;
   const a=element('a','['+ref.number+']','research-citation-link');a.href='#'+ref.id;a.dataset.researchCitation='true';a.id='research-cite-'+(++count);
   a.title=old.title||ref.title;a.setAttribute('aria-label',mapText('参考文献 '+ref.number+'：','Reference '+ref.number+': ')+ref.title);sup.append(a);
   if(!ref.entry.querySelector('.research-citation-return')){const back=element('a',mapText('返回引用处 ↑','Back to citation ↑'),'research-citation-return');back.href='#'+a.id;back.dataset.researchCitation='true';ref.entry.append(document.createTextNode(' '),back);}
  }
  if(!sup.childElementCount)continue;
  const block=group.parentElement,note=block.querySelector(':scope > p.meta'),previous=group.previousElementSibling;
  const target=block.matches?.('.quant-route-card')?block.querySelector('.quant-route-result p'):(note||(previous?.tagName==='P'?previous:null));
  if(target){target.append(document.createTextNode(' '),sup);group.remove();}else group.replaceWith(sup);
 }
}

function weightTopicCitations(parent,cardIds){
 const dossier=researchDossier(),links=element('div','','topic-dossier-citations'),seen=new Set();
 for(const ref of dossier.refs.filter(r=>cardIds.includes(r.card_id))){
  const source=dossier.sources.find(s=>s.source_id===ref.source_id);if(!source||seen.has(source.source_id))continue;seen.add(source.source_id);
  const a=element('a',source.title);a.href=safeUrl(source.canonical_url);a.title=source.title+' · '+textOf(ref,'locator')+' · '+(ref.observed_version==='current_abstract'?mapText('摘要记录','Abstract record'):ref.observed_version)+' · '+ref.checked_at;links.append(a);
 }if(links.childElementCount)parent.append(links);
}
function configureWeightCase(card,label,initiallyOpen=false){
 card.classList.add('quant-case-disclosure');card.setAttribute('name','weight-quantization-cases');
 card.dataset.disclosureKey='weight-case:'+card.dataset.researchCard;
 const summary=element('summary');summary.append(element('h4',label));card.append(summary);
 card.open=initiallyOpen||state.disclosureOpen.get(card.dataset.disclosureKey)===true;
 let activated=false;summary.addEventListener('click',()=>{activated=true;});
 card.addEventListener('toggle',()=>{const align=activated;activated=false;if(card.open){openResearchTarget(card);if(align)requestAnimationFrame(()=>card.scrollIntoView({block:'start'}));}});
}
function weightTopicCards(parent,ids,headingTag='h4'){
 const dossier=researchDossier();
 for(const id of ids){
  const row=dossier.cards.find(c=>c.card_id===id);if(!row)continue;
  const paperCase=row.card_kind==='case'&&row.section_kind==='papers',card=element(paperCase?'details':'article','','quant-article-card');card.id='research-card-'+id;card.dataset.researchCard=id;card.dataset.claimKind=row.claim_kind;
 if(paperCase)configureWeightCase(card,title(row));
 if(row.card_kind==='case')expertCardTools(card,row,dossier);
 if(!paperCase&&!['parameters-precision__principles_brief','parameters-precision__insight_scope'].includes(id))card.append(element(headingTag,title(row)));
 if(headingTag==='h5')card.dataset.contentHeading='h6';
 if(['parameters-precision__hardware_nvidia','parameters-precision__hardware_ascend'].includes(id)){
  const lines=textOf(row,'body').split('\n'),rows=lines.filter(line=>line.includes('\t')).map(line=>line.split('\t'));
  const wrap=element('div','','weight-progress-scroll');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label',title(row));
  const table=element('table','','weight-progress-table chip-format-table');table.append(element('caption',id.endsWith('nvidia')?mapText('单 GPU 稠密 Tensor Core 理论峰值；每种格式一个数值，不含结构化稀疏折算','One-GPU dense Tensor Core theoretical peaks; one value per format, excluding sparse-equivalent throughput'):mapText('310P、910B：所列板卡官网峰值；950：所列配置的单芯片 Cube 峰值','310P and 910B: specified card peaks; 950: single-chip Cube peaks for the listed configuration')));
  const head=element('thead'),hr=element('tr');for(const label of rows[0]){const th=element('th',label);th.setAttribute('scope','col');hr.append(th);}head.append(hr);table.append(head);
  const body=element('tbody');for(const cells of rows.slice(1)){const tr=element('tr');for(const [i,value]of cells.entries()){const cell=element(i===0?'th':'td');if(i===0)cell.setAttribute('scope','row');for(const part of value.split(state.locale==='en'?'; ':'；'))cell.append(element('p',part));tr.append(cell);}body.append(tr);}table.append(body);wrap.append(table);card.append(wrap);
 }else appendWeightStructuredText(card,textOf(row,'body'));weightTopicCitations(card,[id]);renderTopicSourceStrip(card,row,dossier);parent.append(card);
 }
}
function weightTopicRoutes(parent){
 const dossier=researchDossier(),selected=new URLSearchParams(location.search).get('route'),all=dossier.routes.slice().sort((a,b)=>a.position-b.position);
 if(selected&&!all.some(r=>r.route_id===selected)){parent.append(element('p',mapText('该路线不属于当前专题。','This route is outside the current topic.'),'direction-gap'));return;}
 if(selected){const a=element('a',mapText('← 本专题全部路线','← All routes'));a.href=researchHref('overview','routes');parent.append(a);}
 for(const route of all.filter(r=>!selected||r.route_id===selected)){
  const card=element('details','','quant-route-card');card.id='research-card-'+route.supporting_card_id;card.dataset.researchRoute=route.route_id;card.dataset.researchCard=route.supporting_card_id;
  configureWeightCase(card,title(route),Boolean(selected));
  const routeAnchor=element('span','','research-route-anchor');routeAnchor.id='weight-route-'+route.route_id;card.append(routeAnchor);
  const paragraph=(zh,en,text,cls='')=>{const block=element('section','','weight-explanation-part '+cls);block.append(element('h5',mapText(zh,en)),element('p',text,'weight-explanation-text'));card.append(block);};
  paragraph('针对的挑战','Challenge',textOf(route,'problem'));
  paragraph('核心方法','Mechanism',textOf(route,'principle'));
  card.append(element('h5',mapText('方法步骤','Method steps'),'weight-steps-heading'));const steps=element('ol','','quant-route-steps');for(let i=1;i<=3;i++)steps.append(element('li',textOf(route,'step_'+i)));card.append(steps);
  const result=dossier.cards.find(c=>c.card_id===route.supporting_card_id);
  if(result){card.dataset.claimKind=result.claim_kind;const box=element('div','','quant-route-result');box.dataset.claimKind=result.claim_kind;expertCardTools(box,result,dossier);box.append(element('h5',mapText('原文证据','Primary-source evidence'),'weight-steps-heading'));appendWeightStructuredText(box,textOf(result,'body'));card.append(box);}
  paragraph('研究启示','Research implication',textOf(route,'tradeoff'),'quant-route-implication');
  weightTopicCitations(card,[route.supporting_card_id]);parent.append(card);
 }
}
function weightAdditionalCaseIds(dossier){
 const represented=new Set(dossier.routes.map(route=>route.supporting_card_id));
 return dossier.cards.filter(card=>card.section_kind==='papers'&&card.card_kind==='case'&&!represented.has(card.card_id)).sort((a,b)=>a.position-b.position||a.card_id.localeCompare(b.card_id)).map(card=>card.card_id);
}

function compressionFoundationHref(method=''){
 const anchors={precision:'quantization',selection:'pruning-sparsity',distillation:'distillation',factorization:'low-rank'};
 const u=new URL('foundations.html',location.href);
 for(const [key,value]of [['month',state.period],['scope',state.scope]])if(value)u.searchParams.set(key,value);
 if(topicPage())u.searchParams.set('return_topic',compressionTopicId());
 if(anchors[method])u.hash=anchors[method];
 return u.pathname+u.search+u.hash;
}
function renderFoundationLink(parent,method=''){
 const note=element('aside','','compression-foundation-link');
 note.append(element('p',mapText('量化、剪枝与稀疏、蒸馏、低秩分解的共同原理，集中在“压缩基础”中阅读。','Read the shared principles of quantization, pruning and sparsity, distillation and low-rank factorization in Compression foundations.')));
 const link=element('a',mapText('阅读压缩基础 →','Read compression foundations →'));link.href=compressionFoundationHref(method);note.append(link);parent.append(note);
}

function renderEditorialTakeaway(hero){
 const row=topicSectionRow('implication');if(!row)return;
 const sentence=textOf(row,'body').split(state.locale==='en'?/(?<=\.)\s/:/。/)[0];
 if(sentence)hero.append(element('p',sentence+(state.locale==='en'?'':'。'),'topic-takeaway'));
}
function renderWeightProgress(parent,dossier){
 const cards=dossier.cards.filter(c=>c.card_id.startsWith('parameters-precision__progress_')).sort((a,b)=>a.position-b.position);if(!cards.length)return;
 const section=element('section','','quant-reader-section weight-progress');section.id='direction-precision-progress';section.dataset.sectionOutline='false';
 section.append(element('h3',mapText('量化进展：按位宽与具体数值格式区分','Quantization progress by bit width and numerical format')));
 section.append(element('p',mapText('位宽用于检索，技术主线是误差控制、表示设计与执行协同。先理解各路线新增了什么能力，再按变化的应用需求选择。','Use bit width for retrieval; organize research by error control, representation and execution. Understand new capabilities before selecting them for changing applications.'),'topic-takeaway'));
 section.append(element('p',mapText('经典方法与近期进展按格式排列。各条来源分别保留核对日期与版本，月内修订注明修订日。','Foundational and recent evidence is organized by format. Each source retains its own review date and version. Revisions carry their original dates.'),'meta'));
 const wrap=element('div','','weight-progress-scroll');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label',mapText('量化进展对照表，可横向滚动','Quantization progress table; scroll horizontally'));
 const table=element('table','','weight-progress-table'),caption=element('caption',mapText('按权重位宽与数值格式比较；W 表示权重，A 表示激活。','Comparison by weight precision and numerical format; W means weights and A means activations.'));table.append(caption);
 const head=element('thead'),hr=element('tr');for(const label of [mapText('位宽 / 数值格式','Bits / format'),mapText('格式与配置','Representation'),mapText('学术进展 · 经典与近期','Research · Foundational and recent'),mapText('产业应用','Deployment'),mapText('效果与边界','Evidence and limits'),mapText('技术判断与适用条件','Interpretation and applicability')]){const th=element('th',label);th.scope='col';hr.append(th);}head.append(hr);table.append(head);
 const body=element('tbody');for(const card of cards){const tr=element('tr');tr.id='research-card-'+card.card_id;tr.dataset.researchCard=card.card_id;const th=element('th',title(card));th.scope='row';tr.append(th);const fields=textOf(card,'body').split('\n').filter(Boolean);for(const index of [0,2,1,3,4]){const text=fields[index],td=element('td'),value=text.replace(/^[^：:]+[：:]\s*/,'');if([2,4].includes(index)&&value.includes(' ⟂ ')){td.className=index===2?'weight-academic-cell':'weight-action-cell';for(const [part,chunk]of value.split(' ⟂ ').entries()){const split=chunk.indexOf('｜'),block=element('div','','weight-academic-era');if(index===2)block.dataset.academicEra=part===0?'classic':'recent';else block.dataset.experimentStep=String(part+1);block.append(element('strong',split<0?'':chunk.slice(0,split)),element('p',split<0?chunk:chunk.slice(split+1)));td.append(block);}}else td.append(element('p',value));tr.append(td);}weightTopicCitations(tr.lastElementChild,[card.card_id]);body.append(tr);}table.append(body);wrap.append(table);section.append(wrap);
 section.append(element('p',mapText('容量口径：若全部权重由16位改为8/4/2位，纯载荷理论分别减少50%/75%/87.5%；总内存还包含尺度、未量化层、激活、KV Cache和工作区。验证时分别报告TTFT、TPOT、吞吐及逐任务质量，并明确“1%”采用相对变化还是百分点。','Capacity: changing every weight from 16 bits to 8/4/2 bits theoretically reduces the raw payload by 50%/75%/87.5%. Total memory also includes scales, unquantized layers, activations, KV cache and workspace. Report TTFT, TPOT, throughput and task quality separately, defining relative percent versus percentage points.'),'reader-note'));parent.append(section);
}
let weightExpertSearchQuery='';
function renderWeightExpertEntry(host,parent,dossier){
 renderExpertTopicEntry(host,state.data.compression_topics.find(t=>t.compression_topic_id===compressionTopicId()),dossier);
 const tools=element('section','','expert-retrieval');tools.append(element('h3',mapText('按技术或问题直接查找','Find a technique or technical problem')));
 const label=element('label',mapText('查找论文、方法、格式或能力','Search papers, methods, formats or capabilities'));label.htmlFor='weight-expert-search';
 const input=element('input');input.type='search';input.id='weight-expert-search';input.value=weightExpertSearchQuery;input.placeholder=mapText('例如：GPTQ、码本、低秩、FP8、解码','For example: GPTQ, codebook, low-rank, FP8');
 const results=element('div','','expert-search-results');results.setAttribute('aria-live','polite');
 const shortcuts=element('nav','','expert-capability-links');shortcuts.setAttribute('aria-label',mapText('按能力检索','Retrieve by capability'));
 for(const thread of weightResearchThreads(dossier)){const a=element('a',thread.title);bindResearchJump(a,'weight-thread-'+thread.key);shortcuts.append(a);}
 const evidence=element('a',mapText('证据对照与缺口','Evidence comparisons and gaps'));evidence.href='#direction-evidence-audit';shortcuts.append(evidence);
 const refreshSearch=()=>{weightExpertSearchQuery=input.value;results.replaceChildren();const q=input.value.trim().toLocaleLowerCase();if(!q)return;const direct=new Map([...parent.querySelectorAll('[data-research-card]')].map(n=>[n.dataset.researchCard,n]));const matches=[];
  for(const c of dossier.cards){if(!(title(c)+' '+textOf(c,'body')).toLocaleLowerCase().includes(q))continue;let node=direct.get(c.card_id);if(!node){const route=dossier.routes.find(r=>r.supporting_card_id===c.card_id);if(route)node=parent.querySelector('#weight-route-'+route.route_id);}if(node)matches.push({c,node});}
  results.append(element('p',matches.length?mapText('找到 ','Found ')+matches.length+mapText('项，显示前12项。',' results; showing up to 12.'):mapText('当前已展示资料中未找到匹配项；不代表该技术不存在。','No match in displayed material; this does not imply the technique does not exist.'),'meta'));
  const list=element('ul');for(const {c,node}of matches.slice(0,12)){const li=element('li'),a=element('a',title(c));bindResearchJump(a,node.id);li.append(a);list.append(li);}results.append(list);
 };input.addEventListener('input',refreshSearch);tools.append(label,input,shortcuts,results);host.append(tools);requestAnimationFrame(()=>{if(tools.isConnected)refreshSearch();});
 // Detailed updates live with technical progress, keeping the brief concise.
}
function renderWeightResearchBackground(host,sub){
 const overview=sub(host,'background-overview','为什么研究权重量化','Why study weight quantization');renderResearchFraming(overview,'why');
 const value=sub(host,'value','量化收益：理论容量与实际性能','Theoretical capacity and measured performance');renderResearchFraming(value,'value');
 const hardware=sub(host,'hardware-formats','芯片支持格式与算力','Chip formats and compute');weightTopicCards(hardware,['parameters-precision__hardware_nvidia','parameters-precision__hardware_ascend']);
}
function renderWeightRelatedTopics(host){
 const related=element('nav','','quantization-related-topics');related.setAttribute('aria-label',mapText('联合量化与缓存专题','Related joint-quantization and cache topics'));related.append(scientificLink('activations','precision',mapText('权重—激活联合量化 →','Joint W/A quantization →')),scientificLink('kv_cache','precision',mapText('KV Cache 量化 →','KV Cache quantization →')));host.append(related);
}
function weightResearchThreads(dossier){
 const challenges=textOf(dossier.frames[0],'challenge').split(/\n+/).filter(Boolean);
 return ['representation','quality','execution'].map((key,i)=>{
  const text=challenges[i]||'',match=/^([^：:]+)[：:]\s*(.*)$/.exec(text);
  return {key,number:String(i+1).padStart(2,'0'),title:match?match[1]:text,problem:match?match[2]:'',cards:dossier.cards.filter(card=>card.card_id.startsWith('parameters-precision__landscape_')&&card.challenge_group===key).sort((a,b)=>a.position-b.position)};
 });
}
function bindWeightThreadJump(link,id,view){
 if(researchView()==='overview')bindResearchJump(link,id);
 else{const target=new URL(researchHref(view),location.href);target.hash=id;link.href=target.pathname+target.search+target.hash;link.dataset.compressionResearchView=view;}
}
function renderWeightChallenges(host,dossier){
 const frame=dossier.frames[0];
 host.append(element('p',textOf(frame,'technical_summary'),'weight-technical-thesis'));
 const grid=element('div','','quant-challenge-grid weight-thread-map');
 for(const thread of weightResearchThreads(dossier)){
  const box=element('article');box.id='weight-challenge-'+thread.key;box.dataset.challengeGroup=thread.key;
  box.append(element('span',thread.number,'quant-challenge-number'),element('h4',thread.title),element('p',thread.problem));
  const links=element('nav','','weight-thread-links');links.setAttribute('aria-label',thread.title+mapText('对应的技术路线',' approaches'));
  for(const card of thread.cards){const link=element('a',title(card).split(/[：:]/)[0]+' →');bindWeightThreadJump(link,'research-card-'+card.card_id,'mechanism');links.append(link);}
  box.append(links);grid.append(box);
 }
 host.append(grid);
 const cost=element('aside','','weight-common-cost');cost.id='weight-comparison-basis';
 cost.append(element('h4',mapText('共同比较条件：质量与完整成本','Shared comparison conditions: quality and complete cost')));
 appendResearchText(cost,textOf(frame,'comparison_basis'));host.append(cost);
 weightTopicCitations(host,[frame.supporting_card_id]);
}
function renderWeightRouteLandscape(host,dossier){
 host.append(element('p',mapText('七条技术路线按主要贡献归入下面三个问题。方法可以跨组组合；论文细节在后面的“代表案例”中按需展开。','Seven approaches are grouped by their main contribution to three problems. Methods can combine across groups; expand the representative cases below for paper details.'),'meta'));
 for(const thread of weightResearchThreads(dossier)){
  const group=element('section','','weight-route-thread');group.id='weight-thread-'+thread.key;group.dataset.challengeGroup=thread.key;
  const header=element('header'),back=element('a',mapText('对应挑战 ','Challenge ')+thread.number+' ↑');bindWeightThreadJump(back,'weight-challenge-'+thread.key,'background');
  header.append(element('h4',thread.number+' · '+thread.title),back);group.append(header);
  weightTopicCards(group,thread.cards.map(card=>card.card_id),'h5');host.append(group);
 }
}
function dossierSourceCheck(dossier){
 const date=dossier?.refs.map(row=>row.checked_at).filter(value=>/^\d{4}-\d{2}-\d{2}$/.test(value)).sort().at(-1);
 return date?mapText('常设资料最近核对 ', 'Latest standing reference check ')+date:mapText('常设资料 · 核对日期见各条来源','Standing references · Check dates are listed with each source');
}
// Load the earlier edition only when the reader opens a comparison. An earlier
// paper in the same topic is not necessarily the same work or the same version.
async function linkEarlierEvidence(link,d,c){
 const scope=d.candidate_audit.previous_scope;
 try{
  const {edition,papers}=await readTopicMonth(c.topic,state.revision,d.period_id,scope);
  if(edition?.scope_id!==scope||edition.period_id!==d.period_id)return;
  const match=papers.some(({event})=>event.source_revision===c.source+c.version&&event.observed_version===c.version);
  if(!match)return;
  link.href=reviewTopicHref(d,c,scope);
  link.textContent=mapText('旧版同篇记录','Earlier review of this paper');
 }catch(_){/* The general edition link remains usable when its topic index is unavailable. */}
}
function reviewTopicHref(d,c,scope=d.scope_id){
 return 'topic.html?'+new URLSearchParams({month:d.period_id,scope,topic:c.topic,paper:c.source})+'#topic-monthly-review';
}
function renderRevisionReader(block,d,cases,report,addLink){
 if(!cases.length)return;
 const labels={'修正':'Revised','收窄':'Narrowed','补充':'Extended'};
 const types=[...new Set(cases.map(c=>c.status))];
 const params=new URLSearchParams(location.search);
 const direct=(!params.has('scope')||params.get('scope')===d.scope_id)&&(!params.has('month')||params.get('month')===d.period_id)
  &&cases.find(c=>c.key===params.get('caseKey'));
 const bar=element('div','','revision-filters'),list=element('div','','revision-list');
 bar.setAttribute('role','group');bar.setAttribute('aria-label',mapText('按判断变化筛选','Filter by change in assessment'));
 const controls=new Map(),rows=[];
 function select(type){
  for(const [status,button] of controls)button.setAttribute('aria-pressed',String(type===status));
  for(const [c,card] of rows){
   card.hidden=c.status!==type;
   if(card.hidden)card.open=false;
  }
 }
 for(const type of types){
  const count=cases.filter(c=>c.status===type).length;
  const b=element('button',mapText(type,labels[type]||type)+' '+count);
  b.type='button';b.addEventListener('click',()=>select(type));controls.set(type,b);bar.append(b);
 }
 for(const c of cases){
  const card=element('details'),head=element('summary'),body=element('div','','revision-content');
  const en=d.recheck.focus.find(h=>h.paper===c.source)?.en;
  card.dataset.caseKey=c.key;
  head.append(element('b',c.name),element('span',mapText(c.title,en||c.name)));
  const notes=element('dl');
  for(const [title,english,key] of [['原有判断','Earlier view','before'],['实验条件','Test conditions','setting'],['复核结论','Updated assessment','verdict'],['什么会改变判断','What would change it','challenge']]){
   const detail=element('dd',c[key]);detail.lang='zh-CN';
   notes.append(element('dt',mapText(title,english)),detail);
  }
  if(state.locale==='en')body.append(element('small','Detailed review in Chinese'));
  body.append(notes);
  const actions=element('div','','review-actions');
  addLink(actions,mapText('实验对照图','See chart'),report+'#'+encodeURIComponent(c.key));
  addLink(actions,mapText('专题详解','Topic'),reviewTopicHref(d,c));
  const pdf=addLink(actions,mapText('论文原文 · 第 '+c.page+' 页 ↗','Paper · p. '+c.page+' ↗'),'https://arxiv.org/pdf/'+c.source+c.version+'#page='+c.page);
  pdf.target='_blank';pdf.rel='noopener noreferrer';
  const prev=d.candidate_audit.previous_scope;
  const prior=prev&&addLink(actions,mapText('旧版月报','Earlier edition'),'index.html?'+new URLSearchParams({month:d.period_id,scope:prev})+'#view-home');
  const share=addLink(actions,mapText('本条链接','Permalink'),'index.html?'+new URLSearchParams({month:d.period_id,scope:d.scope_id,caseKey:c.key})+'#view-home');
  if(globalThis.navigator?.clipboard?.writeText){
   share.textContent=mapText('复制本条链接','Copy link');
   share.addEventListener('click',async event=>{
    if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||event.button)return;
    event.preventDefault();
    try{await navigator.clipboard.writeText(share.href);share.textContent=mapText('链接已复制','Link copied');}
    catch(_){share.textContent=mapText('右键或长按复制链接','Use the context menu to copy');}
   });
  }
  body.append(actions);card.append(head,body);rows.push([c,card]);list.append(card);
  let checked=false;
  card.addEventListener('toggle',()=>{
   if(!card.open||card.hidden)return;
   for(const [,other] of rows)if(other!==card)other.open=false;
   if(prior&&!checked){checked=true;linkEarlierEvidence(prior,d,c);}
  });
  if(c===direct){
   card.open=true;
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(card.isConnected&&card.open&&!card.hidden&&!card.closest('[hidden]')&&new URLSearchParams(location.search).get('caseKey')===c.key)
     card.scrollIntoView({block:'start'});
   }));
  }
 }
 select(direct?.status||types[0]);
 block.append(bar,list);
}
function reviewSupplement(parent,d,topicId,base){
 const r=d.recheck;
 const features=topicId?d.public_issue?.articles?.filter(a=>a.topic===topicId)||[]:[];
 if(!r&&!features.length)return;
 const requested=new URLSearchParams(location.search).get('paper');
 const cases=r?.cases.filter(c=>!topicId||c.topic===topicId||c.related.includes(topicId))||[];
 const focus=r?.focus.filter(h=>!topicId||h.topic===topicId)||[];
 if(topicId&&requested)focus.sort((a,b)=>Number(b.paper===requested)-Number(a.paper===requested));
 if(topicId&&!focus.length&&!cases.length&&!features.length)return;
 const block=element('section','','review-shift');
 block.dataset.sectionOutline='false';
 const version=globalThis.CCNReaderRelease?.assetQuery||'';
 const report=base+'-report.html'+version;
 const addLink=(node,label,url,download=false)=>{
  const a=element('a',label);a.href=url;
  if(download)a.download=d.period_id+'-compression.html';
  node.append(a);return a;
 };
 const nav=element('div','','review-actions');
 const kicker=element('div','','review-kicker');
 kicker.append(element('b',topicId?mapText('本专题增补','Topic supplement'):mapText('判断复核','Evidence review')),element('span',r?.date||d.cutoff));
 block.append(kicker);
 let host=block;
 if(!topicId){
  block.append(element('h3',mapText('哪些结论会随测试条件改变？','Which conclusions depend on the test conditions?')));
  renderRevisionReader(block,d,cases,report,addLink);
  addLink(nav,mapText('逐图查看 '+cases.length+' 项判断 →','Explore '+cases.length+' charts (Chinese) →'),report);
  addLink(nav,mapText('下载离线汇报版 ↓','Offline report (Chinese) ↓'),report,true);
  if(d.candidate_audit.previous_scope)addLink(nav,mapText('查看旧版月报','Earlier edition'),'index.html?'+new URLSearchParams({month:d.period_id,scope:d.candidate_audit.previous_scope})+'#view-home');
  block.append(nav);
  const trail=element('details','','review-trail');
  trail.append(element('summary',mapText('复核精选 · '+focus.length+' 篇论文与专题','Read '+focus.length+' follow-up reviews by topic')));
  block.append(trail);
  host=trail;
 }else{
  for(const a of features)addLink(nav,mapText('月刊精读 · '+a.title,'Monthly feature (Chinese) · '+a.name),base+'-issue.html'+version+'#'+encodeURIComponent(a.id));
  for(const c of cases)addLink(nav,mapText(c.title,c.name)+' ↗',report+'#'+c.key);
  if(features.length||cases.length)block.append(nav);
 }
 const list=element('div','','review-findings');
 if(!topicId){
  const old=focus.filter(h=>h.existing).length;
  list.append(element('p',mapText('新选 '+(focus.length-old)+' 篇，另有 '+old+' 篇补齐了先前摘录的实验条件。点击论文查看数据和适用范围。',(focus.length-old)+' new selections and '+old+' expanded earlier selections. Detailed notes in Chinese.'),'meta'));
 }
 for(const item of focus){
  const card=element('details');
  if(item.paper===requested&&topicId)card.open=true;
  const title=element('summary');title.append(element('b',(item.existing?mapText('补证 · ','Expanded · '):'')+item.name+' · '),document.createTextNode(mapText(item.question,item.en||item.question)));
  card.append(title);
  for(const [caption,k] of [['方法','method'],['结果','result'],['判断','judgment'],['局限','limit']]){
   const line=element('p');line.append(element('b',caption+'　'),document.createTextNode(item[k]));card.append(line);
  }
  const refs=element('div','','review-actions');
  const page=item.locator.match(/第\s*(\d+)/)?.[1];
  const pdf=addLink(refs,item.paper+item.version+' · '+item.locator+' ↗','https://arxiv.org/pdf/'+item.paper+item.version+(page?'#page='+page:''));
  pdf.target='_blank';pdf.rel='noopener noreferrer';
  const study=r.cases.find(c=>c.source===item.paper);
  if(study)addLink(refs,mapText('看实验对照图','See chart'),report+'#'+study.key);
  if(!topicId&&item.topic!=='kv-systems')addLink(refs,mapText('进入专题 →','Open topic →'),'topic.html?'+new URLSearchParams({month:d.period_id,scope:d.scope_id,topic:item.topic,paper:item.paper})+'#topic-monthly-review');
  card.append(refs);list.append(card);
 }
 host.append(list);parent.append(block);
}
function candidateAuditIndex(parent,d,topicId=''){
 const audit=d?.candidate_audit;
 if(!audit)return;
 const keywords=audit.initial_candidates+audit.additional_candidates;
 const count=Object.keys(audit.mapping).length;
 const sections=d.metrics.find(m=>m.key==='section_checked').count;
 const base='local-content/monthly-digests/'+encodeURIComponent(d.scope_id);
 const r=d.recheck;
 reviewSupplement(parent,d,topicId,base);
 const choices={promote:mapText('纳入专题','Included'),track:mapText('保留观察','Watch'),exclude:mapText('不纳入本期','Excluded'),pending:mapText('待核','Pending')};
 const area=element('details','','candidate-review');
 const requested=topicId?new URLSearchParams(location.search).get('paper'):'';
 const label=r&&!topicId?mapText('检索 '+count+' 篇论文 · 查看 '+r.total+' 篇全文复核记录','Search '+count+' papers · '+r.total+' PDF checks'):topicId?mapText('查本专题论文与取舍理由','Search papers in this topic'):mapText('检索 '+count+' 篇论文 · '+sections+' 篇核对正文指定章节，'+(count-sections)+' 篇核对摘要','Search '+count+' papers · '+sections+' section checks, '+(count-sections)+' abstract checks');
 area.append(element('summary',label));
 const intro=element('p',mapText('关键词候选 '+keywords+' 篇（首轮 '+audit.initial_candidates+' 篇、补查 '+audit.additional_candidates+' 篇），另定向补充 '+(count-keywords)+' 篇。阅读深度按推理压缩统计，Agent 调度的核对位置单列。',keywords+' keyword candidates and '+(count-keywords)+' targeted papers. Review depth refers to compression. Agent reviews are listed separately.'),'meta');
 const download=element('div','','monthly-digest-actions');
 for(const [suffix,caption] of [['reviewed',mapText('全部核对表 · '+count+' 篇 ↓','All reviews · '+count+' ↓')],['candidates',mapText('关键词候选表 · '+keywords+' 篇 ↓','Keyword candidates · '+keywords+' ↓')]]){
  const link=element('a',caption);link.href=base+'-'+suffix+'.csv'+(globalThis.CCNReaderRelease?.assetQuery||'');link.download=d.scope_id+'-'+suffix+'.csv';download.append(link);
 }
 if(r){
  const n=r.depth.sections||0,extra=r.depth.scan||0;
  intro.textContent=mapText('初筛共 '+count+' 篇，其中关键词候选 '+keywords+' 篇，定向补查 '+(count-keywords)+' 篇。首轮查阅正文的 '+sections+' 篇保留原记录。其余 '+r.total+' 篇逐页检索 PDF 文本，共 '+r.pages.toLocaleString('zh-CN')+' 页。'+n+' 篇另查方法、实验或相关段落'+(extra?'，'+extra+' 篇仅筛查全文文本':'')+'。未逐图复现。复核精选 '+r.by_decision.promote+' 篇，观察 '+r.by_decision.track+' 篇，排除 '+r.by_decision.exclude+' 篇。',count+' papers ('+keywords+' keyword candidates). '+sections+' initial section checks. Text extracted across '+r.pages+' pages of the remaining '+r.total+' PDFs, with targeted section checks for '+n+'. No independent replication.');
  for(const a of download.children)a.textContent=mapText('初筛 · ','Initial · ')+a.textContent;
  const csv=element('a',mapText('全文复核表 · '+r.total+' 篇 ↓','PDF checks · '+r.total+' ↓'));
  csv.href=base+'-rechecks.csv'+(globalThis.CCNReaderRelease?.assetQuery||'');csv.download=d.scope_id+'-rechecks.csv';download.prepend(csv);
 }
 const status=element('p','','meta');status.setAttribute('role','status');
 area.append(intro,download,status);parent.append(area);
 let loaded=false;
 area.addEventListener('toggle',async()=>{
  if(loaded||!area.open)return;
  loaded=true;
  status.textContent=mapText('正在读取核对表…','Loading review index…');
  try{
   const response=await fetch(base+'-review.json'+(globalThis.CCNReaderRelease?.assetQuery||''));
   if(!response.ok)throw Error('Missing index');
   const {papers,labels,names}=await response.json();
   if(papers.length!==count)throw Error('Edition mismatch');
   const controls=element('div','','candidate-review-filters');
   const search=element('input');search.type='search';search.placeholder=mapText('论文名、编号、方法或结论','Title, ID, method or finding');search.setAttribute('aria-label',search.placeholder);
   const subjects=p=>[...new Set([...p.topics,...(p.recheck?[p.recheck.subject]:[])])];
   if(requested&&papers.some(p=>p.id===requested&&subjects(p).includes(topicId)))search.value=requested;
   controls.append(search);
   const makeSelect=(title,values)=>{
    const node=element('select');node.setAttribute('aria-label',title);
    for(const [key,text] of [['',title],...Object.entries(values)]){
     const option=element('option',text);option.value=key;node.append(option);
    }
    controls.append(node);return node;
   };
   const topics=makeSelect(mapText('全部方向','All topics'),labels);topics.value=topicId;
   const choice=makeSelect(mapText('全部结论','All decisions'),r?{...choices,...Object.fromEntries(Object.entries(names).map(([k,v])=>[k,mapText('首轮 · ','Initial · ')+v]))}:names);
   const level=makeSelect(mapText('全部阅读深度','All review levels'),r?{deep:mapText('首轮正文','First pass sections'),recheck:mapText('本轮全文复核','All follow-up checks'),sections:mapText('本轮重点段落','Follow-up sections'),...(r.depth.scan?{scan:mapText('全文文本筛查','Text screening')}:{} )}:{deep:mapText('正文指定章节','Selected sections'),abstract:mapText('仅摘要','Abstract only')});
   const batch=makeSelect(mapText('全部批次','All batches'),{new:mapText('关键词补查','Follow-up'),first:mapText('关键词首轮','Initial'),targeted:mapText('定向补充','Targeted')});
   const cross=makeSelect(mapText('全部研究领域','All research areas'),{agent:mapText('关联 Agent 调度','Also in Agent scheduling')});
   const research=d.training_free&&state.locale!=='en'?makeSelect('全部研究线索',{verified:'免训练专题已核',vision:'多模态线索',text:'语言模型线索',free:'免训练或 PTQ 线索'}):null;
   const reviewed=new Set(d.training_free?.entries.filter(e=>e.track!=='control').map(e=>e.candidate).filter(Boolean));
   function inResearch(p){
    if(!research?.value)return true;
    if(research.value==='verified')return reviewed.has(p.id);
    const text=[p.title,p.reason,p.recheck?.finding_zh].join(' ');
    const match={vision:/multimodal|multi-modal|vision.language|\b(?:vlms?|mllms?)\b|visual|video|image|audio|多模态|视觉|图文|视频|音频/i,
     text:/\b(?:llms?|slms?|lms?|moe|gdn)\b|language model|linear attention|text generation|语言模型|线性注意力|文本生成/i,
     free:/training[ -]free|post[ -]training|\bPTQ\b|without (?:re)?training|免训练|无需训练|训练后量化/i};
    return match[research.value].test(text);
   }
   const clear=element('button',mapText('重置筛选','Reset'));clear.type='button';controls.append(clear);
   const list=element('ol','','candidate-review-list'),nav=element('div','','candidate-review-nav');
   const prev=element('button',mapText('上一页','Previous')),next=element('button',mapText('下一页','Next')),counter=element('span');
   prev.type=next.type='button';nav.append(prev,counter,next);
   area.insertBefore(controls,status);area.append(list,nav);
   let pageNo=0;
   const origin=p=>p.targeted?'targeted':p.first?'first':'new';
   const render=()=>{
    const query=search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches=papers.filter(p=>inResearch(p)&&(!topics.value||subjects(p).includes(topics.value))&&(!choice.value||p.status===choice.value||p.recheck?.decision===choice.value)
     &&(!level.value||level.value===(p.deep?'deep':'abstract')||(p.recheck&&(level.value==='recheck'||level.value===p.recheck.depth)))&&(!batch.value||origin(p)===batch.value)&&(!cross.value||p.agent)
     &&query.every(s=>[p.id+p.version,p.title,p.reason,p.locator,p.recheck?.finding_zh,p.recheck?.locator,p.recheck?.limit_zh,...subjects(p).map(k=>labels[k]),p.agent?'Agent 调度 '+p.agent_locator:''].join(' ').toLowerCase().includes(s)));
    const from=pageNo*8,to=Math.min(from+8,matches.length);
    status.textContent=matches.length?mapText('共 '+matches.length+' 篇 · 显示 '+(from+1)+'–'+to,matches.length+' results · '+(from+1)+'–'+to):mapText('当前组合没有匹配论文，可更换方向或关键词。','No results. Try another topic or term.');
    if(research?.value&&research.value!=='verified')status.textContent+=' · 关键词线索，需逐篇确认训练条件';
    list.replaceChildren();list.start=from+1;
    for(const p of matches.slice(from,to)){
     const li=element('li'),a=element('a',p.title+' ↗');a.href='https://arxiv.org/abs/'+p.id+p.version;a.target='_blank';a.rel='noopener noreferrer';
     const meta=[p.date,p.id+p.version,p.targeted?mapText('定向补充','Targeted'):mapText('关键词候选','Keyword'),names[p.status],
      (p.agent?mapText('推理压缩 · ','Compression · '):'')+(p.deep?mapText('正文 · ','Sections · ')+p.locator:mapText('仅摘要','Abstract only'))];
     if(p.recheck){
      const x=p.recheck,old=element('details'),pdf=element('a',x.locator+' ↗');
      const page=x.locator.match(/第\s*(\d+)/)?.[1];
      pdf.href='https://arxiv.org/pdf/'+p.id+p.version+(page?'#page='+page:'');pdf.target='_blank';pdf.rel='noopener noreferrer';
      old.append(element('summary',mapText('初筛记录','Initial review')),element('p',meta.slice(3).join(' · ')+' · '+p.reason));
      li.append(a,element('p',[...meta.slice(0,3),choices[x.decision],x.pages+mapText(' 页',' pp.'),x.depth==='scan'?mapText('全文文本筛查','Text screening'):mapText('全文检索与重点段落核对','Text and section checks')].join(' · '),'meta'),element('p',x.finding_zh),element('p',x.limit_zh,'meta'),pdf,old);
     }else li.append(a,element('p',meta.join('  ·  '),'meta'),element('p',p.reason));
     for(const id of subjects(p)){
      if(id==='kv-systems'||id==='other'||id===topicId){li.append(element('span',labels[id],'candidate-review-topic'));continue;}
      const tag=element('a',labels[id],'candidate-review-topic');
      tag.href='topic.html?'+new URLSearchParams({topic:id,month:d.period_id,scope:d.scope_id,paper:p.id})+'#topic-monthly-review';li.append(tag);
     }
     const focus=d.training_free?.entries.find(row=>row.candidate===p.id);
     if(focus&&state.locale!=='en'&&globalThis.CCNTrainingFree)li.append(globalThis.CCNTrainingFree.entryLink(d,focus));
     if(p.agent){
      const report=element('a',mapText('Agent 调度 · '+p.agent_status+' · ','Agent scheduling · ')+p.agent_locator+' →','candidate-review-topic');
      report.href='agent_orchestration/#publication-'+encodeURIComponent(p.agent);li.append(report);
     }
     list.append(li);
    }
    nav.hidden=matches.length<=8;prev.disabled=!pageNo;next.disabled=to>=matches.length;
    counter.textContent=(pageNo+1)+' / '+Math.ceil(matches.length/8);
   };
   controls.addEventListener('input',()=>{pageNo=0;render();});
   clear.addEventListener('click',()=>{for(const node of [search,choice,level,batch,cross,research])if(node)node.value='';topics.value=topicId;pageNo=0;render();search.focus();});
   for(const [node,delta] of [[prev,-1],[next,1]])node.addEventListener('click',()=>{pageNo+=delta;render();controls.scrollIntoView({block:'start'});});
   render();
  }catch(e){loaded=false;status.textContent=mapText('暂时无法读取。可下载核对表，或收起后重试。','Index unavailable. Download the CSV or reopen to retry.');}
 });
 if(requested&&((r&&audit.mapping[requested])||audit.mapping[requested]?.includes(topicId))&&!r?.focus.some(h=>h.paper===requested&&h.topic===topicId)&&!state.topicMonth?.papers?.some(x=>x.event.source_revision===requested+x.event.observed_version))area.open=true;
}
globalThis.CCNReviewIndex=candidateAuditIndex;
function renderTopicMonth(parent){
 if(!topicPage())return;
 const section=element('section','','topic-monthly-review');
 section.id='topic-monthly-review';
 section.dataset.sectionLabel=mapText('本月进展','Monthly evidence');
 const heading=element('h2',mapText('本月进展','Monthly evidence'));
 section.append(heading);parent.append(section);
 const reviewHost=element('div');
 section.append(reviewHost);
 globalThis.CCNCloudReview?.show(reviewHost,{month:selectedReviewMonth(),topic:compressionTopicId(),locale:state.locale,view:'topic'});
 const monthly=state.topicMonth;
 if(!monthly||monthly.error){
  const status=element('p',monthly?.error?mapText('月度证据暂时无法读取。','Monthly evidence is temporarily unavailable.'):mapText('正在读取已核对的月度证据…','Loading reviewed monthly evidence…'),'meta');
  status.setAttribute('role','status');
  if(monthly?.error)status.append(button(mapText('重试','Retry'),()=>loadTopicMonth(state.epoch,state.revision,compressionTopicId())));
  section.append(status);return;
 }
 const {edition,papers}=monthly;
 if(!edition){section.append(element('p',mapText('所选月份暂无可用审阅版。','No reviewed edition is available for this month.'),'meta'));return;}
 heading.textContent=mapText('专题月度进展','Monthly topic progress');
 section.append(element('h3',edition.period_id+' · '+mapText('专题研读','Research dossier')));
 const update=new URL('index.html',location.href);
 update.searchParams.set('month',edition.period_id);update.searchParams.set('scope',edition.scope_id);update.hash='view-home';
 const link=element('a',mapText('查看 '+edition.period_id+' 完整洞察 →','Read the '+edition.period_id+' report →'),'science-route-link');
 link.href=update.pathname+update.search+update.hash;
 const windowText=mapText('本版证据窗口 ','Edition window ')+edition.window_start+' — '+edition.window_end;
 const checked=papers.map(row=>row.summary.reviewed_at).sort().at(-1);
 const deep=papers.filter(row=>row.summary.review_status==='method_results_checked').length;
 const status=element('p',windowText+(checked?mapText(' · 本专题月度证据最近核对 ',' · Latest topic evidence check ')+checked:''),'meta');
 section.append(status);
 const digest=edition.digest_json?JSON.parse(edition.digest_json):null;
 globalThis.CCNTrainingFree?.shortcut(section,digest,state.locale,compressionTopicId());
 globalThis.CCNTrainingFree?.cloud?.(section,state.locale,selectedReviewMonth(),compressionTopicId());
 if(digest?.candidate_audit)candidateAuditIndex(section,digest,compressionTopicId());
 if(!papers.length){
  section.append(element('p',digest?.recheck?mapText('首轮未收录本专题论文。','No papers in the initial selection.'):mapText('本版暂无入选本专题的论文。','This edition contains no selected papers for this topic.')),link);return;
 }
 if(digest?.recheck){
  section.append(element('p',mapText('首轮入选 '+papers.length+' 篇，其中 '+deep+' 篇首轮核对方法或结果，'+(papers.length-deep)+' 篇后续核对正文。与上方补证条目有重合。',papers.length+' initial selections, '+deep+' with first-pass checks and '+(papers.length-deep)+' with follow-up checks. Expanded studies may also appear above.'),'meta'));
 }else{
  section.append(element('p',mapText('本版入选 '+papers.length+' 篇 · '+deep+' 篇核对方法与结果 · '+(papers.length-deep)+' 篇仅核对摘要',
   papers.length+' selected · '+deep+' with methods and results checked · '+(papers.length-deep)+' with abstracts checked'),'meta'));
 }
 const renderPapers=(host,rows)=>{
  const list=element('ul','','topic-monthly-papers');
  for(const {ref,summary,event,story} of rows){
   const card=element('li');
   card.dataset.monthlySummary=ref.summary_id;
   const source=element('a',textOf(summary,'one_sentence'));
   source.href=safeUrl(summary.evidence_url);source.target='_blank';source.rel='noopener noreferrer';
   source.title=summary.evidence_locator;
   const dateLabels={first_submission:['首发 ','First submission '],revision:['修订 ','Revision ']};
   const eventDate=mapText(...(dateLabels[event.date_kind]||['原文事件 ','Source event ']))+event.event_date;
   const extra=digest?.recheck?.previously_selected?.[event.source_revision?.split('v')[0]];
   const level=extra?mapText('复核 · 正文指定段落','Follow-up · selected sections'):summary.review_status==='method_results_checked'?mapText('核对方法与结果','Methods and results checked'):mapText('仅核对摘要','Abstract checked');
   const title=element('h3');title.append(source);
   card.append(title,element('p',eventDate+' · '+ref.observed_version+' · '+level,'meta'),
               element('p',extra?mapText(extra.finding_zh,textOf(summary,'results')):textOf(summary,'results')),
               element('p',mapText('原文位置 ','Source location ')+(extra?.locator||summary.evidence_locator),'meta'));
   if(extra)card.append(element('p',extra.limit_zh));
   if(digest?.candidate_audit&&summary.review_status==='method_results_checked'){
    const note=element('details');
    note.append(element('summary',mapText('方法与适用条件','Method and limitations')),element('p',textOf(summary,'innovation')));
    if(story)note.append(element('p',textOf(story,'boundary')));
    card.append(note);
   }
   list.append(card);
  }
  host.append(list);
 };
 const requested=new URLSearchParams(location.search).get('paper');
 const match=requested&&papers.find(r=>r.event.source_revision===requested+r.event.observed_version);
 const orderedPapers=match?[match,...papers.filter(r=>r!==match)]:papers;
 renderPapers(section,orderedPapers.slice(0,3));
 if(papers.length>3){
  const more=element('details');
  more.append(element('summary',mapText('查看其余 '+(papers.length-3)+' 篇','Read the other '+(papers.length-3)+' papers')));
  renderPapers(more,orderedPapers.slice(3));section.append(more);
 }
 section.append(link);
}
function renderWeightQuantizationTopic(parent,topic,dossier){
 if(topicPage()&&['#research-overview-principles','#direction-quantization-principles'].includes(location.hash)){location.replace(compressionFoundationHref('precision'));return;}
 parent.classList.add('research-topic-report','weight-topic');
 const breadcrumb=element('nav','','topic-breadcrumb');breadcrumb.setAttribute('aria-label',mapText('研究路径','Research path'));
 for(const [href,zh,en]of [['/','CCN','CCN'],['/ai-infra/','AI Infra','AI Infra'],[mainReaderHref('topics'),'推理压缩','Inference compression']]){const a=element('a',mapText(zh,en));a.href=href;breadcrumb.append(a,element('span','/'));}breadcrumb.append(element('span',title(topic)));parent.append(breadcrumb);
 const hero=element('header','','direction-hero compression-topic-hero');
 hero.append(element('p',mapText('推理压缩 · 持续研究专题','Inference compression · Living research topic'),'meta'),element('h1',title(topic)));
 const concept=state.data.compression_topic_concepts.find(row=>row.compression_topic_id===topic.compression_topic_id);if(concept)hero.append(element('p',textOf(concept,'summary'),'direction-lead'));
 const status=element('p',dossier?dossierSourceCheck(dossier):mapText('正在读取本专题资料…','Loading the topic…'),'meta');status.dataset.dossierReady=String(Boolean(dossier));hero.append(status);if(!dossier?.cards.some(card=>card.card_id==='parameters-precision__expert_brief'))renderEditorialTakeaway(hero);parent.append(hero);
 const quick=element('nav','','topic-reading-actions');quick.setAttribute('aria-label',mapText('量化专题快速阅读','Quantization quick reading'));
 quick.append(paperEffectShortcut());const evidenceShortcut=topicEvidenceShortcut(dossier);if(evidenceShortcut)quick.append(evidenceShortcut);
 for(const [href,zh,en]of [['#research-overview-comparison','先看比较判断','Compare the evidence'],['#direction-recent-research','10 月专题复盘','October topic review'],['#direction-precision-progress','查位宽与格式','Find bits and formats'],[compressionFoundationHref('precision'),'量化原理与动画','Principles and animation']]){const a=element('a',mapText(zh,en));a.href=href;quick.append(a);}hero.append(quick);
 renderTopicMonth(parent);
 const stages=[
 ['brief','速览与证据','Overview and evidence',['background','comparison']],
 ['problem','研究背景','Research context',['background']],
 ['basics','基本原理','Basic principles',['background']],
 ['challenges','关键挑战','Key challenges',['background']],
 ['solutions','技术进展','Technical progress',['mechanism','industry','literature']],
 ['comparison','比较判断','Comparative interpretation',['comparison']],
 ['implications','研究结论','Conclusions and application index',['implications']]
 ];
 const view=researchView(),complete=view==='overview',selected=new URLSearchParams(location.search).get('route'),nav=element('nav','','research-reader-tabs');nav.setAttribute('aria-label',mapText('权重量化阅读顺序','Weight quantization reading order'));
 if(!complete){const a=element('a',mapText('完整专题','Complete topic'));a.href=researchHref('overview');nav.append(a);}
 for(const [key,zh,en,views]of stages){const a=element('a',mapText(zh,en));a.href=complete?'#research-overview-'+key:researchHref(views[0],({problem:'background-overview',basics:'principles-brief',challenges:'challenges',solutions:'routes',comparison:'comparison',implications:'implications'})[key]);if(!complete)a.dataset.compressionResearchView=views[0];nav.append(a);}parent.append(nav);
 document.body.dataset.lriReaderNavigation='.research-reader-tabs';document.body.dataset.lriReaderNavigationLabel=mapText('权重量化 · 阅读顺序','Weight quantization · Reading order');
 hero.append(element('p',mapText('按问题查路线，按原文核对效果；背景与原理可随时回看。','Find approaches by problem, inspect original results, and return to context or principles when needed.'),'reader-note'));
 if(!dossier){const error=dossierErrors.get(state.revision+'__'+compressionTopicId());if(error)parent.append(element('p',error,'direction-gap'),button(mapText('重试专题','Retry topic'),()=>{dossierErrors.delete(state.revision+'__'+compressionTopicId());renderDirectionDetail();}));return;}
 const sections={};
 for(const [key,zh,en,views]of stages){
  const section=element('section','','research-overview-section');section.id='research-overview-'+key;section.dataset.sectionLabel=mapText(zh,en);
  section.hidden=selected?key!=='solutions':!complete&&!views.includes(view);
  section.dataset.readingLayer=key==='implications'?'conclusion':key==='comparison'?'analysis':'facts';
  section.append(element('h2',String(stages.findIndex(r=>r[0]===key)+1).padStart(2,'0')+' · '+mapText(zh,en)));parent.append(section);sections[key]=section;
 }
 const progressNav=element('nav','','topic-progress-nav');progressNav.setAttribute('aria-label',mapText('技术进展子目录','Technical progress sections'));
 progressNav.hidden=Boolean(selected)||!complete;
 for(const [id,zh,en]of [['academic','学术界进展','Academic research'],['industry','业界进展','Industry developments'],['precision-progress','位宽与格式对照','Bits and formats'],['recent-research','10 月专题复盘','October topic review']]){const a=element('a',mapText(zh,en));a.href='#direction-'+id;progressNav.append(a);}sections.solutions.append(progressNav);
 const sub=(host,id,zh,en)=>{const node=element('section','','quant-reader-section');node.id='direction-'+id;node.dataset.sectionOutline='false';node.append(element('h3',mapText(zh,en)));host.append(node);return node;};
 sections.brief.append(paperEffectShortcut());renderWeightExpertEntry(sections.brief,parent,dossier);
 renderWeightResearchBackground(sections.problem,sub);
 const principle=sub(sections.basics,'principles-brief','量化改变了什么，为什么会影响结果','What quantization changes and why outputs change');weightTopicCards(principle,['parameters-precision__principles_brief']);const lesson=element('a',mapText('查看完整原理动画与编码示例 →','View the full animated principles and coding example →'),'science-route-link');lesson.href=compressionFoundationHref('precision');principle.append(lesson);
 renderWeightRelatedTopics(principle);
 for(const id of ['direction-scope','research-card-parameters-precision__insight_scope']){const legacy=element('span');legacy.id=id;sections.challenges.append(legacy);}
 const challenge=sub(sections.challenges,'challenges',"三个挑战，对应三组技术路线","Three challenges, three groups of approaches");renderWeightChallenges(challenge,dossier);
 if(!selected){const landscape=sub(sections.solutions,'research-landscape','技术路线：按三个核心问题展开','Approaches organized by three core problems');renderWeightRouteLandscape(landscape,dossier);}
 const recent=sub(sections.solutions,'recent-research','10 月专题复盘','October topic review');weightTopicCards(recent,['parameters-precision__expert_updates','parameters-precision__refresh_data','parameters-precision__refresh_mtp','parameters-precision__refresh_ascend','parameters-precision__refresh_watch','parameters-precision__refresh_coverage']);
 renderWeightProgress(sections.solutions,dossier);
 const industry=sub(sections.solutions,'industry',"业界进展：实现与适配条件","Industry developments: implementation and adaptation");
 industry.hidden=!complete&&!selected&&view!=='industry';const industryAlias=element('span');industryAlias.id='research-overview-industry';industry.append(industryAlias);
 weightTopicCards(industry,['parameters-precision__industry_vllm','parameters-precision__msmodelslim_implementation','parameters-precision__industry_kernel','parameters-precision__industry_domain','parameters-precision__expert_evidence']);
 const routes=sub(sections.solutions,'routes',"代表案例：机制细读与原文效果","Research methods and experimental results");routes.hidden=!complete&&!selected&&!['mechanism','literature'].includes(view);if(selected)industry.hidden=true;
 const routesAlias=element('span');routesAlias.id='research-overview-routes';routes.append(routesAlias);
 weightTopicRoutes(routes);if(!selected)weightTopicCards(routes,weightAdditionalCaseIds(dossier));
 const academic=sub(sections.solutions,'academic','学术界进展','Academic research');
 const landscape=sections.solutions.querySelector('#direction-research-landscape');
 if(landscape)academic.append(landscape);academic.append(routes);
 for(const section of [landscape,routes].filter(Boolean)){const heading=section.querySelector('h3');if(heading){if(section===landscape)heading.remove();else heading.replaceWith(element('h4',heading.textContent));}}
 academic.hidden=!complete&&!selected&&!['mechanism','literature'].includes(view);
 sections.solutions.insertBefore(academic,progressNav.nextSibling);
 sections.solutions.insertBefore(industry,academic.nextSibling);
 sections.solutions.append(recent);
 renderPaperEffectTable(sections.comparison,dossier);
 const audit=sub(sections.comparison,'evidence-audit','可追溯对照：哪些结果可比，哪些仍有缺口','Traceable comparisons: comparable results and remaining gaps');weightTopicCards(audit,['parameters-precision__audit_coverage','parameters-precision__audit_awq','parameters-precision__audit_alignquant','parameters-precision__audit_compensation']);
 const compare=sub(sections.comparison,'comparison',"跨路线比较：新增能力、代价与证据边界","Cross-route interpretation: capabilities, costs and evidence");
 weightTopicCards(compare,['parameters-precision__dossier_3','parameters-precision__dossier_4']);
 const conclusion=sub(sections.implications,'implications',"研究结论与持续跟踪方向","Research conclusions and continuing directions");
 weightTopicCards(conclusion,['parameters-precision__dossier_5','parameters-precision__expert_questions']);
 const next=sub(sections.implications,'watch',"按应用条件检索技术储备","Retrieve capabilities by application conditions");
 weightTopicCards(next,['parameters-precision__dossier_6']);
 const sources=element('section','','quant-reader-section');sources.id='direction-sources';sources.dataset.sectionOutline='false';sources.append(element('h3',mapText("参考文献与章节","References and sections")));
 const list=element('ol','','topic-report-sources');
 for(const source of dossier.sources){const li=element('li');external(li,source.canonical_url,source.title);const refs=dossier.refs.filter(r=>r.source_id===source.source_id).sort((a,b)=>b.checked_at.localeCompare(a.checked_at)),preferred=refs.find(r=>r.card_id.includes('__case_')||r.card_id.includes('__industry_'))||refs[0];if(preferred)li.append(element('p',textOf(preferred,'locator')+' · '+preferred.observed_version+' · '+preferred.checked_at,'meta'));list.append(li);}sources.append(list);parent.append(sources);
 compactResearchCitations(parent);simplifyTopicOutline(parent);parent.dataset.researchView=view;
 if(topicPage())document.title=title(topic)+' · 推理压缩专题 · 云核';
 document.dispatchEvent(new Event('lri:sections-changed'));
 if(location.hash)requestAnimationFrame(()=>{const target=$(location.hash.slice(1));if(target&&!target.closest('[hidden]')){openResearchTarget(target);target.scrollIntoView({block:'start'});}});
}


function renderCompressionTopic(parent,cell){
 parent.classList.add('research-topic-report');
 const id=compressionTopicId(),topic=state.data.compression_topics.find(row=>row.compression_topic_id===id),techniques=techniquesForCell(cell),routes=linkedLineages(cell),dossier=researchDossier();ensureResearchDossier();
 if(id==='parameters-precision'){renderWeightQuantizationTopic(parent,topic,dossier);return;}
 parent.classList.add('research-topic-report','structured-topic');
 const back=element('a',mapText('← 全部技术专题','← All research topics'),'direction-back');back.href='index.html'+readingQuery()+'#view-library';back.dataset.compressionTopicBack='true';parent.append(back);
 const hero=element('header','','direction-hero compression-topic-hero'),badges=element('div','','direction-badges');
 badges.append(element('span',mapText('推理压缩 · 持续研究专题','Inference compression · Living research topic')),element('span',id==='parameters-distillation'?mapText('知识蒸馏 · 主专题','Knowledge distillation · Main topic'):topic.method_term_id==='distillation'?mapText('知识蒸馏 · 关联案例','Knowledge distillation · Related case'):topic.catalog_kind==='matrix'?title(mapTerm(topic.method_term_id)):mapText('关联专题','Related topic')));
 hero.append(badges,element(topicPage()?'h1':'h2',title(topic)),element('p',textOf(topic,'question'),'direction-lead'));
 const concept=state.data.compression_topic_concepts.find(row=>row.compression_topic_id===id);if(concept&&!textOf(topic,'question'))hero.append(element('p',textOf(concept,'summary'),'research-concept'));
 // The shared overview presents the conclusion once, before the detailed chapters.
 const stats=element('div','','direction-stats topic-report-meta');for(const [value,name,en] of [[state.referencePending?'—':techniques.length,'代表技术','Representative methods'],[dossier?dossier.cards.filter(row=>row.card_kind==='case').length:'—','原文案例','Primary-source cases'],[dossier?dossier.sources.length:'—','关联原文','Primary sources']]){const box=element('div');box.append(element('strong',value),element('span',mapText(name,en)));stats.append(box);}const counts=researchBlock('research-metadata-'+id,mapText('资料覆盖与审阅状态','Coverage and review status'));counts.append(stats);hero.append(counts);
 const status=element('p','','topic-dossier-status');status.setAttribute('role','status');
 if(dossier){status.textContent=dossierSourceCheck(dossier);status.dataset.dossierReady='true';}
 else {const error=dossierErrors.get(state.revision+'__'+id);status.textContent=error?mapText('专题资料读取失败：','Dossier read failed: ')+error:mapText('正在读取当前专题的研究资料…','Loading this topic’s research dossier…');if(error)status.append(button(mapText('重试专题资料','Retry dossier'),()=>{dossierErrors.delete(state.revision+'__'+id);renderDirectionDetail();}));}hero.append(status);
 const quick=element('nav','','topic-reading-actions');quick.setAttribute('aria-label',mapText('专题快捷阅读','Topic reading shortcuts'));
 quick.append(paperEffectShortcut());const evidenceShortcut=topicEvidenceShortcut(dossier);if(evidenceShortcut)quick.append(evidenceShortcut);
 renderFoundationLink(quick,topic.method_term_id);hero.append(quick);parent.append(hero);renderTopicMonth(parent);researchNav(parent);
 const sections=[['scope','研究对象与问题','Research scope and problem'],['value','价值来源与评价目标','Value and evaluation goals'],['challenges','挑战与失效条件','Challenges and failure conditions'],['mechanism','原理与执行过程','Principles and execution'],['routes','学术路线与代表机制','Research routes and mechanisms'],['industry','产业实现与适配','Industry implementation and adaptation'],['papers','原文结果与条件','Reported results and conditions'],['comparison','跨路线比较','Cross-route comparison'],['boundary','适用条件与证据缺口','Conditions and evidence gaps'],['implications','判断与技术取舍','Judgments and trade-offs'],['watch','下一步研究与验证','Further research and validation'],['sources','参考文献与审阅范围','References and review scope']];
 // Shared Shell owns the reader path; avoid a second full outline above every subpage.
 renderTopicOverview(parent,topic,dossier);
 const section=key=>{const index=sections.findIndex(row=>row[0]===key),name=mapText(sections[index][1],sections[index][2]),node=element('section','','direction-section');node.id='direction-'+key;node.dataset.sectionLabel=name;node.dataset.sectionNumber=String(index+1).padStart(2,'0');node.dataset.readingLayer=['comparison','boundary'].includes(key)?'analysis':['implications','watch'].includes(key)?'conclusion':'facts';const heading=element(topicPage()?'h2':'h3',String(index+1).padStart(2,'0')+' · '+name);node.append(heading);if(['papers','comparison','implications'].includes(key)){const divider=element('p',key==='papers'?mapText('原文事实','Primary-source facts'):key==='comparison'?mapText('整合分析','Synthesis and analysis'):mapText('研究建议','Research suggestions'),'topic-report-part');node.insertBefore(divider,heading);}parent.append(node);return node;};
 const paragraph=(node,kind)=>{const row=topicSectionRow(kind);if(row)node.append(element('p',textOf(row,'body')));};
 const scope=section('scope');renderResearchFraming(scope,'why');if(!dossier?.frames?.length)paragraph(scope,'problem');renderTopicTargetDiagram(scope);if(dossier?.frames?.length){const value=section('value');renderResearchFraming(value,'value');}const challenges=section('challenges');if(dossier?.cards.some(c=>c.section_kind==='challenges'))renderDossierCards(challenges,'challenges');else renderResearchFraming(challenges,'challenge');if(!dossier?.frames?.length)paragraph(challenges,'boundary');
 const paths=element('div','','direction-definition-grid');
 for(const [view,zh,en,bodyZh,bodyEn] of [['industry',"产业实现","Industry implementations",'先核对工具、算子与适配条件，明确哪些挑战已有实现。','Check tools, operators and conditions to identify implemented challenges.'],['mechanism',"学术路线","Research approaches",'针对工程缺口，比较文献中的表示、误差控制和成本取舍。','Compare representations, error control and cost tradeoffs against engineering gaps.']]){
  const box=element('article'),link=element('a',mapText(zh,en));if(researchView()==='overview')bindResearchJump(link,view==='industry'?'direction-industry':'direction-routes');else{link.href=researchHref(view);link.dataset.compressionResearchView=view;}box.append(link,element('p',mapText(bodyZh,bodyEn)));paths.append(box);
 }challenges.append(paths);
 const mechanism=section('mechanism');renderMechanismDiagram(mechanism);renderDossierCards(mechanism,'mechanism');if(!dossier)paragraph(mechanism,'mechanism');
 const routeSection=section('routes');renderResearchRoutes(routeSection);if(!dossier)paragraph(routeSection,'mechanism');
 const industry=section('industry');if(['industry','overview'].includes(researchView())){renderTopicIndustry(industry);renderDossierCards(industry,'industry');}
 const papers=section('papers');papers.append(element('p',mapText("代表文献持续保留，实验结果附有原文的模型、任务、硬件和基线条件；各项资料注明已审阅的范围。","Representative papers remain available over time. Results retain the original model, task, hardware and baseline conditions, with the review scope stated for each source."),'meta'));renderDossierCards(papers,'papers');
 if(state.referencePending)papers.append(element('p',state.referenceError?mapText('补充技术索引暂不可用：','Supplementary technique index unavailable: ')+state.referenceError:mapText('专题原文已加载，正在补充跨专题的代表技术索引。','Topic sources are ready; supplementing the cross-topic technique index.'),'meta'));
 if(!techniques.length&&!state.referencePending)papers.append(element('div',mapText("该组合尚待补充直接文献。下方相关蒸馏或低秩工作用于解释相近原理，其适用性仍需进一步确认。","Direct references are still needed for this combination. Related distillation or low-rank work below explains adjacent principles; applicability requires further review."),'direction-gap'));
 if(techniques.length){const index=element('nav','','topic-method-source-index');index.setAttribute('aria-label',mapText('代表方法的原文与比较','Method sources and comparison'));index.append(element('h4',mapText('其他代表方法：原文与横向比较','Other representative methods: sources and comparison')));for(const row of techniques){const item=element('div'),jump=element('a',title(row)+mapText(' · 查看机制与边界',' · Mechanism and limits'));bindResearchJump(jump,'research-card-technique-'+row.technique_id);item.append(jump);for(const ref of state.data.source_refs.filter(ref=>ref.technique_id===row.technique_id)){const source=sourceById(ref.source_id);if(source)external(item,source.canonical_url,mapText('原文 ↗','Source ↗'));}index.append(item);}papers.append(index);}
 const comparison=section('comparison');renderPaperEffectTable(comparison,dossier);const primaryComparison=renderRouteEvidence(comparison),comparisonContent=primaryComparison?.supplement||comparison;renderDossierCards(comparisonContent,'comparison');if(!dossier)paragraph(comparisonContent,'comparison');if(primaryComparison)comparison.querySelector('.topic-report-part').textContent=mapText('路线与原文证据','Routes and primary evidence');
 if(techniques.length){const wrap=element('div','','table-wrap'),table=element('table','','topic-comparison-table'),head=element('thead'),tr=element('tr');for(const text of [mapText('代表方法','Method'),mapText('机制差异','Mechanism'),mapText('适用条件与限制','Conditions and limits')])tr.append(element('th',text));head.append(tr);table.append(head);const body=element('tbody');for(const row of techniques){const tr=element('tr');tr.id='research-card-technique-'+row.technique_id;tr.append(element('th',title(row)),element('td',row.mechanism),element('td',row.boundary));body.append(tr);}table.append(body);wrap.append(table);comparisonContent.append(wrap);}else if(!state.referencePending)comparisonContent.append(element('p',mapText("现有资料的实验条件尚不足以支持同条件排名。","Available evidence does not yet support a ranking under matched conditions."),'direction-gap'));
 comparisonContent.append(element('p',mapText("比较时需核对模型与任务、位宽或压缩配置、输入长度与批量、硬件和运行栈，并在一致的基线下评估质量与成本。","Check model and task, compression settings, input length, batch size, hardware and runtime, then compare quality and cost against a consistent baseline."),'topic-metric-contract'));
 const boundary=section('boundary');renderDossierCards(boundary,'boundary');if(!dossier)paragraph(boundary,'boundary');if(primaryComparison)boundary.append(primaryComparison.decisions);
 const implications=section('implications');renderDossierCards(implications,'implication');if(!dossier)paragraph(implications,'implication');implications.append(element('p',mapText('研究结论用于建立技术储备；具体模型、硬件与业务门槛在应用选型时核对，不能将文献结果直接视为目标平台的收益。','Conclusions build a technology knowledge base; check models, hardware and business thresholds during application selection. Literature results are not target-platform measurements.'),'meta'));
 const watch=section('watch');renderDossierCards(watch,'watch');if(!dossier)paragraph(watch,'watch');
 const accumulation=section('sources'),sourceSet=new Set();const sourceList=element('ol','','topic-report-sources');const sourceRows=dossier?dossier.sources:state.data.source_refs.filter(ref=>techniques.some(t=>t.technique_id===ref.technique_id)).map(ref=>sourceById(ref.source_id));for(const source of sourceRows)if(source&&!sourceSet.has(source.source_id)){sourceSet.add(source.source_id);const entry=element('li');external(entry,source.canonical_url,source.title);sourceList.append(entry);}
 accumulation.append(sourceList);
 external(accumulation,topicSectionRow('problem').evidence_url,mapText('分类与边界综述 →','Taxonomy and boundaries survey →'));accumulation.append(element('p',mapText("本专题持续整理与该对象、方法相关的代表文献，按原始来源去重；当前收录范围尚非完整的系统综述。","This topic collects representative literature for the target and method, deduplicated by primary source. Coverage is not an exhaustive systematic review."),'meta'));
 const timelineLink=element('a',mapText('查看此专题相关的本期动态 →','View current updates related to this topic →'),'science-route-link');timelineLink.dataset.compressionTopicTimeline='true';timelineLink.href='index.html'+readingQuery(id)+'#view-updates';accumulation.append(timelineLink);
 const more=researchBlock('topic-neighbors',mapText('同一对象的其他研究专题','Other topics for this target')),neighbors=element('div','','direction-neighbors');for(const row of ordered(state.data.compression_topics.filter(row=>row.target_term_id===state.focusTarget&&row.compression_topic_id!==id)))neighbors.append(scientificLink(row.target_term_id,row.method_term_id,title(row)));more.append(neighbors);accumulation.append(more);
 composeResearchOverview(parent);const implementation=parent.querySelector('[data-research-card="'+id+'__msmodelslim_implementation"]');if(implementation)industry.append(implementation);parent.querySelector('[data-research-block="topic-neighbors"]')?.remove();renderTopicCatalogue(parent,id);compactResearchCitations(parent);
 applyResearchView(parent);if(topicPage())document.title=title(topic)+' · 推理压缩专题 · 云核';document.dispatchEvent(new Event('lri:sections-changed'));
 if(topicPage()&&/^(research-overview-|research-card-|direction-|expert-evidence-index$)/.test(location.hash.slice(1)))requestAnimationFrame(()=>{const target=$(location.hash.slice(1));if(target&&!target.closest('[hidden]'))target.scrollIntoView({block:'start'});});
}

function validateTopicEvent(row,scope,period,id){
 must(row.scope_id===scope&&row.period_id===period&&row.compression_topic_id===id&&row.scope_topic_key===scope+'__'+id&&row.evidence_id&&row.source_id&&['primary_review','title_candidate'].includes(row.review_status),'Invalid compression topic event');safeUrl(row.classification_basis);
}
async function topicScopeRows(scope,period,revision){
 const records=[];let offset=0,total=null;for(;;){const result=await page('compression_topic_events','scope_id',scope,revision,{offset,limit:100});validateEvidenceRevision(result,revision);const meta=result.page;must(meta&&Number.isSafeInteger(meta.total)&&meta.total<=2000&&typeof meta.truncated==='boolean','Invalid topic scope page');if(total===null)total=meta.total;else must(total===meta.total,'Topic scope total changed');for(const row of result.records){must(state.data.compression_topics.some(topic=>topic.compression_topic_id===row.compression_topic_id),'Unknown topic event');validateTopicEvent(row,scope,period,row.compression_topic_id);records.push(row);}must(records.length<=total&&meta.truncated===(records.length<total),'Incomplete topic associations');if(!meta.truncated)break;must(result.records.length>0&&meta.nextOffset===offset+result.records.length,'Invalid topic scope cursor');offset=meta.nextOffset;}must(new Set(records.map(row=>row.link_id)).size===records.length,'Repeated topic association');return records;
}
async function loadCompressionTopicEvidence(offset=0,allTopics=false){
 const request=++state.evidenceEpoch,revision=state.revision,scope=state.scope,period=state.period,id=allTopics?'':compressionTopicId(),object=state.object,cell=state.cell;const active=()=>request===state.evidenceEpoch&&revision===state.revision&&scope===state.scope&&period===state.period&&(allTopics?!state.focusTarget&&object===state.object&&cell===state.cell:id===compressionTopicId())&&state.scopeReady;
 state.evidenceBusy=true;state.evidenceError=false;state.paperSummaryError='';state.evidence=[];state.evidencePage=null;state.evidenceOffset=offset;renderEvidence();
 try{
  must(Number.isSafeInteger(offset)&&offset>=0,'Invalid topic offset');
  const catalog=new Set(state.data.compression_topics.map(row=>row.compression_topic_id));
  const associations=allTopics?state.topicScopeLinks:topicEventsFor(id);
  must(associations.every(row=>catalog.has(row.compression_topic_id)&&row.scope_id===scope&&row.period_id===period),'Invalid monthly topic scope');
  const unique=new Map();for(const row of associations){const previous=unique.get(row.evidence_id);if(previous)must(previous.source_id===row.source_id,'Cross-topic source mismatch');if(!previous||row.review_status==='primary_review')unique.set(row.evidence_id,row);}
  const records=(allTopics?[...unique.values()]:associations).sort((a,b)=>(a.review_status==='primary_review'?0:1)-(b.review_status==='primary_review'?0:1)||b.position-a.position||a.evidence_id.localeCompare(b.evidence_id));
  must(new Set(records.map(row=>row.evidence_id)).size===records.length,'Repeated event within topic');must(offset===0||offset<records.length,'Topic page outside scope');const selected=records.slice(offset,offset+20),ids=selected.map(row=>row.evidence_id);
  let evidence=[];if(ids.length){const items=await LRITableGit.loadRowsByKeys('ic_evidence_items',ids,revision);if(!active())return;validateEvidenceRevision(items,revision);assertBusiness(items.records);must(items.records.length===ids.length&&new Set(items.records.map(row=>row.evidence_id)).size===ids.length,'Missing topic evidence');const itemMap=new Map(items.records.map(row=>[row.evidence_id,row]));must(selected.every(row=>itemMap.get(row.evidence_id)?.source_id===row.source_id),'Topic evidence source mismatch');
   const sourceIds=[...new Set(selected.map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',sourceIds,revision,['source_id','business_id','title','canonical_url']);if(!active())return;validateEvidenceRevision(sources,revision);must(sources.records.length===sourceIds.length&&new Set(sources.records.map(row=>row.source_id)).size===sourceIds.length&&sources.records.every(row=>row.business_id==='cloud-core'&&sourceIds.includes(row.source_id)),'Missing topic canonical source');const sourceMap=new Map(sources.records.map(row=>[row.source_id,row]));evidence=selected.map(row=>{const source=sourceMap.get(row.source_id);safeUrl(source.canonical_url);return {topicBinding:row,placements:[],placement:{},item:itemMap.get(row.evidence_id),source};});
   try{const index=await paperSummaryIndex(revision,period);if(!active())return;evidence=await hydratePaperSummaries(evidence,revision,index);}catch(error){if(!active())return;state.paperSummaryError=summaryReadError(error);}
  }
  if(!active())return;state.evidence=evidence;state.evidencePage={total:records.length,offset,limit:20,truncated:offset+evidence.length<records.length,nextOffset:offset+evidence.length};state.evidenceBusy=false;renderEvidence();
 }catch(error){if(!active())return;if(fatal(error))fail(error);else{state.evidenceBusy=false;state.evidenceError=true;renderEvidence();}}
}
function persistTopicScope(){
 const url=new URL(location.href);
 if(state.focusTarget&&state.focusMechanism)url.searchParams.set('topic',compressionTopicId());else url.searchParams.delete('topic');
 // An implicit "latest" must stay live on reopen. A requested archive or a
 // user's selection remains pinned to the original month and/or edition.
 const keepMonth=state.editionChoice||url.searchParams.has('month');
 if(state.editionChoice){url.searchParams.delete('reviewMonth');url.searchParams.delete('reviewPaper');}
 const keepScope=state.editionChoice?state.editionChoice==='scope':url.searchParams.has('scope');
 if(keepMonth&&state.period)url.searchParams.set('month',state.period);
 if(keepScope&&state.scope)url.searchParams.set('scope',state.scope);
 else if(!keepScope)url.searchParams.delete('scope');
 history.replaceState(history.state,'',url.pathname+url.search+url.hash);
 document.dispatchEvent(new Event('lri:sections-changed'));
}

function validateScientificTaxonomy(data){
 const facets=new Set(data.map_facets.map(row=>row.facet_id)),terms=new Map(data.map_terms.map(row=>[row.term_id,row]));
 must(facets.size===5&&facets.size===data.map_facets.length,'Invalid scientific facets');must(terms.size===data.map_terms.length,'Duplicate scientific term');
 for(const row of data.map_terms){must(facets.has(row.facet_id)&&(!row.parent_term_id||terms.has(row.parent_term_id)),'Broken scientific term');const seen=new Set([row.term_id]);let parent=row.parent_term_id;while(parent){must(!seen.has(parent),'Scientific term cycle');seen.add(parent);parent=terms.get(parent).parent_term_id;}safeUrl(row.source_url);}
 const domains={technique:new Set(data.techniques.map(row=>row.technique_id)),lineage:new Set(data.lineages.map(row=>row.lineage_id)),legacy_cell:new Set(data.cells.map(row=>row.cell_id)),legacy_object:new Set(data.objects.map(row=>row.object_id)),legacy_method:new Set(data.methods.map(row=>row.method_id))},seen=new Set();
 for(const row of data.map_assignments){must(!seen.has(row.assignment_id)&&terms.has(row.term_id)&&domains[row.subject_kind]?.has(row.subject_id),'Broken scientific assignment');seen.add(row.assignment_id);}
}
function mapTerm(id){return state.data.map_terms.find(row=>row.term_id===id);}
function scientificDescendants(id){const result=new Set([id]);let changed=true;while(changed){changed=false;for(const row of state.data.map_terms)if(result.has(row.parent_term_id)&&!result.has(row.term_id)){result.add(row.term_id);changed=true;}}return result;}
function scientificTechniqueIds(id){const terms=scientificDescendants(id);return new Set(state.data.map_assignments.filter(row=>row.subject_kind==='technique'&&terms.has(row.term_id)).map(row=>row.subject_id));}
function scientificFocusTitle(){return state.focusTarget?title(mapTerm(state.focusTarget))+' × '+title(mapTerm(state.focusMechanism)):'';}
function scientificLink(target,mechanism,text){const link=element('a',text,'science-route-link');link.href='topic.html'+readingQuery(target+'-'+mechanism);link.dataset.compressionTopicRoute=target+'-'+mechanism;link.dataset.scientificTarget=target;link.dataset.scientificMechanism=mechanism;return link;}
function readingQuery(topic=''){
 const src=new URL(location.href).searchParams,dest=new URL('index.html',location.href);
 if(topic)dest.searchParams.set('topic',topic);
 if(state.editionChoice){
  if(state.period)dest.searchParams.set('month',state.period);
  if(state.editionChoice==='scope'&&state.scope)dest.searchParams.set('scope',state.scope);
 }else for(const key of ['month','scope','reviewMonth'])if(src.get(key))dest.searchParams.set(key,src.get(key));
 return dest.search;
}
function selectScientificFocus(target,mechanism){
  if(target==='persistent_state')target='kv_cache'; // Preserve links from the former state grouping.
  const targetTerm=mapTerm(target),methodTerm=mapTerm(mechanism);if(!targetTerm||!methodTerm||targetTerm.facet_id!=='target'||!['mechanism','construction'].includes(methodTerm.facet_id))return;
  const objectIds=new Set(state.data.map_assignments.filter(row=>row.subject_kind==='legacy_object'&&scientificDescendants(target).has(row.term_id)).map(row=>row.subject_id));
  const methodIds=new Set(state.data.map_assignments.filter(row=>row.subject_kind==='legacy_method'&&row.term_id===mechanism&&row.basis!=='review_required').map(row=>row.subject_id));
  if(['sharing','compact_architecture'].includes(mechanism))methodIds.add('G');if(mechanism==='merging')methodIds.add('P');
  const cells=ordered(state.data.cells.filter(row=>objectIds.has(row.object_id)&&methodIds.has(row.method_id)));if(!cells.length)return;
  state.focusTarget=target;state.focusMechanism=mechanism;state.focusCells=cells.map(row=>row.cell_id);
  return cells;
}
function openScientificFocus(target,mechanism,updateHash=true){
  const cells=selectScientificFocus(target,mechanism);if(!cells)return;
  openDirection(cells[0].cell_id,false,true);if(updateHash)history.pushState(null,'','#focus-'+target+'-'+mechanism);
  if(state.scopeReady){persistTopicScope();loadEvidence(0);}
}
function mapTopicLabel(topic){
 if(topic.method_term_id==='distillation')return title(topic);
 const object=title(mapTerm(topic.target_term_id)),method=title(mapTerm(topic.method_term_id));return method.startsWith(object)?method:object+' · '+method;
}
// Generated retrieval view, not a second editable knowledge source.
const expertLibraryState={query:'',mode:'all',limit:12};
const expertLibraryCache=new Map();
function expertOpenedCards(){try{const value=JSON.parse(localStorage.getItem('ccn.expert.opened.v1')||'{}');return value&&typeof value==='object'&&!Array.isArray(value)?value:{};}catch{return {};}}
function rememberExpertOpen(card){try{const opened=expertOpenedCards();opened[card.id]=card.hash;localStorage.setItem('ccn.expert.opened.v1',JSON.stringify(opened));}catch{}}
async function expertLibraryRead(revision){
 if(expertLibraryCache.has(revision))return expertLibraryCache.get(revision);
 const request=(async()=>{const u=new URL('local-content/expert-index.json',location.href);u.searchParams.set('revision',revision);const response=await fetch(u,{credentials:'same-origin',cache:'no-cache'});if(!response.ok)throw Error('index unavailable');const index=await response.json();
  must(index.schema_version===1&&index.revision===revision&&Array.isArray(index.topics)&&Array.isArray(index.cards),'Research index revision mismatch');
  const topics=new Map(index.topics.map(t=>[t.id,t])),ids=new Set();for(const c of index.cards){must(c.id&&!ids.has(c.id)&&topics.has(c.topic)&&/^[a-f0-9]{64}$/.test(c.hash)&&typeof c.anchor==='string'&&/^[a-zA-Z0-9_-]+$/.test(c.anchor),'Invalid research entry');ids.add(c.id);for(const source of c.sources)safeUrl(source.url);}return index;
 })();expertLibraryCache.set(revision,request);request.catch(()=>{if(expertLibraryCache.get(revision)===request)expertLibraryCache.delete(revision);});return request;
}
function renderExpertLibrary(parent){
 const revision=state.revision,root=element('section','','expert-library');root.id='expert-library';root.dataset.sectionLabel=mapText('研究速查','Research library');root.dataset.sectionLevel='3';
 const heading=element('header','','expert-library-head'),intro=element('div');intro.append(element('p',mapText('RESEARCH LIBRARY · 研究速查','RESEARCH LIBRARY'),'expert-library-kicker'),element('h4',mapText('从一个问题，直达技术与证据','From a question to a method and its evidence')));heading.append(intro);const counts=element('p',mapText('正在建立本版本检索入口…','Loading this revision’s research index…'),'expert-library-count');heading.append(counts);root.append(heading);
 const tools=element('div','','expert-library-tools'),search=element('input');search.type='search';search.value=expertLibraryState.query;search.id='expert-library-query';search.setAttribute('aria-label',mapText('跨专题检索技术、论文、原始证据','Search methods, papers and primary evidence across topics'));search.placeholder=mapText('搜索技术、论文或问题，例如 KIVI、INT4、重建开销','Search KIVI, INT4, reconstruction cost…');
 const modes=element('div','','expert-library-modes');modes.setAttribute('role','group');modes.setAttribute('aria-label',mapText('检索范围','Search range'));const buttons=[];for(const [mode,zh,en]of [['cases','原文案例','Primary cases'],['all','全部知识','All knowledge'],['saved','我的待读','Saved'],['changed','打开后有更新','Changed since opened']]){const b=button(mapText(zh,en),()=>{expertLibraryState.mode=mode;expertLibraryState.limit=12;paint();});b.dataset.libraryMode=mode;buttons.push(b);modes.append(b);}tools.append(search,modes);root.append(tools);
 const status=element('p','','expert-library-status');status.setAttribute('role','status');status.setAttribute('aria-live','polite');const results=element('div','','expert-library-results');root.append(status,results);const more=button(mapText('再显示12项','Show 12 more'),()=>{expertLibraryState.limit+=12;paint();});more.className='expert-library-more';more.hidden=true;root.append(more);
 root.append(element('p',mapText('检索当前已展示的研究资料；日期表示资料整理或原文核对，不表示论文发表。待读与打开记录仅保存在本浏览器。','Search currently displayed research material. Dates reflect editing or source checks, not publication. Saved and opened records stay in this browser.'),'expert-library-note'));parent.append(root);
 let index=null;
 const paint=()=>{
  if(!index)return;const saved=expertSavedIds(),opened=expertOpenedCards(),q=expertLibraryState.query.trim().toLocaleLowerCase(),tokens=q.split(/\s+/).filter(Boolean),topicMap=new Map(index.topics.map(t=>[t.id,t]));
  for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.libraryMode===expertLibraryState.mode));
  const mode=expertLibraryState.mode;if(mode==='all'&&!q){status.textContent=mapText('输入方法、论文或问题跨专题查找；也可直接浏览案例与待读。','Search across topics by method, paper or question, or browse cases and saved items.');results.replaceChildren();more.hidden=true;return;}let cards=index.cards.filter(c=>mode==='all'||mode==='cases'&&c.kind==='case'||mode==='saved'&&saved.has(c.id)||mode==='changed'&&opened[c.id]&&opened[c.id]!==c.hash);
   cards=cards.map(c=>{const topic=topicMap.get(c.topic),head=(title(c)+' '+title(topic)).toLocaleLowerCase(),body=(textOf(c,'body')+' '+textOf(c,'search_text')+' '+c.sources.map(s=>s.title).join(' ')).toLocaleLowerCase();return {c,score:tokens.reduce((n,t)=>n+(head.includes(t)?4:body.includes(t)?1:0),0),matches:tokens.every(t=>head.includes(t)||body.includes(t))};}).filter(r=>r.matches).sort((a,b)=>b.score-a.score||a.c.topic.localeCompare(b.c.topic)||a.c.title_zh.localeCompare(b.c.title_zh));
  status.textContent=cards.length+mapText(' 项匹配 · 显示 ',' matches · Showing ')+Math.min(cards.length,expertLibraryState.limit);results.replaceChildren();more.hidden=cards.length<=expertLibraryState.limit;
  for(const {c}of cards.slice(0,expertLibraryState.limit)){
   const topic=topicMap.get(c.topic),item=element('article','','expert-library-result'),top=element('div','','expert-library-result-top');top.append(element('span',title(topic),'expert-library-topic'));
   const depth=element('span',c.review_depth==='sections'?mapText('含章节核对','Selected sections checked'):mapText('摘要级记录','Abstract-level record'),'expert-proof-badge');depth.dataset.depth=c.review_depth==='sections'?'section':'abstract';top.append(depth);if(opened[c.id]&&opened[c.id]!==c.hash)top.append(element('span',mapText('资料已更新','Material changed'),'expert-library-updated'));item.append(top);
   const link=element('a',title(c),'expert-library-title'),url=new URL('topic.html'+readingQuery(c.topic),location.href);url.hash=c.anchor;link.href=url.pathname+url.search+url.hash;link.addEventListener('click',()=>rememberExpertOpen(c));item.append(link);
    const lines=(textOf(c,'body')+'\n'+textOf(c,'search_text')).split('\n').filter(Boolean),matching=lines.find(t=>tokens.length&&tokens.some(q=>t.toLocaleLowerCase().includes(q)))||lines[0]||'';item.append(element('p',matching.length>230?matching.slice(0,230)+'…':matching,'expert-library-excerpt'));
   const bottom=element('div','','expert-library-result-bottom'),sources=element('div','','expert-library-sources');for(const source of c.sources.slice(0,2)){const a=element('a',source.title+' ↗');a.href=safeUrl(source.url);a.target='_blank';a.rel='noopener noreferrer';a.title=(state.locale==='en'?source.locator_en:source.locator_zh)+' · '+source.checked_at;sources.append(a);}if(c.sources.length>2)sources.append(element('span','+'+(c.sources.length-2)+mapText(' 个依据',' sources'),'meta'));bottom.append(sources,expertSaveButton(c.id));item.append(bottom);results.append(item);
  }
  if(!cards.length)results.append(element('p',mode==='saved'?mapText('尚未保存案例。可在任意专题或检索结果中加入待读。','No saved items. Save a case from any topic or result.'):mode==='changed'?mapText('已打开的资料暂无内容变化；未打开的资料不计入此范围。','No content changes among opened items; unopened material is outside this range.'):mapText('当前资料中没有匹配项；可切换“全部知识”或调整关键词。没有命中不代表该技术不存在。','No match in this material. Try All knowledge or another term. This is not evidence that a technique does not exist.'),'expert-library-empty'));
 };
 search.addEventListener('input',()=>{expertLibraryState.query=search.value;expertLibraryState.limit=12;paint();});root.addEventListener('click',e=>{if(e.target.closest('[data-save-card]'))requestAnimationFrame(paint);});
 const load=()=>{status.textContent=mapText('正在读取当前版本…','Reading current revision…');expertLibraryRead(revision).then(value=>{if(!root.isConnected||state.revision!==revision)return;index=value;counts.textContent=value.topics.length+mapText(' 个专题 · ',' topics · ')+value.cards.length+mapText(' 条可定位资料',' reachable entries');paint();document.dispatchEvent(new Event('lri:sections-changed'));}).catch(()=>{if(!root.isConnected)return;status.textContent=mapText('跨专题索引暂不可用，上方专题目录仍可正常使用。','Cross-topic index unavailable; the topic directory above remains available.');status.append(button(mapText('重试索引','Retry index'),()=>{status.replaceChildren();load();}));});};load();
}

const topicCatalogState={query:'',target:'',method:''};
function renderTopicCatalog(){
 const root=$('topic-catalog');
 if(!root||topicPage()||!state.data.compression_topics?.length)return;
 const context=[state.revision,state.locale,state.period,state.scope].join('|');
 if(root.dataset.catalogContext===context&&root.children.length)return;
 root.dataset.catalogContext=context;root.replaceChildren();
 const heading=element('header','','topic-catalog-head');
 heading.append(element('p',mapText('持续研究 · 专题目录','CONTINUOUS RESEARCH · TOPICS'),'science-eyebrow'),element('h3',mapText('技术专题','Research topics')),element('p',mapText('按研究问题查找专题，直接阅读原理、技术路线、原文结果与比较判断。','Find a topic by research question and open its principles, methods, primary results and comparisons.')));
 const mapLink=element('a',mapText('查看技术地图 →','View the technology map →'));mapLink.href='#view-topics';mapLink.dataset.view='topics';heading.append(mapLink);root.append(heading);
 globalThis.CCNTrainingFree?.entry(heading,state.locale);
 const topics=ordered(state.data.compression_topics),controls=element('div','','topic-catalog-controls');
 const search=element('input');search.type='search';search.id='topic-catalog-query';search.value=topicCatalogState.query;search.placeholder=mapText('搜索专题或研究问题，例如 权重、量化、KV','Search topics or questions, e.g. weights, quantization, KV');search.setAttribute('aria-label',mapText('搜索技术专题','Search research topics'));
 const filter=(field,labelText,allText)=>{const select=element('select');select.setAttribute('aria-label',labelText);const all=element('option',allText);all.value='';select.append(all);const seen=new Set();for(const topic of topics){const id=topic[field];if(seen.has(id))continue;seen.add(id);const option=element('option',title(mapTerm(id)));option.value=id;select.append(option);}return select;};
 const target=filter('target_term_id',mapText('专题压缩对象','Topic compression target'),mapText('全部对象','All targets')),method=filter('method_term_id',mapText('专题技术路线','Topic research method'),mapText('全部路线','All methods'));
 target.value=topicCatalogState.target;method.value=topicCatalogState.method;
 const reset=button(mapText('重置','Reset'),()=>{topicCatalogState.query='';topicCatalogState.target='';topicCatalogState.method='';search.value='';target.value='';method.value='';paint();});reset.setAttribute('aria-label',mapText('重置专题筛选','Reset topic filters'));
 controls.append(search,target,method,reset);root.append(controls);
 const status=element('p','','topic-catalog-status');status.setAttribute('role','status');status.setAttribute('aria-live','polite');const grid=element('div','','topic-catalog-grid');root.append(status,grid);
 const paint=()=>{
  const tokens=topicCatalogState.query.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const selected=topics.filter(topic=>(!topicCatalogState.target||topic.target_term_id===topicCatalogState.target)&&(!topicCatalogState.method||topic.method_term_id===topicCatalogState.method)&&tokens.every(token=>[title(topic),textOf(topic,'question'),title(mapTerm(topic.target_term_id)),title(mapTerm(topic.method_term_id))].join(' ').toLocaleLowerCase().includes(token)));
  status.textContent=mapText('显示 ','Showing ')+selected.length+' / '+topics.length+mapText(' 个专题',' topics');grid.replaceChildren();reset.disabled=!topicCatalogState.query&&!topicCatalogState.target&&!topicCatalogState.method;
  for(const topic of selected){const card=element('article','','topic-catalog-card');card.dataset.catalogTopic=topic.compression_topic_id;card.append(element('p',title(mapTerm(topic.target_term_id))+' · '+title(mapTerm(topic.method_term_id)),'topic-catalog-tags'));const titleNode=element('h4');titleNode.append(scientificLink(topic.target_term_id,topic.method_term_id,title(topic)+' →'));card.append(titleNode,element('p',textOf(topic,'question')));if(topic.reviewed_at)card.append(element('small',mapText('资料核对 ','Materials checked ')+topic.reviewed_at));grid.append(card);}
  if(!selected.length)grid.append(element('p',mapText('没有匹配的专题，请调整关键词或筛选条件。','No matching topics. Adjust the keywords or filters.')));
 };
 search.addEventListener('input',()=>{topicCatalogState.query=search.value;paint();});target.addEventListener('change',()=>{topicCatalogState.target=target.value;paint();});method.addEventListener('change',()=>{topicCatalogState.method=method.value;paint();});paint();
 renderExpertLibrary(root);
 const references=element('footer','','topic-library-references');references.id='map-references';references.dataset.sectionOutline='false';renderFoundationLink(references);
 for(const id of ['precision','kv_eviction']){const term=mapTerm(id);if(term?.source_url)external(references,term.source_url,mapText(id==='precision'?'模型压缩分类综述 ↗':'KV Cache 管理综述 ↗',id==='precision'?'Model-compression taxonomy survey ↗':'KV cache management survey ↗'));}root.append(references);
 document.dispatchEvent(new Event('lri:sections-changed'));
}

function renderMapObjectMatrix(parent,methods){
 const topics=ordered(state.data.compression_topics||[]),methodIds=new Set(methods.map(row=>row.term_id));
 const targets=ordered(state.data.map_terms.filter(row=>row.facet_id==='target'&&topics.some(topic=>topic.target_term_id===row.term_id)));
 const section=element('section','','compression-map-objects');section.setAttribute('aria-labelledby','map-object-matrix-title');
 section.append(element('h4',mapText('压缩对象 × 根技术','Compression targets × core techniques')));section.children[0].id='map-object-matrix-title';
 section.append(element('p',mapText('横向看采用什么技术，纵向看压缩什么对象；格内名称与技术专题一致。','Read across for the technique and down for the compression target. Cell names match the research topics.'),'compression-map-matrix-intro'));
 const wrap=element('div','','compression-map-matrix-scroll');wrap.setAttribute('role','region');wrap.setAttribute('aria-labelledby','map-object-matrix-title');wrap.setAttribute('tabindex','0');
 const table=element('table','','compression-map-matrix');
 const caption=element('caption',mapText('对象与技术的交叉关系；这是专题对应表，不表示各项技术成熟度相同。','Target–technique correspondence; entries do not imply equal technical maturity.'));table.append(caption);
 const head=element('thead'),headRow=element('tr'),corner=element('th',mapText('压缩对象','Compression target'));corner.setAttribute('scope','col');headRow.append(corner);
 for(const method of methods){const th=element('th',title(method));th.setAttribute('scope','col');th.dataset.mapMethod=method.term_id;headRow.append(th);}head.append(headRow);table.append(head);
 const body=element('tbody');
 const topicName=topic=>{const name=element('span',title(topic),'compression-map-topic-name');name.dataset.mapCorrespondence=topic.compression_topic_id;return name;};
 for(const target of targets){
  const tr=element('tr');tr.dataset.mapObject=target.term_id;const label=element('th');label.setAttribute('scope','row');label.append(element('strong',title(target)));tr.append(label);
  for(const method of methods){const td=element('td');td.dataset.mapObject=target.term_id;td.dataset.mapMethod=method.term_id;const matches=topics.filter(topic=>topic.target_term_id===target.term_id&&topic.method_term_id===method.term_id);if(matches.length)for(const topic of matches)td.append(topicName(topic));else td.append(element('span',mapText('暂无对应专题','No topic yet'),'compression-map-matrix-empty'));tr.append(td);}body.append(tr);
 }table.append(body);wrap.append(table);section.append(wrap);
 const distillation=mapTerm('distillation');if(distillation)section.append(element('p',textOf(distillation,'boundary'),'compression-map-matrix-note'));
 const extra=topics.filter(topic=>!methodIds.has(topic.method_term_id));
 if(extra.length){const extensions=element('div','','compression-map-object-extensions');extensions.append(element('h5',mapText('关联方向','Related directions')));for(const target of targets){const matches=extra.filter(topic=>topic.target_term_id===target.term_id);if(!matches.length)continue;const row=element('div','','compression-map-extension-row');row.append(element('strong',title(target)));const list=element('div');for(const topic of matches)list.append(topicName(topic));row.append(list);extensions.append(row);}section.append(extensions);}parent.append(section);
}
function renderScientificMap(){
 const parent=$('scientific-map');parent.replaceChildren();if(!state.data.map_facets?.length)return;
 const methods=['precision','selection','distillation','factorization'].map(mapTerm).filter(Boolean);
 const header=element('header','','compression-map-heading');
 header.append(element('p',mapText('INFERENCE COMPRESSION · 技术全景','INFERENCE COMPRESSION · LANDSCAPE'),'science-eyebrow'),element('h3',mapText('推理压缩的四类核心技术','Four core techniques for inference compression')),element('p',mapText('看清压缩从哪里发生，以及四类技术之间的区别。','See what each technique changes and how the four approaches differ.')));parent.append(header);
 const figure=element('figure','','compression-map-figure');figure.setAttribute('aria-labelledby','compression-map-caption');
 const root=element('div',mapText('推理压缩','Inference compression'),'compression-map-root');figure.append(root);
 const grid=element('div','','compression-map-branches');
 for(const [index,method] of methods.entries()){
  const card=element('section','','compression-map-branch');card.id='route-'+method.term_id;card.dataset.mapRoute=method.term_id;card.dataset.sectionOutline='false';card.setAttribute('aria-labelledby',card.id+'-title');
  const top=element('div','','compression-map-branch-top');top.append(element('span',String(index+1).padStart(2,'0'),'compression-map-number'),LRICompressionVisuals.icon(method.term_id,28));card.append(top);
  const heading=element('h4',title(method));heading.id=card.id+'-title';card.append(heading,element('p',textOf(method,'map_summary')||textOf(method,'description'),'compression-map-summary'));
  card.append(element('div',textOf(method,'map_notation'),'compression-map-notation'),element('p',textOf(method,'map_caveat')||textOf(method,'boundary'),'compression-map-caveat'));grid.append(card);
 }figure.append(grid);
 const caption=element('figcaption',mapText('四类技术可组合：例如用蒸馏恢复量化或剪枝后的质量。模型表示、模型结构与训练方法属于不同层面。','The techniques can combine: distillation can recover quality after quantization or pruning. Representation, architecture and training operate at different levels.'));caption.id='compression-map-caption';figure.append(caption);parent.append(figure);
 renderMapObjectMatrix(parent,methods);
 const next=element('div','','compression-map-next');next.append(element('p',mapText('查原理、方法、论文和效果，进入技术专题。','Open research topics for principles, methods, papers and results.')));const link=element('a',mapText('进入技术专题 →','Explore research topics →'));link.href='#view-library';link.dataset.view='library';next.append(link);parent.append(next);
 document.dispatchEvent(new Event('lri:sections-changed'));
}

function renderSelectors() {
  const periods=$('period-filter'); periods.replaceChildren();
  for(const row of state.data.trend_periods.filter(row=>row.month>='2026-10').sort((a,b)=>b.month.localeCompare(a.month))) {
    const option=element('option',row.month+(isOngoingCalendarMonth(row)?' · '+label('ongoing'):''));
    option.value=row.period_id;
    periods.append(option);
  }
  periods.value=state.period;
  const scopes=$('scope-filter'); scopes.replaceChildren();
  for(const row of preferredMonthlyScopes(ordered(state.scopes))) { const option=element('option',title(row)); option.value=row.scope_id; scopes.append(option); }
  scopes.value=state.scope;
  const objects=$('object-filter'); objects.replaceChildren(element('option',label('all_objects'))); objects.options[0].value='';
  for(const row of state.data.objects) { const option=element('option',title(row)); option.value=row.object_id; objects.append(option); }
  objects.value=state.object;
}
function renderScope() {
  renderMonthlyEditionJump();
  renderOverview(); renderMonthlyDirections(); renderEvidence();
  const detail=$('scope-detail'); detail.replaceChildren(); const scope=currentScope();
  $('scope-retry').hidden=!state.scopeError;
  if(state.scopeError)$('monthly-status').textContent=label('scope_read_failed');
  else if(state.scopeBusy)$('monthly-status').textContent=label('loading');
  else if(!scope)$('monthly-status').textContent=label('no_scope');
  else $('monthly-status').textContent=title(scope)+' · '+label('sample_boundary')+' · '+label(state.scopeReady?'ready':'loading')+(scope.coverage_note?' · '+scope.coverage_note:'');
  if(!scope){detail.append(element('p',label(state.scopeError?'scope_read_failed':state.scopeBusy?'loading':'scope_empty_help'),'reader-note'));return;}
  field(detail,'scope_window',scope.window_start+' — '+scope.window_end);
  field(detail,'month_basis',enumLabel('basis_',scope.month_basis)); field(detail,'coverage',scope.coverage_note);
  field(detail,'source_pool',enumLabel('pool_',scope.source_pool)); field(detail,'selection_rule',scope.selection_rule); field(detail,'dedup_rule',scope.dedup_rule);
  field(detail,'collected_at',scope.collected_at); field(detail,'review_status',enumLabel('status_',scope.status));
}
function renderMap() {
  renderLineages();renderScientificMap();if(state.view==='library')renderTopicCatalog();renderDirectionDetail();
}
function renderSelection() {
  renderOverview(); renderMonthlyDirections();renderReadingContext();
  const cell=currentCell(); $('selection-title').textContent=cell?(scientificFocusTitle()||cellTitle(cell)):label(state.all?'all_techniques':'choose_direction'); $('selection-status').textContent=label('candidate_boundary');if(state.focusTarget&&!topicPage()){const route=scientificLink(state.focusTarget,state.focusMechanism,'打开完整研究专题 →');$('selection-title').append(document.createTextNode(' · '),route);}
  const detail=$('cell-review'); detail.replaceChildren(); detail.hidden=!cell;
  if(cell) {
    const review=currentReview(cell.cell_id);
    if(state.scopeReady&&review) {
      if(state.focusTarget)detail.append(element('p',mapText('兼容细格复核：'+cellTitle(cell)+'。该记录不是新版专题的全部事件统计。','Legacy cell review: '+cellTitle(cell)+'. This record is not the event count for the entire scientific topic.'),'meta'));
      detail.append(element('h4',label('technical_analysis'))); field(detail,'highlight',review.highlight); field(detail,'samples',review.sample_count);
      detail.append(element('p',enumLabel('direction_',review.direction),'meta'));
      const more=element('details'); more.append(element('summary',label('review_details')));
      field(more,'change_kind',enumLabel('change_',review.change_kind)); field(more,'question',review.next_question); field(more,'review_status',enumLabel('status_',review.status)); detail.append(more);
    }
    else detail.append(element('p',label(state.scopeError?'scope_read_failed':state.scopeBusy?'loading':'no_scope')));
  }
  const parent=$('technique-cards'); parent.replaceChildren(); const rows=visibleTechniques();
  if(!rows.length)parent.append(element('p',label(state.cell||state.object||state.all?'no_candidates':'choose_help')));
  for(const row of rows) {
    const card=element('article','','card');card.dataset.techniqueId=row.technique_id; card.append(element('h3',title(row))); field(card,'mechanism',row.mechanism); field(card,'boundary',row.boundary); card.append(element('p',label(row.verification_status==='primary_mechanism_checked'?'mechanism_checked':'candidate'),'meta'));
    const actions=element('div','','actions');
    for(const reference of state.data.source_refs.filter(item=>item.technique_id===row.technique_id)){
      const source=sourceById(reference.source_id);external(actions,source?.canonical_url,label('primary_url'));
      field(card,'review_depth',enumLabel('depth_',reference.checked_scope));field(card,'checked_at',reference.checked_at);
    }
    if(row.source_document_id)actions.append(button(label('source_context'),()=>openDocument(row.source_document_id))); card.append(actions); parent.append(card);
  }
  renderDisclosureStatus();ensureOpenedDisclosuresLoaded();
}
function selectCell(id,view='topics') {
  if(!state.revision)return;state.focusTarget='';state.focusMechanism='';state.focusCells=[]; const cell=state.data.cells.find(row=>row.cell_id===id); must(Boolean(cell),'Unknown selected cell');
  state.cell=id; state.object=cell.object_id; state.method=cell.method_id; state.all=false; resetDetails(); resetEvidence();
  renderSelectors(); renderMap(); renderSelection(); controls(true); showView(view,true);
  if(view==='topics'){$('technique-disclosure').open=true;$('direction-detail').setAttribute('tabindex','-1');$('direction-detail').focus({preventScroll:true});$('direction-detail').scrollIntoView({block:'start'});}
  else{$('selection-title').setAttribute('tabindex','-1');$('selection-title').focus({preventScroll:true});}
  loadEvidence(0);
}
function selectMonthlyFocus(target='',mechanism=''){
 if(!state.revision)return;
 if(target){const cells=selectScientificFocus(target,mechanism);must(cells?.length,'Unavailable monthly topic');state.cell=cells[0].cell_id;state.object=cells[0].object_id;state.method=cells[0].method_id;state.all=false;}
 else{state.focusTarget='';state.focusMechanism='';state.focusCells=[];state.cell='';state.object='';state.method='';state.all=true;}
 state.directionMode=false;persistTopicScope();resetDetails();resetEvidence();renderSelectors();renderSelection();controls(true);showView('updates',true);renderEvidence();loadEvidence(0);
}
function renderMonthlyDirections() {
  const parent=$('monthly-directions'); parent.replaceChildren();parent.hidden=false;
  const targets=ordered(state.data.map_terms.filter(row=>row.facet_id==='target'&&!row.parent_term_id)),methods=ordered(state.data.map_terms.filter(row=>['mechanism','construction'].includes(row.facet_id)));
  const coverage=element('div','','topic-monthly-coverage');
  coverage.append(element('h4',state.period+mapText(' · 技术地图相关动态',' · Technology-map updates')),element('p',mapText("按压缩对象浏览已收录进展。跨对象的研究可关联多个专题，已审阅资料与待审阅候选分别展示。","Browse developments by compression target. Work spanning several targets may link to multiple topics; reviewed material and candidates are shown separately."),'meta'));
  if(state.scopeReady){const summary=element('div','','direction-stats');for(const target of targets){const rows=(state.topicScopeLinks||[]).filter(row=>row.compression_topic_id.startsWith(target.term_id+'-')),all=new Set(rows.map(row=>row.evidence_id)),reviewed=new Set(rows.filter(row=>row.review_status==='primary_review').map(row=>row.evidence_id));const card=element('div');card.append(element('strong',title(target)),element('span',all.size+mapText(' 项已收录 · ',' collected · ')+reviewed.size+mapText(' 项已审阅',' reviewed')));summary.append(card);}coverage.append(summary);}parent.append(coverage);
  const grid=element('div','','wb-direction-filters');
  for(const target of targets){const group=element('section');group.append(element('h4',title(target)));const ids=scientificTechniqueIds(target.term_id);for(const method of methods){if(!state.data.compression_topics?.some(row=>row.target_term_id===target.term_id&&row.method_term_id===method.term_id))continue;const select=button(title(method)+' · '+topicEventsFor(target.term_id+'-'+method.term_id).length,()=>selectMonthlyFocus(target.term_id,method.term_id),true);select.dataset.monthlyScientific=target.term_id+'-'+method.term_id;select.setAttribute('aria-pressed',String(state.focusTarget===target.term_id&&state.focusMechanism===method.term_id));group.append(select);}grid.append(group);}parent.append(grid);
  const reset=button(mapText('清除技术筛选','Clear technical filter'),()=>selectMonthlyFocus(),true);parent.append(reset);
  if(state.cell)return;
  const legacy=disclosure('monthly-legacy-filter',mapText('旧版分类筛选','Legacy category filters'));parent.append(legacy);
  if(!state.scopeReady) { parent.append(element('p',label(state.scopeError?'scope_read_failed':state.scopeBusy?'loading':'no_scope'))); return; }
  const rows=ordered(state.data.cells).filter(cell=>!state.object||cell.object_id===state.object).map(cell=>({cell,review:currentReview(cell.cell_id)})).filter(row=>row.review?.sample_count>0);
  if(!rows.length) { parent.append(element('p',label('monthly_direction_gap'))); return; }
  const list=element('ul');
  // Canonical order preserves the taxonomy; sample counts are not a popularity ranking.
  for(const {cell,review} of rows) {
    const li=element('li'),select=button(cellTitle(cell),()=>selectCell(cell.cell_id,'updates'),true);
    select.dataset.monthlyCell=cell.cell_id; li.append(select,element('span',' — '+label('samples')+': '+review.sample_count)); list.append(li);
  }legacy.append(list);
}
function renderEvidence() {
  renderReadingContext();refreshSynthesis();
  if(!topicPage()&&state.scopeReady&&(!state.cell||Boolean(state.focusTarget)))globalThis.LRICompressionMonthly?.refresh({revision:state.revision,period:state.period,scope:state.scope,locale:state.locale,topicId:state.focusTarget?compressionTopicId():'',topics:state.data.compression_topics,associations:state.topicScopeLinks});
  else globalThis.LRICompressionMonthly?.reset();
  const parent=$('evidence-cards'); parent.replaceChildren(); $('evidence-retry').hidden=!(state.evidenceError||state.paperSummaryError);
  if(!state.scopeReady)$('evidence-status').textContent=label(state.scopeError?'scope_read_failed':state.scopeBusy?'loading':'no_scope');
  else if(state.evidenceBusy)$('evidence-status').textContent=state.evidenceProgress?label('related_read_progress')+' '+state.evidenceProgress.loaded+' / '+state.evidenceProgress.total:label('loading');
  else if(state.evidenceError)$('evidence-status').textContent=label(state.cell?'evidence_read_failed':'related_read_failed');
  else if(!state.evidence.length)$('evidence-status').textContent=state.focusTarget?mapText("本月暂未收录该专题的相关进展，可切换月份；专题中的原理与代表文献仍可阅读。","No related developments have been collected for this topic this month. Try another month; principles and representative papers remain available."):label(state.cell?'no_evidence_samples':'related_scope_empty');
  else $('evidence-status').textContent=(state.evidenceOffset+1)+'–'+(state.evidenceOffset+state.evidence.length)+' / '+state.evidencePage.total+' · '+label('evidence_events')+' · '+label('related_scope_only');
  const papers=state.evidence.filter(row=>/^https:\/\/arxiv\.org\/abs\//.test(row.source.canonical_url)),summarized=papers.filter(row=>row.paperSummary).length;
  $('paper-summary-status').textContent=state.paperSummaryError?label('paper_summary_failed')+' · '+state.paperSummaryError:papers.length?label('paper_summary_page')+' '+summarized+' / '+papers.length+' · '+label('paper_summary_order'):'';
  $('paper-summary-status').setAttribute('role',state.paperSummaryError?'alert':'status');
  for(const {placement,placements=[placement],item,source,paperSummary,summaryKeywords=[],topicBinding} of state.evidence) {
    const card=element('article','','card monthly-research-card');
    const mechanismHead=paperSummary?textOf(paperSummary,'innovation').split(/[；;。]/)[0]:'';
    const paperName=ordered(summaryKeywords).map(row=>textOf(row,'keyword'))[0]||'';
    card.dataset.evidenceId=item.evidence_id;card.dataset.reviewed=String(Boolean(paperSummary));
    card.append(element('h3',paperSummary?(paperName+'｜'+(mechanismHead.length>70?mechanismHead.slice(0,70)+'…':mechanismHead)):(source.title||source.canonical_url)));
    card.append(element('p',enumLabel('date_',item.date_kind)+' · '+(item.event_date||label('pending'))+(item.observed_version?' · '+item.observed_version:''),'meta'),element('p',paperSummary?enumLabel('paper_review_',paperSummary.review_status):enumLabel('status_',item.status),'meta'));
    const nativeTopics=(state.topicScopeLinks||[]).filter(row=>row.evidence_id===item.evidence_id);const topicTags=element('div','','direction-neighbors');for(const binding of nativeTopics){const topic=state.data.compression_topics.find(row=>row.compression_topic_id===binding.compression_topic_id);if(topic){const link=scientificLink(topic.target_term_id,topic.method_term_id,title(topic));link.dataset.evidenceTopic=topic.compression_topic_id;topicTags.append(link);}}if(nativeTopics.length)card.append(topicTags);
    if(topicBinding)card.append(element('p',(topicBinding.review_status==='primary_review'?'原文审阅后关联':'待审阅候选 · 标题 / 旧版本线索')+' · '+topicBinding.association_note,'topic-binding-label'+(topicBinding.review_status==='title_candidate'?' is-candidate':'')));
    const cellIds=new Set(placements.map(link=>link.cell_id));
    const isPaper=/^https:\/\/arxiv\.org\/abs\//.test(source.canonical_url);
    if(paperSummary) {
      const sentence=field(card,'paper_one_sentence',textOf(paperSummary,'one_sentence'));sentence.className='monthly-one-sentence';
      const cite=element('a',' ['+source.canonical_url.split('/').at(-1).replace(/v\d+$/,'')+paperSummary.observed_version+']');cite.href=safeUrl(paperSummary.evidence_url);cite.target='_blank';cite.rel='noopener noreferrer';cite.setAttribute('aria-label',label('paper_citation')+' '+paperSummary.observed_version);sentence.append(cite);
      field(card,'paper_keywords',ordered(summaryKeywords).map(row=>textOf(row,'keyword')).join(' · '));
      const read=disclosure('paper-'+paperSummary.summary_id,label('paper_read_more'));
      field(read,'paper_background',textOf(paperSummary,'background')).className='monthly-fact-field';
      field(read,'paper_innovation',textOf(paperSummary,'innovation')).className='monthly-fact-field';
      field(read,'paper_results',textOf(paperSummary,'results')).className='monthly-fact-field';
      read.append(element('p',enumLabel('paper_review_',paperSummary.review_status)+' · '+paperSummary.observed_version+' · '+paperSummary.reviewed_at+' · '+paperSummary.evidence_locator,'meta'));
      external(read,paperSummary.evidence_url,label('paper_review_source'));card.append(read);
    } else if(isPaper)card.append(element('p',label(state.paperSummaryError?'paper_summary_unavailable':'paper_summary_pending'),'meta'));
    else {
      field(card,item.status==='public_metadata_candidate'?'candidate_classification':'mechanism',[...new Set(placements.map(link=>link.mechanism_summary).filter(Boolean))].join('\n'));

    }
    const actions=element('div','','actions'); external(actions,source.canonical_url,label('primary_url')); if(item.source_document_id)actions.append(button(label('source_context'),()=>openDocument(item.source_document_id))); card.append(actions); parent.append(card);
    const more=element('details'); more.append(element('summary',label('evidence_details')));
    const legacyTags=element('p');legacyTags.append(element('strong',mapText('历史索引标签（待按文献分类复核）：','Historical index labels (pending literature classification review): ')),document.createTextNode(ordered(state.data.cells).filter(cell=>cellIds.has(cell.cell_id)).map(cellTitle).join(' · ')));if(cellIds.size)more.append(legacyTags);if(topicBinding){more.append(element('p',topicBinding.association_note));external(more,topicBinding.classification_basis,'专题归类依据 →');}
    field(more,item.status==='public_metadata_candidate'?'candidate_classification':'mechanism',[...new Set(placements.map(link=>link.mechanism_summary).filter(Boolean))].join('\n'));
    field(more,'boundary',[...new Set(placements.map(link=>link.limitation).filter(Boolean))].join('\n'));
    field(more,'paper_original_title',source.title||source.canonical_url);
    field(more,'evidence_status',enumLabel('status_',item.status)); field(more,'provenance_kind',enumLabel('provenance_',item.provenance_kind));
    field(more,'date_kind',enumLabel('date_',item.date_kind)); field(more,item.date_kind==='source_declared_date'?'publication_date_unverified':'publication_date',item.publication_date); field(more,'event_date',item.event_date); field(more,'date_precision',enumLabel('precision_',item.date_precision)); field(more,'observed_version',item.observed_version);
    field(more,item.status==='public_metadata_candidate'?'metadata_checked_at':'verified_at',item.verified_at); field(more,'source_revision',item.source_revision);
    for(const link of placements) {
      field(more,'stage',cellTitle(state.data.cells.find(cell=>cell.cell_id===link.cell_id))+' · '+enumLabel('stage_',link.stage));
      field(more,'placement_status',enumLabel('status_',link.status)); field(more,'question',link.validation_question);
    }card.append(more);
  }controls(Boolean(state.revision));
}
function validateEvidenceLink(row,scope,period) {
  must(row.scope_id===scope&&row.period_id===period&&typeof row.evidence_id==='string'&&row.evidence_id&&typeof row.link_id==='string'&&row.link_id&&state.data.cells.some(cell=>cell.cell_id===row.cell_id)&&row.scope_cell_key===scope+'__'+row.cell_id,'Invalid evidence placement scope');
  // TableGit stages are descriptive text, including "prefill/decode" and
  // profiling-to-deployment descriptions; reject empty and training-only rows.
  must(typeof row.stage==='string'&&row.stage.trim().length>0&&row.stage.length<=200&&!['training','training_only'].includes(row.stage.trim().toLowerCase().replace(/[ -]+/g,'_')),'Invalid inference evidence stage');
}
function validateEvidenceRevision(result,revision) {
  if(result.revision!==undefined)must(result.revision===revision,'Evidence revision mismatch');
}

// Reviews are independent of candidate metadata and tied to the observed version.
// Failure in this optional layer must not erase the underlying event list.
async function paperSummaryIndex(revision,period) {
  if(state.paperIndexCache?.revision===revision&&state.paperIndexCache.period===period)return state.paperIndexCache.index;
  const index=new Map();let offset=0,total=null;
  for(;;) {
    const result=await page('paper_summary_events','period_id',period,revision,{offset,limit:100});validateEvidenceRevision(result,revision);
    const meta=result.page;
    must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&meta.total<=2000&&typeof meta.truncated==='boolean'&&Array.isArray(result.records)&&result.records.length<=100,'Invalid paper-summary index page');
    if(total===null)total=meta.total;else must(total===meta.total,'Paper-summary index total changed');
    must(meta.offset===undefined||meta.offset===offset,'Paper-summary index offset drift');
    for(const row of result.records) {
      must(row.period_id===period&&row.evidence_id&&row.source_id&&/^v\d+$/.test(row.observed_version)&&row.summary_id===row.source_id+'__'+row.observed_version&&!index.has(row.evidence_id),'Invalid or repeated paper-summary binding');
      index.set(row.evidence_id,row);
    }
    must(index.size<=total&&meta.truncated===(index.size<total)&&(result.records.length>0||total===0),'Incomplete paper-summary index');
    if(!meta.truncated)break;
    must(Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===offset+result.records.length&&meta.nextOffset>offset,'Invalid paper-summary index cursor');offset=meta.nextOffset;
  }
  state.paperIndexCache={revision,period,index};return index;
}
async function hydratePaperSummaries(evidence,revision,index) {
  const bindings=evidence.map(row=>index.get(row.item.evidence_id)).filter(Boolean),ids=[...new Set(bindings.map(row=>row.summary_id))];
  if(!ids.length)return evidence;
  for(const row of evidence) {
    const binding=index.get(row.item.evidence_id);if(!binding)continue;
    must(binding.source_id===row.item.source_id&&binding.observed_version===row.item.observed_version&&binding.period_id===row.item.event_date.slice(0,7),'Paper-summary event version mismatch');
  }
  const result=await LRITableGit.loadRowsByKeys('ic_paper_summaries',ids,revision);validateEvidenceRevision(result,revision);assertBusiness(result.records);
  must(result.records.length===ids.length&&new Set(result.records.map(row=>row.summary_id)).size===ids.length&&result.records.every(row=>ids.includes(row.summary_id)),'Missing paper-summary record');
  const summaries=new Map(result.records.map(row=>[row.summary_id,row]));
  for(const row of result.records) {
    must(row.summary_id===row.source_id+'__'+row.observed_version&&Number.isSafeInteger(row.keyword_count)&&row.keyword_count>=1&&row.keyword_count<=8&&['primary_abstract_checked','method_results_checked'].includes(row.review_status),'Invalid paper-summary review contract');
    for(const key of ['one_sentence','background','innovation','results'])must(typeof row[key+'_zh']==='string'&&row[key+'_zh'].trim(),'Incomplete paper-summary text');
    safeUrl(row.evidence_url);must(row.evidence_locator&&/^\d{4}-\d{2}-\d{2}$/.test(row.reviewed_at),'Missing paper-summary provenance');
  }
  const keywordIds=result.records.flatMap(row=>Array.from({length:row.keyword_count},(_,i)=>row.summary_id+'__'+i));
  const keywords=await LRITableGit.loadRowsByKeys('ic_paper_summary_keywords',keywordIds,revision);validateEvidenceRevision(keywords,revision);assertBusiness(keywords.records);
  must(keywords.records.length===keywordIds.length&&new Set(keywords.records.map(row=>row.keyword_id)).size===keywordIds.length,'Missing paper-summary keywords');
  for(const row of keywords.records)must(summaries.has(row.summary_id)&&keywordIds.includes(row.keyword_id)&&Number.isSafeInteger(row.position)&&row.position>=0&&row.position<summaries.get(row.summary_id).keyword_count&&row.keyword_id===row.summary_id+'__'+row.position&&typeof row.keyword_zh==='string'&&row.keyword_zh.trim(),'Invalid paper-summary keyword');
  return evidence.map(row=>{const binding=index.get(row.item.evidence_id);if(!binding)return row;const summary=summaries.get(binding.summary_id);must(summary.source_id===row.item.source_id&&summary.observed_version===row.item.observed_version,'Paper-summary source mismatch');return {...row,paperSummary:summary,summaryKeywords:keywords.records.filter(word=>word.summary_id===summary.summary_id)};});
}
function summaryReadError(error) { return String(error.message||error).replace(/https?:\/\/\S+/g,'[URL]').slice(0,200); }

async function loadRelatedEvidence(offset=0) {
  if(!state.revision||!state.scopeReady||(state.cell&&!state.focusCells.length))return;
  const request=++state.evidenceEpoch,revision=state.revision,scope=state.scope,period=state.period,object=state.object,focusKey=JSON.stringify(state.focusCells);
  const active=()=>request===state.evidenceEpoch&&revision===state.revision&&scope===state.scope&&period===state.period&&object===state.object&&focusKey===JSON.stringify(state.focusCells)&&(!state.cell||state.focusCells.length>0)&&state.scopeReady;
  state.evidenceBusy=true; state.evidenceError=false; state.paperSummaryError=''; state.evidence=[]; state.evidencePage=null; state.evidenceOffset=offset; state.evidenceProgress=null; renderEvidence();
  try {
    must(Number.isSafeInteger(offset)&&offset>=0,'Invalid evidence event offset');
    must(!object||state.data.objects.some(row=>row.object_id===object),'Unknown evidence object');
    let links=state.relatedCache?.revision===revision&&state.relatedCache.scope===scope&&state.relatedCache.period===period?state.relatedCache.links:null;
    if(!links) {
      links=[]; let cursor=0,total=null; const seen=new Set();
      for(;;) {
        const result=await page('monthly_evidence_cells','scope_id',scope,revision,{offset:cursor,limit:100});
        if(!active())return; validateEvidenceRevision(result,revision);
        const meta=result.page;
        must(meta&&Number.isSafeInteger(meta.total)&&meta.total>=0&&typeof meta.truncated==='boolean'&&Array.isArray(result.records)&&result.records.length<=100,'Invalid scope evidence page');
        must(meta.total<=2000,'Scope evidence limit exceeded (2000)');
        if(total===null)total=meta.total; else must(meta.total===total,'Scope evidence total changed');
        if(meta.offset!==undefined)must(meta.offset===cursor,'Scope evidence offset drift');
        for(const link of result.records) { validateEvidenceLink(link,scope,period); must(!seen.has(link.link_id),'Repeated scope evidence placement'); seen.add(link.link_id); links.push(link); }
        must(links.length<=total&&(result.records.length>0||total===0),'Scope evidence pagination made no progress');
        state.evidenceProgress={loaded:links.length,total}; renderEvidence();
        must(meta.truncated===(links.length<total),'Incomplete scope evidence pagination');
        if(!meta.truncated) { must(links.length===total,'Incomplete scope evidence total'); break; }
        must(Number.isSafeInteger(meta.nextOffset)&&meta.nextOffset===cursor+result.records.length&&meta.nextOffset>cursor&&meta.nextOffset<total,'Invalid scope evidence pagination cursor');
        cursor=meta.nextOffset;
      }
      if(!active())return; state.relatedCache={revision,scope,period,links};
    }
    const grouped=new Map();
    for(const link of ordered(links)) {
      if(!grouped.has(link.evidence_id))grouped.set(link.evidence_id,{evidence_id:link.evidence_id,placements:[]});
      grouped.get(link.evidence_id).placements.push(link);
    }
    let paperIndex=null;
    try { paperIndex=await paperSummaryIndex(revision,period); }catch(error){if(!active())return;state.paperSummaryError=summaryReadError(error);}
    if(!active())return;
    const events=[...grouped.values()].filter(event=>state.focusCells.length?event.placements.some(link=>state.focusCells.includes(link.cell_id)):!object||event.placements.some(link=>state.data.cells.find(cell=>cell.cell_id===link.cell_id).object_id===object));
    if(paperIndex)events.sort((a,b)=>Number(paperIndex.has(b.evidence_id))-Number(paperIndex.has(a.evidence_id)));
    const selected=events.slice(offset,offset+20),ids=selected.map(event=>event.evidence_id);
    must(offset===0||offset<events.length,'Evidence event page is outside the selected scope');
    let evidence=[];
    if(ids.length) {
      const items=await LRITableGit.loadRowsByKeys('ic_evidence_items',ids,revision);
      if(!active())return; validateEvidenceRevision(items,revision); assertBusiness(items.records);
      must(items.records.length===ids.length&&new Set(items.records.map(row=>row.evidence_id)).size===ids.length&&items.records.every(row=>ids.includes(row.evidence_id)&&typeof row.source_id==='string'&&row.source_id),'Missing or mismatched evidence item');
      const sourceIds=[...new Set(items.records.map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',sourceIds,revision,['source_id','business_id','title','canonical_url']);
      if(!active())return; validateEvidenceRevision(sources,revision);
      must(sources.records.length===sourceIds.length&&new Set(sources.records.map(row=>row.source_id)).size===sourceIds.length&&sources.records.every(row=>sourceIds.includes(row.source_id)&&row.business_id==='cloud-core'),'Missing or mismatched canonical source');
      const itemMap=new Map(items.records.map(row=>[row.evidence_id,row])),sourceMap=new Map(sources.records.map(row=>[row.source_id,row]));
      evidence=selected.map(event=>{const item=itemMap.get(event.evidence_id),source=sourceMap.get(item.source_id);safeUrl(source.canonical_url);return {placements:event.placements,placement:event.placements[0],item,source};});
    }
    if(!active())return;
    if(paperIndex)try { evidence=await hydratePaperSummaries(evidence,revision,paperIndex); }catch(error){if(!active())return;state.paperSummaryError=summaryReadError(error);}
    if(!active())return;
    state.evidence=evidence; state.evidencePage={total:events.length,offset,limit:20,truncated:offset+evidence.length<events.length,nextOffset:offset+evidence.length}; state.evidenceBusy=false; state.evidenceProgress=null; renderEvidence();
  } catch(error) { if(!active())return; if(fatal(error))fail(error); else { state.evidenceBusy=false; state.evidenceError=true; state.evidenceProgress=null; renderEvidence(); } }
}
async function loadEvidence(offset=0) {
  if(topicPage())return; // Period evidence belongs to the updates reader.
  if(!state.revision||!state.scopeReady)return;
  if(state.focusTarget)return loadCompressionTopicEvidence(offset);
  if(!state.cell&&!state.object&&state.data.compression_topics?.length&&Array.isArray(state.topicScopeLinks))return loadCompressionTopicEvidence(offset,true);
  if(!state.cell||state.focusCells.length)return loadRelatedEvidence(offset);
  const request=++state.evidenceEpoch,revision=state.revision,scope=state.scope,cell=state.cell,period=state.period,object=state.object;
  const active=()=>request===state.evidenceEpoch&&revision===state.revision&&scope===state.scope&&cell===state.cell&&period===state.period&&object===state.object&&state.scopeReady;
  state.evidenceBusy=true; state.evidenceError=false; state.paperSummaryError=''; state.evidence=[]; state.evidencePage=null; state.evidenceOffset=offset; renderEvidence();
  try {
    const result=await page('monthly_evidence_cells','scope_cell_key',scope+'__'+cell,revision,{offset,limit:20});
    if(!active())return; validateEvidenceRevision(result,revision);
    must(result.records.every(row=>row.scope_id===scope&&row.period_id===period&&row.cell_id===cell&&row.scope_cell_key===scope+'__'+cell),'Invalid evidence placement scope');
    for(const link of result.records)validateEvidenceLink(link,scope,period);
    const ids=[...new Set(result.records.map(row=>row.evidence_id))],items=await LRITableGit.loadRowsByKeys('ic_evidence_items',ids,revision); assertBusiness(items.records); must(items.records.length===ids.length,'Missing evidence item');
    if(!active())return; validateEvidenceRevision(items,revision); must(new Set(items.records.map(row=>row.evidence_id)).size===ids.length&&items.records.every(row=>ids.includes(row.evidence_id)&&typeof row.source_id==='string'&&row.source_id),'Mismatched evidence item');
    const sourceIds=[...new Set(items.records.map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',sourceIds,revision,['source_id','business_id','title','canonical_url']);
    if(!active())return; validateEvidenceRevision(sources,revision);
    must(sources.records.length===sourceIds.length&&sources.records.every(row=>row.business_id==='cloud-core'),'Missing canonical source');
    must(new Set(sources.records.map(row=>row.source_id)).size===sourceIds.length&&sources.records.every(row=>sourceIds.includes(row.source_id)),'Mismatched canonical source');
    const itemMap=new Map(items.records.map(row=>[row.evidence_id,row])),sourceMap=new Map(sources.records.map(row=>[row.source_id,row]));
    let evidence=result.records.map(placement=>{ const item=itemMap.get(placement.evidence_id),source=sourceMap.get(item.source_id); safeUrl(source.canonical_url); return {placement,item,source}; });
    if(request!==state.evidenceEpoch||revision!==state.revision||scope!==state.scope||cell!==state.cell||period!==state.period||object!==state.object)return;
    try { const index=await paperSummaryIndex(revision,period);if(!active())return;evidence=await hydratePaperSummaries(evidence,revision,index); }catch(error){if(!active())return;state.paperSummaryError=summaryReadError(error);}
    if(!active())return;
    state.evidence=evidence; state.evidencePage=result.page; state.evidenceBusy=false; renderEvidence();
  }catch(error) { if(!active())return; if(fatal(error))fail(error); else { state.evidenceBusy=false; state.evidenceError=true; renderEvidence(); } }
}
function validateReviews(records,scope,period) {
  const cells=new Set(state.data.cells.map(row=>row.cell_id));
  must(records.length===cells.size&&new Set(records.map(row=>row.cell_id)).size===cells.size,'Monthly scope must cover canonical cells exactly once');
  for(const row of records)must(row.scope_id===scope&&row.period_id===period&&cells.has(row.cell_id)&&row.scope_cell_key===scope+'__'+row.cell_id&&Number.isSafeInteger(row.sample_count)&&row.sample_count>=0,'Invalid monthly review scope');
  return ordered(records);
}
async function scopeRows(period,revision) { const result=await page('monthly_scopes','period_id',period,revision); must(!result.page.truncated&&result.records.every(row=>row.period_id===period),'Invalid monthly scope list'); return ordered(result.records); }
function preferredMonthlyScopes(scopes) {
  const reviewed=scopes.filter(row=>row.status==='reviewed_sample'&&row.digest_json);
  if(!reviewed.length)return scopes;
  reviewed.sort((a,b)=>b.window_end.localeCompare(a.window_end)||b.collected_at.localeCompare(a.collected_at)||(b.position||0)-(a.position||0));
  return [...reviewed,...scopes.filter(row=>!reviewed.includes(row))];
}
// A cloud review may be published before its monthly report. Only bind the
// report to a cloud permalink if that month is in the collected catalog.
function explicitReportMonth(params){
  return params.get('month')||params.get('scope')?.match(/^ic-(\d{4}-\d{2})-/)?.[1]||'';
}
function catalogReportMonth(periods,reviewMonth){
  const months=periods.filter(row=>!/template|uncollected/i.test(row.source_status)).map(row=>row.period_id);
  return months.includes(reviewMonth)?reviewMonth:months.sort().at(-1)||'';
}
async function readTopicMonth(topicId,revision,period,preferredScope,reviewMonth=''){
  if(!period){
    const periods=await small('trend_periods',revision);
    period=catalogReportMonth(periods,reviewMonth);
  }
  if(!/^\d{4}-\d{2}$/.test(period||''))return {edition:null,papers:[]};
  const scopes=preferredMonthlyScopes(await scopeRows(period,revision));
  const edition=preferredScope?scopes.find(row=>row.scope_id===preferredScope):scopes[0];
  if(!edition)return {edition:null,papers:[]};
  const refs=[];
  let offset=0;
  for(;;){
    const result=await page('monthly_route_evidence','scope_id',edition.scope_id,revision,{offset});
    must(result.revision===revision,'Monthly topic evidence revision mismatch');
    must(result.records.every(row=>row.scope_id===edition.scope_id&&row.period_id===period),'Invalid monthly topic evidence scope');
    refs.push(...result.records.filter(row=>row.compression_topic_id===topicId));
    if(!result.page.truncated)break;
    must(result.records.length>0&&result.page.nextOffset===offset+result.records.length,'Invalid monthly topic evidence cursor');
    offset=result.page.nextOffset;
  }
  if(!refs.length)return {edition,papers:[]};
  const summaryIds=[...new Set(refs.map(row=>row.summary_id))],eventIds=[...new Set(refs.map(row=>row.evidence_id))];
  const audited=edition.digest_json&&JSON.parse(edition.digest_json).candidate_audit;
  const [summaries,events,stories]=await Promise.all([
    LRITableGit.loadRowsByKeys('ic_paper_summaries',summaryIds,revision),
    LRITableGit.loadRowsByKeys('ic_evidence_items',eventIds,revision),
    audited?LRITableGit.loadRowsByKeys('ic_monthly_route_insights',[...new Set(refs.map(r=>r.story_id))],revision):null
  ]);
  must(summaries.revision===revision&&events.revision===revision,'Monthly topic detail revision mismatch');
  assertBusiness(summaries.records);assertBusiness(events.records);
  const bySummary=new Map(summaries.records.map(row=>[row.summary_id,row]));
  const byEvent=new Map(events.records.map(row=>[row.evidence_id,row]));
  must(bySummary.size===summaryIds.length&&byEvent.size===eventIds.length,'Incomplete monthly topic evidence');
  const entries=refs.map(ref=>{
    const summary=bySummary.get(ref.summary_id),event=byEvent.get(ref.evidence_id);
    must(summary&&event&&summary.source_id===ref.source_id&&event.source_id===ref.source_id&&summary.observed_version===ref.observed_version&&event.observed_version===ref.observed_version,'Monthly topic evidence source or version mismatch');
    must(event.event_date>=edition.window_start&&event.event_date<=edition.window_end&&
      ['primary_abstract_checked','method_results_checked'].includes(summary.review_status)&&summary.evidence_locator&&summary.reviewed_at,'Monthly topic evidence date or review mismatch');
    safeUrl(summary.evidence_url);
    const story=stories?.records.find(r=>r.story_id===ref.story_id&&r.scope_id===edition.scope_id);
    return {ref,summary,event,story};
  });
  entries.sort((a,b)=>a.summary.review_status.localeCompare(b.summary.review_status)||b.event.event_date.localeCompare(a.event.event_date)||a.ref.position-b.ref.position);
  const sources=new Set();
  return {edition,papers:entries.filter(({ref})=>{if(sources.has(ref.source_id))return false;sources.add(ref.source_id);return true;})};
}
async function loadTopicMonth(request,revision,topicId){
  const active=()=>request===state.epoch&&revision===state.revision&&topicId===compressionTopicId();
  try{
    const month=await readTopicMonth(topicId,revision,state.period,state.scope,selectedReviewMonth());
    if(!active())return;
    state.topicMonth=month;
    if(month.edition){state.period=month.edition.period_id;state.scope=month.edition.scope_id;}
  }catch(error){if(!active())return;state.topicMonth={error};}
  renderDirectionDetail();
}
function monthlyEditionJump(scopes, current, period, view, href) {
  if(!['updates','home'].includes(view))return null;
  const active=scopes.find(row=>row.scope_id===current);
  const latest=preferredMonthlyScopes(scopes)[0];
  if(!active||latest?.status!=='reviewed_sample'||!latest.digest_json||latest.scope_id===current)return null;
  const target=new URL(href);
  target.searchParams.set('month',period);
  target.searchParams.set('scope',latest.scope_id);
  target.hash='view-'+view;
  return {active,latest,href:target.pathname+target.search+target.hash};
}
function renderMonthlyEditionJump() {
  const notice=$('monthly-edition-jump');if(!notice)return;
  const edition=monthlyEditionJump(state.scopes,state.scope,state.period,state.view,location.href);
  notice.hidden=!edition;notice.replaceChildren();
  if(!edition)return;
  notice.setAttribute('aria-label',mapText('月报版本','Monthly report edition'));
  const current=element('p',mapText('正在查看旧版 · ','Viewing an earlier edition · ')+title(edition.active));
  const link=element('a',mapText('查看最新审阅版 →','Open latest reviewed edition →'));
  link.href=edition.href;
  link.title=title(edition.latest);
  notice.append(current,link);
}
async function reviewRows(scope,period,revision) { const result=await page('monthly_cell_reviews','scope_id',scope,revision); must(!result.page.truncated,'Monthly review pagination requires repair'); return validateReviews(result.records,scope,period); }
async function loadScope(scope=state.scope) {
  if(!state.revision||!scope)return; const request=++state.scopeEpoch,revision=state.revision,period=state.period;
  state.scope=scope; state.topicScopeLinks=[];state.scopeReady=false; state.scopeBusy=true; state.scopeError=false; state.reviews=[]; resetEvidence(); resetDetails(); renderSelectors(); renderScope(); renderMap(); renderSelection(); controls(true);
  try {
    const [records,topicLinks]=await Promise.all([reviewRows(scope,period,revision),topicScopeRows(scope,period,revision)]);
    if(request!==state.scopeEpoch||revision!==state.revision||scope!==state.scope||period!==state.period)return;
    state.reviews=records;state.topicScopeLinks=topicLinks;state.scopeReady=true;persistTopicScope(); state.scopeBusy=false; renderScope(); renderMap(); renderSelection(); controls(true); await loadEvidence(0);
  }catch(error) { if(request!==state.scopeEpoch||revision!==state.revision)return; if(fatal(error))fail(error); else { state.scopeBusy=false; state.scopeError=true; renderScope(); controls(true); } }
}
async function loadPeriod(period=state.period,preferredScope='') {
  if(!state.revision||!period)return; const request=++state.periodEpoch,revision=state.revision;
  state.scopeEpoch++; state.legacyEpoch++; state.period=period; state.scope=''; state.scopes=[]; state.reviews=[]; state.scopeReady=false; state.scopeBusy=true; state.scopeError=false; state.legacy=[]; state.legacyPeriod=''; state.legacyBusy=false; $('monthly-rows').replaceChildren(); $('legacy-status').textContent=''; resetEvidence(); resetDetails(); renderSelectors(); renderScope(); renderMap(); renderSelection(); controls(true);
  try {
    const scopes=await scopeRows(period,revision);
    if(request!==state.periodEpoch||revision!==state.revision||period!==state.period)return;
    state.scopes=preferredMonthlyScopes(scopes); state.scopeBusy=false; state.scope=state.scopes.some(row=>row.scope_id===preferredScope)?preferredScope:state.scopes[0]?.scope_id||'';
  if(state.readerMode==='sources'){renderViewPurpose();renderChannels();if(!state.sourceStatusError)$('runtime-status').textContent=mapText('','Current source category ready · Other categories load on demand');return;}
  renderSelectors(); renderScope(); controls(true); if(state.scope)await loadScope(state.scope);
  }catch(error) { if(request!==state.periodEpoch||revision!==state.revision)return; if(fatal(error))fail(error); else { state.scopeBusy=false; state.scopeError=true; renderScope(); controls(true); } }
}
async function chooseDefaultPeriod(revision,request) {
  const periods=[...state.data.trend_periods].sort((a,b)=>b.month.localeCompare(a.month));
  for(const period of periods.filter(row=>!/template|uncollected/i.test(row.source_status))) {
    const scopes=await scopeRows(period.period_id,revision); if(request!==state.epoch)return '';
    for(const scope of preferredMonthlyScopes(scopes)) { const reviews=await reviewRows(scope.scope_id,period.period_id,revision); if(request!==state.epoch)return null; if(reviews.some(row=>row.sample_count>0))return {period:period.period_id,scope:scope.scope_id}; }
  }return {period:'',scope:''};
}
function renderLegacy() {
  const body=$('monthly-rows'); body.replaceChildren();
  const visible=state.data.cells.filter(cell=>(!state.object||cell.object_id===state.object)&&state.legacy.some(row=>row.cell_id===cell.cell_id));
  $('legacy-table').hidden=state.legacyBusy||visible.length===0;
  for(const cell of visible) {
    const row=state.legacy.find(item=>item.cell_id===cell.cell_id),tr=element('tr'),heading=element('th',cellTitle(cell)); heading.scope='row'; tr.append(heading);
    for(const key of ['month_start_count','month_end_count','monthly_added_count','growth_rate','accepted_count','github_added_count','stars_score'])tr.append(element('td',row?.[key]??'—'));
    tr.append(element('td',row?[row.trend_change||'—',row.status,row.review_note].filter(Boolean).join(' · '):label('pending'))); body.append(tr);
  }
  $('legacy-status').textContent=label(state.legacyBusy?'loading':state.legacyPeriod?(state.legacy.length?'observations_boundary':'legacy_empty_help'):'legacy_not_loaded');
}
async function loadLegacy() {
  if(!state.revision)return; const request=++state.legacyEpoch,revision=state.revision,period=state.period; state.legacyBusy=true; state.legacy=[]; renderLegacy();
  try {
    const result=await page('trend_observations','period_id',period,revision);
    const cells=new Set(state.data.cells.map(row=>row.cell_id));
    must(!result.page.truncated&&result.records.every(row=>row.period_id===period&&cells.has(row.cell_id))&&new Set(result.records.map(row=>row.cell_id)).size===result.records.length,'Invalid legacy observation scope');
    if(request!==state.legacyEpoch||revision!==state.revision||period!==state.period)return; state.legacy=result.records; state.legacyPeriod=period; state.legacyBusy=false; renderLegacy();
  }catch(error) { if(request!==state.legacyEpoch||revision!==state.revision)return; if(fatal(error))fail(error); else { state.legacyBusy=false; $('legacy-status').textContent=label('scope_read_failed'); } }
}
function renderTasks() {
  const stages=state.data.flywheel_stages; $('flywheel-path').textContent=stages.map(title).join(' → ')+(stages.length?' → '+title(stages[0]):'');
  const rules=$('flywheel-rules'); rules.replaceChildren(); for(const row of stages) { const li=element('li'); li.append(element('strong',title(row))); field(li,'entry',row.entry_rule); field(li,'exit',row.exit_rule); rules.append(li); }
  const parent=$('task-cards'); parent.replaceChildren(); for(const row of state.data.tasks) { const card=element('article','','card'); card.append(element('h3',title(row))); field(card,'question',row.question||row.hypothesis); field(card,'test_design',row.validation_plan||row.validation_contract); field(card,'metrics',row.metrics); field(card,'acceptance',row.acceptance_rule); card.append(element('p',label('proposed'),'meta')); parent.append(card); }
  $('measurement-status').textContent=label(state.data.measurementCount||state.data.decisionCount?'measurements_boundary':'no_measurements');
  const contract=$('benchmark-contract'); contract.replaceChildren(); for(const row of state.data.evaluation_dimensions)field(contract,title(row),row.contract);
}
function renderNotes() { const parent=$('review-notes'); parent.replaceChildren(); for(const row of state.data.review_notes) { const p=element('p'); p.append(element('strong',title(row)+': '),document.createTextNode(row.resolution||row.rule||row.detail||'')); parent.append(p); } }
function renderDocument(navigate=true) {
  if(!state.document)return; const row=state.document,detail=$('document-detail'),close=button(label('close'),()=>{state.detailEpoch++;state.document=null;detail.hidden=true;detail.replaceChildren();});
  detail.replaceChildren(close,element('h3',row.title),element('p',label('source_only'),'reader-note'),element('p',mapText("以下为历史笔记原文，其中统计、实验结果与观点尚需结合原始来源复核。","The following are original historical notes. Statistics, experimental results and interpretations still require review against their primary sources."),'direction-note'),element('pre',row.body)); detail.hidden=false; if(navigate)showView('reports',true);
}
function renderReadingContext() {
  const parent=$('reading-context');if(!state.profile){parent.textContent=label('loading');return;}
  const period=state.data.trend_periods.find(row=>row.period_id===state.period),scope=currentScope(),cell=currentCell();
  const object=state.data.objects.find(row=>row.object_id===state.object);
  const focus=scientificFocusTitle()||(cell?cellTitle(cell):object?title(object):label('all_directions'));
  const count=state.scopeReady&&state.evidencePage?state.evidencePage.total:state.scopeReady?mapText('按需读取本期事件','Read current events on demand'):label(state.scopeBusy?'loading':'pending');
  parent.textContent=label('period')+': '+(period?.month||label('pending'))+' · '+label('reading_focus')+': '+focus+' · '+label('registered_items')+': '+count+' · '+label('collected_at')+': '+(scope?.collected_at||label('pending'));
}
function renderDisclosureStatus() {
  if(!state.profile)return;
  const summary=(id,key,value)=>{const node=$(id)?.querySelector('summary');if(node)node.textContent=label(key)+' · '+value;};
  const count=n=>n+' '+label('entries_unit');
  summary('source-collection-details','actual_source_screening',count(state.data.source_scans.length));
  summary('representative-routes','historical_lineages',count(visibleLineages().length));
  summary('technique-disclosure','related_techniques',count(visibleTechniques().length));
  summary('current-source-readings','checked_source_details',count(visibleFindings(true).length));
  summary('scope-disclosure','scope_contract',label(state.scopeReady?'ready':state.scopeBusy?'loading':'no_scope'));
  summary('source-panel','source_documents',count(relevantDocumentIds().length)+(state.documentPending?' · '+label('loading'):''));
  summary('legacy-panel','legacy_statistics',label(state.legacyBusy?'loading':state.legacyPeriod?(state.legacy.length?'ready':'no_comparable_snapshots'):'expand_to_load'));
  summary('task-disclosure','suggested_tasks',count(state.data.tasks.length));
  summary('benchmark-disclosure','contract',count(state.data.evaluation_dimensions.length));
  summary('flywheel-disclosure','flywheel_rules',count(state.data.flywheel_stages.length));
  summary('governance-disclosure','governance',count(state.data.review_notes.length));
  if(state.documentListKey)$('document-status').textContent=$('document-list').children.length?$('document-list').children.length+' · '+label('source_only'):label('documents_empty_help');
  else if(!state.documentPending&&!$('document-status').textContent)$('document-status').textContent=label('documents_expand_help');
}
function documentContextKey() { return JSON.stringify([state.revision,state.object,state.cell,relevantDocumentIds().sort()]); }
async function loadExpandedDocuments(force=false) {
  if(!$('source-panel').open)return;
  if(!state.revision){$('document-status').textContent=label('loading');return;}
  const key=documentContextKey();
  if(!force&&state.documentListKey===key)return;
  if(state.documentPending?.key===key&&state.documentPending.ticket===state.listEpoch)return state.documentPending.promise;
  const promise=loadDocuments(),pending={key,ticket:state.listEpoch,promise};state.documentPending=pending;renderDisclosureStatus();
  try {await promise;if(pending.ticket===state.listEpoch&&key===documentContextKey()&&($('document-list').children.length||!relevantDocumentIds().length))state.documentListKey=key;}
  finally {if(state.documentPending===pending)state.documentPending=null;renderDisclosureStatus();}
}
async function loadExpandedLegacy(force=false) {
  if(!$('legacy-panel').open)return;
  if(!state.revision||!state.period){$('legacy-status').textContent=label(state.revision?'no_scope':'loading');return;}
  if(state.legacyBusy)return;
  if(!force&&state.legacyPeriod===state.period){renderLegacy();renderDisclosureStatus();return;}
  await loadLegacy();renderDisclosureStatus();
}
function ensureOpenedDisclosuresLoaded() {
  if($('source-panel').open)loadExpandedDocuments();
  if($('legacy-panel').open)loadExpandedLegacy();
}
function render() {
  document.querySelectorAll('[data-i18n-aria-label]').forEach(node=>node.setAttribute('aria-label',label(node.dataset.i18nAriaLabel)));
  if(!state.profile){if(state.directoryReady)renderChannels();return;} $('topic-title').textContent=state.profile['payload_'+state.locale].title; $('topic-summary').textContent=state.profile['payload_'+state.locale].summary;
  renderSelectors(); renderScope(); renderMap(); renderSelection(); renderEvidence(); if(state.legacyPeriod||state.legacyBusy)renderLegacy(); renderChannels(); renderSourceScans(); renderAscend(); renderTasks(); renderNotes(); renderReports(); renderDocument(false); showView(state.view);
  $('runtime-status').textContent=label('snapshot_ready'); controls(true);renderReadingContext();renderDisclosureStatus();ensureOpenedDisclosuresLoaded();
}
function relevantDocumentIds() {
  const filtered=state.cell||state.object,rows=filtered?visibleTechniques():state.data.techniques,ids=rows.map(row=>row.source_document_id).filter(Boolean);
  ids.push(...state.evidence.map(row=>row.item.source_document_id).filter(Boolean)); if(!filtered)ids.push(...state.data.review_notes.map(row=>row.source_document_id),...state.data.trend_periods.map(row=>row.source_document_id));
  return [...new Set(ids)].filter(Boolean);
}
async function loadDocuments() {
  if(!state.revision)return; resetDetails(); const request=++state.listEpoch,revision=state.revision; $('document-status').textContent=label('loading');
  try { const ids=relevantDocumentIds(); if(!ids.length){$('document-status').textContent=label('no_candidates');return;}
    const result=await LRITableGit.loadRowsByKeys('cloud_core_documents',ids,revision,['document_id','business_id','title','review_status','logical_path']);
    if(request!==state.listEpoch||revision!==state.revision)return; must(result.records.length===ids.length&&result.records.every(row=>row.business_id==='cloud-core'),'Missing source document');
    const list=$('document-list'); list.replaceChildren(); for(const row of result.records){const p=element('p');p.append(button(row.title,()=>openDocument(row.document_id)));list.append(p);} $('document-status').textContent=String(result.records.length)+' · '+label('source_only');
  }catch(error){if(request!==state.listEpoch||revision!==state.revision)return;if(fatal(error))fail(error);else $('document-status').textContent=label('read_failed');}
}
async function openDocument(id) {
  if(!state.revision)return; const request=++state.detailEpoch,revision=state.revision,detail=$('document-detail'); state.document=null; detail.hidden=true; detail.replaceChildren();
  try { const result=await LRITableGit.loadRowsByKeys('cloud_core_documents',[id],revision);
    if(request!==state.detailEpoch||revision!==state.revision)return; const row=result.records[0]; must(result.records.length===1&&row.business_id==='cloud-core'&&typeof row.body==='string','Missing source document');
    state.document=row; renderDocument(); detail.scrollIntoView({block:'start'});
  }catch(error){if(request!==state.detailEpoch||revision!==state.revision)return;if(fatal(error))fail(error);else $('document-status').textContent=label('read_failed');}
}
async function loadSourcePreview(request,revision) {
  const group=state.domain;
  if(group!=='hotspot')return; // Other groups retain their complete ecosystem contract.
  const read=async(table)=>{const result=await LRITableGit.loadTablePage(table,{filterField:'ui_group',filterValue:group,expectedRevision:revision,offset:0,limit:100});validateEvidenceRevision(result,revision);must(!result.page.truncated&&result.records.every(row=>row.ui_group===group),'Incomplete source preview');assertBusiness(result.records);return result.records;};
  const [channels,families]=await Promise.all([read('ic_channels'),read('ic_source_families')]);
  if(request!==state.epoch)return;
  const memberships=await LRITableGit.loadRowsByValues('ic_channel_families','family_id',families.map(row=>row.family_id),revision);
  validateEvidenceRevision(memberships,revision);assertBusiness(memberships.records);
  const ids=[...new Set(channels.map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']);
  if(request!==state.epoch)return;validateEvidenceRevision(sources,revision);
  must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)&&row.title),'Missing preview canonical source');
  for(const source of sources.records)safeUrl(source.canonical_url);
  const data={...Object.fromEntries(collectionNames.map(name=>[name,[]])),...Object.fromEntries(directoryNames.map(name=>[name,[]])),channels,source_families:families,channel_families:memberships.records,primarySources:sources.records,legacyChannels:[],ascendAssessments:[],collection_runs:[],collection_retrievals:[],collection_run_id:'',measurementCount:0,decisionCount:0};
  LRIGroupedSources.validate(data);
  state.data=data;state.revision=revision;state.directoryReady=true;state.directoryPartial=true;
  renderChannels();$('runtime-status').textContent=mapText('信源已显示，正在补充完整目录与采集状态…','Sources available; completing the catalog and collection status…');
  (globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-source-content'));
}

async function loadDirectory(request) {
  $('runtime-status').textContent=label('directory_loading');
  const deferred=!topicPage()&&(document.body.dataset.compressionMonthly==='true'||state.view!=='sources');state.directoryDeferred=deferred;
  const metadata=await LRITableGit.loadTableMetadata(topicPage()||deferred?'ic_compression_topics':'ic_channels');if(request!==state.epoch)return null;
  const revision=metadata.revision;
  if(!topicPage()&&!deferred)await loadSourcePreview(request,revision);
  if(request!==state.epoch)return null;
  const rows=topicPage()||deferred?directoryNames.map(()=>[]):await boundedRead(directoryNames,name=>loadCatalog(name,revision));if(request!==state.epoch)return null;
  const data={...Object.fromEntries(collectionNames.map(name=>[name,[]])),...Object.fromEntries(directoryNames.map((name,i)=>[name,rows[i]])),legacyChannels:[],ascendAssessments:[],primarySources:[],collection_runs:[],collection_retrievals:[],collection_run_id:'',measurementCount:0,decisionCount:0};
  validateResearch(data); LRIGroupedSources.validate(data);
  const ids=[...new Set(data.channels.map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']);
  if(request!==state.epoch)return null;validateEvidenceRevision(sources,revision);
  must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)&&typeof row.title==='string'&&row.title),'Missing canonical channel source');
  for(const source of sources.records)safeUrl(source.canonical_url);
  data.primarySources=sources.records;state.data=data;state.revision=revision;state.directoryReady=!deferred;state.directoryPartial=false;state.directoryData=data;state.directoryRevision=revision;$('topic-title').textContent=label('eyebrow');
  renderChannels();if(!deferred)(globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-source-content'));$('runtime-status').textContent=label('directory_ready');$('reading-context').textContent=label('directory_ready');
  return data;
}
async function topicRows(table,revision) {
  const rows=[];let offset=0;
  for(;;){const result=await LRITableGit.loadTablePage(table,{filterField:'topic_id',filterValue:'cloud_core',expectedRevision:revision,offset,limit:100});validateEvidenceRevision(result,revision);
    must(result.records.every(row=>row.topic_id==='cloud_core'),'Cross-topic workbench row');rows.push(...result.records);must(rows.length<=1000,'Topic workbench row limit exceeded');
    if(!result.page.truncated)return rows;must(result.records.length>0&&result.page.nextOffset===offset+result.records.length,'Invalid topic workbench cursor');offset=result.page.nextOffset;
  }
}
// Read only the active source category; research and historical audits are demand-loaded.
function emptyReaderData(){return {...Object.fromEntries(collectionNames.map(name=>[name,[]])),...Object.fromEntries(directoryNames.map(name=>[name,[]])),legacyChannels:[],ascendAssessments:[],primarySources:[],collection_runs:[],collection_retrievals:[],collection_run_id:'',measurementCount:0,decisionCount:0};}
async function readSourceGroup(group,revision,request,first=null){
  const read=async(name,seed=null)=>{
    const records=[],seen=new Set();let offset=0,total=null;
    for(;;){
      const result=seed||await LRITableGit.loadTablePage('ic_'+name,{filterField:'ui_group',filterValue:group,expectedRevision:revision,offset,limit:100});seed=null;
      if(request!==state.epoch)return null;validateEvidenceRevision(result,revision);assertBusiness(result.records);
      const meta=result.page;must(meta&&Number.isSafeInteger(meta.total)&&meta.total<=2000&&typeof meta.truncated==='boolean','Invalid source category page');
      if(total===null)total=meta.total;else must(total===meta.total,'Source category total changed');
      for(const row of result.records){const key=row[name==='channels'?'channel_id':'family_id'];must(row.ui_group===group&&key&&!seen.has(key),'Invalid source category identity');seen.add(key);records.push(row);}
      must(records.length<=total&&meta.truncated===(records.length<total),'Incomplete source category');
      if(!meta.truncated)return ordered(records);
      must(result.records.length>0&&meta.nextOffset===offset+result.records.length,'Invalid source category cursor');offset=meta.nextOffset;
    }
  };
  if(typeof globalThis.LRICloudSemanticRead==='function'){
    const channels=await read('channels',first);if(request!==state.epoch||!channels)return null;
    const batch=await LRICloudSemanticRead('sources',revision,{group,channels});if(request!==state.epoch)return null;
    validateEvidenceRevision(batch,revision);
    const g=batch.groups,ids=[...new Set(channels.map(row=>row.source_id))];
    assertBusiness(g.source_families);assertBusiness(g.channel_families);assertBusiness(g.industry_source_scopes||[]);
    must(g.profiles.length===1&&g.profiles[0].payload_zh?.title&&g.profiles[0].payload_en?.title,'Missing localized cloud-core profile');
    must(g.primarySources.length===ids.length&&new Set(g.primarySources.map(row=>row.source_id)).size===ids.length&&g.primarySources.every(row=>ids.includes(row.source_id)&&row.title),'Missing category canonical source');
    for(const source of g.primarySources)safeUrl(source.canonical_url);
    const data={...emptyReaderData(),...g,channels,industry_source_scopes:g.industry_source_scopes||[]};LRIGroupedSources.validate(data);return data;
  }
  const [channels,families]=await Promise.all([read('channels',first),read('source_families')]);if(request!==state.epoch||!channels||!families)return null;
  const ids=[...new Set(channels.map(row=>row.source_id))],fids=families.map(row=>row.family_id);
  const [memberships,sources,scopes]=await Promise.all([
    LRITableGit.loadRowsByValues('ic_channel_families','family_id',fids,revision),
    LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']),
    group==='industry'?LRITableGit.loadRowsByKeys('ic_industry_source_scopes',fids,revision):Promise.resolve({revision,records:[]})
  ]);if(request!==state.epoch)return null;
  for(const result of [memberships,sources,scopes])validateEvidenceRevision(result,revision);assertBusiness(memberships.records);assertBusiness(scopes.records);
  must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)&&row.title),'Missing category canonical source');
  for(const source of sources.records)safeUrl(source.canonical_url);
  const data={...emptyReaderData(),channels,source_families:families,channel_families:memberships.records,industry_source_scopes:scopes.records,primarySources:sources.records};LRIGroupedSources.validate(data);return data;
}
async function showSourceGroup(group,first=null){
  const request=state.epoch,revision=state.revision,key=revision+'__'+group;
  if(!state.sourceGroups.has(key)){
    if(!state.sourcePending.has(key)){const pending=readSourceGroup(group,revision,request,first).finally(()=>{if(state.sourcePending.get(key)===pending)state.sourcePending.delete(key);});state.sourcePending.set(key,pending);}
    const data=await state.sourcePending.get(key);if(!data||request!==state.epoch)return;state.sourceGroups.set(key,data);
  }
  if(request!==state.epoch||revision!==state.revision||state.readerMode!=='sources')return;
  const data=state.sourceGroups.get(key),discovery={collection_runs:state.data.collection_runs||[],collection_run_id:state.data.collection_run_id||'',collection_retrievals:state.data.collection_retrievals||[]},groups=['academic','industry','hotspot'].map(name=>state.sourceGroups.get(revision+'__'+name)).filter(Boolean),combined={...emptyReaderData(),...discovery};
  const sourceKeys={channels:r=>r.channel_id,source_families:r=>r.family_id,channel_families:r=>r.membership_id||r.channel_id+'__'+r.family_id,industry_source_scopes:r=>r.family_id,primarySources:r=>r.source_id,channel_categories:r=>r.link_id||r.channel_id+'__'+r.category_id,source_categories:r=>r.category_id};
  for(const [field,keyOf] of Object.entries(sourceKeys))combined[field]=[...new Map(groups.flatMap(g=>g[field]||[]).map(row=>[keyOf(row),row])).values()];
  LRIGroupedSources.validate(combined);state.data=combined;if(data.profiles){state.profile=data.profiles[0];$('topic-summary').textContent=state.profile['payload_'+state.locale].summary;}state.directoryData=state.data;state.directoryRevision=revision;state.directoryReady=true;state.directoryPartial=!state.sourceStatusReady;
  renderChannels();$('channel-category').disabled=false;$('runtime-status').textContent=mapText('','Current source category ready · Other categories load on demand');$('topic-title').textContent=state.profile?state.profile['payload_'+state.locale].title:label('eyebrow');controls(false);
  $('channel-prev').disabled=state.channelOffset===0;$('channel-next').disabled=state.channelOffset+20>=state.channelTotal;
  (globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-source-content'));
}
function refreshImportedPapers(){
 const queue=document.getElementById('imported-paper-review'),reviewRequested=location.hash==='#imported-paper-review';
 if(queue)queue.hidden=state.view!=='sources'||!reviewRequested;
 globalThis.LRIImportedPaperReview?.update({revision:state.revision,period:state.period||new URLSearchParams(location.search).get('month')||new Date().toISOString().slice(0,7),locale:state.locale,view:state.view==='sources'&&!reviewRequested?'idle':state.view,scope:state.scope||new URLSearchParams(location.search).get('scope')||'',strings:state.packs[state.locale]?.strings||{}});
}
async function startSourceReader(request,first){
  if(request!==state.epoch)return;
  state.readerMode='sources';state.revision=first.revision;state.sourceGroups.clear();state.sourcePending.clear();state.sourceStatusPending=null;state.sourceScansPending=null;state.sourceStatusReady=false;state.sourceStatusError='';state.data=emptyReaderData();
  const profile=typeof globalThis.LRICloudSemanticRead==='function'?null:topicRows('topic_workbench_profiles',first.revision).then(rows=>{
    if(request!==state.epoch||state.readerMode!=='sources')return;
    must(rows.length===1&&rows[0].payload_zh?.title&&rows[0].payload_en?.title,'Missing localized cloud-core profile');
    state.profile=rows[0];$('topic-title').textContent=state.profile['payload_'+state.locale].title;$('topic-summary').textContent=state.profile['payload_'+state.locale].summary;
  }).catch(error=>{if(request===state.epoch)showLoadError(error,true);});
  await showSourceGroup(state.domain,first.records.every(row=>row.ui_group===state.domain)?first:null);if(request!==state.epoch)return;refreshImportedPapers();
  state.sourceGroupErrors=new Map();await Promise.all(['academic','industry','hotspot'].filter(group=>group!==state.domain).map(async group=>{try{await showSourceGroup(group);}catch(error){if(request===state.epoch){state.sourceGroupErrors.set(group,String(error.message||error));renderChannels();}}}));
  if(document.querySelector('script[src^="local-content-adapter.js"]')||document.querySelector('.wb-collection-audit')?.open)await ensureSourceStatus();
  if($('source-collection-details')?.open)await ensureSourceScans();
}
async function ensureSourceStatus(){
  if(state.readerMode!=='sources'||state.sourceStatusReady||!state.revision)return;
  if(state.sourceStatusPending)return state.sourceStatusPending;
  const request=state.epoch,revision=state.revision;
  const promise=(async()=>{
    state.sourceStatusError='';$('collection-summary').textContent=label('loading');
    const runs=await loadCollectionRows('collection_runs','topic_id','cloud_core',revision,request);if(request!==state.epoch)return;
    const run=[...runs].sort((a,b)=>(b.completed_at||b.started_at).localeCompare(a.completed_at||a.started_at))[0];
    const retrievals=run?await loadCollectionRows('channel_retrievals','run_id',run.run_id,revision,request):[];if(request!==state.epoch||revision!==state.revision)return;
    const discovery={collection_runs:runs,collection_run_id:run?.run_id||'',collection_retrievals:retrievals};const channels=await loadCatalog('channels',revision);if(request!==state.epoch)return;validateCollectionSnapshot({...state.data,...discovery,channels});
    Object.assign(state.data,discovery);state.sourceStatusReady=true;state.directoryPartial=false;renderChannels();
  })().catch(error=>{if(request===state.epoch){state.sourceStatusError=mapText('采集状态读取失败，收起后重新展开可重试：','Collection status failed; close and reopen to retry: ')+error.message;renderCollectionRun();}}).finally(()=>{if(state.sourceStatusPending===promise)state.sourceStatusPending=null;});
  state.sourceStatusPending=promise;return promise;
}
async function ensureSourceScans(){
  if(state.readerMode!=='sources'||!state.revision||state.sourceScansPending)return;
  const request=state.epoch,revision=state.revision;
  const promise=(async()=>{
    $('source-scan-cards').textContent=label('loading');
    const [scans,screenings]=await Promise.all([small('source_scans',revision),small('source_screenings',revision)]);if(request!==state.epoch)return;
    const data={...emptyReaderData(),source_scans:scans,source_screenings:screenings};validateEnrichment(data);
    const ids=[...new Set([...scans.map(row=>row.channel_source_id).filter(Boolean),...screenings.map(row=>row.source_id)])],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']);
    if(request!==state.epoch)return;validateEvidenceRevision(sources,revision);must(sources.records.length===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)),'Missing screening source');
    for(const row of sources.records)safeUrl(row.canonical_url);
    state.data.source_scans=scans;state.data.source_screenings=screenings;
    state.data.primarySources=[...new Map([...state.data.primarySources,...sources.records].map(row=>[row.source_id,row])).values()];renderSourceScans();
  })().catch(error=>{if(request===state.epoch)$('source-scan-cards').textContent=mapText('筛选记录读取失败，收起后重新展开可重试：','Screening records failed; close and reopen to retry: ')+error.message;}).finally(()=>{if(state.sourceScansPending===promise)state.sourceScansPending=null;});
  state.sourceScansPending=promise;return promise;
}
// The topic reader has its own critical path; directory and period evidence
// belong to index/monthly readers and must never delay research content.
async function loadTopicReferenceSupplement(request,revision){
  try{
    const names=['techniques','placements','source_refs','lineages','lineage_nodes','lineage_relations','lineage_cells','map_assignments'];
    const batch=typeof globalThis.LRICloudSemanticRead==='function'?await LRICloudSemanticRead('references',revision):null;
    if(batch){validateEvidenceRevision(batch,revision);for(const rows of Object.values(batch.groups))assertBusiness(rows);}
    const rows=batch?names.map(name=>ordered(batch.groups[name])):await boundedRead(names,name=>small(name,revision),3);
    if(request!==state.epoch||revision!==state.revision||!topicPage())return;
    const data={...state.data,...Object.fromEntries(names.map((name,i)=>[name,rows[i]]))};validateEnrichment(data);validateScientificTaxonomy(data);
    const ids=[...new Set([...data.source_refs,...data.lineage_nodes,...data.lineage_relations].map(row=>row.source_id))],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']);
    if(request!==state.epoch||revision!==state.revision||!topicPage())return;validateEvidenceRevision(sources,revision);
    must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)&&row.title),'Missing supplementary topic source');
    for(const source of sources.records)safeUrl(source.canonical_url);
    state.data={...data,primarySources:sources.records};state.referencePending=false;state.referenceError='';renderDirectionDetail();performance.mark('cloud-core-topic-supplement');
  }catch(error){if(request===state.epoch&&revision===state.revision){state.referenceError=error.message;renderDirectionDetail();}}
}
async function startTopicReader(request,metadata) {
  state.readerMode=topicPage()?'topic':'map';
  state.topicMonth=null;
  metadata=metadata||await LRITableGit.loadTableMetadata('ic_compression_topics');
  if(request!==state.epoch)return;
  const revision=metadata.revision,id=requestedTopic(),params=new URLSearchParams(location.search);
  if(topicPage())must(/^([a-z_]+)-([a-z_]+)$/.test(id),'Select a topic from the technology map');
  const fast=topicPage(),names=fast?['objects','methods','cells','map_facets','map_terms','compression_topics','compression_topic_sections','compression_topic_concepts']:['objects','methods','cells','techniques','placements','source_refs','lineages','lineage_nodes','lineage_relations','lineage_cells','map_facets','map_terms','map_assignments','compression_topics','compression_topic_sections','compression_topic_concepts','trend_periods'];
  let profiles,rows,assignments=null,dossier;
  if(typeof globalThis.LRICloudSemanticRead==='function'){
    const batch=await LRICloudSemanticRead(fast?'topic':'map',revision,{topicId:id});if(request!==state.epoch)return;
    validateEvidenceRevision(batch,revision);const groups=batch.groups;
    for(const name of Object.keys(groups))if(name!=='profiles')assertBusiness(groups[name]);
    profiles=groups.profiles;rows=names.map(name=>ordered(groups[name]));
    if(fast)assignments={revision,records:groups.map_assignments};
    const api=dossierReadApi(groups,id,revision);
    dossier=fast?LRITopicDossier.ensure(id,revision,api).catch(error=>{dossierErrors.set(revision+'__'+id,error.message);return null;}):Promise.resolve(null);
  }else{
    dossier=id?LRITopicDossier.ensure(id,revision,LRITableGit).catch(error=>{dossierErrors.set(revision+'__'+id,error.message);return null;}):Promise.resolve(null);
    [profiles,rows,assignments]=await Promise.all([topicRows('topic_workbench_profiles',revision),boundedRead(names,name=>small(name,revision),4),fast?LRITableGit.loadRowsByValues('ic_map_assignments','subject_kind',['legacy_object','legacy_method'],revision):Promise.resolve(null)]);
  }
  if(assignments){validateEvidenceRevision(assignments,revision);assertBusiness(assignments.records);must(assignments.records.every(row=>['legacy_object','legacy_method'].includes(row.subject_kind)),'Invalid topic navigation assignment');}
  if(request!==state.epoch)return;
  must(profiles.length===1&&profiles[0].payload_zh?.title&&profiles[0].payload_en?.title,'Missing localized cloud-core profile');
  const data={...Object.fromEntries(collectionNames.map(name=>[name,[]])),...Object.fromEntries(directoryNames.map(name=>[name,[]])),...Object.fromEntries(names.map((name,i)=>[name,rows[i]])),legacyChannels:[],ascendAssessments:[],primarySources:[],collection_runs:[],collection_retrievals:[],collection_run_id:'',measurementCount:0,decisionCount:0};
  if(assignments)data.map_assignments=assignments.records;
  must(data.objects.length===7&&data.methods.length===6&&data.cells.length===42&&new Set(data.cells.map(row=>row.cell_id)).size===42,'Invalid canonical compression taxonomy');
  validateEnrichment(data);validateScientificTaxonomy(data);validateCompressionTopics(data);
  if(id)must(data.compression_topics.some(row=>row.compression_topic_id===id),'Unknown compression topic');
  const ids=[...new Set([...data.source_refs,...data.lineage_nodes,...data.lineage_relations].map(row=>row.source_id))];
  const sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',ids,revision,['source_id','business_id','canonical_url','title','external_id']);
  if(request!==state.epoch)return;validateEvidenceRevision(sources,revision);
  must(sources.records.length===ids.length&&new Set(sources.records.map(row=>row.source_id)).size===ids.length&&sources.records.every(row=>row.business_id==='cloud-core'&&ids.includes(row.source_id)&&row.title),'Missing canonical topic source');
  for(const source of sources.records)safeUrl(source.canonical_url);
  if(fast)await dossier;if(request!==state.epoch)return;
  data.primarySources=sources.records;state.data=data;state.profile=profiles[0];state.revision=revision;state.referencePending=fast;
  $('topic-title').textContent=state.profile['payload_'+state.locale].title;$('topic-summary').textContent=state.profile['payload_'+state.locale].summary;
  state.period=explicitReportMonth(params)||catalogReportMonth(data.trend_periods,params.get('reviewMonth'));state.scope=params.get('scope')||'';
  if(id){const [target,method]=id.split('-');openScientificFocus(target,method,false);}else{renderSelectors();renderMap();renderSelection();showView(state.view==='library'?'library':'topics');revealHashTarget();(globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-map-content'));document.dispatchEvent(new Event('lri:sections-changed'));}
  $('runtime-status').textContent=label('snapshot_ready');controls(true);
  performance.mark('cloud-core-topic-content');
  await dossier;
  if(id&&request===state.epoch&&state.revision===revision&&compressionTopicId()===id){renderDirectionDetail();(globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-topic-dossier'));}
  if(fast&&request===state.epoch){loadTopicReferenceSupplement(request,revision);loadTopicMonth(request,revision,id);}
}

async function startCurrentReader(request,metadata) {
  if(request!==state.epoch)return;
  const revision=metadata.revision,params=new URLSearchParams(location.search),period=explicitReportMonth(params),scope=params.get('scope');
  const boundedScope=/^\d{4}-\d{2}$/.test(period||'')&&scope?{period,scope}:{};
  if(boundedScope.scope&&typeof globalThis.LRICloudSemanticRead==='function')LRICloudSemanticRead('synthesis',revision,boundedScope).catch(()=>{});
  state.readerMode='current';state.directoryDeferred=true;state.directoryReady=false;
  const names=['objects','methods','cells','map_facets','map_terms','compression_topics','compression_topic_sections','compression_topic_concepts','trend_periods'];
  let groups;
  if(typeof globalThis.LRICloudSemanticRead==='function'){
    const batch=await LRICloudSemanticRead('current',revision,boundedScope);validateEvidenceRevision(batch,revision);groups=batch.groups;
  }else{
    const [profiles,rows,assignments]=await Promise.all([topicRows('topic_workbench_profiles',revision),boundedRead(names,name=>small(name,revision)),LRITableGit.loadRowsByValues('ic_map_assignments','subject_kind',['legacy_object','legacy_method'],revision)]);
    validateEvidenceRevision(assignments,revision);groups={...Object.fromEntries(names.map((name,i)=>[name,rows[i]])),profiles,map_assignments:assignments.records};
  }
  if(request!==state.epoch)return;
  for(const [name,rows] of Object.entries(groups))if(name!=='profiles')assertBusiness(rows);
  must(groups.profiles.length===1&&groups.profiles[0].payload_zh?.title&&groups.profiles[0].payload_en?.title,'Missing localized cloud-core profile');
  const data={...emptyReaderData(),...groups};
  must(data.objects.length===7&&data.methods.length===6&&data.cells.length===42,'Invalid canonical compression taxonomy');
  validateScientificTaxonomy(data);validateCompressionTopics(data);
  state.data=data;state.profile=groups.profiles[0];state.revision=revision;
  state.period=period||catalogReportMonth(data.trend_periods,params.get('reviewMonth'));
  state.scope=params.get('scope')||'';
  const requested=params.get('topic')||'';
  if(requested){must(data.compression_topics.some(row=>row.compression_topic_id===requested),'Unknown compression topic');const [target,method]=requested.split('-'),cells=selectScientificFocus(target,method);must(cells?.length,'Unavailable compression topic navigation');state.cell=cells[0].cell_id;state.object=cells[0].object_id;state.method=cells[0].method_id;state.all=false;}
  else{state.focusTarget='';state.focusMechanism='';state.focusCells=[];state.cell='';state.object='';state.method='';state.all=true;}
  state.directionMode=false;render();performance.mark('cloud-core-current-structure');
  if(groups.monthly_scopes&&boundedScope.scope){
    must(groups.monthly_scopes.every(row=>row.period_id===state.period),'Invalid monthly scope list');
    state.scopes=preferredMonthlyScopes(ordered(groups.monthly_scopes));must(state.scopes.some(row=>row.scope_id===state.scope),'Selected monthly scope unavailable');
    state.reviews=validateReviews(groups.monthly_cell_reviews,state.scope,state.period);
    const links=groups.compression_topic_events,topics=new Set(data.compression_topics.map(row=>row.compression_topic_id));
    for(const row of links){must(topics.has(row.compression_topic_id),'Unknown compression topic');validateTopicEvent(row,state.scope,state.period,row.compression_topic_id);}
    must(new Set(links.map(row=>row.link_id)).size===links.length,'Duplicate compression topic event');
    state.topicScopeLinks=links;state.scopeReady=true;state.scopeBusy=false;persistTopicScope();renderSelectors();renderScope();renderMap();renderSelection();controls(true);
  }else if(state.period)await loadPeriod(state.period,state.scope);
}

function readerMatchesView(){
 return state.readerMode==='sources'?state.view==='sources':state.readerMode==='map'?['topics','library'].includes(state.view):state.readerMode==='current'?['updates','home'].includes(state.view):true;
}
async function start(preferredView='') {
  state.view=preferredView||(topicPage()?'topics':document.body.dataset.compressionMonthly==='true'?'updates':viewFromHash());
  if(topicPage())restoreTopicNodes();
  state.readerMode='';state.referencePending=false;state.referenceError='';
  const openingView=state.view;
  const request=++state.epoch,preferredPeriod=state.period,preferredScope=state.scope; state.periodEpoch++; state.scopeEpoch++; state.legacyEpoch++; state.revision=''; state.profile=null; state.directoryReady=false;state.directoryPartial=false;state.directoryDeferred=false; state.directoryData=null;state.directoryRevision=''; state.scopeReady=false; state.scopeBusy=false; state.scopeError=false; state.scopes=[]; state.reviews=[]; state.legacy=[]; state.legacyPeriod=''; state.legacyBusy=false; clear(); $('topic-title').textContent=mapText('推理压缩洞察','Inference compression insights'); renderViewPurpose(); controls(false); $('scope-retry').hidden=true;$('runtime-status').setAttribute('role','status'); $('runtime-status').textContent=label('loading');
  try {
    const anchor=state.view==='sources'&&!topicPage()?LRITableGit.loadTablePage('ic_channels',{filterField:'ui_group',filterValue:state.domain,offset:0,limit:100}):['topics','library','updates','home'].includes(state.view)?(globalThis.LRICloudFirstRead?globalThis.LRICloudFirstRead.then(result=>({revision:result.revision})).catch(()=>LRITableGit.loadTableMetadata('ic_compression_topics')):LRITableGit.loadTableMetadata('ic_compression_topics')):null;
    if(anchor)anchor.catch(()=>{}); // The request is awaited below; prevent an early rejected promise.
    if(!state.packs.zh&&globalThis.LRICloudUIPacks)state.packs=globalThis.LRICloudUIPacks;
    if(!state.packs.zh) { const packs=await Promise.all(['zh','en'].map(async locale=>{const response=await fetch(document.querySelector('meta[name="lri-page-i18n"]').content.replace('{lang}',locale));if(!response.ok)throw new Error('UI locale unavailable');return response.json();})); state.packs={zh:packs[0],en:packs[1]}; }
    if(request!==state.epoch)return;
    if(state.view!==openingView){start(state.view);return;}
    if(topicPage()||['topics','library'].includes(state.view)){await startTopicReader(request,await anchor);if(request===state.epoch&&!readerMatchesView())start(state.view);return;}
    if(state.view==='sources'){await startSourceReader(request,await anchor);if(request===state.epoch&&!readerMatchesView())start(state.view);return;}
    if(['updates','home'].includes(state.view)){await startCurrentReader(request,await anchor);if(request===state.epoch&&!readerMatchesView())start(state.view);return;}
    state.readerMode='full';
    const directory=await loadDirectory(request);if(request!==state.epoch||!directory)return;
    const revision=state.revision;
    const collection_runs=topicPage()||state.directoryDeferred?[]:await loadCollectionRows('collection_runs','topic_id','cloud_core',revision,request);if(request!==state.epoch)return;
    const directoryRun=[...collection_runs].sort((a,b)=>(b.completed_at||b.started_at).localeCompare(a.completed_at||a.started_at))[0],collection_run_id=directoryRun?.run_id||'';
    const collection_retrievals=directoryRun?await loadCollectionRows('channel_retrievals','run_id',directoryRun.run_id,revision,request):[];if(request!==state.epoch)return;
    const discovery={collection_runs,collection_run_id,collection_retrievals};validateCollectionSnapshot({...directory,...discovery});Object.assign(directory,discovery);renderChannels();
    const names=collectionNames.filter(name=>!directoryNames.includes(name));
    const batch=typeof globalThis.LRICloudSemanticRead==='function'?await LRICloudSemanticRead('workbench',revision):null;
    if(batch){validateEvidenceRevision(batch,revision);for(const [name,rows] of Object.entries(batch.groups))if(!['profiles','items'].includes(name))assertBusiness(rows);}
    const [profiles,items]=batch?[batch.groups.profiles,batch.groups.items]:await boundedRead(['topic_workbench_profiles','topic_workbench_items'],name=>topicRows(name,revision));if(request!==state.epoch)return;
    must(profiles.length===1&&profiles[0].payload_zh?.title&&profiles[0].payload_en?.title,'Missing localized cloud-core profile');
    const snapshot={profile:profiles[0],items,revision};
    const data=batch?names.map(name=>ordered(batch.groups[name])):await boundedRead(names,name=>small(name,revision),8);if(request!==state.epoch)return;const collected={...directory,...Object.fromEntries(names.map((name,i)=>[name,data[i]]))};
    must(collected.objects.length===7&&collected.methods.length===6&&collected.cells.length===42&&new Set(collected.cells.map(row=>row.cell_id)).size===42,'Invalid canonical compression taxonomy');
    validateEnrichment(collected); validateResearch(collected);validateScientificTaxonomy(collected);validateCompressionTopics(collected);
    const channels=[...(snapshot.items||[])].filter(row=>row.collection_key==='information_channels').sort((a,b)=>(a.ordinal||0)-(b.ordinal||0));
    for(const row of channels) {
      const zh=row.payload_zh,en=row.payload_en;
      must(row.topic_id==='cloud_core'&&zh&&en&&typeof zh.channel_id==='string'&&zh.channel_id&&zh.channel_id===en.channel_id&&typeof zh.source_id==='string'&&zh.source_id&&zh.source_id===en.source_id,'Invalid information channel identity');
      for(const payload of [zh,en])must(['title','focus','review_rule'].every(key=>typeof payload[key]==='string'&&payload[key]),'Invalid information channel payload');
    }
    must(new Set(channels.map(row=>row.payload_zh.channel_id)).size===channels.length,'Duplicate information channel');
    const ascendAssessments=[...(snapshot.items||[])].filter(row=>row.collection_key==='ascend_assessments').sort((a,b)=>(a.ordinal||0)-(b.ordinal||0));
    for(const row of ascendAssessments) {
      const zh=row.payload_zh,en=row.payload_en;
      must(row.topic_id==='cloud_core'&&zh&&en&&['assessment_id','cell_id','source_id'].every(key=>typeof zh[key]==='string'&&zh[key]&&zh[key]===en[key])&&typeof zh.technique_id==='string'&&zh.technique_id===en.technique_id,'Invalid Ascend assessment identity');
      must(collected.cells.some(cell=>cell.cell_id===zh.cell_id)&&(!zh.technique_id||collected.techniques.some(technique=>technique.technique_id===zh.technique_id)),'Unknown Ascend assessment placement');
      for(const payload of [zh,en])must(['title','finding','boundary','next_action','status'].every(key=>typeof payload[key]==='string'&&payload[key]),'Invalid Ascend assessment payload');
    }
    must(new Set(ascendAssessments.map(row=>row.payload_zh.assessment_id)).size===ascendAssessments.length,'Duplicate Ascend assessment');
    const sourceIds=[...new Set([...collected.source_refs.map(row=>row.source_id),...channels.map(row=>row.payload_zh.source_id),...ascendAssessments.map(row=>row.payload_zh.source_id),...collected.lineage_nodes.map(row=>row.source_id),...collected.lineage_relations.map(row=>row.source_id),...collected.source_screenings.map(row=>row.source_id),...collected.source_scans.map(row=>row.channel_source_id).filter(Boolean),...collected.channels.map(row=>row.source_id),...collected.finding_evidence.map(row=>row.source_id)])],sources=await LRITableGit.loadRowsByKeys('cloud_core_sources',sourceIds,snapshot.revision,['source_id','business_id','canonical_url','title','external_id']);
    if(request!==state.epoch)return; validateEvidenceRevision(sources,snapshot.revision);
    must(sources.records.length===sourceIds.length&&new Set(sources.records.map(row=>row.source_id)).size===sourceIds.length&&sources.records.every(row=>row.business_id==='cloud-core'&&sourceIds.includes(row.source_id)&&typeof row.title==='string'&&row.title),'Missing canonical source');
    for(const source of sources.records)safeUrl(source.canonical_url);
    const outcomes=await Promise.all(['measurements','decisions'].map(name=>page(name,'topic_id','cloud_core',snapshot.revision,{limit:1}))); if(request!==state.epoch)return;
    state.data={...collected,legacyChannels:channels,ascendAssessments,primarySources:sources.records,measurementCount:outcomes[0].page.total,decisionCount:outcomes[1].page.total}; state.profile=snapshot.profile; state.revision=snapshot.revision;
    state.period=collected.trend_periods.some(row=>row.period_id===preferredPeriod)?preferredPeriod:''; render();if(state.view==='topics')(globalThis.LRICloudFirstRetire?.(),performance.mark('cloud-core-map-content'));
    const requested=requestedTopic(),match=/^([a-z_]+)-([a-z_]+)$/.exec(requested);if(match){must(collected.compression_topics.some(row=>row.compression_topic_id===requested),'Unknown compression topic');openScientificFocus(match[1],match[2],false);if(!topicPage())showView(viewFromHash());}else if(topicPage())throw integrity('Select a topic from the technology map');else revealHashTarget();
    const periodRequest=state.periodEpoch;
    const params=new URLSearchParams(location.search),reviewMonth=params.get('reviewMonth');
    const month=explicitReportMonth(params)||(reviewMonth&&catalogReportMonth(collected.trend_periods,reviewMonth));
    const selected=month&&collected.trend_periods.some(row=>row.period_id===month)?{period:month,scope:params.get('scope')||''}:state.period?{period:state.period,scope:preferredScope}:await chooseDefaultPeriod(snapshot.revision,request);
    if(request!==state.epoch||periodRequest!==state.periodEpoch)return; if(selected?.period)await loadPeriod(selected.period,selected.scope);
  }catch(error){if(request!==state.epoch)return;if(state.directoryReady){state.profile=null;state.scopeReady=false;controls(false);renderChannels();showLoadError(error,true);console.error('Compression research module unavailable',error);}else fail(error);}
}
$('reload').addEventListener('click',async()=>{
 if(await globalThis.CCNReaderRelease?.refresh())return;
 LRITableGit.invalidate();start();
});
$('period-filter').addEventListener('change',()=>{state.editionChoice='month';loadPeriod($('period-filter').value);});
$('scope-filter').addEventListener('change',()=>{state.editionChoice='scope';loadScope($('scope-filter').value);});
$('scope-retry').addEventListener('click',()=>state.scope?loadScope(state.scope):loadPeriod(state.period));
$('object-filter').addEventListener('change',()=>{if(!state.revision)return;state.directionMode=false;state.focusTarget='';state.focusMechanism='';state.focusCells=[];state.object=$('object-filter').value;state.cell='';state.method='';state.all=true;resetDetails();resetEvidence();renderMap();renderSelection();renderEvidence();if(state.legacyPeriod)renderLegacy();controls(true);loadEvidence(0);});
$('evidence-prev').addEventListener('click',()=>loadEvidence(Math.max(0,state.evidenceOffset-20)));
$('evidence-next').addEventListener('click',()=>loadEvidence(state.evidencePage?.nextOffset||0));
$('evidence-retry').addEventListener('click',()=>loadEvidence(state.evidenceOffset));
$('channel-category').addEventListener('change',()=>{state.channelCategory=$('channel-category').value;state.channelOffset=0;state.industryOffsets={ascend:0,general:0};renderChannels();});
document.querySelectorAll('.wb-domain-tabs [role=tab]').forEach(tab=>tab.setAttribute('aria-controls','channel-cards'));
$('channel-query').addEventListener('input',()=>{state.channelQuery=$('channel-query').value;state.channelOffset=0;state.industryOffsets={ascend:0,general:0};renderChannels();});
$('channel-priority').addEventListener('change',()=>{state.channelImportant=$('channel-priority').value==='important';state.channelOffset=0;state.industryOffsets={ascend:0,general:0};renderChannels();});
$('channel-prev').addEventListener('click',()=>{state.channelOffset=Math.max(0,state.channelOffset-20);renderChannels();});
$('channel-next').addEventListener('click',()=>{state.channelOffset=Math.min(Math.max(0,Math.floor((state.channelTotal-1)/20)*20),state.channelOffset+20);renderChannels();});
$('load-legacy').addEventListener('click',()=>loadExpandedLegacy(true)); $('load-documents').addEventListener('click',()=>loadExpandedDocuments(true));
$('source-panel').addEventListener('toggle',()=>{if($('source-panel').open)loadExpandedDocuments();});
$('legacy-panel').addEventListener('toggle',()=>{if($('legacy-panel').open)loadExpandedLegacy();});
document.addEventListener('toggle',event=>{const node=event.target;if(node.open&&state.readerMode==='sources'){if(node.matches('.wb-collection-audit')||node.dataset.disclosureKey?.startsWith('source-status-'))ensureSourceStatus();if(node.id==='source-collection-details')ensureSourceScans();}if(node.dataset?.disclosureKey)state.disclosureOpen.set(node.dataset.disclosureKey,node.open);if(node.open&&node.dataset.collectionRetrieval)loadCollectionEntries(node.dataset.collectionRetrieval);},true);
$('funnel-sources-link').addEventListener('click',()=>showView('sources'));
document.addEventListener('click',event=>{
 const citation=(event.composedPath?.()||[event.target]).find(n=>n?.tagName==='A'&&n.dataset.researchCitation);
 if(citation&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey&&(event.button===undefined||event.button===0)){
  const target=document.getElementById(citation.hash.slice(1));
  if(target){event.preventDefault();if(citation.classList.contains('research-citation-link')){const back=target.querySelector('.research-citation-return');if(back)back.href='#'+citation.id;}history.replaceState(null,'',citation.hash);openResearchTarget(target);target.scrollIntoView({block:'center'});target.focus({preventScroll:true});return;}
 }

  if(!event.defaultPrevented&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey&&(event.button===undefined||event.button===0)&&topicPage()){
    const anchor=(event.composedPath?.()||[event.target]).find(n=>n?.tagName==='A'&&n.getAttribute('href'));
    if(anchor&&(!anchor.target||anchor.target==='_self')&&!anchor.hasAttribute('download')){
      const url=new URL(anchor.getAttribute('href'),location.href),current=new URL(location.href);
      if(url.origin===current.origin&&url.pathname===current.pathname&&url.searchParams.get('topic')===requestedTopic()&&['month','scope'].every(k=>url.searchParams.get(k)===current.searchParams.get(k))){
        event.preventDefault();history.pushState(null,'',url.href);renderDirectionDetail();revealHashTarget();performance.mark('cloud-core-topic-navigation');return;
      }
    }
  }
  const research=(event.composedPath?.()||[event.target]).find(n=>n?.tagName==='A'&&n.dataset.compressionResearchView);if(research){event.preventDefault();history.pushState(null,'',research.getAttribute('href'));renderDirectionDetail();revealHashTarget();return;}
  const route=(event.composedPath?.()||[event.target]).find(node=>node?.tagName==='A'&&(node.dataset.compressionTopicRoute||node.dataset.compressionTopicBack||node.dataset.compressionTopicTimeline));
  if(route&&(route.dataset.compressionTopicTimeline||route.dataset.compressionTopicBack)&&/\/topic(?:\.html)?\/?$/.test(location.pathname))return; // Load the separate main reader and its period module.
  if(route){event.preventDefault();if(route.dataset.compressionTopicTimeline){restoreTopicNodes();document.body.dataset.compressionTopic='false';document.title='推理压缩 · 云核 · LRI';history.pushState(null,'',route.getAttribute('href'));renderSelection();showView('updates');loadEvidence(0);document.dispatchEvent(new Event('lri:sections-changed'));}else if(route.dataset.compressionTopicBack){restoreTopicNodes();document.body.dataset.compressionTopic='false';document.title='推理压缩 · 云核 · LRI';history.pushState(null,'',route.getAttribute('href'));revealHashTarget('view-topics');showView('topics');document.dispatchEvent(new Event('lri:sections-changed'));}else{history.pushState(null,'',route.getAttribute('href'));document.body.dataset.compressionTopic='true';const [target,method]=route.dataset.compressionTopicRoute.split('-');openScientificFocus(target,method,false);}return;}
  const link=(event.composedPath?.()||[event.target]).find(node=>node?.tagName==='A'&&node.getAttribute('href')?.startsWith('#'));
  if(!link)return;const id=link.getAttribute('href').slice(1);
  if(link.dataset.scientificTarget){event.preventDefault();openScientificFocus(link.dataset.scientificTarget,link.dataset.scientificMechanism);return;}
  if(link.dataset.directionCell){event.preventDefault();openDirection(link.dataset.directionCell);return;}
  if(id==='view-topics'&&state.directionMode){state.directionMode=false;state.focusTarget='';state.focusMechanism='';state.focusCells=[];state.object='';state.cell='';state.method='';state.all=true;resetEvidence();renderSelectors();renderMap();renderSelection();}
  if(link.dataset.view){event.preventDefault();if(topicPage()||document.body.dataset.compressionMonthly==='true'){location.assign(mainReaderHref(link.dataset.view));return;}showView(link.dataset.view,true);}
  else if($(id)){showView(viewForTarget(id));revealHashTarget(id);}
});
window.addEventListener('hashchange',()=>{const view=/^#view-(sources|topics|library|updates|home|reports)$/.exec(location.hash);if((topicPage()||document.body.dataset.compressionMonthly==='true')&&view){location.replace(mainReaderHref(view[1]));return;}showView(viewFromHash());revealHashTarget();if(view)scrollViewStart(view[1]);});
window.addEventListener('popstate',()=>{restoreTopicNodes();document.body.dataset.compressionTopic=String(/\/topic(?:\.html)?\/?$/.test(location.pathname));const topic=requestedTopic();if(topic&&state.revision){const [target,method]=topic.split('-');openScientificFocus(target,method,false);if(!topicPage())showView(viewFromHash());}else{showView(viewFromHash());revealHashTarget();}document.dispatchEvent(new Event('lri:sections-changed'));});
document.querySelectorAll('[data-domain]').forEach(tab=>{
  tab.addEventListener('click',()=>{state.domain=tab.dataset.domain;state.channelCategory='';state.channelOffset=0;state.industryOffsets={ascend:0,general:0};if(state.readerMode==='sources'){if(!state.sourceGroups.has(state.revision+'__'+state.domain)){for(const item of document.querySelectorAll('[data-domain]')){const active=item.dataset.domain===state.domain;item.setAttribute('aria-selected',String(active));item.tabIndex=active?0:-1;}$('channel-cards').textContent=mapText('正在读取','Loading ')+enumLabel('domain_',state.domain)+mapText('信源…',' sources…');$('channel-status').textContent=enumLabel('domain_',state.domain)+' · '+mapText('读取中','Loading');$('channel-category').replaceChildren();$('channel-category').disabled=true;$('channel-prev').disabled=true;$('channel-next').disabled=true;}showSourceGroup(state.domain).catch(error=>showLoadError(error,true));}else renderChannels();});
  tab.addEventListener('keydown',event=>{
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();const tabs=[...document.querySelectorAll('[data-domain]')],index=tabs.indexOf(tab);
    const target=event.key==='Home'?0:event.key==='End'?tabs.length-1:(index+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;
    tabs.forEach((item,i)=>item.tabIndex=i===target?0:-1);tabs[target].focus();
  });
});
document.addEventListener('lri:locale-change',event=>{state.locale=event.detail.locale==='en'?'en':'zh';render();});
document.addEventListener('lri:force-refresh-ready',()=>{LRITableGit.invalidate();start();});
showView(viewFromHash());revealHashTarget();start();



