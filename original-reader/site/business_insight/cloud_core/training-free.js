/* Topic links, monthly evidence and the full review list all point to the same records. */
(() => {
 'use strict';
 const el=(tag,text='',cls='')=>{
  const n=document.createElement(tag); n.textContent=text;
  if(cls)n.className=cls; return n;
 };
 const link=(text,href,external=false)=>{
  const a=el('a',text);a.href=href;
  if(external){a.target='_blank';a.rel='noopener noreferrer';}
  return a;
 };
 const action=(text,fn,cls)=>{
  const b=el('button',text,cls);b.type='button';b.addEventListener('click',fn);return b;
 };
 const labels={online:'无需离线校准',calib:'需校准或预测量',grad:'需反向打分',runtime:'沿用量化权重',fit:'需训练参数'};
 function href(d,id){
  return 'index.html?'+new URLSearchParams({month:d.period_id,scope:d.scope_id,study:id})+'#view-updates';
 }
 const norm=value=>String(value).toLowerCase().replace(/[\s._-]/g,'');
 const entryLink=(d,e)=>link(e.name+' · '+e.metric+' →',href(d,e.id));
 let latest;
 function entry(parent,locale){
  if(locale==='en'||!globalThis.CCNReaderRelease)return;
  const box=el('div','','tf-shortcut');box.hidden=true;parent.append(box);
  if(!latest)latest=fetch('local-content/monthly-digests/training-free-index.json'+(globalThis.CCNReaderRelease.assetQuery||''))
   .then(r=>r.ok?r.json():null).catch(()=>null);
  latest.then(d=>{
   if(!box.isConnected||!d?.tracks?.length)return;
   box.append(el('strong','免训练推理压缩 · '+d.period_id));
   for(const t of d.tracks)box.append(link(t.label+' →',href(d,t.first)));
   box.hidden=false;
  });
 }
 function shortcut(parent,d,locale,topic=''){
  const f=d?.training_free;
  if(!f||locale==='en')return;
  const rows=f.entries.filter(e=>e.track!=='control'&&(!topic||e.topics.includes(topic)));
  if(!rows.length)return;
  const box=el('div','','tf-shortcut');
  box.append(el('strong',topic?'免训练研究对照':'免训练推理压缩'));
  if(topic){
   for(const e of rows)box.append(entryLink(d,e));
  }else{
   for(const t of f.tracks.slice(0,2))box.append(link(t.label+' →',href(d,t.first)));
  }
  parent.append(box);
 }
 function mount(parent,d,locale,topics){
  const f=d.training_free;
  if(!f||locale==='en')return;
  const names=new Map(topics.map(t=>[t.compression_topic_id,t.title_zh]));
  const query=new URLSearchParams(location.search);
  const preferred=f.entries.find(e=>e.id===query.get('study'));
  let track=preferred?.track||'vision',chosen=preferred?.id,ordered=false;
  const root=el('section','','tf-guide');
  root.id='training-free-guide';root.dataset.sectionOutline='false';
  root.setAttribute('aria-label','免训练推理压缩研究');
  const head=el('header','','tf-heading');
  const newest=f.entries.filter(e=>e.paper).map(e=>e.date).sort().at(-1);
  head.append(el('h3','免训练推理压缩'),el('span','最新首投 '+newest+' · 核对 '+f.reviewed.slice(5)+' · 作者数据，本站未复现'));
  const nav=el('div','','tf-switch');nav.setAttribute('role','group');nav.setAttribute('aria-label','选择研究方向');
  const lead=el('p','','tf-lead'),why=el('p','','tf-why');
  const filters=el('div','','tf-tools');
  const search=el('input');search.type='search';search.placeholder='跨方向查方法、模型、指标或论文编号';search.setAttribute('aria-label','跨方向搜索研究证据');
  const prep=el('select');prep.setAttribute('aria-label','准备条件');
  for(const [key,name] of Object.entries({'':'全部准备条件',...labels})){
   const option=el('option',name);option.value=key;prep.append(option);
  }
  const order=el('select');order.setAttribute('aria-label','排列方式');
  for(const [value,name] of [['focus','研究优先'],['recent','最新在前']]){
   const option=el('option',name);option.value=value;order.append(option);
  }
  const status=el('span','','tf-count');status.setAttribute('role','status');
  filters.append(search,prep,order,status);
  const board=el('div','','tf-board'),list=el('div','','tf-list'),panel=el('article','','tf-panel');
  panel.setAttribute('aria-live','polite');panel.setAttribute('aria-atomic','true');
  panel.dataset.sectionOutline='false';board.append(list,panel);
  const note=el('details','','tf-help'),candidates=f.entries.filter(e=>e.candidate).length;
  const inventory=Object.keys(d.candidate_audit.mapping).length;
  const papers=f.entries.filter(e=>e.paper).length;
  note.append(el('summary','选入标准与覆盖范围 · '+papers+' 篇论文、'+(f.entries.length-papers)+' 项工程记录'),
   el('p','这里的免训练指不做梯度训练或微调。校准、闭式补偿、反向打分和硬件测量仍有成本，部分方法会改写权重。选择「无需离线校准」可先看能直接在推理阶段尝试的方法，逐请求的额外计算仍须计时。'),
   el('p','优先选入给出同条件对照、能说明失败边界或能在推理框架里验证的工作。研究优先按问题与复现实用性编排，日期取论文首投或工程事件日。方法名相同也要核对版本。'),
   el('p','本期核查库共 '+inventory+' 篇，其中 '+f.first_published+' 篇当月首投、'+(inventory-f.first_published)+' 篇往期首投。本栏从库中选出 '+candidates+' 篇，另补 '+(papers-candidates)+' 篇新稿和往期工作。下方保留全库检索。'),
   el('p',f.coverage));
  const sources=el('div','','tf-links');
  for(const k of ['CL','CV','LG','AI','DC','AR','SD','MM'])sources.append(link('arXiv · cs.'+k+' ↗','https://arxiv.org/list/cs.'+k+'/new',true));
  sources.append(link('Hugging Face 每日论文 ↗','https://huggingface.co/papers',true));note.append(sources);
  const lab=el('details','','tf-lab');
  lab.append(el('summary',f.protocols.length+' 组研究方案 · 对照、指标与改判条件'));
  const labNav=el('div','','tf-switch'),labBody=el('div','','tf-lab-body');
  lab.append(labNav,labBody);
  const field=(body,key,value)=>{
   const p=el('p');p.append(el('strong',key),document.createTextNode(value));body.append(p);
  };
  function experiment(i){
   const [label,title,plan,metric,stop,...ids]=f.protocols[i];
   [...labNav.children].forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
   labBody.replaceChildren(el('h4',title));
   field(labBody,'实验分组',plan);field(labBody,'如何测量',metric);field(labBody,'何时改判',stop);
   const related=el('div','','tf-links');
   for(const id of ids){const e=f.entries.find(v=>v.id===id);related.append(link(e.name+' →',href(d,id)));}
   labBody.append(related);
  }
  f.protocols.forEach(([label],i)=>labNav.append(action(label,()=>experiment(i))));
  const engines=el('details','','tf-help');engines.append(el('summary','可用的推理框架与对照实现'));
  for(const [name,url,desc] of f.links){const p=el('p');p.append(link(name+' ↗',url,true),document.createTextNode('　'+desc));engines.append(p);}
  root.append(head,nav,lead,why,filters,board,lab);
  if(f.watch?.length){
   const watch=el('details','','tf-help tf-watch');
   watch.append(el('summary','相关研究线索 · '+f.watch.length+' 篇待进一步验证'),
    el('p','这些工作涉及相邻技术、测试偏差或额外训练。这里只列下一步要核实的问题，不计入上方免训练结果。'));
   for(const [date,id,name,why] of f.watch){
    const row=el('p');
    row.append(el('time',date.slice(5)),link(name+' ↗','https://arxiv.org/abs/'+id,true),document.createTextNode(why));
    watch.append(row);
   }
   root.append(watch);
  }
  root.append(engines,note);
  parent.append(root);
  function choose(e,update){
   chosen=e.id;
   for(const button of list.children)button.setAttribute('aria-pressed',String(button.dataset.id===chosen));
   const meta=el('div','','tf-meta');
   meta.append(el('strong',e.name),el('span',labels[e.prep]),el('span',e.date+(e.paper?' 首投 · '+e.paper:' · 工程记录')));
   const evidence=el('div','','tf-result');field(evidence,'作者结果',e.result);
   panel.replaceChildren(meta,el('h4',e.question),el('p',e.setup,'tf-setup'),evidence);
   field(panel,'压缩机制',e.mechanism);field(panel,'结论边界',e.caveat);field(panel,'建议验证',e.test);
   const refs=el('div','','tf-links');
   refs.append(link('原文 · '+e.locator+' ↗',e.url,true));
   if(e.code)refs.append(link(e.paper?'作者实现 ↗':'版本说明 ↗',e.code,true));
   for(const id of e.topics)refs.append(link((names.get(id)||id)+' →','topic.html?'+new URLSearchParams({topic:id,month:d.period_id,scope:d.scope_id})+'#topic-monthly-review'));
   refs.append(link('单项链接',href(d,e.id)));panel.append(refs);
   const p=f.protocols.findIndex(row=>row.slice(5).includes(e.id));
   experiment(p<0?0:p);
   if(update){
    const u=new URL(location.href);u.searchParams.set('study',e.id);
    history.replaceState(history.state,'',u.pathname+u.search+u.hash);
   }
  }
  function draw(update=true){
   const terms=search.value.trim().split(/\s+/).filter(Boolean).map(norm);
   const active=f.tracks.find(t=>t.id===track);
   const searching=terms.length>0;
   lead.textContent=searching?'跨方向检索 · 包含需训练的对照项':active.lead;
   why.textContent=searching?'结果按实验条件标明是否需要校准或训练。选择上方方向可退出检索。':active.why;
   [...nav.children].forEach((b,i)=>b.setAttribute('aria-pressed',String(!searching&&f.tracks[i].id===track)));
   let matches=f.entries.filter(e=>(searching||e.track===track)&&(!prep.value||e.prep===prep.value)&&terms.every(k=>
    norm([e.id,e.name,e.metric,e.tag,e.paper||'',e.question,e.mechanism,e.setup,e.caveat,e.result,e.test,labels[e.prep],...e.topics.map(id=>names.get(id))].join(' ')).includes(k)));
   if(ordered)matches.sort((a,b)=>b.date.localeCompare(a.date));
   const item=matches.find(e=>e.id===chosen)||matches[0];
   status.textContent=matches.length+' 项';
   list.replaceChildren();panel.replaceChildren();
   if(!item){
    if(update&&new URLSearchParams(location.search).has('study')){
     const u=new URL(location.href);u.searchParams.delete('study');
     history.replaceState(history.state,'',u.pathname+u.search+u.hash);
    }
    panel.append(el('p','未找到匹配记录。可换关键词，或在下方核查库继续检索。'),action('清除筛选',()=>reset(track)));
    return;
   }
   for(const e of matches){
    const b=action('',()=>choose(e,true));
    b.dataset.id=e.id;b.append(el('span',e.date.slice(5)+'  /  '+e.tag+(e.prep==='fit'?' · 需训练':'')),el('strong',e.name),el('small',e.metric));
    list.append(b);
   }
   choose(item,update);
   const selected=[...list.children].find(b=>b.dataset.id===chosen);
   // The monthly report is assembled off-DOM. Measure after the report is attached.
   requestAnimationFrame(()=>{
    if(!selected.isConnected||selected.dataset.id!==chosen)return;
    list.scrollTop=Math.max(0,selected.offsetTop-7);
    list.scrollLeft=Math.max(0,selected.offsetLeft-10);
   });
  }
  function reset(next){
   track=next;chosen='';search.value='';prep.value='';draw();
  }
  for(const t of f.tracks)nav.append(action(t.label+' '+f.entries.filter(e=>e.track===t.id).length,()=>reset(t.id)));
  search.addEventListener('input',()=>{chosen='';draw();});
  prep.addEventListener('change',()=>{chosen='';if(prep.value==='fit')track='control';else if(prep.value&&track==='control')track='vision';draw();});
  order.addEventListener('change',()=>{ordered=order.value==='recent';chosen='';draw();});
  draw(false);
  if(preferred)requestAnimationFrame(()=>{
   if(root.isConnected&&!root.closest('[hidden]')&&new URLSearchParams(location.search).get('study')===preferred.id)root.scrollIntoView({block:'start'});
  });
 }
 let cloudIndex;
 function cloud(parent,locale,month='',topic=''){
  if(locale==='en'||!globalThis.CCNReaderRelease)return;
  const box=el('div','','tf-shortcut');box.hidden=true;parent.append(box);
  if(!cloudIndex)cloudIndex=fetch('local-content/monthly-digests/cloud-index.json'+(globalThis.CCNReaderRelease.assetQuery||''))
   .then(r=>r.ok?r.json():null).catch(()=>null);
  cloudIndex.then(d=>{
   if(!box.isConnected||!d?.months?.length)return;
   const months=month==='archive'?d.months:month?[month]:d.months.slice(0,1);
   const anchor=d.topics?.[topic]?'#'+d.topics[topic]:'';
   if(!months.every(m=>/^20\d\d-\d\d$/.test(m)&&d.months.includes(m)))return;
   box.append(el('strong','月度追踪 · 自动初筛'));
   for(const m of months){
    if(month==='archive'&&d.review_months?.includes(m))
     box.append(link(m+' 复核与研究判断 →','index.html?reviewMonth='+m+'#view-updates'));
    box.append(link(m+(anchor?' 相关线索':' 论文与产业动态')+' →','/monthly/'+m+'.html'+anchor));
   }
   box.hidden=false;
  });
 }
 globalThis.CCNTrainingFree=Object.freeze({mount,shortcut,entry,entryLink,cloud});
})();
