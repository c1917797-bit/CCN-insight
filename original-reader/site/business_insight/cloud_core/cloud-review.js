/* Monthly and topic readers consume the same version-bound review projection. */
(() => {
 'use strict';
 const requests=new Map(), slots=new WeakMap();
 const calendar=/^20\d\d-(?:0[1-9]|1[0-2])$/;
 function load(file){
  const url='local-content/monthly-digests/'+file+(globalThis.CCNReaderRelease?.assetQuery||'');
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
 function card(item,month,topic,names,word){
  const box=node('details','','ccn-ai-item');
  box.dataset.reviewPaper=item.id;
  const summary=node('summary');
  const label=item.name||item.title;
  const level=item.level==='section'?word('正文选段','Selected section'):word('仅摘要','Abstract only');
  const date=item.date+' '+(item.event==='revision'?word('修订','revised'):word('首投','submitted'));
  const meta=node('span','','ccn-ai-meta');
  meta.append(node('span',date),node('b',level));
  if(item.training)meta.append(node('span',item.training));
  summary.append(meta,node('strong',item.question?label+' · '+item.question:label));
  if(item.metric)summary.append(node('span',item.metric,'ccn-ai-metric'));
  box.append(summary);
  const body=node('div','','ccn-ai-body');
  function row(title,text,cls=''){
   if(!text)return;
   const p=node('p','',cls);p.append(node('b',title),document.createTextNode(text));body.append(p);
  }
  if(label!==item.title)body.append(node('p',item.title,'ccn-ai-title'));
  row(item.editorial?word('研究判断','Assessment'):word('专题判断','Topic assessment'),item.judgment,'ccn-ai-point');
  row(word('技术方法','Method'),item.mechanism||item.method);
  row(word('实验条件','Setup'),item.setup);
  row(word('同版论文结果','Reported results'),item.result);
  row(word('适用边界','Limits'),item.boundary||item.limit);
  if(item.boundary&&item.limit!==item.boundary)row(word('复核要点','Checks'),item.limit);
  row(word('建议验证','Next test'),item.test);
  const quote=node('blockquote',item.excerpt);
  quote.append(node('small',[level,item.engine,word('复核于 ','Checked ')+item.checked].filter(Boolean).join(' · ')));
  body.append(quote);
  const actions=node('div','','ccn-ai-links');
  const version=item.id+item.version;
  actions.append(link('arXiv '+version+' ↗',item.url,true));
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
  for(const id of item.topics){
   if(id===topic)continue;
   actions.append(link((names[id]||id)+' →',
     'topic.html?'+new URLSearchParams({topic:id,...params})+'#topic-monthly-review'));
  }
  body.append(actions);box.append(body);
  return box;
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
  box.dataset.sectionLabel=word('AI 复核','AI review');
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
   const items=data.items.filter(e=>e.date?.slice(0,7)===selected&&e.date<=data.cutoff&&
    /^\d{4}\.\d{4,5}$/.test(e.id)&&/^v[1-9]\d*$/.test(e.version)&&
    e.url==='https://arxiv.org/abs/'+e.id+e.version&&Array.isArray(e.topics)&&(!topic||e.topics.includes(topic)));
   if(!items.length)return;
   const seen=new Set(),firstReads=[],other=[];
   for(const e of items){
    if(firstReads.length<3&&!seen.has(e.topics[0])){firstReads.push(e);seen.add(e.topics[0]);}
    else other.push(e);
   }
   items.splice(0,items.length,...firstReads,...other);
   const focused=items.findIndex(e=>e.id===paper);
   if(focused>0)items.unshift(...items.splice(focused,1));
   const head=node('header');
   head.append(node('h3',selected+word(' · AI 复核',' · AI review')),
    node('span',items.length+word(' 篇 · 证据截至 ',' papers · Through ')+data.cutoff));
   box.append(head,node('p',word('AI 核对论文选段与方法是否相符。研究判断和验证建议来自专题分析。实验数据取自同版论文，本站未复现。',
    'AI-selected excerpts with research notes in Chinese. Results are author-reported and have not been independently reproduced.'),'ccn-ai-intro'));
   const names=data.topic_names||index.topic_names||{};
   let first,more;
   for(const [i,item] of items.entries()){
    if(i===3){
     more=node('details','','ccn-ai-more');
     more.append(node('summary',word('展开其余 '+(items.length-3)+' 篇复核','Show '+(items.length-3)+' more reviews')));
     box.append(more);
    }
    const detail=card(item,selected,view==='topic'?topic:'',names,word);
    if(!first){first=detail;detail.open=true;}
    (more||box).append(detail);
   }
   box.dataset.period=selected;
   box.hidden=false;
   document.dispatchEvent(new Event('lri:sections-changed'));
   if(focused>=0)requestAnimationFrame(()=>requestAnimationFrame(()=>{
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
