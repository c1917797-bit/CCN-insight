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
   prep:{direct:word('免训练 · 未见校准要求','Training-free · no calibration identified'),calibration:word('免训练 · 需校准','Calibration only'),
    gradient:word('需梯度计算','Gradients needed'),trained:word('需训练','Training required'),unknown:word('训练条件待核','Training unclear')},
   status:{complete:word('全文已核','Reviewed'),pending:word('待复核','Pending'),queued:word('未开始','Queued'),
    unavailable:word('待重试','Retry needed'),out_of_scope:word('已排除','Excluded')},
   kind:{method:word('方法','Method'),experiment:word('实验','Experiment'),limit:word('边界','Limits')}
  };
 }
 const validPaper=e=>/^\d{4}\.\d{4,5}$/.test(e?.id)&&/^v[1-9]\d*$/.test(e.version)&&e.url==='https://arxiv.org/abs/'+e.id+e.version;
 const inTopic=(e,topic)=>Array.isArray(e.topics)&&(!topic||e.topics.includes(topic));
 const pageEvidence=item=>Array.isArray(item.evidence)?item.evidence.filter(e=>Number.isInteger(e?.page)&&
  e.page>0&&e.page<=item.pages&&['method','experiment','limit'].includes(e.kind)&&typeof e.text==='string'&&e.text.trim()):[];
 function card(item,month,topic,names,word){
  const box=node('details','','ccn-ai-item');
  box.dataset.reviewPaper=item.id;
  const summary=node('summary');
  const label=item.name||item.title;
  const full=item.level==='fulltext', labels=dictionaries(word);
  const level=full?word('全文 · '+item.pages+' 页','Full text · '+item.pages+' pages'):
    item.level==='section'?word('正文选段','Selected section'):word('仅摘要','Abstract only');
  const date=item.date+' '+(item.event==='discovery'?word('发现','discovered'):
   item.event==='revision'?word('修订','revised'):word('首投','submitted'));
  const meta=node('span','','ccn-ai-meta');
  meta.append(node('span',date),node('b',level));
  if(full)meta.append(node('span',labels.modality[item.modality]||labels.modality.other),
    node('span',labels.prep[item.prep]||labels.prep.unknown));
  else if(item.training)meta.append(node('span',item.training));
  summary.append(meta,node('strong',item.question?label+' · '+item.question:label));
  if(item.metric)summary.append(node('span',item.metric,'ccn-ai-metric'));
  box.append(summary);
  const body=node('div','','ccn-ai-body');
  function row(title,text,cls=''){
   if(!text)return;
   const p=node('p','',cls);p.append(node('b',title),document.createTextNode(text));body.append(p);
  }
  if(label!==item.title)body.append(node('p',item.title,'ccn-ai-title'));
  row(full||item.editorial?word('研究判断','Assessment'):word('专题判断','Topic assessment'),item.judgment,'ccn-ai-point');
  row(word('技术方法','Method'),full?item.method:item.mechanism||item.method);
  row(word('实验条件','Setup'),item.setup);
  row(word('同版论文结果','Reported results'),item.result);
  row(item.result?word('补充实验','Additional experiment'):word('原文对照','Reported comparison'),item.observed);
  row(word('适用边界','Limits'),item.boundary||item.limit);
  if(item.boundary&&item.limit!==item.boundary)row(word('复核要点','Checks'),item.limit);
  row(word('建议验证','Next test'),item.test);
  const version=item.id+item.version;
  const quote=node('blockquote',full?'':item.excerpt);
  if(full)for(const e of pageEvidence(item)){
   const line=node('div','','ccn-ai-proof');
   line.append(link(labels.kind[e.kind]+' · PDF p.'+e.page+' ↗','https://arxiv.org/pdf/'+version+'#page='+e.page,true),
    node('span',e.text));
   quote.append(line);
  }
  quote.append(node('small',[level,item.engine,word('复核于 ','Checked ')+item.checked].filter(Boolean).join(' · ')));
  body.append(quote);
  const actions=node('div','','ccn-ai-links');
  actions.append(link('arXiv '+version+' ↗',item.url,true));
  if(full&&Number.isInteger(item.prep_page)&&item.prep_page>0&&item.prep_page<=item.pages)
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
  for(const id of item.topics){
   if(id===topic)continue;
   actions.append(link((names[id]||id)+' →',
     'topic.html?'+new URLSearchParams({topic:id,...params})+'#topic-monthly-review'));
  }
  body.append(actions);box.append(body);
  return box;
 }
 // Limit the number of openable cards/rows as the monthly corpus grows.
 function paged(parent,rows,{word,filters,render,size,searchText,placeholder}){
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
  const reset=button(word('重置','Reset'),()=>{
   input.value='';for(const {select} of selects)select.value='';filter();
  });
  bar.append(reset);
  let page=0,matched=rows;
  const prev=button(word('上一页','Previous'),()=>jump(-1)),next=button(word('下一页','Next'),()=>jump(1));
  nav.append(count,prev,next);
  parent.append(bar,nav,list);
  const terms=rows.map(r=>searchText(r).toLowerCase());
  function filter(){
   const words=(input.value||'').trim().toLowerCase().split(/\s+/);
   matched=rows.filter((r,i)=>selects.every(({select,field})=>!select.value||r[field]===select.value)&&
    words.every(w=>terms[i].includes(w)));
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
  const bar=node('progress');bar.max=stats.total;bar.value=stats.complete;
  bar.setAttribute('aria-label',word('候选论文全文复核进度','Full-text coverage of candidates'));
  section.append(node('strong',word('已核对全文 '+stats.complete+' / '+stats.total+' 篇',
   'Full texts reviewed · '+stats.complete+' / '+stats.total)),bar);
  const counts=node('div','','ccn-ai-counts');
  for(const id of ['queued','pending','unavailable','out_of_scope']){
   const value=stats[id==='out_of_scope'?'excluded':id];
   if(Number.isInteger(value))counts.append(node('span',labels.status[id]+' '+value));
  }
  section.append(counts);box.append(section);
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
    body.replaceChildren();
    const download=link(word('下载全月处理记录（JSON）','Download all monthly records (JSON)'),asset(file));
    download.download=file;
    body.append(download);
    paged(body,rows,{word,size:12,placeholder:word('搜索论文、编号或处理原因','Search title, ID or reason'),
     filters:[['status',word('全部状态','All statuses'),labels.status],['priority',word('全部方向','All domains'),labels.modality]],
     searchText:e=>[e.id+e.version,e.title,e.reason,...e.topics.map(t=>names[t]||t)].join(' '),
     render:e=>{
      const row=node('div','','ccn-ai-record'),meta=node('div','','ccn-ai-meta');
      meta.append(node('b',labels.status[e.status]||labels.status.pending),node('span',labels.modality[e.priority]||labels.modality.other));
      if(e.checked)meta.append(node('span',e.checked));
      const verified=validPaper(e);
      const safe=verified||(/^\d{4}\.\d{4,5}$/.test(e.id)&&e.url==='https://arxiv.org/abs/'+e.id);
      row.append(meta,safe?link(e.title+' · '+e.id+(verified?e.version:'')+' ↗',e.url,true):node('strong',e.title));
      if(e.reason)row.append(node('span',e.reason));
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
 function fullReviews(box,items,month,topic,names,word,paper){
  const labels=dictionaries(word);
  const rank=e=>({direct:0,calibration:1,unknown:2,gradient:3,trained:4}[e.prep]??2)*3+
   ({vision:0,text:1,other:2}[e.modality]??2);
  items.sort((a,b)=>Number(b.id===paper)-Number(a.id===paper)||rank(a)-rank(b)||b.date.localeCompare(a.date));
  const list=paged(box,items,{word,size:6,placeholder:word('搜索标题、方法、结论或编号','Search title, method, assessment or ID'),
   filters:[['modality',word('全部方向','All domains'),labels.modality],['prep',word('全部训练条件','All preparation'),labels.prep]],
   searchText:e=>[e.id+e.version,e.title,e.name,e.method,e.judgment,e.limit,e.result,e.test,...e.topics.map(t=>names[t]||t)].join(' '),
   render:(e,i)=>{
    const detail=card(e,month,topic,names,word);
    detail.open=i===0;return detail;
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
   const stats=topic?data.deep?.by_topic?.[topic]:data.deep;
   const tracked=Number.isInteger(stats?.total)&&stats.total>0&&Number.isInteger(stats.complete)&&
    stats.complete>=0&&stats.complete<=stats.total;
   const candidates=data.items.filter(e=>e.date?.slice(0,7)===selected&&e.date<=data.cutoff&&validPaper(e)&&inTopic(e,topic));
   const full=tracked?candidates.filter(e=>e.level==='fulltext'&&(!e.status||e.status==='complete')&&
    pageEvidence(e).length&&e.method&&e.judgment&&e.limit&&e.test).slice(0,stats.complete):[];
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
   head.append(node('h3',selected+word(' · AI 复核',' · AI review')),
    node('span',(tracked?'':items.length+word(' 篇 · ',' papers · '))+word('证据截至 ','Through ')+data.cutoff));
   box.append(head);
   const names=data.topic_names||index.topic_names||{};
   const targetTopic=view==='topic'?topic:'';
   let first,more,legacy=box;
   if(tracked){
    progress(box,stats,data.deep.ledger,selected,topic,names,word,live);
    box.append(node('p',full.length?word('免训练方案优先，需校准的单列。自动研读覆盖 PDF 可提取文字，纯图片表格可能遗漏。点击页码核查原文。实验结果来自作者，本站未复现。',
     'Training-free methods first. Automated reading covers extractable text and may miss figures. Follow page links for author evidence. No independent replication.'):
     word('暂无通过全文复核的论文。下方如有摘要或选段，仅供查找研究线索。',
      'No full-text reviews yet. Abstracts and excerpts are leads only.'),'ccn-ai-intro'));
    if(full.length)first=fullReviews(box,full,selected,targetTopic,names,word,paper);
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
