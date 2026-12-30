/* Monthly and topic readers consume the same version-bound review projection. */
(() => {
 'use strict';
 const requests=new Map(), slots=new WeakMap();
 const calendar=/^20\d\d-(?:0[1-9]|1[0-2])$/;
 const asset=file=>'local-content/monthly-digests/'+file+(globalThis.CCNReaderRelease?.assetQuery||'');
 function load(file){
  const url=asset(file);
  if(!requests.has(url)){
   const pending=fetch(url).then(r=>{
    if(!r.ok)throw new Error('Review unavailable');
    return r.json();
   }).catch(error=>{requests.delete(url);throw error;});
   requests.set(url,pending);
  }
  return requests.get(url);
 }
 function node(tag,text='',cls=''){
  const n=document.createElement(tag);n.textContent=text;
  if(cls)n.className=cls;
  return n;
 }
 function link(label,href,external=false){
  const a=node('a',label);a.href=href;
  if(external){a.target='_blank';a.rel='noopener noreferrer';}
  return a;
 }
 function dictionaries(word){
  return {
   modality:{vision:word('多模态与视觉','Vision & multimodal'),text:word('文本','Text'),other:word('其他方向','Other')},
   prep:{direct:word('免训练 · 未见校准要求','Training-free · no calibration identified'),calibration:word('免训练 · 有校准或调参','Calibration or tuning'),
    gradient:word('需梯度打分或优化','Gradient scoring or optimization'),trained:word('需训练','Training required'),unknown:word('训练条件待核','Training unclear')},
   status:{complete:word('全文已核','Reviewed'),pending:word('待复核','Pending'),queued:word('未开始','Queued'),
    unavailable:word('待重试','Retry needed'),out_of_scope:word('已排除','Excluded')},
   kind:{method:word('方法','Method'),experiment:word('实验','Experiment'),limit:word('边界','Limits')}
  };
 }
 const validPaper=e=>/^\d{4}\.\d{4,5}$/.test(e?.id)&&/^v[1-9]\d*$/.test(e.version)&&e.url==='https://arxiv.org/abs/'+e.id+e.version;
 const inTopic=(e,topic)=>Array.isArray(e.topics)&&(!topic||e.topics.includes(topic));
 const cloudRead=e=>e.protocol?['pdf-v1','pdf-v2'].includes(e.protocol):!!e.engine?.includes('PDF 全文分块研读');
 const onPage=(e,page)=>Number.isInteger(page)&&page>0&&page<=e.pages;
 const pdf=(paper,page)=>link('PDF p.'+page+' ↗','https://arxiv.org/pdf/'+paper+'#page='+page,true);
 const pageEvidence=item=>Array.isArray(item.evidence)?item.evidence.filter(e=>Number.isInteger(e?.page)&&
  e.page>0&&e.page<=item.pages&&['method','experiment','limit'].includes(e.kind)&&typeof e.text==='string'&&e.text.trim()):[];
 // A judgment can refer to an adjacent topic, but each cited PDF must still be in this edition.
 function comparisons(rows,available,topic){
  if(!Array.isArray(rows))return [];
  const papers=new Map(available.map(e=>[e.id+e.version,e]));
  const matched=[];
  for(const entry of rows){
   if(!entry?.topic||(topic&&entry.topic!==topic)||!Array.isArray(entry.sources)||
      ![entry.question,entry.judgment,entry.condition,entry.test,entry.revise].every(Boolean))continue;
   const sources=entry.sources.map(s=>({ref:s,item:papers.get(s?.paper)}));
   if(!sources.every(({ref,item})=>item?.focus&&ref.note&&onPage(item,ref.page))||
      new Set(sources.map(s=>s.item.id)).size<2)continue;
   matched.push({entry,sources});
  }
  return matched;
 }
 function algorithmPanel(item,word,compact=false){
  const a=item.focus?.algorithm;
  if(!a||!Array.isArray(a.pages)||!a.pages.length||!a.pages.every(p=>onPage(item,p))||
     !Array.isArray(a.pseudocode)||a.pseudocode.length<3||
     ![a.principle,a.formula,a.symbols,a.complexity,a.idea,a.locator].every(s=>typeof s==='string'&&s.trim()))return null;
  const panel=node('details','',compact?'ccn-algorithm ccn-pair-algorithm':'ccn-algorithm');
  const summary=node('summary');
  summary.append(node('strong',word('算法详解','Algorithm analysis')));
  if(!compact)summary.append(node('span',word('原理 · 公式 · 伪代码 · 复杂度 · 创新点','Method · Formula · Pseudocode · Cost · Ideas')));
  panel.append(summary);
  const group=node('div','','ccn-algo-content');
  function block(index,title,kind=''){
   const part=node('div','','ccn-algo-part');
   const label=node('div','','ccn-algo-label');
   label.append(node('span','0'+index),node('strong',title));
   if(kind)label.append(node('small',kind));
   part.append(label);group.append(part);return part;
  }
  block(1,word('核心算法原理','Core principle')).append(node('p',a.principle));
  const math=block(2,word('数学公式','Formula'),a.basis==='source'?
    word('据原文等价改写','Rewritten from source'):word('本站推导 · 核心步骤','Derived for this operation'));
  math.append(node('div',a.formula,'ccn-algo-math'),node('p',a.symbols,'ccn-algo-symbols'));
  const refs=node('div','','ccn-algo-refs');
  refs.append(node('span',a.locator));
  for(const p of a.pages)refs.append(pdf(item.id+item.version,p));
  math.append(refs);
  const code=block(3,word('伪代码','Pseudocode'),word('流程示意','Illustrative'));
  const steps=node('pre','','ccn-algo-steps');
  for(const [i,line] of a.pseudocode.entries()){
   const step=node('span');
   step.append(node('i',String(i+1).padStart(2,'0')),node('code',line));
   steps.append(step);
  }
  code.append(steps);
  block(4,word('复杂度分析','Complexity'),word('本站推导','Our analysis')).append(node('p',a.complexity));
  block(5,word('可借鉴的创新点','Transferable idea'),word('建议验证','Proposed test')).append(node('p',a.idea));
  panel.append(group);
  const query=new URLSearchParams(location.search);
  if(!compact&&query.get('reviewPaper')===item.id&&query.get('algorithm')==='1')panel.open=true;
  return panel;
 }
 function judgmentCards(box,claims,month,topic,names,word){
  const host=node('div','','ccn-judgments');
  const heading=node('div','','ccn-judgments-title');
  heading.append(node('strong',word('跨论文判断','Cross-paper findings')),
    node('span',word('展开查看证据与改判条件','Open for evidence and revision criteria')));
  host.append(heading);
  for(const [index,{entry:d,sources}] of claims.entries()){
   const panel=node('details','','ccn-judgment');
   panel.open=index===0;
   const summary=node('summary');
   const label=d.kind==='curated'?word('编辑选题','Curated'):word('自动归纳','Automated');
   summary.append(node('span',(!topic&&names[d.topic]?names[d.topic]+' · ':'')+label),node('strong',d.question));
   const body=node('div','','ccn-judgment-body');
   body.append(node('p',d.judgment,'ccn-judgment-text'));
   const limits=node('p');
   limits.append(node('b',word('适用条件','Scope')),node('span',d.condition));
   body.append(limits);
   const pairs=node('div','','ccn-judgment-pair');
   for(const {ref,item} of sources){
    const source=node('div'),jump=node('div','','ccn-judgment-links');
    const stay=topic&&inTopic(item,topic);
    const params=new URLSearchParams({reviewMonth:month,reviewPaper:item.id});
    if(stay)params.set('topic',topic);
    jump.append(link((topic&&!stay?word('本期洞察','Monthly review'):word('查看精读','Detailed review'))+' →',
      (stay?'topic.html?':'index.html?')+params+(stay?'#topic-monthly-review':'#view-updates')),pdf(ref.paper,ref.page));
    source.append(node('strong',item.name||item.title),node('p',ref.note));
    const breakdown=algorithmPanel(item,word,true);
    if(breakdown)source.append(breakdown);
    else if(item.method&&onPage(item,item.focus?.method_page)){
     const mechanism=node('details','','ccn-pair-method');
     mechanism.append(node('summary',word('核心算法','Core algorithm')),node('p',item.method),
      pdf(ref.paper,item.focus.method_page));
     source.append(mechanism);
    }
    source.append(jump);
    pairs.append(source);
   }
   body.append(pairs);
   for(const [text,note] of [[word('复现建议','Replication plan'),d.test],[word('改判条件','Revision criteria'),d.revise]]){
    const line=node('p');
    line.append(node('b',text),node('span',note));body.append(line);
   }
   panel.append(summary,body);host.append(panel);
  }
  box.append(host);
 }
 function highlights(box,full,month,topic,word){
  // When there are no edited pairs, surface page-checked findings without inferring any numbers.
  const ready=full.filter(e=>e.metric||e.observed||e.result);
  const rank=e=>({direct:0,calibration:1,gradient:2,unknown:3,trained:4}[e.prep]??3);
  ready.sort((a,b)=>rank(a)-rank(b)||String(b.checked).localeCompare(String(a.checked))||b.date.localeCompare(a.date));
  const area=node('div','','ccn-review-picks');
  for(const [key,name] of Object.entries(dictionaries(word).modality)){
   const e=ready.find(x=>x.modality===key);
   if(!e)continue;
   const params={reviewMonth:month,reviewPaper:e.id};
   if(topic)params.topic=topic;
   const jump=link(name+' · '+e.name+' →',(topic?'topic.html?':'index.html?')+new URLSearchParams(params)+
    (topic?'#topic-monthly-review':'#view-updates'));
   const item=node('div');
   item.append(jump,node('span',dictionaries(word).prep[e.prep]),node('p',e.metric||e.observed||e.result));
   area.append(item);
  }
  if(area.children.length)box.append(area);
  return !!area.children.length;
 }
 function decisions(box,full,choices,month,topic,names,word,paper){
  const valid=new Map(full.map(e=>[e.id+e.version,e]));
  const cases=(choices||[]).filter(r=>valid.has(r.paper));
  if(!cases.length)return highlights(box,full,month,topic,word);
  const panel=node('div','','ccn-decision'),tabs=node('div','','ccn-decision-tabs');
  tabs.setAttribute('role','group');tabs.setAttribute('aria-label',word('按研究问题切换','Research questions'));
  const detail=node('div','','ccn-decision-body');
  detail.setAttribute('aria-live','polite');
  const buttons=cases.map((d,i)=>{
   const b=node('button',d.label);
   b.type='button';
   b.addEventListener('click',()=>showCase(i));
   tabs.append(b);return b;
  });
  function showCase(index){
   const d=cases[index],item=valid.get(d.paper);
   buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
   const copy=node('div','','ccn-decision-copy'),chart=node('div','','ccn-pairs');
   const tag=node('div','','ccn-decision-tag');
   tag.append(node('b',d.name),node('span',word('编辑精选实验','Curated experiment')),node('span',dictionaries(word).prep[item.prep]));
   copy.append(tag,node('h4',d.question),node('p',d.claim,'ccn-conclusion'));
   for(const [title,txt] of [[word('适用边界','Limits'),d.exception],[word('如何验证','Test'),d.test]]){
    const p=node('p');p.append(node('b',title),node('span',txt));copy.append(p);
   }
   const jumps=node('div','','ccn-ai-links');
   const params={reviewMonth:month,reviewPaper:item.id};
   if(topic)params.topic=topic;
   jumps.append(link(word('查看全文分析 →','Full analysis →'),
    (topic?'topic.html?':'index.html?')+new URLSearchParams(params)+(topic?'#topic-monthly-review':'#view-updates')));
   if(!topic){
    const t=item.topics[0];
    jumps.append(link((names[t]||t)+' →','topic.html?'+new URLSearchParams({topic:t,...params})+'#topic-monthly-review'));
   }else jumps.append(link(word('本期洞察 →','Monthly →'),
    'index.html?'+new URLSearchParams({reviewMonth:month,reviewPaper:item.id})+'#view-updates'));
   copy.append(jumps);
   chart.append(node('strong',d.setup));
   for(const [label,unit,a,b,direction,page] of d.pairs){
    const block=node('div','','ccn-pair');
    const heading=node('div','','ccn-pair-heading');
    const change=b-a,good=direction==='down'?change<0:change>0;
    const abs=(unit==='%'&&a!==100)||unit==='分'||unit==='PPL'||a===0;
    const diff=abs?Math.abs(change):Math.abs(change/a)*100;
    const sign=change===0?'':change>0?'+':'−';
    const delta=sign+Number(diff.toFixed(abs?3:1))+(abs?(unit==='%'?word(' 个百分点',' pp'):' '+unit):'%');
    heading.append(node('span',label+(direction==='down'?' ↓':' ↑')),node('b',delta,good?'gain':change?'cost':''));
    block.append(heading);
    for(const [name,value] of [[d.base,a],[d.variant,b]]){
     const line=node('div','','ccn-pair-line'),track=node('span'),fill=node('i');
     fill.style.width=(100*value/(Math.max(a,b)||1))+'%';track.append(fill);
     line.append(node('span',name),track,node('b',value+(unit==='%'||unit==='×'?'':' ')+unit));
     block.append(line);
    }
    chart.append(block);
   }
   const sources=node('div','','ccn-pair-sources');
   sources.append(node('span',word('作者实测 · 各指标独立刻度','Authors’ results · independent scales')));
   for(const page of new Set(d.pairs.map(row=>row[5])))
    sources.append(link('PDF p.'+page+' ↗','https://arxiv.org/pdf/'+d.paper+'#page='+page,true));
   chart.append(sources);
   detail.replaceChildren(copy,chart);
  }
  showCase(Math.max(0,cases.findIndex(c=>valid.get(c.paper).id===paper)));
  if(cases.length>1)panel.append(tabs);
  panel.append(detail);box.append(panel);return true;
 }
 function card(item,month,topic,names,word){
  const box=node('details','','ccn-ai-item');
  box.dataset.reviewPaper=item.id;
  const summary=node('summary');
  const label=item.name||item.title;
  const full=item.level==='fulltext', labels=dictionaries(word),focus=full&&item.focus;
  const level=full?(focus?word('重点精读','Detailed review'):word('证据核对通过','Evidence checked'))+
    ' · '+item.pages+word(' 页',' pages'):
    item.level==='section'?word('正文选段','Selected section'):word('仅摘要','Abstract only');
  const date=item.date+' '+(item.event==='discovery'?word('发现','discovered'):
   item.event==='revision'?word('修订','revised'):word('首投','submitted'));
  const meta=node('span','','ccn-ai-meta');
  meta.append(node('span',date),node('b',level));
  if(full)meta.append(node('span',labels.modality[item.modality]||labels.modality.other),
    node('span',labels.prep[item.prep]||labels.prep.unknown));
  else if(item.training)meta.append(node('span',item.training));
  if(item.recheck)meta.append(node('span',item.recheck.kind==='evaluation'?word('量化评测','Evaluation'):
   focus?word('复核后精读','Detailed recheck'):word('对照阅读','Reference'),'ccn-ai-origin'));
  else if(full&&cloudRead(item))meta.append(node('span',word('云端自动研读','Automated review'),'ccn-ai-origin'));
  const status=item.study_status;
  if(status?.detail&&!focus)meta.append(node('span',status.state==='reference'?word('对照阅读','Reference'):
    status.state==='waiting'?word('待独立复核','Awaiting review'):word('待补证','Evidence pending')));
  summary.append(meta,node('strong',item.question?label+' · '+item.question:label));
  const headline=item.metric||focus?.finding;
  if(headline)summary.append(node('span',headline,'ccn-ai-metric'));
  box.append(summary);
  const body=node('div','','ccn-ai-body');
  const printed=new Set([headline?.trim()]);
  function row(title,text,cls='',host=body){
   if(!text||printed.has(text.trim()))return;
   printed.add(text.trim());
   const p=node('p','',cls);p.append(node('b',title),document.createTextNode(text));host.append(p);
  }
  if(label!==item.title)body.append(node('p',item.title,'ccn-ai-title'));
  if(status?.detail){
   const retry=status.next?word(' '+status.next+' 起可重试（UTC）。',' Retry from '+status.next+' UTC.'):'';
   row(status.state==='reference'?word('未入选原因','Why reference only'):word('精读进度','Review status'),status.detail+retry);
   if(onPage(item,status.page))body.append(pdf(item.paper,status.page));
  }
  row(item.recheck&&!focus?word('未入选原因','Why reference only'):
   full||item.editorial?word('研究判断','Assessment'):word('专题判断','Topic assessment'),item.judgment,'ccn-ai-point');
  if(item.recheck){
   const refs=node('div','','ccn-focus-pages');
   refs.append(node('b',word('复核依据','Review evidence')));
   for(const p of item.recheck.pages)if(onPage(item,p))refs.append(pdf(item.paper,p));
   body.append(refs);
  }
  const breakdown=focus&&algorithmPanel(item,word);
  if(!breakdown)row(full?word('核心方法','Core method'):word('技术方法','Method'),full?item.method:item.mechanism||item.method);
  const measurement=focus||item.measurement;
  if(measurement){
   row(word('实验条件','Setup'),measurement.setup);
   row(word('主要结果','Finding'),measurement.finding);
   row(word('适用边界','Limits'),measurement.boundary);
   if(item.algorithm_pending&&onPage(item,measurement.experiment_page)){
    const pending=node('p',word('算法细节待核，暂未列入重点精读。','Algorithm pending verification. '));
    pending.append(pdf(item.id+item.version,measurement.experiment_page));body.append(pending);
   }
  }
  if(breakdown)body.append(breakdown);
  const extra=focus?node('details','','ccn-focus-more'):body;
  if(focus)extra.append(node('summary',word('补充实验与核对记录','Additional results and checks')));
  if(breakdown&&!item.recheck)row(word('方法补充','Additional method notes'),item.method,'',extra);
  row(word('实验条件','Setup'),item.setup,'',extra);
  row(word('同版论文结果','Reported results'),item.result,'',extra);
  row(item.result?word('补充实验','Additional experiment'):word('原文对照','Reported comparison'),item.observed,'',extra);
  row(word('适用边界','Limits'),item.boundary||item.limit,'',extra);
  if(item.boundary)row(word('复核要点','Checks'),item.limit,'',extra);
  if(focus&&extra.children.length>1)body.append(extra);
  if(!item.recheck)row(word('建议验证','Next test'),item.test);
  const version=item.id+item.version;
  if(focus){
   const sources=node('div','','ccn-focus-pages');
   for(const [field,title] of [['method',labels.kind.method],['prep',word('训练条件','Preparation')],
      ['experiment',labels.kind.experiment],['limit',labels.kind.limit]]){
    const page=focus[field+'_page'];
    if(!onPage(item,page))continue;
    const jump=pdf(version,page);
    jump.textContent=title+' · '+jump.textContent;sources.append(jump);
   }
   if(sources.children.length)body.append(sources);
  }
  const quote=node('blockquote',full?'':item.excerpt);
  if(full&&item.recheck)quote.append(node('b',word('初筛摘录 · 具体判断见上方复核依据','Screening excerpts · see recheck above')));
  if(full)for(const e of pageEvidence(item)){
   const line=node('div','','ccn-ai-proof');
   line.append(link(labels.kind[e.kind]+' · PDF p.'+e.page+' ↗','https://arxiv.org/pdf/'+version+'#page='+e.page,true),
    node('span',e.text));
   quote.append(line);
  }
  const origin=node('small',[level,item.engine,focus&&item.protocol!=='page-review-v1'&&item.focus_engine,
   word('复核于 ','Checked ')+item.checked].filter(Boolean).join(' · '));
  if(focus){
   extra.append(quote);
   if(!extra.parentNode)body.append(extra);
   body.append(origin);
  }else if(item.recheck){
   extra.append(origin);
   const excerpts=node('details','','ccn-focus-more');
   excerpts.append(node('summary',word('查看初筛摘录','Screening excerpts')),quote);
   body.append(excerpts);
  }else{
   quote.append(origin);body.append(quote);
  }
  const actions=node('div','','ccn-ai-links');
  actions.append(link('arXiv '+version+' ↗',item.url,true));
  if(full&&onPage(item,item.prep_page)&&item.prep_page!==focus?.prep_page)
   actions.append(link(word('训练条件','Preparation')+' · PDF p.'+item.prep_page+' ↗',
    'https://arxiv.org/pdf/'+version+'#page='+item.prep_page,true));
  if(item.source&&item.locator){
   const src=new URL(item.source,location.href);
   if(src.origin==='https://arxiv.org'&&['/pdf/'+version,'/html/'+version].includes(src.pathname))
    actions.append(link(item.locator+' ↗',src.href,true));
  }
  if(item.study?.startsWith('/business_insight/cloud_core/index.html?'))
   actions.append(link(word('同版实验对照','Experiment details')+(item.study_checked?' · '+item.study_checked:'')+' →',item.study));
  const params={reviewMonth:month,reviewPaper:item.id};
  if(topic)actions.append(link(word('回到本期洞察','Monthly review')+' →',
    'index.html?'+new URLSearchParams(params)+'#view-updates'));
  else actions.append(link(word('本篇固定链接','Permalink'),'index.html?'+new URLSearchParams(params)+'#view-updates'));
  for(const id of item.topics){
   if(id===topic)continue;
   actions.append(link((names[id]||id)+' →',
     'topic.html?'+new URLSearchParams({topic:id,...params})+'#topic-monthly-review'));
  }
  body.append(actions);box.append(body);
  return box;
 }
 // Limit the number of openable cards/rows as the monthly corpus grows.
 function paged(parent,rows,{word,filters,render,size,searchText,placeholder,groups=[]}){
  const bar=node('div','','ccn-ai-filter'),input=node('input');
  input.type='search';input.placeholder=placeholder;input.setAttribute('aria-label',placeholder);
  bar.append(input);
  const selects=filters.map(([field,label,choices])=>{
   const select=node('select');
   select.setAttribute('aria-label',label);
   for(const [key,text] of [['',label],...Object.entries(choices)]){
    const option=node('option',text);option.value=key;select.append(option);
   }
   select.value='';bar.append(select);
   return {select,field};
  });
  const count=node('span'),list=node('div','','ccn-ai-list'),nav=node('div','','ccn-ai-pager');
  count.setAttribute('aria-live','polite');
  const button=(label,action)=>{
   const b=node('button',label);b.type='button';b.addEventListener('click',action);return b;
  };
  let active=0;
  const choices=[];
  function choose(index){
   active=index;
   choices.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
   filter();
  }
  if(groups.length>1){
   const switches=node('div','','ccn-review-scope');
   switches.setAttribute('role','group');
   switches.setAttribute('aria-label',word('选择全文研读范围','Full-text review selection'));
   groups.forEach((g,i)=>{
    const b=button(g.label,()=>choose(i));
    b.setAttribute('aria-pressed',String(i===active));
    choices.push(b);
    switches.append(b);
   });
   parent.append(switches);
  }
  const reset=button(word('重置','Reset'),()=>{
   input.value='';for(const {select} of selects)select.value='';choose(0);
  });
  bar.append(reset);
  let page=0,matched=rows;
  const prev=button(word('上一页','Previous'),()=>jump(-1)),next=button(word('下一页','Next'),()=>jump(1));
  nav.append(count,prev,next);
  parent.append(bar,nav,list);
  const terms=rows.map(r=>searchText(r).toLowerCase());
  function filter(){
   const words=(input.value||'').trim().toLowerCase().split(/\s+/);
   const group=groups[active];
   matched=rows.filter((r,i)=>(!group||group.test(r))&&selects.every(({select,field})=>!select.value||
    (field==='prep'&&select.value==='free'?['direct','calibration'].includes(r.prep):r[field]===select.value))&&
    words.every(w=>terms[i].includes(w)));
   if(group?.sort)matched.sort(group.sort);
   page=0;paint();
  }
  function jump(direction){
   page=Math.max(0,Math.min(page+direction,Math.ceil(matched.length/size)-1));paint();
  }
  function paint(){
   const offset=page*size,end=Math.min(matched.length,offset+size);
   count.textContent=matched.length?(offset+1)+'–'+end+word(' / '+matched.length+' 篇',' of '+matched.length):
    word('没有匹配项，请调整筛选条件','No matches. Try another filter.');
   prev.disabled=!page;next.disabled=end>=matched.length;
   prev.hidden=next.hidden=matched.length<=size;
   list.replaceChildren(...matched.slice(offset,end).map(render));
  }
  input.addEventListener('input',filter);
  for(const {select} of selects)select.addEventListener('change',filter);
  paint();
  return list;
 }
 function progress(box,stats,file,month,topic,names,word,live){
  const labels=dictionaries(word),section=node('div','','ccn-ai-progress');
  const screened=Number.isInteger(stats.scanned)&&stats.scanned>=stats.complete&&stats.scanned<=stats.total;
  const bar=node('progress');bar.max=stats.total;bar.value=screened?stats.scanned:stats.complete;
  const stage=screened?word('全文筛读进度','Full-text screening'):word('已核对全文','Full texts reviewed');
  bar.setAttribute('aria-label',stage);
  section.append(node('strong',stage+' '+bar.value+' / '+stats.total+word(' 篇',' papers')),bar);
  if(screened){
   const passed=node('span',word('通过核对 '+stats.complete+' 篇','Verified '+stats.complete));
   if(Number.isInteger(stats.focused)&&stats.focused>=0&&stats.focused<=stats.complete)
    passed.append(node('b',word('其中重点精读 '+stats.focused+' 篇','Detailed reviews '+stats.focused)));
   section.append(passed);
  }
  const counts=node('div','','ccn-ai-counts');
  for(const id of ['queued','pending','unavailable','out_of_scope']){
   const value=stats[id==='out_of_scope'?'excluded':id];
   if(Number.isInteger(value))counts.append(node('span',labels.status[id]+' '+value));
  }
  section.append(counts);box.append(section);
  if(Number.isInteger(stats.awaiting_focus)&&Number.isInteger(stats.references)){
   section.append(node('span',word('通过核对的论文中，'+stats.focused+' 篇已精读，'+stats.references+' 篇作对照，'+stats.awaiting_focus+' 篇待复核或补证。',
    stats.focused+' detailed · '+stats.references+' reference only · '+stats.awaiting_focus+' awaiting review or evidence.'),'ccn-ai-statnote'));
  }
  if(stats.interrupted||stats.needs_review){
   section.append(node('span',word('未通过或尚未读完的论文中，'+(stats.interrupted||0)+' 篇已保存进度，'+(stats.needs_review||0)+' 篇需另行核查',
    (stats.interrupted||0)+' paused · '+(stats.needs_review||0)+' need review'),'ccn-ai-statnote'));
  }
  if(file!=='fulltext-'+month+'.json')return;
  const queue=node('details','','ccn-ai-queue');
  const summary=node('summary',topic?word('查看专题候选论文与处理记录','Topic candidates & status'):
   word('查看全部候选论文与处理记录','All candidates & status'));
  const body=node('div','','ccn-ai-queue-body');
  queue.append(summary,body);box.append(queue);
  let loading=false;
  queue.addEventListener('toggle',async()=>{
   if(!queue.open||loading)return;
   loading=true;
   body.replaceChildren(node('span',word('正在读取候选论文…','Loading candidates…')));
   try{
    const result=await load(file);
    if(!live())return;
    if(result.period!==month||!Array.isArray(result.rows))throw new Error('Ledger period mismatch');
    const rows=result.rows.filter(e=>inTopic(e,topic));
    const order={resume:0,manual:1,retry:2,complete:3,queued:4,out_of_scope:5};
    rows.sort((a,b)=>(order[a.stage]??6)-(order[b.stage]??6));
    body.replaceChildren();
    const download=link(word('下载全月处理记录（JSON）','Download all monthly records (JSON)'),asset(file));
    download.download=file;
    body.append(download);
    paged(body,rows,{word,size:12,placeholder:word('搜索论文、编号或处理原因','Search title, ID or reason'),
     filters:[['status',word('全部状态','All statuses'),labels.status],['priority',word('全部方向','All domains'),labels.modality],
       ['stage',word('全部处理阶段','All stages'),{resume:word('等待续读','Resume'),retry:word('等待重试','Retry'),manual:word('需另行核查','Needs review')}]],
     searchText:e=>[e.id+e.version,e.title,e.reason,e.study_status?.detail,...e.topics.map(t=>names[t]||t)].join(' '),
     render:e=>{
      const row=node('div','','ccn-ai-record'),meta=node('div','','ccn-ai-meta');
      meta.append(node('b',labels.status[e.status]||labels.status.pending),node('span',labels.modality[e.priority]||labels.modality.other));
      if(e.checked)meta.append(node('span',e.checked));
      const verified=validPaper(e);
      const safe=verified||(/^\d{4}\.\d{4,5}$/.test(e.id)&&e.url==='https://arxiv.org/abs/'+e.id);
      row.append(meta,safe?link(e.title+' · '+e.id+(verified?e.version:'')+' ↗',e.url,true):node('strong',e.title));
      if(e.reason)row.append(node('span',e.reason));
      if(e.study_status?.detail)row.append(node('span',e.study_status.detail));
      if(e.stage==='resume')row.append(node('span',word('已保存 '+e.saved_calls+' 次模型判断，下一轮接续处理。',e.saved_calls+' decisions saved for the next run.')));
      if(e.stage==='manual')row.append(node('span',word('需另行核查，等待补证或新版本。','Needs evidence or a new revision.')));
      if(verified&&e.status==='complete'){
       const params=new URLSearchParams({reviewMonth:month,reviewPaper:e.id});
       if(topic)params.set('topic',topic);
       row.append(link(word('阅读全文分析 →','Read assessment →'),topic?'topic.html?'+params+'#topic-monthly-review':'index.html?'+params+'#view-updates'));
      }
      return row;
     }});
   }catch{
    loading=false;
    if(live())body.replaceChildren(node('span',word('暂时无法读取记录，请收起后重试。','Close and reopen to retry.')));
   }
  });
 }
 function fullReviews(box,items,month,topic,names,word,paper,hasBrief){
  const labels=dictionaries(word);
  const rank=e=>({direct:0,calibration:1,unknown:2,gradient:3,trained:4}[e.prep]??2)*3+
   ({vision:0,text:1,other:2}[e.modality]??2);
  items.sort((a,b)=>Number(b.id===paper)-Number(a.id===paper)||rank(a)-rank(b)||b.date.localeCompare(a.date));
  // Use the check date, not the paper's submission date. A later review may be in a different month.
  const latest=items.map(e=>e.checked).filter(s=>/^20\d\d-\d\d-\d\d$/.test(s)).sort().pop();
  const groups=[];
  function add(label,test,sort){
   const count=items.filter(test).length;
   if(count)groups.push({label:label+' · '+count,test,sort});
  }
  add(word('全部已通过','All verified'),()=>true);
  add(word('重点精读','Detailed reviews'),e=>e.focus);
  add(word('复核后精读','Detailed rechecks'),e=>e.recheck&&e.focus);
  add(word('待复核与补证','Awaiting review'),e=>['waiting','retry','legacy'].includes(e.study_status?.state),
    (a,b)=>Number(b.study_status.state==='retry')-Number(a.study_status.state==='retry'));
  add(word('未入选原因','Reference only'),e=>e.study_status?.state==='reference'||(e.recheck&&!e.focus));
  add(word('云端自动研读','Automated reviews'),e=>!e.recheck&&cloudRead(e),
    (a,b)=>String(b.checked||'').localeCompare(String(a.checked||'')));
  if(latest)add(word('最近核对 ','Last checked ')+latest,e=>e.checked===latest,
    (a,b)=>Number(cloudRead(b))-Number(cloudRead(a)));
  const list=paged(box,items,{word,size:6,groups,placeholder:word('搜索标题、方法、结论或编号','Search title, method, assessment or ID'),
   filters:[['modality',word('全部方向','All domains'),labels.modality],['prep',word('全部训练条件','All preparation'),{free:word('免训练 · 含校准，不含梯度','Training-free incl. calibration, no gradients'),...labels.prep}]],
   searchText:e=>[e.id+e.version,e.title,e.name,e.method,e.judgment,e.limit,e.result,e.metric,e.observed,e.setup,e.test,
    e.focus?.setup,e.focus?.finding,e.focus?.boundary,e.measurement?.setup,e.measurement?.finding,
    e.study_status?.detail,...Object.values(e.focus?.algorithm||{}),...e.topics.map(t=>names[t]||t)].join(' '),
   render:(e,i)=>{
    const detail=card(e,month,topic,names,word);
    detail.open=i===0&&(!hasBrief||paper===e.id);return detail;
   }});
  return list.querySelector('.ccn-ai-item');
 }
 async function show(parent,{month='',topic='',locale='zh',view='updates'}={}){
  if(!parent)return;
  const query=new URLSearchParams(location.search);
  const pinned=query.get('reviewMonth')||'';
  const requested=month||pinned;
  const paper=(!pinned||pinned===requested)?query.get('reviewPaper'):'';
  const key=JSON.stringify([requested,topic,locale,view,paper,globalThis.CCNReaderRelease?.assetQuery]);
  const last=slots.get(parent);
  if(last?.key===key&&last.box.isConnected)return last.promise;
  last?.box.remove();
  const box=node('section','','ccn-ai-review');
  box.hidden=true;
  const word=(zh,en)=>locale==='en'?en:zh;
  box.dataset.sectionLabel=word('关键实验对照','Key experiments');
  box.dataset.sectionLabelEn='Key experiments';
  const baseId=view==='home'?'report':'monthly';
  if(view!=='topic')box.id=baseId+'-reading';
  parent.append(box);
  const slot={box,key};
  slots.set(parent,slot);
  const live=()=>slots.get(parent)===slot&&box.isConnected;
  slot.promise=(async()=>{
   if(requested&&!calendar.test(requested))return;
   const index=await load('cloud-index.json');
   const months=index.review_months||[];
   const selected=requested||months[0];
   if(!live()||!calendar.test(selected)||!months.includes(selected))return;
   const data=await load('ai-review-'+selected+'.json');
   if(!live()||data.period!==selected||!Array.isArray(data.items))return;
   const stats=topic?data.deep?.by_topic?.[topic]:data.deep;
   const tracked=Number.isInteger(stats?.total)&&stats.total>0&&Number.isInteger(stats.complete)&&
    stats.complete>=0&&stats.complete<=stats.total;
   const issue=data.items.filter(e=>e.date?.slice(0,7)===selected&&e.date<=data.cutoff&&validPaper(e));
   const candidates=issue.filter(e=>inTopic(e,topic));
   const available=tracked?issue.filter(e=>e.level==='fulltext'&&(!e.status||e.status==='complete')&&
    pageEvidence(e).length&&e.method&&e.judgment&&e.limit&&(e.test||e.recheck?.kind==='reference')):[];
   const full=tracked?available.filter(e=>inTopic(e,topic)).slice(0,stats.complete):[];
   const items=candidates.filter(e=>e.level==='section'||e.level==='abstract');
   if(!items.length&&!tracked)return;
   const seen=new Set(),firstReads=[],other=[];
   for(const e of items){
    if(firstReads.length<3&&!seen.has(e.topics[0])){firstReads.push(e);seen.add(e.topics[0]);}
    else other.push(e);
   }
   items.splice(0,items.length,...firstReads,...other);
   const focused=items.findIndex(e=>e.id===paper);
   if(focused>0)items.unshift(...items.splice(focused,1));
   const head=node('header');
   const claims=comparisons(data.synthesis,available,topic);
   const hasExamples=full.some(e=>data.decisions?.some(r=>r.paper===e.id+e.version));
   if(claims.length){box.dataset.sectionLabel='研究判断';box.dataset.sectionLabelEn='Research findings';}
   else if(!hasExamples){box.dataset.sectionLabel='全文复核';box.dataset.sectionLabelEn='Full-text coverage';}
   const section=claims.length?word('推理压缩','Inference compression'):hasExamples?
    word('推理压缩关键实验','Key compression experiments'):word('AI 复核','AI review');
   head.append(node('h3',selected+' · '+section),
    node('span',(tracked?'':items.length+word(' 篇 · ',' papers · '))+word('检索截至 ','Sources through ')+data.cutoff));
   box.append(head);
   const names=data.topic_names||index.topic_names||{};
   const targetTopic=view==='topic'?topic:'';
   let first,more,legacy=box;
   if(tracked){
    if(claims.length)judgmentCards(box,claims,selected,targetTopic,names,word);
    const hasBrief=!!(claims.length&&!hasExamples)||decisions(box,full,data.decisions,selected,targetTopic,names,word,paper);
    if(full.length){
     const title=node('div','','ccn-studies');
     title.append(node('strong',word('论文研读','Paper reviews')),
      node('span',Object.entries(dictionaries(word).modality).map(([m,l])=>[l,full.filter(e=>e.modality===m).length])
       .filter(([,n])=>n).map(([l,n])=>l+' '+n).join(' · ')));
     if(view!=='topic'){title.id=baseId+'-fulltexts';title.dataset.sectionId=title.id;
      title.dataset.sectionLabel='论文研读';title.dataset.sectionLabelEn='Paper reviews';}
     box.append(title);
    }
    progress(box,stats,data.deep.ledger,selected,topic,names,word,live);
    box.append(node('p',full.length?word('证据核对检查方法、实验和局限。重点精读另列公式、伪代码、复杂度与可验证的改进思路。正文筛读可能漏掉图片信息，实验数据来自论文，本站未独立复现。',
     'Screening covers extractable text and may miss figures. Detailed reviews check the setup, findings and limits. Results are author-reported, not independently replicated.'):
     word('暂无通过全文复核的论文。下方如有摘要或选段，仅供查找研究线索。',
      'No full-text reviews yet. Abstracts and excerpts are leads only.'),'ccn-ai-intro'));
    const rechecked=full.filter(e=>e.recheck);
    if(rechecked.length){
     const detailed=rechecked.filter(e=>e.focus);
     const free=detailed.filter(e=>['direct','calibration'].includes(e.prep));
     const note=node('div','','ccn-recheck-note');
     note.append(node('b',word('逐篇复核 '+rechecked.length+' 篇',rechecked.length+' rechecked')),
      node('span',word(detailed.length+' 篇补齐算法详解，其中 '+free.length+' 篇无需梯度。另有 '+(rechecked.length-detailed.length)+' 篇保留判断与原文依据。',
       detailed.length+' detailed, '+free.length+' without gradients. '+(rechecked.length-detailed.length)+' reference only.')),
      link(word('查看复核清单 →','Review log →'),'/monthly/'+selected+'.html#rechecks'));
     box.append(note);
    }
    if(full.length)first=fullReviews(box,full,selected,targetTopic,names,word,paper,hasBrief);
    if(items.length){
     legacy=node('details','','ccn-ai-more');
     legacy.open=focused>=0;
     legacy.append(node('summary',word('摘要与正文选段 · '+items.length+' 篇（不计入全文复核）',
      'Abstracts & excerpts · '+items.length+' (not full reviews)')));
     box.append(legacy);
    }
   }else box.append(node('p',word('AI 核对论文选段与方法是否相符。研究判断和验证建议来自专题分析。实验数据取自同版论文，本站未复现。',
    'AI-selected excerpts with research notes in Chinese. Results are author-reported and have not been independently reproduced.'),'ccn-ai-intro'));
   for(const [i,item] of items.entries()){
    if(i===3&&!tracked){
     more=node('details','','ccn-ai-more');
     more.append(node('summary',word('展开其余 '+(items.length-3)+' 篇复核','Show '+(items.length-3)+' more reviews')));
     box.append(more);
    }
    const detail=card(item,selected,targetTopic,names,word);
    if(i===0&&(!tracked||focused>=0)){first=detail;detail.open=true;}
    (more||legacy).append(detail);
   }
   box.dataset.period=selected;
   box.hidden=false;
   document.dispatchEvent(new Event('lri:sections-changed'));
   if(!paper&&view!=='topic'&&[box.id,baseId+'-fulltexts'].includes(location.hash?.slice(1)))
    requestAnimationFrame(()=>{if(live())document.getElementById(location.hash.slice(1))?.scrollIntoView({block:'start'});});
   if(first&&first.dataset.reviewPaper===paper)requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(live()&&!box.closest?.('[hidden]')&&new URLSearchParams(location.search).get('reviewPaper')===paper)
     first.scrollIntoView?.({block:'start'});
   }));
  })().catch(()=>{
   if(slots.get(parent)===slot){slots.delete(parent);box.remove();}
  });
  return slot.promise;
 }
 globalThis.CCNCloudReview=Object.freeze({show});
})();
